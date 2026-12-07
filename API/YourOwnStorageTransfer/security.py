from fastapi import Header, HTTPException
import database


async def require_user(authorization: str = Header(default="")):
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Authentification Supabase requise")
    token = authorization[7:].strip()
    if not token:
        raise HTTPException(401, "Jeton Supabase manquant")
    try:
        result = database.db().auth.get_user(token)
        user = getattr(result, "user", None)
        if user is None:
            raise ValueError("Utilisateur Supabase introuvable")
        return {"user": user, "access_token": token}
    except Exception as exc:
        raise HTTPException(401, "Jeton Supabase absent, invalide ou expiré") from exc
