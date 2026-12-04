
import io
import requests

from urllib.parse import urlencode
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from fastapi import FastAPI, Header, HTTPException, UploadFile, File, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, StreamingResponse
from pydantic import BaseModel

import dropbox_service as service

from dropbox_config import *

app = FastAPI(title="Dropbox API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8000",
        "http://127.0.0.1:8000"
    ],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"]
)

dropbox_signer = URLSafeTimedSerializer(
    DROPBOX_STATE_SECRET,
    salt="dropbox-oauth"
)


def dropbox_auth(authorization: str = Header(default="")):

    if authorization != f"Bearer {DROPBOX_ADMIN_TOKEN}":
        raise HTTPException(401, "Accès Dropbox non autorisé")


@app.get("/api/dropbox/health")
def dropbox_health():
    return {"ok": True, "service": "Dropbox API"}


@app.get("/api/dropbox/auth/url", dependencies=[Depends(dropbox_auth)])
def dropbox_auth_url():

    state = dropbox_signer.dumps("dropbox-connect")

    params = {
        "client_id": DROPBOX_APP_KEY,
        "response_type": "code",
        "redirect_uri": DROPBOX_REDIRECT_URI,
        "token_access_type": "offline",
        "scope": (
            "account_info.read "
            "files.metadata.read "
            "files.metadata.write "
            "files.content.read "
            "files.content.write"
        ),
        "state": state
    }

    return {
        "url": "https://www.dropbox.com/oauth2/authorize?"
        + urlencode(params)
    }


@app.get("/api/dropbox/oauth/callback")
def dropbox_oauth_callback(code: str = "", state: str = "", error: str = ""):

    if error:
        return RedirectResponse(
            DROPBOX_FRONTEND_URL + "?dropbox_error=" + error
        )

    try:
        payload = dropbox_signer.loads(state, max_age=600)

        if payload != "dropbox-connect":
            raise BadSignature("Etat incorrect")

    except (BadSignature, SignatureExpired):
        raise HTTPException(400, "Etat OAuth invalide ou expiré")

    response = requests.post(
        "https://api.dropboxapi.com/oauth2/token",
        data={
            "code": code,
            "grant_type": "authorization_code",
            "client_id": DROPBOX_APP_KEY,
            "client_secret": DROPBOX_APP_SECRET,
            "redirect_uri": DROPBOX_REDIRECT_URI
        },
        timeout=30
    )

    if not response.ok:
        raise HTTPException(502, "Erreur OAuth Dropbox")

    data = response.json()

    refresh_token = data.get("refresh_token")

    if not refresh_token:
        raise HTTPException(502, "Refresh token Dropbox absent")

    import dropbox

    dbx = dropbox.Dropbox(
        oauth2_access_token=data["access_token"],
        app_key=DROPBOX_APP_KEY,
        app_secret=DROPBOX_APP_SECRET
    )

    account = dbx.users_get_current_account()

    service.dropbox_save_credentials(
        refresh_token,
        account
    )

    return RedirectResponse(
        DROPBOX_FRONTEND_URL + "?dropbox_connected=1"
    )


@app.get("/api/dropbox/status", dependencies=[Depends(dropbox_auth)])
def dropbox_status():

    try:
        account = service.dropbox_get_account()

        return {
            "connected": True,
            "account": account,
            "root": DROPBOX_ROOT
        }

    except Exception:
        return {
            "connected": False,
            "root": DROPBOX_ROOT
        }


@app.post("/api/dropbox/disconnect", dependencies=[Depends(dropbox_auth)])
def dropbox_disconnect():

    from dropbox_service import supabase

    supabase.table(
        "dropbox_credentials"
    ).delete().eq("id", "default").execute()

    return {"ok": True}


@app.get("/api/dropbox/list", dependencies=[Depends(dropbox_auth)])
def dropbox_list(path: str = "/MyData"):

    try:
        return {
            "path": service.dropbox_safe_path(path),
            "entries": service.dropbox_list(path)
        }

    except Exception as e:
        raise HTTPException(400, str(e))


class DropboxFolder(BaseModel):
    path: str


@app.post("/api/dropbox/folder", dependencies=[Depends(dropbox_auth)])
def dropbox_folder(data: DropboxFolder):

    try:
        return {
            "ok": True,
            "path": service.dropbox_create_folder(data.path)
        }

    except Exception as e:
        raise HTTPException(400, str(e))


@app.post("/api/dropbox/upload", dependencies=[Depends(dropbox_auth)])
async def dropbox_upload(
    path: str = Query(...),
    file: UploadFile = File(...)
):

    content = await file.read()

    if len(content) > DROPBOX_MAX_UPLOAD_SIZE:
        raise HTTPException(413, "Fichier trop volumineux")

    try:
        return service.dropbox_upload(path, content)

    except Exception as e:
        raise HTTPException(400, str(e))


@app.get("/api/dropbox/download", dependencies=[Depends(dropbox_auth)])
def dropbox_download(path: str):

    try:
        name, content = service.dropbox_download(path)

        return StreamingResponse(
            io.BytesIO(content),
            media_type="application/octet-stream",
            headers={
                "Content-Disposition":
                f'attachment; filename="{name}"'
            }
        )

    except Exception as e:
        raise HTTPException(400, str(e))


@app.delete("/api/dropbox/file", dependencies=[Depends(dropbox_auth)])
def dropbox_delete(path: str):

    try:
        service.dropbox_delete(path)
        return {"ok": True}

    except Exception as e:
        raise HTTPException(400, str(e))
