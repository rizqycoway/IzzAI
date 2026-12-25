-- AI Creative Studio: schema, row level security and job functions.
-- Rule of thumb: people write their own creative data through RLS; everything that
-- costs money, holds a secret or records an outcome is written by the server only.

create extension if not exists pgcrypto with schema extensions;

-- ---------------------------------------------------------------- tables

create table public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  email text not null default '',
  display_name text not null default '' check (char_length(display_name) <= 80),
  role text not null default 'user' check (role in ('user','admin')),
  is_suspended boolean not null default false,
  daily_image_quota integer check (daily_image_quota >= 0),
  language text not null default 'ms' check (language in ('ms','en')),
  default_provider_id uuid,
  default_ratio text not null default '9:16',
  default_style text not null default 'cinematic',
  default_quality text not null default 'standard' check (default_quality in ('draft','standard','high')),
  auto_fallback boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.api_providers (
  id uuid primary key default gen_random_uuid(),
  name text not null check (char_length(name) between 1 and 80),
  adapter_type text not null check (adapter_type in ('gemini','openai','replicate','flux','ideogram','recraft','custom')),
  categories text[] not null default '{image_generation}'
    check (categories <@ array['image_generation','image_editing','text_generation','video_generation','voice_generation','other'] and cardinality(categories) > 0),
  base_url text not null,
  endpoint text,
  auth_type text not null default 'bearer' check (auth_type in ('bearer','header','none')),
  auth_header text,
  config jsonb not null default '{}',
  docs_url text,
  enabled boolean not null default false,
  status text not null default 'untested' check (status in ('untested','connected','error')),
  last_tested_at timestamptz,
  last_test_result jsonb,
  created_by uuid references public.profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

alter table public.profiles add constraint profiles_default_provider_fk
  foreign key (default_provider_id) references public.api_providers(id) on delete set null;

-- AES-256-GCM ciphertext. No role reachable from the browser has any access here.
create table public.api_credentials (
  id uuid primary key default gen_random_uuid(),
  provider_id uuid not null unique references public.api_providers(id) on delete cascade,
  ciphertext text not null,
  iv text not null,
  auth_tag text not null,
  key_id text not null,
  last_four text not null check (char_length(last_four) <= 4),
  version integer not null default 1,
  created_by uuid references public.profiles(id) on delete set null,
  created_at timestamptz not null default now(),
  rotated_at timestamptz not null default now()
);

create table public.provider_models (
  id uuid primary key default gen_random_uuid(),
  provider_id uuid not null references public.api_providers(id) on delete cascade,
  model_id text not null check (char_length(model_id) between 1 and 200),
  label text not null default '',
  tasks text[] not null check (tasks <@ array['text_to_image','image_to_image','text'] and cardinality(tasks) > 0),
  ratios text[] not null default '{}',
  qualities text[] not null default '{}',
  max_references integer not null default 0 check (max_references between 0 and 20),
  max_outputs integer not null default 1 check (max_outputs between 1 and 8),
  negative_prompt boolean not null default false,
  enabled boolean not null default true,
  is_default boolean not null default false,
  price_amount numeric(12,6) check (price_amount >= 0),
  price_currency text not null default 'USD',
  price_source_url text,
  price_checked_at date,
  created_at timestamptz not null default now(),
  unique (provider_id, model_id),
  -- A price without its source is a guess, and the app never shows guesses.
  check (price_amount is null or price_source_url is not null)
);

create table public.projects (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references public.profiles(id) on delete cascade,
  title text not null check (char_length(title) between 1 and 160),
  description text not null default '' check (char_length(description) <= 4000),
  category text not null default 'cinematic',
  style text not null default 'cinematic',
  ratio text not null default '9:16',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (id, user_id)
);

create table public.characters (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references public.profiles(id) on delete cascade,
  name text not null check (char_length(name) between 1 and 120),
  description text not null default '',
  face text not null default '',
  hair text not null default '',
  clothing text not null default '',
  accessories text not null default '',
  age text not null default '',
  style text not null default 'cinematic',
  personality text not null default '',
  cover_asset_id uuid,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (id, user_id)
);

create table public.media_assets (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  project_id uuid,
  character_id uuid,
  parent_id uuid,
  version integer not null default 1,
  source text not null check (source in ('generated','uploaded','edited')),
  title text not null default '' check (char_length(title) <= 200),
  storage_path text not null unique,
  thumb_path text not null,
  mime_type text not null,
  width integer not null,
  height integer not null,
  bytes bigint not null,
  prompt text not null default '',
  provider_name text,
  model_id text,
  generation_id uuid,
  created_at timestamptz not null default now(),
  unique (id, user_id),
  foreign key (project_id, user_id) references public.projects(id, user_id) on delete set null (project_id),
  foreign key (character_id, user_id) references public.characters(id, user_id) on delete set null (character_id),
  foreign key (parent_id, user_id) references public.media_assets(id, user_id) on delete set null (parent_id)
);

alter table public.characters add constraint characters_cover_fk
  foreign key (cover_asset_id, user_id) references public.media_assets(id, user_id) on delete set null (cover_asset_id);

create table public.scenes (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references public.profiles(id) on delete cascade,
  project_id uuid not null,
  position integer not null default 0,
  title text not null default '',
  description text not null default '',
  background text not null default '',
  image_prompt text not null default '',
  negative_prompt text not null default '',
  camera_angle text not null default '',
  lighting text not null default '',
  narration text not null default '',
  reference_asset_ids uuid[] not null default '{}' check (cardinality(reference_asset_ids) <= 8),
  image_asset_id uuid,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (id, user_id),
  foreign key (project_id, user_id) references public.projects(id, user_id) on delete cascade,
  foreign key (image_asset_id, user_id) references public.media_assets(id, user_id) on delete set null (image_asset_id)
);

create table public.scene_characters (
  scene_id uuid not null,
  character_id uuid not null,
  user_id uuid not null default auth.uid(),
  primary key (scene_id, character_id),
  foreign key (scene_id, user_id) references public.scenes(id, user_id) on delete cascade,
  foreign key (character_id, user_id) references public.characters(id, user_id) on delete cascade
);

create table public.generation_jobs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  kind text not null default 'image' check (kind in ('image')),
  status text not null default 'queued'
    check (status in ('queued','processing','awaiting_approval','succeeded','failed','cancelled')),
  idempotency_key text not null,
  fingerprint text not null,
  provider_id uuid references public.api_providers(id) on delete set null,
  model_ref uuid references public.provider_models(id) on delete set null,
  fallback_model_ref uuid references public.provider_models(id) on delete set null,
  tried_model_refs uuid[] not null default '{}',
  project_id uuid references public.projects(id) on delete set null,
  scene_id uuid references public.scenes(id) on delete set null,
  character_id uuid references public.characters(id) on delete set null,
  image_count integer not null default 1 check (image_count between 1 and 8),
  params jsonb not null,
  generation_id uuid,
  external_ref jsonb,
  lease_token uuid,
  lease_until timestamptz,
  submitted_at timestamptz,
  next_poll_at timestamptz,
  error_code text,
  error_message text,
  created_at timestamptz not null default now(),
  finished_at timestamptz,
  unique (user_id, idempotency_key)
);

