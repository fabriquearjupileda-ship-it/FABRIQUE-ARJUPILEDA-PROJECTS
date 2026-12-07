import os
from dotenv import load_dotenv

load_dotenv()

SERVICE_NAME = "YourOwnGoogleDrive"
API_VERSION = "1.0.0"

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "")

OAUTH_STATE_SECRET = os.getenv("OAUTH_STATE_SECRET", "")
GOOGLE_FERNET_KEY = os.getenv("GOOGLE_FERNET_KEY", "")

FRONTEND_SETTINGS_URL = os.getenv(
    "FRONTEND_SETTINGS_URL",
    "http://localhost:8000/Projet08-CloudHub/YourOwnStorage_explorateur.html",
)
FRONTEND_TEST_URL = os.getenv(
    "FRONTEND_TEST_URL",
    "http://localhost:8000/Projet08-CloudHub/googledrive_test.html",
)
CORS_ORIGINS = [x.strip() for x in os.getenv(
    "CORS_ORIGINS",
    "http://localhost:8000,http://127.0.0.1:8000",
).split(",") if x.strip()]

GOOGLE_SCOPES = [
    "openid",
    "email",
    "profile",
    "https://www.googleapis.com/auth/drive.file",
]
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_REVOKE_URL = "https://oauth2.googleapis.com/revoke"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
GOOGLE_DRIVE_ROOT_NAME = "MyData"
MAX_UPLOAD_SIZE = int(os.getenv("MAX_UPLOAD_SIZE", str(150 * 1024 * 1024)))


def validate_settings():
    required = {
        "SUPABASE_URL": SUPABASE_URL,
        "SUPABASE_SERVICE_ROLE_KEY": SUPABASE_SERVICE_ROLE_KEY,
        "GOOGLE_CLIENT_ID": GOOGLE_CLIENT_ID,
        "GOOGLE_CLIENT_SECRET": GOOGLE_CLIENT_SECRET,
        "GOOGLE_REDIRECT_URI": GOOGLE_REDIRECT_URI,
        "OAUTH_STATE_SECRET": OAUTH_STATE_SECRET,
        "GOOGLE_FERNET_KEY": GOOGLE_FERNET_KEY,
    }
    missing = [key for key, value in required.items() if not value]
    if missing:
        raise RuntimeError("Variables d'environnement manquantes : " + ", ".join(missing))
