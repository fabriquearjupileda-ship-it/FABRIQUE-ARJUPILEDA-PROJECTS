import secrets
from datetime import datetime, timezone
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from cryptography.fernet import Fernet, InvalidToken
from fastapi import Header, HTTPException, Request

import database
from config import OAUTH_STATE_SECRET, GOOGLE_FERNET_KEY

_state_signer = URLSafeTimedSerializer(OAUTH_STATE_SECRET, salt="yourowngoogledrive-oauth-state") if OAUTH_STATE_SECRET else None
_fernet = Fernet(GOOGLE_FERNET_KEY.encode()) if GOOGLE_FERNET_KEY else None


def encrypt_secret(value: str) -> str:
    if not _fernet:
        raise RuntimeError("GOOGLE_FERNET_KEY n'est pas configurée")
    return _fernet.encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_secret(value: str) -> str:
    if not _fernet:
        raise RuntimeError("GOOGLE_FERNET_KEY n'est pas configurée")
    try:
        return _fernet.decrypt(value.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise RuntimeError("Impossible de déchiffrer le jeton Google") from exc


def create_oauth_state(user_id: str, app_id: str) -> str:
    if not _state_signer:
        raise RuntimeError("OAUTH_STATE_SECRET n'est pas configurée")
    return _state_signer.dumps({
        "user_id": user_id,
        "app_id": app_id,
        "nonce": secrets.token_urlsafe(32),
        "issued_at": datetime.now(timezone.utc).isoformat(),
    })


def consume_oauth_state(state: str):
    if not _state_signer:
        raise ValueError("Configuration OAuth absente")
    try:
        # Signature vérifiée et durée de validité limitée à 10 minutes.
        # Le code OAuth Google est lui-même à usage unique.
        return _state_signer.loads(state, max_age=600)
    except (BadSignature, SignatureExpired) as exc:
        raise ValueError("Etat OAuth invalide ou expiré") from exc


async def require_user(authorization: str = Header(default="")):
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Authentification Supabase requise")
    token = authorization[7:].strip()
    if not token:
        raise HTTPException(401, "Jeton Supabase manquant")
    try:
        return database.get_user_from_access_token(token)
    except ValueError as exc:
        raise HTTPException(401, str(exc)) from exc


def require_app_access(request: Request, user, permission: str):
    app_id = request.headers.get("X-App-ID", "").strip()
    if not app_id:
        raise HTTPException(400, "En-tête X-App-ID obligatoire")
    app = database.get_application(app_id)
    if not app:
        raise HTTPException(403, "Application inconnue ou inactive")

    origin = request.headers.get("origin")
    allowed_origins = app.get("allowed_origins") or []
    if origin and allowed_origins and origin not in allowed_origins:
        raise HTTPException(403, "Origine non autorisée pour cette application")

    grant = database.get_permission(str(user.id), app_id)
    if not grant:
        raise HTTPException(403, "Cette application n'a pas été autorisée par l'utilisateur")
    if permission == "read" and not grant.get("can_read"):
        raise HTTPException(403, "Droit de lecture non accordé")
    if permission == "write" and not grant.get("can_write"):
        raise HTTPException(403, "Droit d'écriture non accordé")
    return app_id
