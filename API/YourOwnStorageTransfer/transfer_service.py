import logging
import os
import tempfile
import secrets
from datetime import datetime, timezone

import requests

import database
from config import (
    PROVIDER_APIS,
    MAX_TRANSFER_SIZE,
    HTTP_CONNECT_TIMEOUT,
    HTTP_READ_TIMEOUT,
)

logger = logging.getLogger(__name__)
PROVIDERS = frozenset(PROVIDER_APIS)


class MultipartFileStream:
    """Encodeur multipart minimal en flux, sans charger le fichier complet en mémoire."""
    def __init__(self, filename, fileobj, content_type, on_progress=None):
        self.boundary = "----YourOwnStorage" + secrets.token_hex(16)
        safe_name = str(filename).replace("\r", "_").replace("\n", "_").replace('"', "'")
        safe_type = str(content_type or "application/octet-stream").replace("\r", "").replace("\n", "")
        self.fileobj = fileobj
        self.on_progress = on_progress
        self.prefix = (
            f'--{self.boundary}\r\n'
            f'Content-Disposition: form-data; name="file"; filename="{safe_name}"\r\n'
            f'Content-Type: {safe_type}\r\n\r\n'
        ).encode("utf-8")
        self.suffix = f'\r\n--{self.boundary}--\r\n'.encode("ascii")
        current = fileobj.tell()
        fileobj.seek(0, os.SEEK_END)
        self.file_size = fileobj.tell()
        fileobj.seek(0)
        self.length = len(self.prefix) + self.file_size + len(self.suffix)

    def __len__(self):
        return self.length

    @property
    def content_type(self):
        return f"multipart/form-data; boundary={self.boundary}"

    def __iter__(self):
        yield self.prefix
        sent = 0
        while True:
            chunk = self.fileobj.read(1024 * 1024)
            if not chunk:
                break
            sent += len(chunk)
            if self.on_progress:
                self.on_progress(sent, self.file_size)
            yield chunk
        yield self.suffix


def clean_relative_path(value: str, allow_empty: bool = False) -> str:
    value = (value or "").replace("\\", "/").strip()
    parts = [part for part in value.split("/") if part not in ("", ".")]
    if any(part == ".." for part in parts) or value.startswith("/"):
        raise ValueError("Chemin relatif invalide")
    cleaned = "/".join(parts)
    if not cleaned and not allow_empty:
        raise ValueError("Le chemin du fichier est obligatoire")
    return cleaned


def file_name_from_path(path: str) -> str:
    return path.rsplit("/", 1)[-1]


def _update(transfer_id, user_id, **values):
    database.update_transfer(transfer_id, user_id, values)


def _set_progress(transfer_id, user_id, progress):
    _update(transfer_id, user_id, progress=max(0, min(99, int(progress))))


