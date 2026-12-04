
import os
from dotenv import load_dotenv

load_dotenv()

# Configuration application Dropbox
DROPBOX_APP_KEY = os.getenv("DROPBOX_APP_KEY", "")
DROPBOX_APP_SECRET = os.getenv("DROPBOX_APP_SECRET", "")
DROPBOX_REDIRECT_URI = os.getenv("DROPBOX_REDIRECT_URI", "")

# Sécurité API
DROPBOX_ADMIN_TOKEN = os.getenv("DROPBOX_ADMIN_TOKEN", "")
DROPBOX_STATE_SECRET = os.getenv("DROPBOX_STATE_SECRET", "")
DROPBOX_FERNET_KEY = os.getenv("DROPBOX_FERNET_KEY", "")

# Supabase
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

# Frontend
DROPBOX_FRONTEND_URL = os.getenv(
    "DROPBOX_FRONTEND_URL",
    "http://localhost:8000/Projet08-CloudHub/dropbox_parametrage.html"
)

# Périmètre de stockage autorisé
DROPBOX_ROOT = "/MyData"

# Limite upload V1
DROPBOX_MAX_UPLOAD_SIZE = 150 * 1024 * 1024
