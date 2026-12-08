-- Table d'historique YourOwnStorage V2.
-- À exécuter une seule fois dans le SQL Editor du projet Supabase existant.

create extension if not exists pgcrypto;

create table if not exists public.yourownstorage_transfers (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    app_id text not null,
    source_provider text not null check (source_provider in ('dropbox', 'google', 'onedrive')),
    destination_provider text not null check (destination_provider in ('dropbox', 'google', 'onedrive')),
    source_path text not null,
    destination_path text not null,
    file_name text not null,
    file_size bigint,
    status text not null default 'queued' check (status in ('queued', 'running', 'completed', 'failed')),
    progress integer not null default 0 check (progress between 0 and 100),
    error_message text,
    created_at timestamptz not null default now(),
    started_at timestamptz,
    completed_at timestamptz,
    constraint different_transfer_providers check (source_provider <> destination_provider)
);

-- Colonnes de suivi détaillé (compatibles avec une table V2 déjà créée).
alter table public.yourownstorage_transfers
    add column if not exists stage text not null default 'En attente',
    add column if not exists bytes_transferred bigint not null default 0;

create index if not exists yourownstorage_transfers_user_created_idx
    on public.yourownstorage_transfers (user_id, created_at desc);

alter table public.yourownstorage_transfers enable row level security;

-- Aucune policy anon/authenticated : l'accès passe exclusivement par l'API
-- YourOwnStorageTransfer avec la clé service_role conservée côté serveur.
