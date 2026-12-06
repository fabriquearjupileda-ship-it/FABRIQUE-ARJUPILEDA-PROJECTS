
import io
import logging
from datetime import datetime, timezone
from urllib.parse import urlencode

import requests
from fastapi import FastAPI, Depends, HTTPException, Request, UploadFile, File, Query
from fastapi.responses import RedirectResponse, StreamingResponse
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware

import database
import dropbox_service as storage_service

from config import (
    SERVICE_NAME, API_VERSION, CORS_ORIGINS,
    DROPBOX_APP_KEY, DROPBOX_APP_SECRET, DROPBOX_REDIRECT_URI,
    DROPBOX_AUTH_URL, DROPBOX_TOKEN_URL, DROPBOX_SCOPES,
    FRONTEND_SETTINGS_URL, MAX_UPLOAD_SIZE,
)

from security import (
    require_user, require_app_access, create_oauth_state,
    consume_oauth_state, encrypt_secret,
)

# Création de l'application FastAPI
app = FastAPI(
    title=SERVICE_NAME,
    version=API_VERSION
)

# Configuration CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


logger = logging.getLogger(__name__)
app = FastAPI(title=SERVICE_NAME, version=API_VERSION)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-App-ID"],
)


@app.on_event("startup")
def startup_check():
    from config import validate_settings
    validate_settings()


@app.get("/")
def home():
    return {"service": SERVICE_NAME, "version": API_VERSION, "docs": "/docs"}


@app.get("/api/health")
def health():
    return {"ok": True, "service": SERVICE_NAME, "version": API_VERSION}


class AuthorizationGrant(BaseModel):
    app_id: str = Field(min_length=2, max_length=80)
    can_read: bool = True
    can_write: bool = True


@app.get("/api/applications")
def list_applications(user=Depends(require_user)):
    result = (database.db().table("dropbox_applications")
        .select("app_id,name,description").eq("active", True).execute())
    return {"applications": result.data or []}


@app.post("/api/applications/authorize")
def authorize_application(data: AuthorizationGrant, request: Request, user=Depends(require_user)):
    application = database.get_application(data.app_id)
    if not application:
        raise HTTPException(404, "Application inconnue ou inactive")
    origin = request.headers.get("origin")
    allowed = application.get("allowed_origins") or []
    if origin and allowed and origin not in allowed:
        raise HTTPException(403, "Origine non autorisée")
    database.db().table("dropbox_application_permissions").upsert({
        "user_id": str(user.id), "app_id": data.app_id,
        "can_read": data.can_read, "can_write": data.can_write,
        "revoked": False,
    }, on_conflict="user_id,app_id").execute()
    return {"ok": True, "app_id": data.app_id, "can_read": data.can_read, "can_write": data.can_write}


class RevokeGrant(BaseModel):
    app_id: str


@app.post("/api/applications/revoke")
def revoke_application(data: RevokeGrant, user=Depends(require_user)):
    database.db().table("dropbox_application_permissions").update(
        {"revoked": True}
    ).eq("user_id", str(user.id)).eq("app_id", data.app_id).execute()
    return {"ok": True, "app_id": data.app_id}


@app.get("/api/dropbox/connect")
def dropbox_connect(app_id: str = Query(...), user=Depends(require_user)):
    application = database.get_application(app_id)
    grant = database.get_permission(str(user.id), app_id)
    if not application or not grant:
        raise HTTPException(403, "Autorisez d'abord cette application dans YourOwnDropbox")
    state = create_oauth_state(str(user.id), app_id)
    params = {
        "client_id": DROPBOX_APP_KEY,
        "redirect_uri": DROPBOX_REDIRECT_URI,
        "response_type": "code",
        "token_access_type": "offline",
        "scope": " ".join(DROPBOX_SCOPES),
        "state": state,
    }
    return {"url": DROPBOX_AUTH_URL + "?" + urlencode(params)}


