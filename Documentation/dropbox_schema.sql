
-- =====================================================
-- FABRIQUE ARJUPILEDA
-- Table de configuration Dropbox
-- =====================================================

CREATE TABLE IF NOT EXISTS public.dropbox_credentials (
    id TEXT PRIMARY KEY,
    refresh_token_encrypted TEXT NOT NULL,
    account_id TEXT,
    email TEXT,
    display_name TEXT,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Protection de la table
ALTER TABLE public.dropbox_credentials
ENABLE ROW LEVEL SECURITY;

-- Aucun accès direct depuis le navigateur
REVOKE ALL ON public.dropbox_credentials
FROM anon, authenticated;

-- Accès réservé au backend avec service_role
GRANT ALL ON public.dropbox_credentials
TO service_role;
