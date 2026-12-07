import io
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request as GoogleRequest
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload, MediaIoBaseDownload
from googleapiclient.errors import HttpError

import database
from config import GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GOOGLE_TOKEN_URL, GOOGLE_DRIVE_ROOT_NAME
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


def get_drive(user_id: str):
    connection = database.get_connection(user_id)
    if not connection or not connection.get("refresh_token_encrypted"):
        raise ValueError("Aucun compte Google Drive connecté")
    refresh_token = decrypt_secret(connection["refresh_token_encrypted"])
    credentials = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri=GOOGLE_TOKEN_URL,
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET,
        scopes=["https://www.googleapis.com/auth/drive.file"],
    )
    credentials.refresh(GoogleRequest())
    return build("drive", "v3", credentials=credentials, cache_discovery=False)


def _escape_query(value: str) -> str:
    return value.replace("\\", "\\\\").replace("'", "\\'")



def _find_folder(drive, name: str, parent_id: str):
    q = (
        "mimeType = 'application/vnd.google-apps.folder' and trashed = false "
        f"and name = '{_escape_query(name)}' and '{parent_id}' in parents"
    )
    response = drive.files().list(
        q=q,
        pageSize=100,
        fields="files(id,name,mimeType,modifiedTime)"
    ).execute()

    files = response.get("files", [])
    return files[0] if files else None



def _create_folder(drive, name: str, parent_id: str):
    metadata = {"name": name, "mimeType": "application/vnd.google-apps.folder", "parents": [parent_id]}
    return drive.files().create(body=metadata, fields="id,name,mimeType").execute()


def _ensure_folder(drive, name: str, parent_id: str):
    return _find_folder(drive, name, parent_id) or _create_folder(drive, name, parent_id)


def find_app_root(drive, app_id: str):
    root = _find_folder(drive, GOOGLE_DRIVE_ROOT_NAME, "root")
    if not root:
        return None
    return _find_folder(drive, app_id, root["id"])


def get_app_root(drive, app_id: str):
    root = _ensure_folder(drive, GOOGLE_DRIVE_ROOT_NAME, "root")
    return _ensure_folder(drive, app_id, root["id"])


def _resolve_parent(drive, app_id: str, parts: list[str], create: bool = True):
    folder = get_app_root(drive, app_id) if create else find_app_root(drive, app_id)
    if not folder:
        raise FileNotFoundError("Dossier applicatif introuvable")
    for segment in parts:
        found = _find_folder(drive, segment, folder["id"])
        if not found:
            if not create:
                raise FileNotFoundError("Dossier introuvable")
            found = _create_folder(drive, segment, folder["id"])
        folder = found
    return folder


def ensure_app_folder(user_id: str, app_id: str):
    drive = get_drive(user_id)
    folder = get_app_root(drive, app_id)
    return {"id": folder["id"], "name": folder["name"], "root": GOOGLE_DRIVE_ROOT_NAME}


def list_files(user_id: str, app_id: str, path: str = ""):
    drive = get_drive(user_id)
    if path:
        parent = _resolve_parent(drive, app_id, safe_path(path), create=False)
    else:
        parent = find_app_root(drive, app_id)
        if not parent:
            return []
    q = f"'{parent['id']}' in parents and trashed = false"
    items, token = [], None
    while True:
        response = drive.files().list(
            q=q, pageSize=1000, pageToken=token,
            fields="nextPageToken,files(id,name,mimeType,size,modifiedTime)",
            orderBy="folder,name",
        ).execute()
        for item in response.get("files", []):
            items.append({
                "id": item["id"], "name": item["name"],
                "type": "folder" if item.get("mimeType") == "application/vnd.google-apps.folder" else "file",
                "size": int(item["size"]) if item.get("size") else None,
                "modified": item.get("modifiedTime"),
            })
        token = response.get("nextPageToken")
        if not token:
            break
    return items


