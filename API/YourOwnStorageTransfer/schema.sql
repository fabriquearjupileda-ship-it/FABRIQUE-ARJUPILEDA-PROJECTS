-- YourOwnStorageTransfer : table d'historique et verrou mono-transfert par utilisateur.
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
    bytes_transferred bigint not null default 0,
    status text not null default 'queued' check (status in ('queued', 'running', 'completed', 'failed')),
    stage text not null default 'queued',
    progress integer not null default 0 check (progress between 0 and 100),
    source_deleted boolean not null default false,
    source_delete_attempted boolean not null default false,
    destination_verified boolean not null default false,
    error_message text,
    created_at timestamptz not null default now(),
    started_at timestamptz,
    completed_at timestamptz,
    constraint different_transfer_providers check (source_provider <> destination_provider)
);

-- Migration sans perte pour la table déjà créée avec le schéma V2 précédent.
alter table public.yourownstorage_transfers add column if not exists bytes_transferred bigint not null default 0;
alter table public.yourownstorage_transfers add column if not exists stage text not null default 'queued';
alter table public.yourownstorage_transfers add column if not exists source_deleted boolean not null default false;
alter table public.yourownstorage_transfers add column if not exists source_delete_attempted boolean not null default false;
alter table public.yourownstorage_transfers add column if not exists destination_verified boolean not null default false;

create index if not exists yourownstorage_transfers_user_created_idx
    on public.yourownstorage_transfers (user_id, created_at desc);

-- Verrou atomique : une seule ligne queued/running par utilisateur, même entre onglets.
create unique index if not exists yourownstorage_one_active_transfer_per_user_idx
    on public.yourownstorage_transfers (user_id)
    where status in ('queued', 'running');

alter table public.yourownstorage_transfers enable row level security;
-- Pas de policy anon/authenticated : accès exclusivement via l'API et service_role.
