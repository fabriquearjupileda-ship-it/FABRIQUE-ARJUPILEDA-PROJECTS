from supabase import create_client
from config import SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY

if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
    supabase = None
else:
    supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)


def db():
    if supabase is None:
        raise RuntimeError("Supabase n'est pas configuré sur le serveur")
    return supabase


def get_user_from_access_token(access_token: str):
    try:
        result = db().auth.get_user(access_token)
        user = getattr(result, "user", None)
        if user is None:
            raise ValueError("Utilisateur Supabase introuvable")
        return user
    except Exception as exc:
        raise ValueError("Jeton Supabase absent, invalide ou expiré") from exc


def get_application(app_id: str):
    result = (db().table("google_drive_applications")
        .select("*").eq("app_id", app_id).eq("active", True).limit(1).execute())
    return result.data[0] if result.data else None


def get_permission(user_id: str, app_id: str):
    result = (db().table("google_drive_application_permissions")
        .select("*").eq("user_id", user_id).eq("app_id", app_id)
        .eq("revoked", False).limit(1).execute())
    return result.data[0] if result.data else None


def get_connection(user_id: str):
    result = (db().table("google_drive_credentials")
        .select("*").eq("id", user_id).limit(1).execute())
    return result.data[0] if result.data else None


def save_connection(row: dict):
    return db().table("google_drive_credentials").upsert(row, on_conflict="id").execute()
