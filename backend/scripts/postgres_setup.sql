-- Sift: one-time secure database setup for Supabase Postgres.
-- Run in Supabase Dashboard -> SQL Editor, as the default `postgres` user.
-- BEFORE RUNNING: replace REPLACE_WITH_LONG_RANDOM_PASSWORD (generate with: openssl rand -hex 24).
--
-- Design:
--   * All app tables live in a PRIVATE schema `sift`, which Supabase's public REST/GraphQL API
--     does not expose (it only exposes `public` by default). Never add `sift` to "Exposed schemas".
--   * The backend connects as a dedicated least-privilege role `sift_app` (no superuser, cannot bypass
--     RLS, no access to Supabase's `auth` schema or any other schema).
--   * The built-in API roles (anon / authenticated), whose keys ship in the frontend, are denied.

create schema if not exists sift;

do $$
begin
  if not exists (select 1 from pg_roles where rolname = 'sift_app') then
    create role sift_app login password '66412db607d06f3e6c7997903645c5f3cfb6129bd20be80b'
      nosuperuser nocreatedb nocreaterole noreplication nobypassrls;
  end if;
end $$;

-- Supabase's `postgres` role is not a superuser: it must be a member of the role to reassign ownership.
grant sift_app to postgres;
alter schema sift owner to sift_app;

-- Tables are created unqualified by the app, so they land in `sift`.
alter role sift_app set search_path = sift;
alter role sift_app set statement_timeout = '120s';
alter role sift_app set idle_in_transaction_session_timeout = '60s';

-- Lock out every other role from the schema.
revoke all on schema sift from public;
revoke all on schema sift from anon, authenticated;
revoke all on all tables in schema sift from anon, authenticated;
alter default privileges in schema sift revoke all on tables from anon, authenticated;

-- The app role should see nothing of Supabase's internals.
revoke all on schema auth from sift_app;
revoke all on schema storage from sift_app;

-- Verification (should return rows only for sift_app / postgres, never anon/authenticated):
-- select grantee, privilege_type from information_schema.usage_privileges where object_name = 'sift';
