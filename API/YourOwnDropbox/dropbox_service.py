import json
import requests
from dropbox import Dropbox
from dropbox.exceptions import ApiError, AuthError

import database
from config import (
    DROPBOX_APP_KEY, DROPBOX_APP_SECRET, DROPBOX_TOKEN_URL,
    DROPBOX_ROOT_NAME,
)
from security import decrypt_secret


def safe_path(path: str) -> list[str]:
    value = (path or "").replace("\\", "/").strip().strip("/")
    if "\x00" in value:
        raise ValueError("Chemin invalide")
    parts = value.split("/") if value else []
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError("Le chemin contient un segment interdit")
    if any(len(part) > 200 or ":" in part for part in parts):
        raise ValueError("Nom de dossier ou fichier invalide")
    return parts


def _dbx(user_id: str) -> Dropbox:
    connection = database.get_connection(user_id)
    if not connection or not connection.get("refresh_token_encrypted"):
        raise ValueError("Aucun compte Dropbox connecté")
    refresh_token = decrypt_secret(connection["refresh_token_encrypted"])
    token_response = requests.post(
        DROPBOX_TOKEN_URL,
        data={
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "client_id": DROPBOX_APP_KEY,
            "client_secret": DROPBOX_APP_SECRET,
        },
        timeout=30,
    )
    if not token_response.ok:
        raise ValueError("Impossible de renouveler l'accès Dropbox. Reconnectez votre compte.")
    access_token = token_response.json().get("access_token")
    if not access_token:
        raise ValueError("Dropbox n'a pas fourni de jeton d'accès")
    return Dropbox(oauth2_access_token=access_token)


def _path(parts: list[str]) -> str:
    return "/" + "/".join(parts) if parts else ""


def _ensure_folder(dbx: Dropbox, path: str):
    try:
        dbx.files_get_metadata(path)
    except ApiError:
        dbx.files_create_folder_v2(path, autorename=False)


def _app_root(dbx: Dropbox, app_id: str) -> str:
    # Les app_id sont des identifiants techniques, pas des chemins libres.
    if not app_id or len(app_id) > 80 or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for c in app_id):
        raise ValueError("Identifiant applicatif invalide")
    root = f"/{DROPBOX_ROOT_NAME}"
    app_root = f"{root}/{app_id}"
    _ensure_folder(dbx, root)
    _ensure_folder(dbx, app_root)
    return app_root


def _resolve(dbx: Dropbox, app_id: str, relative_path: str) -> str:
    parts = safe_path(relative_path)
    root = _app_root(dbx, app_id)
    return root + ("/" + "/".join(parts) if parts else "")


def list_files(user_id: str, app_id: str, path: str = ""):
    dbx = _dbx(user_id)
    target = _resolve(dbx, app_id, path)
    try:
        result = dbx.files_list_folder(target)
        entries = list(result.entries)
        while result.has_more:
            result = dbx.files_list_folder_continue(result.cursor)
            entries.extend(result.entries)
    except ApiError as exc:
        raise ValueError("Impossible de lister ce dossier Dropbox") from exc

    output = []
    for item in entries:
        is_folder = item.__class__.__name__ == "FolderMetadata"
        output.append({
            "name": item.name,
            "path": item.path_display,
            "id": item.id,
            "type": "folder" if is_folder else "file",
            "size": getattr(item, "size", None),
            "modified": getattr(item, "server_modified", None).isoformat()
                if getattr(item, "server_modified", None) else None,
        })
    return sorted(output, key=lambda x: (x["type"] != "folder", x["name"].lower()))


def create_folder(user_id: str, app_id: str, relative_path: str):
    parts = safe_path(relative_path)
    if not parts:
        raise ValueError("Le nom du dossier est obligatoire")
    dbx = _dbx(user_id)
    target = _resolve(dbx, app_id, relative_path)
    try:
        metadata = dbx.files_create_folder_v2(target, autorename=False).metadata
        return {"name": metadata.name, "path": metadata.path_display, "type": "folder"}
    except ApiError as exc:
        raise ValueError("Création du dossier impossible (il existe peut-être déjà)") from exc


def upload_file(user_id: str, app_id: str, relative_path: str, content: bytes, content_type: str = "application/octet-stream"):
    parts = safe_path(relative_path)
    if not parts:
        raise ValueError("Le chemin du fichier est obligatoire")
    dbx = _dbx(user_id)
    target = _resolve(dbx, app_id, relative_path)
    try:
        metadata = dbx.files_upload(
            content, target, mode=__import__("dropbox").files.WriteMode.overwrite,
            mute=True,
        )
        return {"name": metadata.name, "path": metadata.path_display, "size": metadata.size}
    except ApiError as exc:
        raise ValueError("Dépôt du fichier impossible") from exc


def download_file(user_id: str, app_id: str, relative_path: str):
    dbx = _dbx(user_id)
    target = _resolve(dbx, app_id, relative_path)
    try:
        metadata, response = dbx.files_download(target)
        return metadata.name, response.content
    except ApiError as exc:
        raise ValueError("Téléchargement impossible : fichier introuvable ou inaccessible") from exc


def delete_file(user_id: str, app_id: str, relative_path: str):
    dbx = _dbx(user_id)
    target = _resolve(dbx, app_id, relative_path)
    try:
        dbx.files_delete_v2(target)
        return True
    except ApiError as exc:
        raise ValueError("Suppression impossible : fichier introuvable ou inaccessible") from exc


def get_account_status(user_id: str, app_id: str):
    connection = database.get_connection(user_id)
    if not connection:
        return {"connected": False, "app_id": app_id, "root": DROPBOX_ROOT_NAME}
    dbx = _dbx(user_id)
    try:
        account = dbx.users_get_current_account()
        root = _app_root(dbx, app_id)
    except (ApiError, AuthError) as exc:
        raise ValueError("Impossible de vérifier le compte Dropbox") from exc
    quota = None
    try:
        usage = dbx.users_get_space_usage()
        allocation = usage.allocation.get_allocated() if hasattr(usage.allocation, "get_allocated") else usage.allocation
        total = getattr(allocation, "allocated", None)
        used = getattr(usage, "used", None)
        if total is not None and used is not None:
            quota = {"total": int(total), "used": int(used), "available": max(0, int(total) - int(used))}
    except Exception as exc:
        # Le quota est facultatif : une indisponibilité ne doit pas bloquer l'explorateur.
        import logging
        logging.getLogger(__name__).warning("Quota Dropbox indisponible: %s", exc)
    return {
        "connected": True,
        "email": connection.get("email") or account.email,
        "display_name": connection.get("display_name") or account.name.display_name,
        "account_id": connection.get("account_id") or account.account_id,
        "app_id": app_id,
        "root": DROPBOX_ROOT_NAME,
        "app_folder": app_id,
        "app_path": root,
        "connected_at": connection.get("updated_at"),
        "quota": quota,
    }
