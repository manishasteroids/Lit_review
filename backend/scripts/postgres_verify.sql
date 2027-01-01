-- Run in the Supabase SQL editor after the first deploy: every table in `sift` should show RLS = true,
-- and anon/authenticated should have no privileges.
select tablename, rowsecurity from pg_tables where schemaname = 'sift' order by 1;
select grantee, table_name, privilege_type from information_schema.role_table_grants
 where table_schema = 'sift' and grantee in ('anon', 'authenticated', 'public');
