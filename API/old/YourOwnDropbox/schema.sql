-- YourOwnDropbox : catalogue applicatif et consentements individuels.
-- La table dropbox_credentials est supposée déjà présente dans le projet Supabase.
-- Structure attendue : id, refresh_token_encrypted, account_id, email,
-- display_name, updated_at.

create table if not exists public.dropbox_applications (
    app_id text primary key,
    name text not null,
    description text,
    allowed_origins text[] not null default '{}',
    active boolean not null default true,
    created_at timestamptz not null default now()
);

create table if not exists public.dropbox_application_permissions (
    user_id text not null,
    app_id text not null references public.dropbox_applications(app_id) on delete cascade,
    can_read boolean not null default true,
    can_write boolean not null default false,
    revoked boolean not null default false,
    granted_at timestamptz not null default now(),
    primary key (user_id, app_id)
);

create index if not exists dropbox_permissions_user_idx
    on public.dropbox_application_permissions(user_id);

insert into public.dropbox_applications
    (app_id, name, description, allowed_origins, active)
values (
    'cloudhub-test',
    'CloudHub - tests Dropbox',
    'Application de test du service YourOwnDropbox',
    array['http://localhost:8000', 'http://127.0.0.1:8000'],
    true
)
on conflict (app_id) do update set
    name = excluded.name,
    description = excluded.description,
    allowed_origins = excluded.allowed_origins,
    active = true;

alter table public.dropbox_applications enable row level security;
alter table public.dropbox_application_permissions enable row level security;

revoke all on table public.dropbox_applications from anon, authenticated;
revoke all on table public.dropbox_application_permissions from anon, authenticated;