-- One row per attempt at a provider (a job that falls back has two).
create table public.image_generations (
  id uuid primary key default gen_random_uuid(),
  job_id uuid not null references public.generation_jobs(id) on delete cascade,
  user_id uuid not null references public.profiles(id) on delete cascade,
  provider_id uuid references public.api_providers(id) on delete set null,
  provider_name text not null,
  model_id text not null,
  prompt text not null,
  negative_prompt text not null default '',
  ratio text,
  quality text,
  status text not null default 'processing' check (status in ('processing','succeeded','failed','cancelled')),
  images_requested integer not null default 1,
  images_returned integer not null default 0,
  cost_amount numeric(12,6),
  cost_unit text,
  warnings text[] not null default '{}',
  error_code text,
  error_message text,
  created_at timestamptz not null default now(),
  finished_at timestamptz
);
alter table public.media_assets add constraint media_generation_fk
  foreign key (generation_id) references public.image_generations(id) on delete set null;

create table public.usage_logs (
  id bigint generated always as identity primary key,
  user_id uuid references public.profiles(id) on delete set null,
  provider_id uuid references public.api_providers(id) on delete set null,
  provider_name text not null,
  model_id text not null,
  operation text not null check (operation in ('image','text')),
  succeeded boolean not null,
  images integer not null default 0,
  cost_amount numeric(12,6),
  cost_unit text,
  latency_ms integer,
  error_code text,
  error_message text,
  created_at timestamptz not null default now()
);

