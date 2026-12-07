-- YourOwnOneDrive : tables propres au connecteur. Les tables Dropbox/Google ne sont pas modifiées.
create table if not exists public.onedrive_credentials (
    id text primary key,
    refresh_token_encrypted text not null,
    account_id text,
    email text,
    display_name text,
    updated_at timestamptz not null default now()
);
create table if not exists public.onedrive_applications (
    app_id text primary key,
    name text not null,
    description text,
    allowed_origins text[] not null default '{}',
    active boolean not null default true,
    created_at timestamptz not null default now()
);
create table if not exists public.onedrive_application_permissions (
    user_id text not null,
    app_id text not null references public.onedrive_applications(app_id) on delete cascade,
    can_read boolean not null default true,
    can_write boolean not null default false,
    revoked boolean not null default false,
    granted_at timestamptz not null default now(),
    primary key (user_id, app_id)
);
create index if not exists onedrive_permissions_user_idx on public.onedrive_application_permissions(user_id);
insert into public.onedrive_applications (app_id,name,description,allowed_origins,active)
values ('cloudhub-test','CloudHub - stockage OneDrive','Application CloudHub utilisant YourOwnOneDrive',
 array['http://localhost:8000','http://127.0.0.1:8000'],true)
on conflict (app_id) do update set name=excluded.name, description=excluded.description,
 allowed_origins=excluded.allowed_origins, active=true;
alter table public.onedrive_credentials enable row level security;
alter table public.onedrive_applications enable row level security;
alter table public.onedrive_application_permissions enable row level security;
revoke all on table public.onedrive_credentials from anon, authenticated;
revoke all on table public.onedrive_applications from anon, authenticated;
revoke all on table public.onedrive_application_permissions from anon, authenticated;