def create_folder(user_id: str, app_id: str, path: str):
    parts = safe_path(path)
    if not parts:
        raise ValueError("Indique un nom de dossier")
    drive = get_drive(user_id)
    parent = _resolve_parent(drive, app_id, parts[:-1])
    folder = _ensure_folder(drive, parts[-1], parent["id"])
    return {"id": folder["id"], "name": folder["name"], "path": "/".join(parts)}


def upload_file(user_id: str, app_id: str, path: str, content: bytes, content_type: str):
    parts = safe_path(path)
    if not parts:
        raise ValueError("Indiquez un chemin de fichier")
    drive = get_drive(user_id)
    parent = _resolve_parent(drive, app_id, parts[:-1])
    name = parts[-1]
    q = f"'{parent['id']}' in parents and name = '{_escape_query(name)}' and trashed = false"
    existing = drive.files().list(q=q, pageSize=10, fields="files(id,name)").execute().get("files", [])
    media = MediaIoBaseUpload(io.BytesIO(content), mimetype=content_type or "application/octet-stream", resumable=True)
    if existing:
        result = drive.files().update(fileId=existing[0]["id"], media_body=media, fields="id,name,size,modifiedTime").execute()
    else:
        result = drive.files().create(
            body={"name": name, "parents": [parent["id"]]},
            media_body=media, fields="id,name,size,modifiedTime",
        ).execute()
    return {"id": result["id"], "name": result["name"], "size": int(result.get("size", len(content))), "modified": result.get("modifiedTime"), "path": "/".join(parts)}


def _find_file(drive, app_id: str, path: str):
    parts = safe_path(path)
    if not parts:
        raise ValueError("Indiquez un fichier")
    if len(parts) > 1:
        parent = _resolve_parent(drive, app_id, parts[:-1], create=False)
    else:
        parent = find_app_root(drive, app_id)
        if not parent:
            raise FileNotFoundError("Dossier applicatif introuvable")
    q = f"'{parent['id']}' in parents and name = '{_escape_query(parts[-1])}' and trashed = false"
    files = drive.files().list(q=q, pageSize=10, fields="files(id,name,mimeType,size)").execute().get("files", [])
    if not files:
        raise FileNotFoundError("Fichier introuvable")
    if files[0].get("mimeType") == "application/vnd.google-apps.folder":
        raise ValueError("Le chemin désigne un dossier, pas un fichier")
    return files[0]


def download_file(user_id: str, app_id: str, path: str):
    drive = get_drive(user_id)
    item = _find_file(drive, app_id, path)
    request = drive.files().get_media(fileId=item["id"])
    output = io.BytesIO()
    downloader = MediaIoBaseDownload(output, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()
    return item["name"], output.getvalue()


def delete_file(user_id: str, app_id: str, path: str):
    drive = get_drive(user_id)
    item = _find_file(drive, app_id, path)
    drive.files().delete(fileId=item["id"]).execute()
    return True


def get_account_status(user_id: str, app_id: str):
    connection = database.get_connection(user_id)
    if not connection:
        return {"connected": False, "app_id": app_id, "root": GOOGLE_DRIVE_ROOT_NAME}
    drive = get_drive(user_id)
    folder = find_app_root(drive, app_id)
    quota = None
    try:
        about = drive.about().get(fields="storageQuota(user,limit,usage,usageInDrive,usageInDriveTrash)").execute()
        storage = about.get("storageQuota") or {}
        total = storage.get("limit")
        used = storage.get("usage")
        if total is not None and used is not None:
            total, used = int(total), int(used)
            quota = {"total": total, "used": used, "available": max(0, total - used)}
    except Exception as exc:
        import logging
        logging.getLogger(__name__).warning("Quota Google Drive indisponible: %s", exc)
    return {
        "connected": True,
        "email": connection.get("email"),
        "display_name": connection.get("display_name"),
        "app_id": app_id,
        "root": GOOGLE_DRIVE_ROOT_NAME,
        "app_folder": folder.get("name") if folder else None,
        "connected_at": connection.get("updated_at"),
        "quota": quota,
    }
