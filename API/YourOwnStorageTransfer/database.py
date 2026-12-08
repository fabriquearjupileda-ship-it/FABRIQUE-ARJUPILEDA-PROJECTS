from functools import lru_cache
from supabase import create_client
from config import SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY


@lru_cache(maxsize=1)
def db():
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        raise RuntimeError("Supabase n'est pas configuré sur le serveur de transfert")
    return create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)


def create_transfer(row: dict):
    result = db().table("yourownstorage_transfers").insert(row).execute()
    if not result.data:
        raise RuntimeError("Impossible de créer l'entrée d'historique du transfert")
    return result.data[0]


def update_transfer(transfer_id: str, user_id: str, values: dict):
    return (db().table("yourownstorage_transfers").update(values)
            .eq("id", transfer_id).eq("user_id", user_id).execute())


def list_transfers(user_id: str, limit: int = 100):
    fields = ("id,app_id,source_provider,destination_provider,source_path,destination_path,file_name,"
              "file_size,bytes_transferred,status,stage,progress,source_deleted,source_delete_attempted,destination_verified,"
              "error_message,created_at,started_at,completed_at")
    result = (db().table("yourownstorage_transfers").select(fields).eq("user_id", user_id)
              .order("created_at", desc=True).limit(limit).execute())
    return result.data or []


def get_transfer(transfer_id: str, user_id: str):
    fields = ("id,app_id,source_provider,destination_provider,source_path,destination_path,file_name,"
              "file_size,bytes_transferred,status,stage,progress,source_deleted,source_delete_attempted,destination_verified,"
              "error_message,created_at,started_at,completed_at")
    result = (db().table("yourownstorage_transfers").select(fields).eq("id", transfer_id)
              .eq("user_id", user_id).limit(1).execute())
    return result.data[0] if result.data else None
