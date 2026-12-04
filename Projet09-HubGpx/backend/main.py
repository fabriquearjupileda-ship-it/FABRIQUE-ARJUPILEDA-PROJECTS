"""
HUB GPX - Backend de gestion des connexions de stockage
Version initiale : Dropbox OAuth 2.0 + PKCE

Démarrage local :
    py -m pip install -r requirements.txt
    py -m uvicorn main:app --reload --host 127.0.0.1 --port 8001

Frontend statique attendu sur :
    http://localhost:8000

Redirect URI Dropbox à déclarer exactement dans la console développeur :
    http://localhost:8001/api/dropbox/callback

Sécurité :
- La Dropbox App Key est un identifiant public.
- Les jetons d'accès et de renouvellement sont chiffrés avec Fernet.
- La clé Fernet est créée automatiquement dans storage.key au premier démarrage.
- Ne jamais publier storage.key ni hub_gpx.sqlite3.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import sqlite3
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import httpx
from cryptography.fernet import Fernet, InvalidToken
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("HUB_GPX_DB", str(BASE_DIR / "hub_gpx.sqlite3")))
KEY_PATH = Path(os.getenv("HUB_GPX_FERNET_KEY", str(BASE_DIR / "storage.key")))

FRONTEND_ORIGIN = os.getenv("HUB_GPX_FRONTEND_ORIGIN", "http://localhost:8000").rstrip("/")
FRONTEND_SETTINGS_PAGE = os.getenv(
    "HUB_GPX_SETTINGS_PAGE",
    FRONTEND_ORIGIN + "/gpx_uploader_parametrage.html",
)
DROPBOX_REDIRECT_URI = os.getenv(
    "DROPBOX_REDIRECT_URI",
    "http://localhost:8001/api/dropbox/callback",
)

DROPBOX_AUTHORIZE_URL = "https://www.dropbox.com/oauth2/authorize"
DROPBOX_TOKEN_URL = "https://api.dropboxapi.com/oauth2/token"
DROPBOX_ACCOUNT_URL = "https://api.dropboxapi.com/2/users/get_current_account"

# Ces scopes doivent également être activés dans l'onglet Permissions
# de l'application Dropbox.
DROPBOX_SCOPES = "files.content.write account_info.read"

OAUTH_STATE_TTL_SECONDS = 10 * 60
REFRESH_EARLY_SECONDS = 120
HTTP_TIMEOUT_SECONDS = 30


# ---------------------------------------------------------------------------
# Chiffrement local des jetons
# ---------------------------------------------------------------------------

def load_or_create_fernet() -> Fernet:
    """
    Crée une clé locale au premier démarrage.
    Cette clé doit rester confidentielle et être sauvegardée avec la base.
    """
    if KEY_PATH.exists():
        key = KEY_PATH.read_bytes().strip()
    else:
        KEY_PATH.parent.mkdir(parents=True, exist_ok=True)
        key = Fernet.generate_key()
        # Mode restrictif sur les systèmes qui le prennent en charge.
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        fd = os.open(str(KEY_PATH), flags, 0o600)
        with os.fdopen(fd, "wb") as key_file:
            key_file.write(key)
    try:
        return Fernet(key)
    except Exception as exc:
        raise RuntimeError(
            f"Clé de chiffrement invalide dans {KEY_PATH}. "
            "Ne la supprime pas si la base contient déjà des jetons."
        ) from exc


cipher = load_or_create_fernet()


def encrypt_secret(value: str | None) -> str | None:
    if not value:
        return None
    return cipher.encrypt(value.encode("utf-8")).decode("ascii")


def decrypt_secret(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return cipher.decrypt(value.encode("ascii")).decode("utf-8")
    except InvalidToken as exc:
        raise RuntimeError(
            "Impossible de déchiffrer un jeton. Vérifie que storage.key "
            "est bien la clé utilisée lors de sa création."
        ) from exc


# ---------------------------------------------------------------------------
# Base SQLite
# ---------------------------------------------------------------------------

def get_db() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH, timeout=20)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                name TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS dropbox_credentials (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                access_token TEXT,
                refresh_token TEXT,
                expires_at REAL,
                account_id TEXT,
                account_name TEXT,
                email TEXT,
                updated_at REAL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS oauth_pending (
                state TEXT PRIMARY KEY,
                verifier TEXT NOT NULL,
                created_at REAL NOT NULL
            )
        """)
        db.commit()


def get_setting(name: str) -> str | None:
    with get_db() as db:
        row = db.execute(
            "SELECT value FROM settings WHERE name = ?", (name,)
        ).fetchone()
    return row["value"] if row else None


def set_setting(name: str, value: str) -> None:
    with get_db() as db:
        db.execute(
            """INSERT INTO settings(name, value) VALUES(?, ?)
               ON CONFLICT(name) DO UPDATE SET value = excluded.value""",
            (name, value),
        )
        db.commit()


