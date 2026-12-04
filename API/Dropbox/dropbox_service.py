
import dropbox
from dropbox.exceptions import ApiError
from cryptography.fernet import Fernet, InvalidToken
from supabase import create_client

from dropbox_config import (
    DROPBOX_APP_KEY,
    DROPBOX_APP_SECRET,
    DROPBOX_FERNET_KEY,
    SUPABASE_URL,
    SUPABASE_SERVICE_ROLE_KEY,
    DROPBOX_ROOT,
)

supabase = create_client(
    SUPABASE_URL,
    SUPABASE_SERVICE_ROLE_KEY
)

fernet = Fernet(DROPBOX_FERNET_KEY.encode())


def dropbox_save_credentials(refresh_token, account):
    encrypted = fernet.encrypt(
        refresh_token.encode()
    ).decode()

    supabase.table("dropbox_credentials").upsert({
        "id": "default",
        "refresh_token_encrypted": encrypted,
        "account_id": account.account_id,
        "email": account.email,
        "display_name": account.name.display_name
    }).execute()


def dropbox_get_refresh_token():

    result = (
        supabase.table("dropbox_credentials")
        .select("*")
        .eq("id", "default")
        .limit(1)
        .execute()
    )

    if not result.data:
        raise Exception("Aucun compte Dropbox connecté")

    encrypted = result.data[0]["refresh_token_encrypted"]

    return fernet.decrypt(
        encrypted.encode()
    ).decode()


def dropbox_get_client():

    refresh_token = dropbox_get_refresh_token()

    return dropbox.Dropbox(
        oauth2_refresh_token=refresh_token,
        app_key=DROPBOX_APP_KEY,
        app_secret=DROPBOX_APP_SECRET
    )



def dropbox_safe_path(path):

    path = (path or "").strip().replace("\\", "/")

    if "\x00" in path:
        raise ValueError("Chemin invalide")

    if path.startswith("/MyData"):
        relative = path[len("/MyData"):].strip("/")
    elif path.startswith("/"):
        relative = path.strip("/")
    else:
        relative = path.strip("/")

    segments = relative.split("/") if relative else []

    if any(segment in ("", ".", "..") for segment in segments):
        raise ValueError("Chemin Dropbox non autorisé")

    if any(":" in segment for segment in segments):
        raise ValueError("Nom de fichier invalide")

    return DROPBOX_ROOT + (
        "/" + "/".join(segments) if segments else ""
    )



def dropbox_list(path="/MyData"):

    dbx = dropbox_get_client()
    path = dropbox_safe_path(path)

    result = dbx.files_list_folder(path)

    entries = list(result.entries)

    while result.has_more:
        result = dbx.files_list_folder_continue(result.cursor)
        entries.extend(result.entries)

    return [
        {
            "name": item.name,
            "path": item.path_display,
            "type": (
                "folder"
                if isinstance(item, dropbox.files.FolderMetadata)
                else "file"
            ),
            "size": getattr(item, "size", None),
            "modified": str(
                getattr(item, "server_modified", "")
            )
        }
        for item in entries
    ]


def dropbox_create_folder(path):

    dbx = dropbox_get_client()
    path = dropbox_safe_path(path)

    result = dbx.files_create_folder_v2(path)

    return result.metadata.path_display


def dropbox_upload(path, content):

    dbx = dropbox_get_client()
    path = dropbox_safe_path(path)

    result = dbx.files_upload(
        content,
        path,
        mode=dropbox.files.WriteMode.overwrite
    )

    return {
        "name": result.name,
        "path": result.path_display,
        "size": result.size
    }


def dropbox_download(path):

    dbx = dropbox_get_client()
    path = dropbox_safe_path(path)

    metadata, response = dbx.files_download(path)

    return metadata.name, response.content


def dropbox_delete(path):

    dbx = dropbox_get_client()
    path = dropbox_safe_path(path)

    if path == DROPBOX_ROOT:
        raise ValueError("Suppression de MyData interdite")

    dbx.files_delete_v2(path)

    return True


def dropbox_get_account():

    dbx = dropbox_get_client()
    account = dbx.users_get_current_account()

    return {
        "name": account.name.display_name,
        "email": account.email,
        "account_id": account.account_id
    }
