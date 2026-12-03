-- NovelCraft AI: Supabase PostgreSQL schema
-- Run this entire file in Supabase Dashboard > SQL Editor for the connected project.
-- Uses Supabase Auth (auth.users) and Row Level Security for every user-owned table.

create extension if not exists pgcrypto;

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  username text,
  email text,
  created_at timestamptz not null default now()
);

create table if not exists public.novels (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  genre text not null default 'Unclassified',
  description text not null default '',
  synopsis text not null default '',
  status text not null default 'Draft',
  created_at timestamptz not null default now()
);

create table if not exists public.chapters (
  id uuid primary key default gen_random_uuid(),
  novel_id uuid not null references public.novels(id) on delete cascade,
  chapter_number integer not null check (chapter_number > 0),
  title text not null,
  content text not null default '',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint chapters_novel_chapter_unique unique (novel_id, chapter_number)
);

create table if not exists public.characters (
  id uuid primary key default gen_random_uuid(),
  novel_id uuid not null references public.novels(id) on delete cascade,
  name text not null,
  personality text not null default '',
  background text not null default '',
  role text not null default 'Other',
  created_at timestamptz not null default now()
);

create table if not exists public.ai_history (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  novel_id uuid references public.novels(id) on delete set null,
  prompt text not null,
  response text not null,
  action_type text not null default 'story',
  created_at timestamptz not null default now()
);

create index if not exists novels_user_created_idx on public.novels(user_id, created_at desc);
create index if not exists chapters_novel_number_idx on public.chapters(novel_id, chapter_number);
create index if not exists characters_novel_created_idx on public.characters(novel_id, created_at desc);
create index if not exists ai_history_user_created_idx on public.ai_history(user_id, created_at desc);

-- Keep the profile row in step with Supabase Auth registrations.
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.profiles (id, username, email)
  values (
    new.id,
    coalesce(new.raw_user_meta_data ->> 'username', split_part(coalesce(new.email, ''), '@', 1)),
    new.email
  )
  on conflict (id) do update
    set username = excluded.username,
        email = excluded.email;
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
after insert on auth.users
for each row execute procedure public.handle_new_user();

create or replace function public.set_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

drop trigger if exists chapters_set_updated_at on public.chapters;
create trigger chapters_set_updated_at
before update on public.chapters
for each row execute procedure public.set_updated_at();

-- Row Level Security
alter table public.profiles enable row level security;
alter table public.novels enable row level security;
alter table public.chapters enable row level security;
alter table public.characters enable row level security;
alter table public.ai_history enable row level security;

-- Profiles: each signed-in user can view/update only their profile.
drop policy if exists "profiles_select_own" on public.profiles;
create policy "profiles_select_own" on public.profiles for select to authenticated using (id = (select auth.uid()));
drop policy if exists "profiles_update_own" on public.profiles;
create policy "profiles_update_own" on public.profiles for update to authenticated using (id = (select auth.uid())) with check (id = (select auth.uid()));

-- Novels: user ownership is represented by user_id.
drop policy if exists "novels_select_own" on public.novels;
create policy "novels_select_own" on public.novels for select to authenticated using (user_id = (select auth.uid()));
drop policy if exists "novels_insert_own" on public.novels;
create policy "novels_insert_own" on public.novels for insert to authenticated with check (user_id = (select auth.uid()));
drop policy if exists "novels_update_own" on public.novels;
create policy "novels_update_own" on public.novels for update to authenticated using (user_id = (select auth.uid())) with check (user_id = (select auth.uid()));
drop policy if exists "novels_delete_own" on public.novels;
create policy "novels_delete_own" on public.novels for delete to authenticated using (user_id = (select auth.uid()));

-- Chapters: access only when the parent novel belongs to the signed-in user.
drop policy if exists "chapters_select_own" on public.chapters;
create policy "chapters_select_own" on public.chapters for select to authenticated using (exists (select 1 from public.novels n where n.id = novel_id and n.user_id = (select auth.uid())));
drop policy if exists "chapters_insert_own" on public.chapters;
create policy "chapters_insert_own" on public.chapters for insert to authenticated with check (exists (select 1 from public.novels n where n.id = novel_id and n.user_id = (select auth.uid())));
drop policy if exists "chapters_update_own" on public.chapters;
create policy "chapters_update_own" on public.chapters for update to authenticated using (exists (select 1 from public.novels n where n.id = novel_id and n.user_id = (select auth.uid()))) with check (exists (select 1 from public.novels n where n.id = novel_id and n.user_id = (select auth.uid())));
drop policy if exists "chapters_delete_own" on public.chapters;
create policy "chapters_delete_own" on public.chapters for delete to authenticated using (exists (select 1 from public.novels n where n.id = novel_id and n.user_id = (select auth.uid())));

-- Characters: access only when the parent novel belongs to the signed-in user.
drop policy if exists "characters_select_own" on public.characters;
create policy "characters_select_own" on public.characters for select to authenticated using (exists (select 1 from public.novels n where n.id = novel_id and n.user_id = (select auth.uid())));
drop policy if exists "characters_insert_own" on public.characters;
create policy "characters_insert_own" on public.characters for insert to authenticated with check (exists (select 1 from public.novels n where n.id = novel_id and n.user_id = (select auth.uid())));
drop policy if exists "characters_update_own" on public.characters;
create policy "characters_update_own" on public.characters for update to authenticated using (exists (select 1 from public.novels n where n.id = novel_id and n.user_id = (select auth.uid()))) with check (exists (select 1 from public.novels n where n.id = novel_id and n.user_id = (select auth.uid())));
drop policy if exists "characters_delete_own" on public.characters;
create policy "characters_delete_own" on public.characters for delete to authenticated using (exists (select 1 from public.novels n where n.id = novel_id and n.user_id = (select auth.uid())));

-- AI History: users can save and read only their own generations.
drop policy if exists "ai_history_select_own" on public.ai_history;
create policy "ai_history_select_own" on public.ai_history for select to authenticated using (user_id = (select auth.uid()));
drop policy if exists "ai_history_insert_own" on public.ai_history;
create policy "ai_history_insert_own" on public.ai_history for insert to authenticated with check (
  user_id = (select auth.uid()) and
  (novel_id is null or exists (select 1 from public.novels n where n.id = novel_id and n.user_id = (select auth.uid())))
);
drop policy if exists "ai_history_delete_own" on public.ai_history;
create policy "ai_history_delete_own" on public.ai_history for delete to authenticated using (user_id = (select auth.uid()));

-- Supabase grants for the browser's authenticated role.
grant usage on schema public to anon, authenticated;
grant select, insert, update, delete on public.novels, public.chapters, public.characters, public.ai_history to authenticated;
grant select, update on public.profiles to authenticated;