def get_credentials() -> dict[str, Any] | None:
    with get_db() as db:
        row = db.execute(
            "SELECT * FROM dropbox_credentials WHERE id = 1"
        ).fetchone()
    if not row:
        return None
    result = dict(row)
    result["access_token"] = decrypt_secret(result.get("access_token"))
    result["refresh_token"] = decrypt_secret(result.get("refresh_token"))
    return result


def save_credentials(
    access_token: str,
    refresh_token: str | None,
    expires_in: int | float | None,
    account_id: str | None = None,
    account_name: str | None = None,
    email: str | None = None,
) -> None:
    old = get_credentials()
    final_refresh = refresh_token or (old or {}).get("refresh_token")
    expires_at = time.time() + float(expires_in or 14400)
    with get_db() as db:
        db.execute("""
            INSERT INTO dropbox_credentials
                (id, access_token, refresh_token, expires_at,
                 account_id, account_name, email, updated_at)
            VALUES (1, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                access_token = excluded.access_token,
                refresh_token = excluded.refresh_token,
                expires_at = excluded.expires_at,
                account_id = COALESCE(excluded.account_id, dropbox_credentials.account_id),
                account_name = COALESCE(excluded.account_name, dropbox_credentials.account_name),
                email = COALESCE(excluded.email, dropbox_credentials.email),
                updated_at = excluded.updated_at
        """, (
            encrypt_secret(access_token),
            encrypt_secret(final_refresh),
            expires_at,
            account_id,
            account_name,
            email,
            time.time(),
        ))
        db.commit()


def clear_credentials() -> None:
    with get_db() as db:
        db.execute("DELETE FROM dropbox_credentials WHERE id = 1")
        db.execute("DELETE FROM oauth_pending")
        db.commit()


# ---------------------------------------------------------------------------
# OAuth PKCE helpers
# ---------------------------------------------------------------------------

def make_pkce_pair() -> tuple[str, str]:
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode().rstrip("=")
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).decode().rstrip("=")
    return verifier, challenge


def store_oauth_pending(state: str, verifier: str) -> None:
    now = time.time()
    with get_db() as db:
        db.execute(
            "DELETE FROM oauth_pending WHERE created_at < ?",
            (now - OAUTH_STATE_TTL_SECONDS,),
        )
        db.execute(
            "INSERT INTO oauth_pending(state, verifier, created_at) VALUES (?, ?, ?)",
            (state, verifier, now),
        )
        db.commit()


def consume_oauth_pending(state: str) -> str | None:
    with get_db() as db:
        row = db.execute(
            "SELECT verifier, created_at FROM oauth_pending WHERE state = ?",
            (state,),
        ).fetchone()
        db.execute("DELETE FROM oauth_pending WHERE state = ?", (state,))
        db.commit()

    if not row or time.time() - row["created_at"] > OAUTH_STATE_TTL_SECONDS:
        return None
    return row["verifier"]


# ---------------------------------------------------------------------------
# Dropbox API helpers
# ---------------------------------------------------------------------------

async def dropbox_account(access_token: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
        response = await client.post(
            DROPBOX_ACCOUNT_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )
    if response.is_error:
        raise HTTPException(
            status_code=502,
            detail=f"Dropbox n'a pas pu confirmer le compte : {response.text[:500]}",
        )
    return response.json()


async def refresh_access_token(credentials: dict[str, Any]) -> dict[str, Any]:
    refresh_token = credentials.get("refresh_token")
    app_key = get_setting("dropbox_app_key")
    if not refresh_token or not app_key:
        raise RuntimeError("Jeton de renouvellement ou Dropbox App Key manquant.")

    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
        response = await client.post(
            DROPBOX_TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": app_key,
            },
        )

    if response.is_error:
        raise RuntimeError(
            "Renouvellement du jeton Dropbox impossible : " + response.text[:500]
        )

    data = response.json()
    save_credentials(
        access_token=data["access_token"],
        refresh_token=data.get("refresh_token"),
        expires_in=data.get("expires_in"),
    )
    updated = get_credentials()
    return updated or {}


async def get_valid_credentials() -> dict[str, Any] | None:
    credentials = get_credentials()
    if not credentials or not credentials.get("refresh_token"):
        return None

    expires_at = credentials.get("expires_at") or 0
    if expires_at <= time.time() + REFRESH_EARLY_SECONDS:
        credentials = await refresh_access_token(credentials)

    return credentials


def frontend_redirect(result: str, message: str | None = None) -> RedirectResponse:
    params = {"dropbox": result}
    if message:
        params["message"] = message[:300]
    return RedirectResponse(
        FRONTEND_SETTINGS_PAGE + "?" + urlencode(params),
        status_code=303,
    )


# ---------------------------------------------------------------------------
# FastAPI application
# ---------------------------------------------------------------------------

app = FastAPI(
    title="HUB GPX Storage API",
    version="0.1.0",
    description="Gestion des connexions aux solutions de stockage de HUB GPX.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/")
