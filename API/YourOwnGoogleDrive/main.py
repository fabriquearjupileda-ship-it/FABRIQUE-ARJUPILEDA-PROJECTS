import io
import logging
from datetime import datetime, timezone
import requests
from urllib.parse import urlencode
from fastapi import FastAPI, Depends, HTTPException, Request, UploadFile, File, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, StreamingResponse
from pydantic import BaseModel, Field

import database
import google_drive_service as drive_service
from config import (
    SERVICE_NAME, API_VERSION, CORS_ORIGINS, GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET, GOOGLE_REDIRECT_URI, GOOGLE_SCOPES,
    GOOGLE_AUTH_URL, GOOGLE_TOKEN_URL, GOOGLE_USERINFO_URL,
    GOOGLE_REVOKE_URL, FRONTEND_SETTINGS_URL, MAX_UPLOAD_SIZE,
    validate_settings,
)
from security import (
    require_user, require_app_access, create_oauth_state,
    consume_oauth_state, encrypt_secret,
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
    result = database.db().table("google_drive_applications").select("app_id,name,description").eq("active", True).execute()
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
    database.db().table("google_drive_application_permissions").upsert({
        "user_id": str(user.id), "app_id": data.app_id,
        "can_read": data.can_read, "can_write": data.can_write,
        "revoked": False,
    }, on_conflict="user_id,app_id").execute()
    return {"ok": True, "app_id": data.app_id, "can_read": data.can_read, "can_write": data.can_write}


class RevokeGrant(BaseModel):
    app_id: str


@app.post("/api/applications/revoke")
def revoke_application(data: RevokeGrant, user=Depends(require_user)):
    database.db().table("google_drive_application_permissions").update({"revoked": True}).eq("user_id", str(user.id)).eq("app_id", data.app_id).execute()
    return {"ok": True, "app_id": data.app_id}


@app.get("/api/google/connect")
def google_connect(app_id: str = Query(...), user=Depends(require_user)):
    application = database.get_application(app_id)
    grant = database.get_permission(str(user.id), app_id)
    if not application or not grant:
        raise HTTPException(403, "Autorisez d'abord cette application dans YourOwnGoogleDrive")
    state = create_oauth_state(str(user.id), app_id)
    params = {
        "client_id": GOOGLE_CLIENT_ID,
        "redirect_uri": GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": " ".join(GOOGLE_SCOPES),
        "access_type": "offline",
        "include_granted_scopes": "true",
        "prompt": "consent",
        "state": state,
    }
    return {"url": GOOGLE_AUTH_URL + "?" + urlencode(params)}


@app.get("/api/google/oauth/callback")
def google_oauth_callback(code: str = "", state: str = "", error: str = ""):
    if error:
        return RedirectResponse(FRONTEND_SETTINGS_URL + "?google_error=authorization_denied")
    try:
        payload = consume_oauth_state(state)
        if not code:
            raise ValueError("Code OAuth absent")
        token_response = requests.post(GOOGLE_TOKEN_URL, data={
            "code": code,
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET,
            "redirect_uri": GOOGLE_REDIRECT_URI,
            "grant_type": "authorization_code",
        }, timeout=30)
        if not token_response.ok:
            raise ValueError("Google n'a pas accepté l'échange du code OAuth")
        tokens = token_response.json()
        access_token = tokens.get("access_token")
        refresh_token = tokens.get("refresh_token")
        if not access_token:
            raise ValueError("Jeton d'accès Google absent")
        userinfo_response = requests.get(GOOGLE_USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"}, timeout=20)
        userinfo_response.raise_for_status()
        info = userinfo_response.json()
        user_id = payload["user_id"]
        old = database.get_connection(user_id)
        if not refresh_token and old:
            encrypted_refresh = old["refresh_token_encrypted"]
        elif refresh_token:
            encrypted_refresh = encrypt_secret(refresh_token)
        else:
            raise ValueError("Google n'a pas fourni de jeton d'actualisation. Relancez la connexion en acceptant l'accès hors connexion.")
        database.save_connection({
            "id": user_id,
            "account_id": info.get("sub"),
            "email": info.get("email"),
            "display_name": info.get("name"),
            "refresh_token_encrypted": encrypted_refresh,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        })
        return RedirectResponse(FRONTEND_SETTINGS_URL + "?google_connected=1&app_id=" + payload["app_id"])
    except Exception:
        logger.exception("Erreur pendant le callback OAuth Google")
        return RedirectResponse(
            FRONTEND_SETTINGS_URL + "?google_error=callback_failed"
        )


@app.get("/api/storage/status")
def storage_status(request: Request, user=Depends(require_user)):
    app_id = require_app_access(request, user, "read")
    try:
        return drive_service.get_account_status(str(user.id), app_id)
    except ValueError as exc:
        return {"connected": False, "app_id": app_id, "message": str(exc)}
    except Exception as exc:
        logger.exception(
            "Erreur vérification Google Drive : user_id=%s app_id=%s",
            str(user.id),
            app_id
        )
    except Exception as exc:
        logger.exception(
            "Erreur vérification Google Drive : user_id=%s app_id=%s",
            str(user.id),
            app_id
        )
        raise HTTPException(
            502,
            "Impossible de vérifier le compte Google Drive"
        ) from exc


@app.post("/api/google/disconnect")
def google_disconnect(user=Depends(require_user)):
    connection = database.get_connection(str(user.id))
    if connection:
        try:
            from security import decrypt_secret
            token = decrypt_secret(connection["refresh_token_encrypted"])
            requests.post(GOOGLE_REVOKE_URL, data={"token": token}, timeout=15)
        except Exception:
            pass
        database.db().table("google_drive_credentials").delete().eq("id", str(user.id)).execute()
    return {"ok": True, "connected": False}


@app.get("/api/storage/files")
def storage_files(request: Request, path: str = "", user=Depends(require_user)):
    app_id = require_app_access(request, user, "read")
    try:
        return {"app_id": app_id, "path": path, "entries": drive_service.list_files(str(user.id), app_id, path)}
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc


class FolderRequest(BaseModel):
    path: str = Field(min_length=1, max_length=1000)


@app.post("/api/storage/folder")
def storage_folder(data: FolderRequest, request: Request, user=Depends(require_user)):
    app_id = require_app_access(request, user, "write")
    try:
        return {"ok": True, **drive_service.create_folder(str(user.id), app_id, data.path)}
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post("/api/storage/upload")
async def storage_upload(request: Request, path: str = Query(...), file: UploadFile = File(...), user=Depends(require_user)):
    app_id = require_app_access(request, user, "write")
    content = await file.read(MAX_UPLOAD_SIZE + 1)
    if len(content) > MAX_UPLOAD_SIZE:
        raise HTTPException(413, "Fichier trop volumineux")
    try:
        return {"ok": True, **drive_service.upload_file(str(user.id), app_id, path, content, file.content_type or "application/octet-stream")}
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/api/storage/download")
def storage_download(request: Request, path: str = Query(...), user=Depends(require_user)):
    app_id = require_app_access(request, user, "read")
    try:
        name, content = drive_service.download_file(str(user.id), app_id, path)
        return StreamingResponse(io.BytesIO(content), media_type="application/octet-stream", headers={"Content-Disposition": f'attachment; filename="{name}"'})
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc


@app.delete("/api/storage/file")
def storage_delete(request: Request, path: str = Query(...), user=Depends(require_user)):
    app_id = require_app_access(request, user, "write")
    try:
        drive_service.delete_file(str(user.id), app_id, path)
        return {"ok": True, "deleted": path}
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc
