import time
from urllib.parse import quote
import requests
import database
from config import MICROSOFT_GRAPH_BASE, MICROSOFT_TOKEN_URL, ONEDRIVE_CLIENT_ID, ONEDRIVE_CLIENT_SECRET, ONEDRIVE_ROOT_NAME
from security import decrypt_secret, encrypt_secret

_TIMEOUT = 45
_access_cache = {}

def safe_path(path):
    value = (path or "").replace("\\", "/").strip().strip("/")
    if "\x00" in value:
        raise ValueError("Chemin invalide")
    parts = value.split("/") if value else []
    if any(p in ("", ".", "..") for p in parts) or any(len(p) > 200 or ":" in p for p in parts):
        raise ValueError("Chemin contenant un segment interdit ou un nom invalide")
    return parts

def _access_token(user_id, force=False):
    cached = _access_cache.get(user_id)
    if cached and not force and cached["expires"] > time.monotonic() + 60:
        return cached["token"]
    row = database.get_connection(user_id)
    if not row or not row.get("refresh_token_encrypted"):
        raise ValueError("Aucun compte Microsoft OneDrive connecté")
    refresh = decrypt_secret(row["refresh_token_encrypted"])
    r = requests.post(MICROSOFT_TOKEN_URL, data={
        "client_id": ONEDRIVE_CLIENT_ID,
        "client_secret": ONEDRIVE_CLIENT_SECRET,
        "grant_type": "refresh_token",
        "refresh_token": refresh,
        "scope": "openid profile email offline_access User.Read Files.ReadWrite",
    }, timeout=_TIMEOUT)
    if not r.ok:
        _access_cache.pop(user_id, None)
        raise RuntimeError("Microsoft a refusé le renouvellement du jeton. Il faut reconnecter OneDrive.")
    tokens = r.json()
    access = tokens.get("access_token")
    if not access:
        raise RuntimeError("Microsoft n'a pas retourné de jeton d'accès.")
    rotated = tokens.get("refresh_token")
    if rotated:
        row["refresh_token_encrypted"] = encrypt_secret(rotated)
        from datetime import datetime, timezone
        database.save_connection({
            "id": user_id, "account_id": row.get("account_id"), "email": row.get("email"),
            "display_name": row.get("display_name"), "refresh_token_encrypted": row["refresh_token_encrypted"],
            "updated_at": datetime.now(timezone.utc).isoformat(),
        })
    _access_cache[user_id] = {"token": access, "expires": time.monotonic() + int(tokens.get("expires_in", 3600))}
    return access

def _request(user_id, method, endpoint_or_url, **kwargs):
    url = endpoint_or_url if endpoint_or_url.startswith("https://") else MICROSOFT_GRAPH_BASE + endpoint_or_url
    headers = dict(kwargs.pop("headers", {}) or {})
    headers.setdefault("Accept", "application/json")
    headers["Authorization"] = "Bearer " + _access_token(user_id)
    response = requests.request(method, url, headers=headers, timeout=_TIMEOUT, **kwargs)
    if response.status_code == 401:
        headers["Authorization"] = "Bearer " + _access_token(user_id, force=True)
        response = requests.request(method, url, headers=headers, timeout=_TIMEOUT, **kwargs)
    if response.status_code == 404:
        return response
    if not response.ok:
        message = f"Microsoft Graph HTTP {response.status_code}"
        try:
            err = response.json().get("error", {})
            message += ": " + " / ".join(x for x in [err.get("code"), err.get("message")] if x)
        except Exception:
            pass
        raise RuntimeError(message)
    return response

def _root(user_id):
    return _request(user_id, "GET", "/me/drive/root?$select=id,name").json()

def _children(user_id, parent_id):
    url = f"{MICROSOFT_GRAPH_BASE}/me/drive/items/{quote(parent_id, safe='')}/children"
    params = {"$select": "id,name,folder,file,size,lastModifiedDateTime", "$top": "200"}
    result = []
    while url:
        data = _request(user_id, "GET", url, params=params).json()
        result.extend(data.get("value", []))
        url = data.get("@odata.nextLink")
        params = None
    return result

def _find_child(user_id, parent_id, name):
    return next((x for x in _children(user_id, parent_id) if x.get("name") == name), None)

def _create_folder(user_id, parent_id, name):
    return _request(user_id, "POST", f"/me/drive/items/{quote(parent_id, safe='')}/children",
        json={"name": name, "folder": {}, "@microsoft.graph.conflictBehavior": "fail"}).json()

def _ensure_folder(user_id, parent_id, name):
    item = _find_child(user_id, parent_id, name)
    if item:
        if item.get("folder") is None:
            raise ValueError(f"Un élément nommé '{name}' existe déjà et n'est pas un dossier.")
        return item
    return _create_folder(user_id, parent_id, name)

def find_app_root(user_id, app_id):
    root = _root(user_id)
    mydata = _find_child(user_id, root["id"], ONEDRIVE_ROOT_NAME)
    if not mydata:
        return None
    if mydata.get("folder") is None:
        raise ValueError("Un fichier nommé MyData existe à la racine OneDrive.")
    app = _find_child(user_id, mydata["id"], app_id)
    if app and app.get("folder") is None:
        raise ValueError("Un fichier portant le nom de l'application existe dans MyData.")
    return app

def get_app_root(user_id, app_id):
    root = _root(user_id)
    mydata = _ensure_folder(user_id, root["id"], ONEDRIVE_ROOT_NAME)
    return _ensure_folder(user_id, mydata["id"], app_id)

def _resolve_folder(user_id, app_id, parts, create=False):
    folder = get_app_root(user_id, app_id) if create else find_app_root(user_id, app_id)
    if not folder:
        raise FileNotFoundError(f"Dossier MyData/{app_id} introuvable")
    for segment in parts:
        child = _find_child(user_id, folder["id"], segment)
        if not child:
            if not create:
                raise FileNotFoundError("Dossier introuvable : " + segment)
            child = _create_folder(user_id, folder["id"], segment)
        if child.get("folder") is None:
            raise ValueError("Le chemin contient un fichier à la place d'un dossier : " + segment)
        folder = child
    return folder

def _find_file(user_id, app_id, path):
    parts = safe_path(path)
    if not parts:
        raise ValueError("Indiquez un chemin de fichier")
    parent = _resolve_folder(user_id, app_id, parts[:-1], create=False)
    item = _find_child(user_id, parent["id"], parts[-1])
    if not item:
        raise FileNotFoundError("Fichier introuvable : " + parts[-1])
    if item.get("folder") is not None:
        raise ValueError("Le chemin désigne un dossier, pas un fichier")
    return item

def ensure_app_folder(user_id, app_id):
    folder = get_app_root(user_id, app_id)
    return {"id": folder["id"], "name": folder["name"], "root": ONEDRIVE_ROOT_NAME}

def list_files(user_id, app_id, path=""):
    folder = _resolve_folder(user_id, app_id, safe_path(path), create=False)
    return [{
        "id": x.get("id"), "name": x.get("name"),
        "type": "folder" if x.get("folder") is not None else "file",
        "size": int(x["size"]) if x.get("size") is not None else None,
        "modified": x.get("lastModifiedDateTime"),
    } for x in _children(user_id, folder["id"])]

def create_folder(user_id, app_id, path):
    parts = safe_path(path)
    if not parts:
        raise ValueError("Indiquez un nom de dossier")
    parent = _resolve_folder(user_id, app_id, parts[:-1], create=True)
    folder = _ensure_folder(user_id, parent["id"], parts[-1])
    return {"id": folder["id"], "name": folder["name"], "path": "/".join(parts)}

def upload_file(user_id, app_id, path, content, content_type):
    parts = safe_path(path)
    if not parts:
        raise ValueError("Indiquez un chemin de fichier")
    parent = _resolve_folder(user_id, app_id, parts[:-1], create=True)
    endpoint = f"/me/drive/items/{quote(parent['id'], safe='')}:/{quote(parts[-1], safe='')}:/content"
    item = _request(user_id, "PUT", endpoint, data=content,
        headers={"Content-Type": content_type or "application/octet-stream"}).json()
    return {"id": item.get("id"), "name": item.get("name"),
        "size": int(item.get("size", len(content))), "modified": item.get("lastModifiedDateTime"),
        "path": "/".join(parts)}

def download_file(user_id, app_id, path):
    item = _find_file(user_id, app_id, path)
    response = _request(user_id, "GET", f"/me/drive/items/{quote(item['id'], safe='')}/content", allow_redirects=True)
    return item.get("name") or safe_path(path)[-1], response.content

def delete_file(user_id, app_id, path):
    item = _find_file(user_id, app_id, path)
    _request(user_id, "DELETE", f"/me/drive/items/{quote(item['id'], safe='')}")
    return True

def get_account_status(user_id, app_id):
    row = database.get_connection(user_id)
    if not row:
        return {"connected": False, "app_id": app_id, "root": ONEDRIVE_ROOT_NAME}
    drive = _request(user_id, "GET", "/me/drive?$select=id,driveType,webUrl,quota").json()
    folder = get_app_root(user_id, app_id)
    raw_quota = drive.get("quota") or {}
    total, used = raw_quota.get("total"), raw_quota.get("used")
    quota = None
    if total is not None and used is not None:
        total, used = int(total), int(used)
        quota = {"total": total, "used": used, "available": max(0, total - used)}
    return {"connected": True, "email": row.get("email"), "display_name": row.get("display_name"),
        "app_id": app_id, "root": ONEDRIVE_ROOT_NAME, "app_folder": folder.get("name"),
        "drive_type": drive.get("driveType"), "connected_at": row.get("updated_at"), "quota": quota}


def clear_access_token_cache(user_id):
    """Efface le jeton temporaire en mémoire lors d’une désassociation."""
    _access_cache.pop(user_id, None)