@app.get("/api/dropbox/oauth/callback")
def dropbox_oauth_callback(code: str = "", state: str = "", error: str = "", error_description: str = ""):
    if error:
        return RedirectResponse(FRONTEND_SETTINGS_URL + "?dropbox_error=authorization_denied")
    try:
        payload = consume_oauth_state(state)
        if not code:
            raise ValueError("Code OAuth absent")
        token_response = requests.post(DROPBOX_TOKEN_URL, data={
            "code": code,
            "grant_type": "authorization_code",
            "client_id": DROPBOX_APP_KEY,
            "client_secret": DROPBOX_APP_SECRET,
            "redirect_uri": DROPBOX_REDIRECT_URI,
        }, timeout=30)
        if not token_response.ok:
            logger.error("Dropbox token exchange failed: %s", token_response.text[:500])
            raise ValueError("Dropbox n'a pas accepté l'échange du code OAuth")
        tokens = token_response.json()
        refresh_token = tokens.get("refresh_token")
        access_token = tokens.get("access_token")
        if not access_token:
            raise ValueError("Jeton d'accès Dropbox absent")

        from dropbox import Dropbox
        dbx = Dropbox(oauth2_access_token=access_token)
        account = dbx.users_get_current_account()
        user_id = payload["user_id"]
        old = database.get_connection(user_id)
        if not refresh_token and old:
            encrypted_refresh = old["refresh_token_encrypted"]
        elif refresh_token:
            encrypted_refresh = encrypt_secret(refresh_token)
        else:
            raise ValueError("Dropbox n'a pas fourni de jeton de renouvellement. Relancez la connexion.")

        database.save_connection({
            "id": user_id,
            "account_id": account.account_id,
            "email": account.email,
            "display_name": account.name.display_name,
            "refresh_token_encrypted": encrypted_refresh,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        })
        return RedirectResponse(FRONTEND_SETTINGS_URL + "?dropbox_connected=1&app_id=" + payload["app_id"])
    except Exception:
        logger.exception("Erreur pendant le callback OAuth Dropbox")
        return RedirectResponse(FRONTEND_SETTINGS_URL + "?dropbox_error=callback_failed")


@app.post("/api/dropbox/disconnect")
def dropbox_disconnect(user=Depends(require_user)):
    # On supprime uniquement les identifiants locaux. Les fichiers Dropbox restent intacts.
    connection = database.get_connection(str(user.id))
    if connection:
        database.db().table("dropbox_credentials").delete().eq("id", str(user.id)).execute()
    return {"ok": True, "connected": False, "files_preserved": True}


@app.get("/api/storage/status")
def storage_status(request: Request, user=Depends(require_user)):
    app_id = require_app_access(request, user, "read")
    try:
        return storage_service.get_account_status(str(user.id), app_id)
    except ValueError as exc:
        return {"connected": False, "app_id": app_id, "message": str(exc)}
    except Exception as exc:
        logger.exception("Erreur vérification Dropbox : user_id=%s app_id=%s", str(user.id), app_id)
        raise HTTPException(502, "Impossible de vérifier le compte Dropbox") from exc


@app.get("/api/storage/files")
def storage_files(request: Request, path: str = "", user=Depends(require_user)):
    app_id = require_app_access(request, user, "read")
    try:
        return {"app_id": app_id, "path": path, "entries": storage_service.list_files(str(user.id), app_id, path)}
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc


class FolderRequest(BaseModel):
    path: str = Field(min_length=1, max_length=1000)


@app.post("/api/storage/folder")
def storage_folder(data: FolderRequest, request: Request, user=Depends(require_user)):
    app_id = require_app_access(request, user, "write")
    try:
        return {"ok": True, **storage_service.create_folder(str(user.id), app_id, data.path)}
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post("/api/storage/upload")
async def storage_upload(request: Request, path: str = Query(...), file: UploadFile = File(...), user=Depends(require_user)):
    app_id = require_app_access(request, user, "write")
    content = await file.read(MAX_UPLOAD_SIZE + 1)
    if len(content) > MAX_UPLOAD_SIZE:
        raise HTTPException(413, "Fichier trop volumineux")
    try:
        return {"ok": True, **storage_service.upload_file(
            str(user.id), app_id, path, content, file.content_type or "application/octet-stream"
        )}
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/api/storage/download")
def storage_download(request: Request, path: str = Query(...), user=Depends(require_user)):
    app_id = require_app_access(request, user, "read")
    try:
        name, content = storage_service.download_file(str(user.id), app_id, path)
        return StreamingResponse(
            io.BytesIO(content), media_type="application/octet-stream",
            headers={"Content-Disposition": f'attachment; filename="{name}"'},
        )
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc


@app.delete("/api/storage/file")
def storage_delete(request: Request, path: str = Query(...), user=Depends(require_user)):
    app_id = require_app_access(request, user, "write")
    try:
        storage_service.delete_file(str(user.id), app_id, path)
        return {"ok": True, "deleted": path}
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc
