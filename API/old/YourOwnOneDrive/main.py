import io
import logging
from datetime import datetime, timezone
from urllib.parse import urlencode
import requests
from fastapi import FastAPI, Depends, HTTPException, Request, UploadFile, File, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, StreamingResponse
from pydantic import BaseModel, Field
import database
import onedrive_service as storage_service
from config import (
    SERVICE_NAME, API_VERSION, CORS_ORIGINS, ONEDRIVE_CLIENT_ID, ONEDRIVE_CLIENT_SECRET,
    ONEDRIVE_REDIRECT_URI, ONEDRIVE_SCOPES, MICROSOFT_AUTH_URL, MICROSOFT_TOKEN_URL,
    FRONTEND_SETTINGS_URL, MAX_UPLOAD_SIZE, validate_settings,
)
from security import require_user, require_app_access, create_oauth_state, consume_oauth_state, encrypt_secret

logger = logging.getLogger(__name__)
app = FastAPI(title=SERVICE_NAME, version=API_VERSION)
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-App-ID"])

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
    result = database.db().table("onedrive_applications").select("app_id,name,description").eq("active", True).execute()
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
    database.db().table("onedrive_application_permissions").upsert({
        "user_id": str(user.id), "app_id": data.app_id, "can_read": data.can_read,
        "can_write": data.can_write, "revoked": False,
    }, on_conflict="user_id,app_id").execute()
    return {"ok": True, "app_id": data.app_id, "can_read": data.can_read, "can_write": data.can_write}

class RevokeGrant(BaseModel):
    app_id: str

@app.post("/api/applications/revoke")
def revoke_application(data: RevokeGrant, user=Depends(require_user)):
    database.db().table("onedrive_application_permissions").update({"revoked": True}).eq("user_id", str(user.id)).eq("app_id", data.app_id).execute()
    return {"ok": True, "app_id": data.app_id}

@app.get("/api/onedrive/connect")
def onedrive_connect(app_id: str = Query(...), user=Depends(require_user)):
    if not database.get_application(app_id) or not database.get_permission(str(user.id), app_id):
        raise HTTPException(403, "Autorisez d'abord CloudHub dans YourOwnStorage")
    state = create_oauth_state(str(user.id), app_id)
    params = {"client_id": ONEDRIVE_CLIENT_ID, "response_type": "code",
        "redirect_uri": ONEDRIVE_REDIRECT_URI, "response_mode": "query",
        "scope": " ".join(ONEDRIVE_SCOPES), "state": state, "prompt": "select_account"}
    return {"url": MICROSOFT_AUTH_URL + "?" + urlencode(params)}

@app.get("/api/onedrive/oauth/callback")
def onedrive_oauth_callback(code: str = "", state: str = "", error: str = "", error_description: str = ""):
    if error:
        logger.warning("Microsoft OAuth authorization returned error: %s", error)
        return RedirectResponse(FRONTEND_SETTINGS_URL + "?onedrive_error=authorization_denied")
    try:
        payload = consume_oauth_state(state)
        if not code:
            raise ValueError("Code OAuth absent")
        user_id, app_id = payload["user_id"], payload["app_id"]
        if not database.get_application(app_id) or not database.get_permission(user_id, app_id):
            raise ValueError("L'autorisation CloudHub n'est plus active")
        token_response = requests.post(MICROSOFT_TOKEN_URL, data={
            "client_id": ONEDRIVE_CLIENT_ID, "client_secret": ONEDRIVE_CLIENT_SECRET,
            "grant_type": "authorization_code", "code": code,
            "redirect_uri": ONEDRIVE_REDIRECT_URI, "scope": " ".join(ONEDRIVE_SCOPES),
        }, timeout=30)
        if not token_response.ok:
            logger.error("Microsoft token exchange failed with HTTP %s", token_response.status_code)
            raise ValueError("Microsoft n'a pas accepté l'échange du code OAuth")
        tokens = token_response.json()
        access, refresh = tokens.get("access_token"), tokens.get("refresh_token")
        if not access or not refresh:
            raise ValueError("Microsoft n'a pas retourné les jetons attendus. Vérifiez offline_access.")
        profile_response = requests.get(
            "https://graph.microsoft.com/v1.0/me?$select=id,displayName,mail,userPrincipalName",
            headers={"Authorization": "Bearer " + access}, timeout=20)
        profile_response.raise_for_status()
        profile = profile_response.json()
        storage_service.clear_access_token_cache(user_id)
        database.save_connection({
            "id": user_id, "account_id": profile.get("id"),
            "email": profile.get("mail") or profile.get("userPrincipalName"),
            "display_name": profile.get("displayName"),
            "refresh_token_encrypted": encrypt_secret(refresh),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        })
        return RedirectResponse(FRONTEND_SETTINGS_URL + "?onedrive_connected=1&app_id=" + app_id)
    except Exception:
        logger.exception("Erreur pendant le callback OAuth OneDrive")
        return RedirectResponse(FRONTEND_SETTINGS_URL + "?onedrive_error=callback_failed")

@app.post("/api/onedrive/disconnect")
def onedrive_disconnect(user=Depends(require_user)):
    storage_service.clear_access_token_cache(str(user.id))
    database.delete_connection(str(user.id))
    return {"ok": True, "connected": False, "files_preserved": True}

@app.get("/api/storage/status")
def storage_status(request: Request, user=Depends(require_user)):
    app_id = require_app_access(request, user, "read")
    try:
        return storage_service.get_account_status(str(user.id), app_id)
    except ValueError as exc:
        return {"connected": False, "app_id": app_id, "message": str(exc)}
    except Exception as exc:
        logger.exception("Erreur vérification OneDrive : user_id=%s app_id=%s", str(user.id), app_id)
        raise HTTPException(502, "Impossible de vérifier le compte OneDrive") from exc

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
        return {"ok": True, **storage_service.upload_file(str(user.id), app_id, path, content, file.content_type or "application/octet-stream")}
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc

@app.get("/api/storage/download")
def storage_download(request: Request, path: str = Query(...), user=Depends(require_user)):
    app_id = require_app_access(request, user, "read")
    try:
        name, content = storage_service.download_file(str(user.id), app_id, path)
        return StreamingResponse(io.BytesIO(content), media_type="application/octet-stream",
            headers={"Content-Disposition": f'attachment; filename="{name}"'})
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
