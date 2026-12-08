import logging
import os
import tempfile
import secrets
import time
from datetime import datetime, timezone

import requests

import database
from config import PROVIDER_APIS, MAX_TRANSFER_SIZE, HTTP_CONNECT_TIMEOUT, HTTP_READ_TIMEOUT

logger = logging.getLogger(__name__)
PROVIDERS = frozenset(PROVIDER_APIS)
CHUNK_SIZE = 1024 * 1024


class MultipartFileStream:
    """Encodeur multipart en flux, sans charger une seconde fois le fichier en mémoire."""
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
            chunk = self.fileobj.read(CHUNK_SIZE)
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


def _progress(transfer_id, user_id, value, **extra):
    _update(transfer_id, user_id, progress=max(0, min(99, int(value))), **extra)


def _provider_headers(access_token, app_id):
    return {"Authorization": "Bearer " + access_token, "X-App-ID": app_id}


def _list_folder(provider, folder, headers):
    response = requests.get(
        PROVIDER_APIS[provider] + "/api/storage/files",
        params={"path": folder}, headers=headers,
        timeout=(HTTP_CONNECT_TIMEOUT, HTTP_READ_TIMEOUT),
    )
    if not response.ok:
        raise RuntimeError(f"Lecture du dossier {provider} impossible ({response.status_code}).")
    payload = response.json()
    return payload.get("entries", [])


def _find_file(provider, path, headers):
    folder = path.rsplit("/", 1)[0] if "/" in path else ""
    filename = file_name_from_path(path)
    return next((item for item in _list_folder(provider, folder, headers)
                 if item.get("type") == "file" and str(item.get("name", "")).casefold() == filename.casefold()), None)


def _find_file_retry(provider, path, headers, attempts=5, delay=1.0):
    """Absorbe un court délai de visibilité éventuel des API cloud après écriture/suppression."""
    last_error = None
    for attempt in range(attempts):
        try:
            found = _find_file(provider, path, headers)
            if found is not None or attempt == attempts - 1:
                return found
        except Exception as exc:
            last_error = exc
            if attempt == attempts - 1:
                raise
        time.sleep(delay)
    if last_error:
        raise last_error
    return None