create table public.prompt_templates (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references public.profiles(id) on delete cascade,
  name text not null check (char_length(name) between 1 and 120),
  prompt text not null check (char_length(prompt) between 1 and 8000),
  negative_prompt text not null default '',
  category text not null default '',
  style text not null default '',
  created_at timestamptz not null default now()
);

create table public.system_settings (
  id integer primary key default 1 check (id = 1),
  default_image_provider_id uuid references public.api_providers(id) on delete set null,
  default_text_provider_id uuid references public.api_providers(id) on delete set null,
  daily_image_quota integer not null default 50 check (daily_image_quota >= 0),
  max_active_jobs integer not null default 5 check (max_active_jobs between 1 and 50),
  signups_open boolean not null default true,
  updated_at timestamptz not null default now()
);
insert into public.system_settings (id) values (1);

create table public.rate_limits (
  bucket text primary key,
  window_start timestamptz not null,
  hits integer not null
);

-- ---------------------------------------------------------------- indexes

create index on public.projects (user_id, updated_at desc);
create index on public.characters (user_id, updated_at desc);
create index on public.scenes (project_id, position);
create index on public.scene_characters (character_id);
create index on public.media_assets (user_id, created_at desc);
create index on public.media_assets (project_id);
create index on public.media_assets (character_id);
create index on public.media_assets (parent_id);
create index on public.media_assets (generation_id);
create index on public.generation_jobs (user_id, created_at desc);
create index on public.generation_jobs (status, next_poll_at) where status in ('queued','processing');
create unique index generation_jobs_no_duplicates on public.generation_jobs (user_id, fingerprint)
  where status in ('queued','processing');
create index on public.image_generations (job_id);
create index on public.image_generations (user_id, created_at desc);
create index on public.usage_logs (created_at desc);
create index on public.usage_logs (provider_id, created_at desc);
create index on public.provider_models (provider_id);
create unique index provider_models_one_default on public.provider_models (provider_id, ('text' = any(tasks))) where is_default;
create index on public.prompt_templates (user_id);

-- ---------------------------------------------------------------- triggers

create function public.touch_updated_at() returns trigger language plpgsql set search_path = '' as $$
begin new.updated_at := now(); return new; end $$;

create trigger t before update on public.profiles for each row execute function public.touch_updated_at();
create trigger t before update on public.projects for each row execute function public.touch_updated_at();
create trigger t before update on public.characters for each row execute function public.touch_updated_at();
create trigger t before update on public.scenes for each row execute function public.touch_updated_at();
create trigger t before update on public.api_providers for each row execute function public.touch_updated_at();

create function public.sync_profile() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  insert into public.profiles (id, email, display_name)
  values (new.id, coalesce(new.email, ''), left(coalesce(new.raw_user_meta_data->>'display_name', ''), 80))
  on conflict (id) do update set email = excluded.email;
  return new;
end $$;
create trigger sync_profile after insert or update of email on auth.users
  for each row execute function public.sync_profile();

-- ---------------------------------------------------------------- functions

create function public.is_admin() returns boolean language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.profiles where id = auth.uid() and role = 'admin' and not is_suspended);
$$;

create function public.reorder_scenes(p_project uuid, p_ids uuid[]) returns void
language sql security invoker set search_path = '' as $$
  update public.scenes s set position = o.ord
  from unnest(p_ids) with ordinality as o(id, ord)
  where s.id = o.id and s.project_id = p_project and s.user_id = auth.uid();
$$;

create function public.hit_rate_limit(p_bucket text, p_limit integer, p_window_seconds integer) returns boolean
language plpgsql security definer set search_path = '' as $$
declare v_hits integer;
begin
  insert into public.rate_limits as r (bucket, window_start, hits) values (p_bucket, now(), 1)
  on conflict (bucket) do update set
    hits = case when r.window_start < now() - make_interval(secs => p_window_seconds) then 1 else r.hits + 1 end,
    window_start = case when r.window_start < now() - make_interval(secs => p_window_seconds) then now() else r.window_start end
  returning hits into v_hits;
  return v_hits <= p_limit;
