import os
from dotenv import load_dotenv
load_dotenv()

SERVICE_NAME = "YourOwnOneDrive"
API_VERSION = "1.0.0"
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
ONEDRIVE_CLIENT_ID = os.getenv("ONEDRIVE_CLIENT_ID", "")
ONEDRIVE_CLIENT_SECRET = os.getenv("ONEDRIVE_CLIENT_SECRET", "")
ONEDRIVE_REDIRECT_URI = os.getenv("ONEDRIVE_REDIRECT_URI", "")
OAUTH_STATE_SECRET = os.getenv("OAUTH_STATE_SECRET", "")
ONEDRIVE_FERNET_KEY = os.getenv("ONEDRIVE_FERNET_KEY", "")
MICROSOFT_TENANT = os.getenv("MICROSOFT_TENANT", "common")
MICROSOFT_AUTH_URL = f"https://login.microsoftonline.com/{MICROSOFT_TENANT}/oauth2/v2.0/authorize"
MICROSOFT_TOKEN_URL = f"https://login.microsoftonline.com/{MICROSOFT_TENANT}/oauth2/v2.0/token"
MICROSOFT_GRAPH_BASE = "https://graph.microsoft.com/v1.0"
ONEDRIVE_SCOPES = ["openid", "profile", "email", "offline_access", "User.Read", "Files.ReadWrite"]
FRONTEND_SETTINGS_URL = os.getenv("FRONTEND_SETTINGS_URL", "http://localhost:8000/Projet08-CloudHub/YourOwnStorage_explorateur.html")
CORS_ORIGINS = [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000").split(",") if x.strip()]
ONEDRIVE_ROOT_NAME = "MyData"
MAX_UPLOAD_SIZE = int(os.getenv("MAX_UPLOAD_SIZE", str(150 * 1024 * 1024)))

def validate_settings():
    required = {
        "SUPABASE_URL": SUPABASE_URL,
        "SUPABASE_SERVICE_ROLE_KEY": SUPABASE_SERVICE_ROLE_KEY,
        "ONEDRIVE_CLIENT_ID": ONEDRIVE_CLIENT_ID,
        "ONEDRIVE_CLIENT_SECRET": ONEDRIVE_CLIENT_SECRET,
        "ONEDRIVE_REDIRECT_URI": ONEDRIVE_REDIRECT_URI,
        "OAUTH_STATE_SECRET": OAUTH_STATE_SECRET,
        "ONEDRIVE_FERNET_KEY": ONEDRIVE_FERNET_KEY,
    }
    missing = [k for k, v in required.items() if not v]
    if missing:
        raise RuntimeError("Variables d'environnement manquantes : " + ", ".join(missing))
