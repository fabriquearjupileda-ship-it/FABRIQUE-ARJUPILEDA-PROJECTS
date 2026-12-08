
import os

SERVICE_NAME = "YourOwnStorageTransfer"
API_VERSION = "2.1.0"

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_SERVICE_ROLE_KEY = os.getenv(
    "SUPABASE_SERVICE_ROLE_KEY", ""
).strip()

# Origines autorisées pour CloudHub
DEFAULT_CORS_ORIGINS = (
    "http://localhost:8000,"
    "http://127.0.0.1:8000"
)

CORS_ORIGINS = [
    value.strip().rstrip("/")
    for value in os.getenv(
        "CORS_ORIGINS",
        DEFAULT_CORS_ORIGINS,
    ).split(",")
    if value.strip()
]

# APIs des connecteurs existants
PROVIDER_APIS = {
    "dropbox": os.getenv(
        "DROPBOX_API_URL",
        "https://yourowndropbox.onrender.com",
    ).rstrip("/"),

    "google": os.getenv(
        "GOOGLE_API_URL",
        "https://yourowngoogledrive.onrender.com",
    ).rstrip("/"),

    "onedrive": os.getenv(
        "ONEDRIVE_API_URL",
        "https://yourownonedrive.onrender.com",
    ).rstrip("/"),
}

# Limites et délais
MAX_TRANSFER_SIZE = int(
    os.getenv("MAX_TRANSFER_SIZE", str(150 * 1024 * 1024))
)

MAX_FILES_PER_BATCH = int(
    os.getenv("MAX_FILES_PER_BATCH", "20")
)

HTTP_CONNECT_TIMEOUT = float(
    os.getenv("HTTP_CONNECT_TIMEOUT", "15")
)

HTTP_READ_TIMEOUT = float(
    os.getenv("HTTP_READ_TIMEOUT", "300")
)


def validate_settings():
    missing = []

    if not SUPABASE_URL:
        missing.append("SUPABASE_URL")

    if not SUPABASE_SERVICE_ROLE_KEY:
        missing.append("SUPABASE_SERVICE_ROLE_KEY")

    if missing:
        raise RuntimeError(
            "Variables d'environnement manquantes : "
            + ", ".join(missing)
        )

    if MAX_TRANSFER_SIZE <= 0:
        raise RuntimeError(
            "MAX_TRANSFER_SIZE doit être supérieur à zéro"
        )

    if MAX_FILES_PER_BATCH <= 0:
        raise RuntimeError(
            "MAX_FILES_PER_BATCH doit être supérieur à zéro"
        )