end $$;

-- Checks quota and inserts in one transaction, serialised per user, so parallel
-- requests can neither overspend the quota nor create the same job twice.
create function public.create_generation_job(
  p_user uuid, p_idempotency_key text, p_fingerprint text, p_provider uuid, p_model uuid,
  p_count integer, p_params jsonb, p_project uuid, p_scene uuid, p_character uuid
) returns jsonb language plpgsql security definer set search_path = '' as $$
declare
  v_job public.generation_jobs;
  v_quota integer; v_active_limit integer; v_used integer; v_active integer;
begin
  perform pg_advisory_xact_lock(hashtextextended(p_user::text, 0));

  select * into v_job from public.generation_jobs
  where user_id = p_user and (idempotency_key = p_idempotency_key
    or (fingerprint = p_fingerprint and status in ('queued','processing')))
  order by created_at desc limit 1;
  if found then return jsonb_build_object('job_id', v_job.id, 'duplicate', true); end if;

  select coalesce(p.daily_image_quota, s.daily_image_quota), s.max_active_jobs
    into v_quota, v_active_limit
  from public.profiles p cross join public.system_settings s
  where p.id = p_user and not p.is_suspended;
  if not found then return jsonb_build_object('error', 'suspended'); end if;

  select coalesce(sum(image_count), 0) into v_used from public.generation_jobs
  where user_id = p_user and created_at >= date_trunc('day', now())
    and status in ('queued','processing','awaiting_approval','succeeded');
  if v_used + p_count > v_quota then
    return jsonb_build_object('error', 'quota', 'used', v_used, 'quota', v_quota);
  end if;

  select count(*) into v_active from public.generation_jobs
  where user_id = p_user and status in ('queued','processing');
  if v_active >= v_active_limit then
    return jsonb_build_object('error', 'too_many_active', 'limit', v_active_limit);
  end if;

  insert into public.generation_jobs
    (user_id, idempotency_key, fingerprint, provider_id, model_ref, image_count, params, project_id, scene_id, character_id)
  values (p_user, p_idempotency_key, p_fingerprint, p_provider, p_model, p_count, p_params, p_project, p_scene, p_character)
  returning * into v_job;
  return jsonb_build_object('job_id', v_job.id, 'duplicate', false);
end $$;

-- Exactly one worker holds a job at a time. A crashed worker's lease simply expires.
create function public.claim_job(p_job uuid, p_lease_seconds integer) returns setof public.generation_jobs
language sql security definer set search_path = '' as $$
  update public.generation_jobs set
    status = 'processing', lease_token = gen_random_uuid(),
    lease_until = now() + make_interval(secs => p_lease_seconds)
  where id = p_job and status in ('queued','processing')
    and (lease_until is null or lease_until < now())
    and (next_poll_at is null or next_poll_at <= now())
  returning *;
$$;

create function public.usage_by_model(p_from timestamptz) returns table (
  provider_name text, model_id text, operation text, requests bigint, succeeded bigint, failed bigint,
  images bigint, cost_unit text, cost_total numeric, uncosted bigint
) language sql stable security definer set search_path = '' as $$
  select provider_name, model_id, operation, count(*), count(*) filter (where u.succeeded),
    count(*) filter (where not u.succeeded), coalesce(sum(images), 0), max(cost_unit), sum(cost_amount),
    count(*) filter (where u.succeeded and cost_amount is null)
  from public.usage_logs u where created_at >= p_from
  group by provider_name, model_id, operation, coalesce(cost_unit, '') order by count(*) desc;
$$;

create function public.usage_by_day(p_from timestamptz) returns table (day date, succeeded bigint, failed bigint)
language sql stable security definer set search_path = '' as $$
  select d::date, count(u.id) filter (where u.succeeded), count(u.id) filter (where not u.succeeded)
  from generate_series(date_trunc('day', p_from), date_trunc('day', now()), interval '1 day') d
  left join public.usage_logs u on u.created_at >= d and u.created_at < d + interval '1 day'
  group by d order by d;
$$;

