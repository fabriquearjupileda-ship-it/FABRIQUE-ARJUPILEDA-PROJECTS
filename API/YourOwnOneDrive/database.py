from supabase import create_client
from config import SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY

_client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY) if SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY else None

def db():
    if _client is None:
        raise RuntimeError("Supabase n'est pas configuré sur le serveur")
    return _client

def get_user_from_access_token(token):
    try:
        result = db().auth.get_user(token)
        user = getattr(result, "user", None)
        if user is None:
            raise ValueError("Utilisateur Supabase introuvable")
        return user
    except Exception as exc:
        raise ValueError("Jeton Supabase absent, invalide ou expiré") from exc

def get_application(app_id):
    r = db().table("onedrive_applications").select("*").eq("app_id", app_id).eq("active", True).limit(1).execute()
    return r.data[0] if r.data else None

def get_permission(user_id, app_id):
    r = db().table("onedrive_application_permissions").select("*").eq("user_id", user_id).eq("app_id", app_id).eq("revoked", False).limit(1).execute()
    return r.data[0] if r.data else None

def get_connection(user_id):
    r = db().table("onedrive_credentials").select("*").eq("id", user_id).limit(1).execute()
    return r.data[0] if r.data else None

def save_connection(row):
    return db().table("onedrive_credentials").upsert(row, on_conflict="id").execute()

def delete_connection(user_id):
    return db().table("onedrive_credentials").delete().eq("id", user_id).execute()
