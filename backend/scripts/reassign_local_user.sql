-- Move data that was saved under the shared placeholder user "local" to a real account.
--
-- WHY: while the backend was missing its SUPABASE_URL setting, every signed-in account was
-- treated as one user called 'local', so everything created in that window sits under it.
-- Once SUPABASE_URL is set, each account sees only its own rows, so the 'local' rows
-- disappear from view until they are reassigned here.
--
-- HOW (Supabase -> SQL editor):
--   1. Supabase dashboard -> Authentication -> Users -> click YOUR account -> copy "User UID".
--   2. Paste it below in place of PASTE-YOUR-USER-UID (keep the quotes).
--   3. Run the whole script. It prints how many rows moved per table.
--
-- Only run this for the person who actually owns that data. If some 'local' rows belong to a
-- different person, move those separately with THEIR uid (add a WHERE on the row's id).

set search_path = sift;

do $$
declare
  uid text := 'PASTE-YOUR-USER-UID';
  t text;
  n bigint;
begin
  if uid like 'PASTE%' then
    raise exception 'Replace PASTE-YOUR-USER-UID with your real User UID first.';
  end if;
  foreach t in array array[
    'sessions', 'projects', 'project_papers', 'project_notes', 'hypothesis_runs',
    'chat_history', 'paper_annotations', 'data_analysis_runs', 'manuscripts',
    'manuscript_files', 'quick_ask_history', 'studio_history', 'watch_follows'
  ] loop
    if to_regclass('sift.' || t) is not null then
      execute format('update sift.%I set user_id = $1 where user_id = ''local''', t) using uid;
      get diagnostics n = row_count;
      raise notice '% rows moved in %', n, t;
    end if;
  end loop;

  -- Tables keyed by user_id (one row per user): move only if the real account has no row yet.
  foreach t in array array['subscriptions', 'user_profile'] loop
    if to_regclass('sift.' || t) is not null then
      execute format(
        'update sift.%I set user_id = $1 where user_id = ''local'' '
        'and not exists (select 1 from sift.%I where user_id = $1)', t, t) using uid;
      get diagnostics n = row_count;
      raise notice '% rows moved in %', n, t;
    end if;
  end loop;
end $$;