create function public.admin_user_stats() returns table (
  id uuid, email text, display_name text, role text, is_suspended boolean, daily_image_quota integer,
  created_at timestamptz, images bigint, bytes numeric
) language sql stable security definer set search_path = '' as $$
  select p.id, p.email, p.display_name, p.role, p.is_suspended, p.daily_image_quota, p.created_at,
    count(m.id), coalesce(sum(m.bytes), 0)
  from public.profiles p left join public.media_assets m on m.user_id = p.id
  group by p.id order by p.created_at desc;
$$;

-- Uploads that were never finalised, for the cleanup cron.
create function public.stale_uploads() returns table (path text)
language sql stable security definer set search_path = '' as $$
  select name from storage.objects
  where bucket_id = 'media' and (storage.foldername(name))[2] = 'incoming' and created_at < now() - interval '1 day' limit 500;
$$;

-- ---------------------------------------------------------------- privileges and RLS

revoke all on all tables in schema public from anon, authenticated;
revoke all on all functions in schema public from public, anon, authenticated;
alter default privileges in schema public revoke all on tables from anon, authenticated;
alter default privileges in schema public revoke execute on functions from public, anon, authenticated;
grant all on all tables in schema public to service_role;
grant usage, select on all sequences in schema public to service_role;
grant execute on all functions in schema public to service_role;
grant execute on function public.is_admin() to authenticated;
grant execute on function public.reorder_scenes(uuid, uuid[]) to authenticated;

do $$ declare t text; begin
  foreach t in array array['profiles','api_providers','api_credentials','provider_models','projects','characters',
    'media_assets','scenes','scene_characters','generation_jobs','image_generations','usage_logs',
    'prompt_templates','system_settings','rate_limits'] loop
    execute format('alter table public.%I enable row level security', t);
  end loop;
end $$;

-- Profiles: role, quota and suspension are not in the update grant, so nobody can promote themselves.
grant select on public.profiles to authenticated;
grant update (display_name, language, default_provider_id, default_ratio, default_style, default_quality, auto_fallback)
  on public.profiles to authenticated;
create policy own_select on public.profiles for select to authenticated using (id = (select auth.uid()) or (select public.is_admin()));
create policy own_update on public.profiles for update to authenticated using (id = (select auth.uid())) with check (id = (select auth.uid()));

grant select, insert, update, delete on public.projects, public.characters, public.scenes, public.scene_characters, public.prompt_templates to authenticated;
create policy own on public.projects for all to authenticated using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
create policy own on public.characters for all to authenticated using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
create policy own on public.scenes for all to authenticated using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
create policy own on public.scene_characters for all to authenticated using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
create policy own on public.prompt_templates for all to authenticated using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));

-- Media rows are created and deleted by the server, together with their files.
grant select on public.media_assets to authenticated;
grant update (title, project_id, character_id) on public.media_assets to authenticated;
create policy own_select on public.media_assets for select to authenticated using (user_id = (select auth.uid()));
create policy own_update on public.media_assets for update to authenticated using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));

grant select on public.generation_jobs, public.image_generations to authenticated;
create policy own_select on public.generation_jobs for select to authenticated using (user_id = (select auth.uid()));
create policy own_select on public.image_generations for select to authenticated using (user_id = (select auth.uid()));

-- Provider tables: admins may read; writes go through the audited server routes.
grant select on public.api_providers, public.provider_models, public.usage_logs, public.system_settings to authenticated;
create policy admin_select on public.api_providers for select to authenticated using ((select public.is_admin()));
create policy admin_select on public.provider_models for select to authenticated using ((select public.is_admin()));
create policy admin_select on public.usage_logs for select to authenticated using ((select public.is_admin()));
create policy admin_select on public.system_settings for select to authenticated using ((select public.is_admin()));

-- api_credentials and rate_limits: RLS on, no policy, no grant. Server only.

-- ---------------------------------------------------------------- storage

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('media', 'media', false, 26214400, array['image/png','image/jpeg','image/webp'])
on conflict (id) do update set public = false, file_size_limit = excluded.file_size_limit, allowed_mime_types = excluded.allowed_mime_types;

create policy media_own_read on storage.objects for select to authenticated
  using (bucket_id = 'media' and (storage.foldername(name))[1] = (select auth.uid())::text);