def execute_transfer(transfer_id, user_id, access_token, app_id,
                     source_provider, destination_provider, source_path, destination_path):
    """Déplace un fichier : copie, vérification destination, puis suppression source."""
    started = datetime.now(timezone.utc).isoformat()
    headers = _provider_headers(access_token, app_id)
    source_url = PROVIDER_APIS[source_provider]
    destination_url = PROVIDER_APIS[destination_provider]
    filename = file_name_from_path(source_path)
    temp = None
    copied = 0

    try:
        _update(transfer_id, user_id, status="running", stage="checking_source", progress=1,
                started_at=started, error_message=None, source_deleted=False, destination_verified=False)

        source_entry = _find_file(source_provider, source_path, headers)
        if not source_entry:
            raise RuntimeError("Le fichier source est introuvable. Aucun déplacement n'a été effectué.")
        expected_size = source_entry.get("size")
        if expected_size is not None and int(expected_size) > MAX_TRANSFER_SIZE:
            raise RuntimeError(f"Fichier trop volumineux. Limite : {MAX_TRANSFER_SIZE} octets.")
        _update(transfer_id, user_id, file_size=expected_size, stage="checking_destination")

        destination_entry = _find_file(destination_provider, destination_path, headers)
        if destination_entry:
            raise RuntimeError(f"Un fichier nommé « {filename} » existe déjà à destination. Aucun fichier n'a été écrasé.")

        _update(transfer_id, user_id, stage="downloading", progress=2, bytes_transferred=0)
        temp = tempfile.SpooledTemporaryFile(max_size=8 * 1024 * 1024, mode="w+b")
        with requests.get(source_url + "/api/storage/download", params={"path": source_path},
                          headers=headers, stream=True,
                          timeout=(HTTP_CONNECT_TIMEOUT, HTTP_READ_TIMEOUT)) as response:
            if not response.ok:
                raise RuntimeError(f"Téléchargement source refusé ({response.status_code}) : {response.text[:400]}")
            header_size = response.headers.get("Content-Length")
            total = int(header_size) if header_size and header_size.isdigit() else expected_size
            downloaded = 0
            for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                if not chunk:
                    continue
                downloaded += len(chunk)
                if downloaded > MAX_TRANSFER_SIZE:
                    raise RuntimeError(f"Fichier supérieur à la limite de {MAX_TRANSFER_SIZE} octets.")
                temp.write(chunk)
                percent = 2 + int(downloaded / total * 33) if total else 2
                _progress(transfer_id, user_id, min(35, percent), bytes_transferred=downloaded,
                          file_size=total, stage="downloading")
            copied = downloaded
        if total is not None and copied != int(total):
            raise RuntimeError(f"Téléchargement incomplet : {copied} octets reçus sur {total} attendus.")
        temp.seek(0)

        _update(transfer_id, user_id, stage="uploading", progress=36, file_size=copied, bytes_transferred=copied)
        mime = "application/octet-stream"
        last_saved = {"bytes": 0}

        def on_upload(sent, file_total):
            if sent - last_saved["bytes"] >= 512 * 1024 or sent >= file_total:
                last_saved["bytes"] = sent
                percent = 36 + int(sent / max(1, file_total) * 49)
                _progress(transfer_id, user_id, percent, stage="uploading", bytes_transferred=sent)

        body = MultipartFileStream(filename, temp, mime, on_upload)
        upload_headers = {**headers, "Content-Type": body.content_type, "Content-Length": str(len(body))}
        with requests.post(destination_url + "/api/storage/upload", params={"path": destination_path},
                           headers=upload_headers, data=body,
                           timeout=(HTTP_CONNECT_TIMEOUT, HTTP_READ_TIMEOUT)) as response:
            if not response.ok:
                raise RuntimeError(f"Écriture destination refusée ({response.status_code}) : {response.text[:400]}")

        _update(transfer_id, user_id, stage="verifying_destination", progress=87)
        verified = _find_file_retry(destination_provider, destination_path, headers)
        if not verified:
            raise RuntimeError("L'envoi a répondu positivement, mais le fichier n'est pas visible dans le dossier destination. La source est conservée.")
        destination_size = verified.get("size")
        if destination_size is not None and int(destination_size) != copied:
            raise RuntimeError(f"Taille différente à destination ({destination_size} octets au lieu de {copied}). La source est conservée.")
        _update(transfer_id, user_id, destination_verified=True, stage="destination_verified", progress=91)

        # La source n'est supprimée qu'après vérification positive de la copie.
        _update(transfer_id, user_id, stage="deleting_source", progress=94, source_delete_attempted=True)
        delete_response = requests.delete(
            source_url + "/api/storage/file", params={"path": source_path}, headers=headers,
            timeout=(HTTP_CONNECT_TIMEOUT, HTTP_READ_TIMEOUT),
        )
        if not delete_response.ok:
            # Un timeout/réseau peut masquer une suppression qui a réellement abouti.
            still_there = _find_file_retry(source_provider, source_path, headers)
            if still_there:
                raise RuntimeError("Copie vérifiée à destination, mais suppression de la source refusée. Les deux fichiers sont conservés.")
        else:
            # Confirmation indépendante de la suppression côté source.
            still_there = _find_file_retry(source_provider, source_path, headers)
            if still_there:
                raise RuntimeError("Copie vérifiée à destination, mais le fichier source est toujours présent. Vérifie manuellement avant toute nouvelle tentative.")

        _update(transfer_id, user_id, status="completed", stage="completed", progress=100,
                bytes_transferred=copied, file_size=copied, source_deleted=True,
                destination_verified=True, completed_at=datetime.now(timezone.utc).isoformat(), error_message=None)
    except Exception as exc:
        logger.exception("Transfer %s failed", transfer_id)
        _update(transfer_id, user_id, status="failed", stage="failed",
                completed_at=datetime.now(timezone.utc).isoformat(), error_message=str(exc)[:1000])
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