def execute_transfer(
    transfer_id: str,
    user_id: str,
    access_token: str,
    app_id: str,
    source_provider: str,
    destination_provider: str,
    source_path: str,
    destination_path: str,
):
    """Copie côté serveur via les API V1; aucun fichier ne transite par le navigateur du client."""
    started = datetime.now(timezone.utc).isoformat()
    headers = {"Authorization": "Bearer " + access_token, "X-App-ID": app_id}
    source_url = PROVIDER_APIS[source_provider] + "/api/storage/download"
    destination_url = PROVIDER_APIS[destination_provider] + "/api/storage/upload"
    filename = file_name_from_path(source_path)
    temp = None

    try:
        _update(transfer_id, user_id, status="running", progress=1, started_at=started, error_message=None)

        # Vérification préalable : V2 refuse les doublons afin d'éviter tout écrasement silencieux.
        destination_folder = destination_path.rsplit("/", 1)[0] if "/" in destination_path else ""
        folder_check = requests.get(
            PROVIDER_APIS[destination_provider] + "/api/storage/files",
            params={"path": destination_folder},
            headers=headers,
            timeout=(HTTP_CONNECT_TIMEOUT, HTTP_READ_TIMEOUT),
        )
        if not folder_check.ok:
            raise RuntimeError(
                "Impossible de vérifier le dossier de destination. Vérifie qu'il existe et que ton compte dispose des droits de lecture et d'écriture."
            )
        destination_entries = folder_check.json().get("entries", [])
        if any(str(item.get("name", "")).casefold() == filename.casefold() for item in destination_entries):
            raise RuntimeError(
                f"Un fichier nommé « {filename} » existe déjà dans la destination. Aucun fichier n'a été écrasé."
            )

        with requests.get(
            source_url,
            params={"path": source_path},
            headers=headers,
            stream=True,
            timeout=(HTTP_CONNECT_TIMEOUT, HTTP_READ_TIMEOUT),
        ) as source_response:
            if not source_response.ok:
                detail = source_response.text[:500]
                raise RuntimeError(f"Lecture source refusée ({source_response.status_code}) : {detail}")

            content_length = source_response.headers.get("Content-Length")
            total = int(content_length) if content_length and content_length.isdigit() else None
            if total is not None and total > MAX_TRANSFER_SIZE:
                raise RuntimeError(
                    f"Fichier trop volumineux ({total} octets). Limite V2 : {MAX_TRANSFER_SIZE} octets."
                )
            _update(transfer_id, user_id, file_size=total)

            # Tampon temporaire serveur : évite le passage par le PC et permet un multipart lisible.
            temp = tempfile.SpooledTemporaryFile(max_size=8 * 1024 * 1024, mode="w+b")
            copied = 0
            for chunk in source_response.iter_content(chunk_size=1024 * 1024):
                if not chunk:
                    continue
                copied += len(chunk)
                if copied > MAX_TRANSFER_SIZE:
                    raise RuntimeError(f"Fichier supérieur à la limite V2 de {MAX_TRANSFER_SIZE} octets.")
                temp.write(chunk)
                if total:
                    _set_progress(transfer_id, user_id, min(40, int(copied / total * 40)))
            temp.seek(0)

            mime = source_response.headers.get("Content-Type", "application/octet-stream").split(";", 1)[0]
            last_saved = {"bytes": 0}

            def on_upload(sent, file_total):
                if sent - last_saved["bytes"] >= 2 * 1024 * 1024 or sent >= file_total:
                    last_saved["bytes"] = sent
                    ratio = sent / max(1, file_total)
                    _set_progress(transfer_id, user_id, 40 + int(ratio * 59))

            body = MultipartFileStream(filename, temp, mime, on_upload)
            upload_headers = {**headers, "Content-Type": body.content_type, "Content-Length": str(len(body))}
            with requests.post(
                destination_url,
                params={"path": destination_path},
                headers=upload_headers,
                data=body,
                timeout=(HTTP_CONNECT_TIMEOUT, HTTP_READ_TIMEOUT),
            ) as destination_response:
                if not destination_response.ok:
                    detail = destination_response.text[:500]
                    raise RuntimeError(
                        f"Écriture destination refusée ({destination_response.status_code}) : {detail}"
                    )

        completed = datetime.now(timezone.utc).isoformat()
        _update(
            transfer_id,
            user_id,
            status="completed",
            progress=100,
            file_size=copied,
            completed_at=completed,
            error_message=None,
        )
    except Exception as exc:
        logger.exception("Transfer %s failed", transfer_id)
        _update(
            transfer_id,
            user_id,
            status="failed",
            completed_at=datetime.now(timezone.utc).isoformat(),
            error_message=str(exc)[:1000],
        )
    finally:
        if temp is not None:
            try:
                temp.close()
            except Exception:
                pass


def prepare_transfer(app_id, source_provider, destination_provider, source_path, destination_folder):
    if source_provider not in PROVIDERS or destination_provider not in PROVIDERS:
        raise ValueError("Fournisseur source ou destination inconnu")
    if source_provider == destination_provider:
        raise ValueError("La source et la destination doivent être deux fournisseurs différents")
    if not app_id or len(app_id) > 80:
        raise ValueError("Identifiant d'application invalide")
    source_path = clean_relative_path(source_path)
    destination_folder = clean_relative_path(destination_folder, allow_empty=True)
    filename = file_name_from_path(source_path)
    destination_path = "/".join(part for part in (destination_folder, filename) if part)
    return source_path, destination_path, filename