def root() -> dict[str, str]:
    return {"application": "HUB GPX Storage API", "status": "running"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Status commun aux deux pages HTML
# ---------------------------------------------------------------------------

@app.get("/api/storage/status")
async def storage_status() -> dict[str, Any]:
    app_key = get_setting("dropbox_app_key")
    connected = False
    account_name = None
    email = None
    message = None

    if app_key:
        try:
            credentials = await get_valid_credentials()
            if credentials and credentials.get("access_token"):
                connected = True
                account_name = credentials.get("account_name")
                email = credentials.get("email")
        except Exception as exc:
            message = str(exc)

    return {
        "services": {
            "dropbox": {
                "configured": bool(app_key),
                "connected": connected,
                "status": "connected" if connected else "disconnected",
                "account_name": account_name,
                "email": email,
                "message": message,
            },
            "onedrive": {
                "configured": False,
                "connected": False,
                "status": "not_configured",
            },
            "google_drive": {
                "configured": False,
                "connected": False,
                "status": "not_configured",
            },
        }
    }


# ---------------------------------------------------------------------------
# Configuration de l'application Dropbox
# ---------------------------------------------------------------------------

class DropboxConfigureRequest(BaseModel):
    app_key: str = Field(min_length=5, max_length=200)


@app.post("/api/storage/dropbox/configure")
def configure_dropbox(payload: DropboxConfigureRequest) -> dict[str, Any]:
    app_key = payload.app_key.strip()
    if not app_key:
        raise HTTPException(status_code=400, detail="La Dropbox App Key est vide.")

    set_setting("dropbox_app_key", app_key)
    return {"ok": True, "configured": True, "provider": "dropbox"}


# ---------------------------------------------------------------------------
# Démarrage OAuth Dropbox
# ---------------------------------------------------------------------------

@app.post("/api/storage/dropbox/connect")
def connect_dropbox() -> dict[str, str]:
    app_key = get_setting("dropbox_app_key")
    if not app_key:
        raise HTTPException(
            status_code=400,
            detail="Enregistre d'abord la Dropbox App Key.",
        )

    verifier, challenge = make_pkce_pair()
    state = secrets.token_urlsafe(32)
    store_oauth_pending(state, verifier)

    params = {
        "client_id": app_key,
        "response_type": "code",
        "redirect_uri": DROPBOX_REDIRECT_URI,
        "token_access_type": "offline",
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": state,
        "scope": DROPBOX_SCOPES,
    }
    return {
        "authorization_url": DROPBOX_AUTHORIZE_URL + "?" + urlencode(params),
        "redirect_uri": DROPBOX_REDIRECT_URI,
    }


# ---------------------------------------------------------------------------
# Retour OAuth Dropbox
# ---------------------------------------------------------------------------

@app.get("/api/dropbox/callback")
async def dropbox_callback(
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    error_description: str | None = None,
):
    if error:
        return frontend_redirect(
            "error",
            error_description or error,
        )

    if not code or not state:
        return frontend_redirect(
            "error",
            "Réponse Dropbox incomplète : code ou state manquant.",
        )

    verifier = consume_oauth_pending(state)
    if not verifier:
        return frontend_redirect(
            "error",
            "État OAuth invalide ou expiré. Recommence la connexion.",
        )

    app_key = get_setting("dropbox_app_key")
    if not app_key:
        return frontend_redirect("error", "Dropbox App Key introuvable côté serveur.")

    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
            response = await client.post(
                DROPBOX_TOKEN_URL,
                data={
                    "code": code,
                    "grant_type": "authorization_code",
                    "client_id": app_key,
                    "redirect_uri": DROPBOX_REDIRECT_URI,
                    "code_verifier": verifier,
                },
            )

        if response.is_error:
            try:
                detail = response.json().get("error_description") or response.text
            except Exception:
                detail = response.text
            return frontend_redirect("error", "Échange OAuth refusé : " + str(detail))

        token_data = response.json()
        access_token = token_data.get("access_token")
        refresh_token = token_data.get("refresh_token")
        if not access_token or not refresh_token:
            return frontend_redirect(
                "error",
                "Dropbox n'a pas fourni les jetons attendus. Vérifie token_access_type=offline.",
            )

        account = await dropbox_account(access_token)
        name_data = account.get("name") or {}
        save_credentials(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=token_data.get("expires_in"),
            account_id=account.get("account_id"),
            account_name=name_data.get("display_name"),
            email=account.get("email"),
        )
        return frontend_redirect("connected")

    except httpx.RequestError as exc:
        return frontend_redirect("error", "Erreur réseau pendant OAuth : " + str(exc))
    except Exception as exc:
        return frontend_redirect("error", str(exc))


# ---------------------------------------------------------------------------
# Déconnexion
# ---------------------------------------------------------------------------

@app.post("/api/storage/dropbox/disconnect")
def disconnect_dropbox() -> dict[str, Any]:
    clear_credentials()
    return {"ok": True, "connected": False, "provider": "dropbox"}


# ---------------------------------------------------------------------------
# Point d'entrée éventuel : python main.py
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8001, reload=True)
