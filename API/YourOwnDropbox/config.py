import os
from dotenv import load_dotenv

load_dotenv()

SERVICE_NAME = "YourOwnDropbox"
API_VERSION = "1.0.0"

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

DROPBOX_APP_KEY = os.getenv("DROPBOX_APP_KEY", "")
DROPBOX_APP_SECRET = os.getenv("DROPBOX_APP_SECRET", "")
DROPBOX_REDIRECT_URI = os.getenv("DROPBOX_REDIRECT_URI", "")

OAUTH_STATE_SECRET = os.getenv("OAUTH_STATE_SECRET", "")
DROPBOX_FERNET_KEY = os.getenv("DROPBOX_FERNET_KEY", "")

FRONTEND_SETTINGS_URL = os.getenv(
    "FRONTEND_SETTINGS_URL",
    "http://localhost:8000/Projet08-CloudHub/YourOwnStorage_explorateur.html",
)
FRONTEND_TEST_URL = os.getenv(
    "FRONTEND_TEST_URL",
    "http://localhost:8000/Projet08-CloudHub/dropbox_test.html",
)
CORS_ORIGINS = [
    x.strip() for x in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:8000,http://127.0.0.1:8000",
    ).split(",") if x.strip()
]

DROPBOX_AUTH_URL = "https://www.dropbox.com/oauth2/authorize"
DROPBOX_TOKEN_URL = "https://api.dropboxapi.com/oauth2/token"
DROPBOX_API_ROOT = "https://api.dropboxapi.com/2"
DROPBOX_CONTENT_ROOT = "https://content.dropboxapi.com/2"
DROPBOX_SCOPES = [
    "account_info.read",
    "files.metadata.read",
    "files.metadata.write",
    "files.content.read",
    "files.content.write",
]
DROPBOX_ROOT_NAME = "MyData"
MAX_UPLOAD_SIZE = int(os.getenv("MAX_UPLOAD_SIZE", str(150 * 1024 * 1024)))


def validate_settings():
    required = {
        "SUPABASE_URL": SUPABASE_URL,
        "SUPABASE_SERVICE_ROLE_KEY": SUPABASE_SERVICE_ROLE_KEY,
        "DROPBOX_APP_KEY": DROPBOX_APP_KEY,
        "DROPBOX_APP_SECRET": DROPBOX_APP_SECRET,
        "DROPBOX_REDIRECT_URI": DROPBOX_REDIRECT_URI,
        "OAUTH_STATE_SECRET": OAUTH_STATE_SECRET,
        "DROPBOX_FERNET_KEY": DROPBOX_FERNET_KEY,
    }
    missing = [key for key, value in required.items() if not value]
    if missing:
        raise RuntimeError("Variables d'environnement manquantes : " + ", ".join(missing))
