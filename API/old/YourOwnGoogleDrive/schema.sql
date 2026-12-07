-- YourOwnGoogleDrive - tables de configuration applicative et d'autorisations.
-- La table google_drive_credentials est créée séparément avec le modèle harmonisé Dropbox.
-- Exécuter ce script après la création de public.google_drive_credentials.

create table if not exists public.google_drive_applications (
    app_id text primary key,
    name text not null,
    description text,
    allowed_origins text[] not null default '{}',
    active boolean not null default true,
    created_at timestamptz not null default now()
);

create table if not exists public.google_drive_application_permissions (
    user_id text not null,
    app_id text not null references public.google_drive_applications(app_id) on delete cascade,
    can_read boolean not null default true,
    can_write boolean not null default false,
    revoked boolean not null default false,
    granted_at timestamptz not null default now(),
    primary key (user_id, app_id)
);

create index if not exists google_drive_permissions_user_idx
    on public.google_drive_application_permissions(user_id);

insert into public.google_drive_applications
    (app_id, name, description, allowed_origins, active)
values (
    'cloudhub-test',
    'CloudHub - tests Google Drive',
    'Application de test du service YourOwnGoogleDrive',
    array['http://localhost:8000', 'http://127.0.0.1:8000'],
    true
)
on conflict (app_id) do update set
    name = excluded.name,
    description = excluded.description,
    allowed_origins = excluded.allowed_origins,
    active = true;

alter table public.google_drive_applications enable row level security;
alter table public.google_drive_application_permissions enable row level security;

-- Aucun accès direct anon/authenticated : seul le backend Render utilise Service Role.

revoke all on table public.google_drive_applications from anon, authenticated;
revoke all on table public.google_drive_application_permissions from anon, authenticated;
