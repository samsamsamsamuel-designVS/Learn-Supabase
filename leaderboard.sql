-- Run once in your project's Supabase SQL Editor. Safe to run again.
create table if not exists public.flappy_leaderboard (
  name_key text primary key,
  name text not null check (char_length(name) between 1 and 24),
  high_score integer not null check (high_score between 0 and 1000000)
);
alter table public.flappy_leaderboard enable row level security;
revoke all on public.flappy_leaderboard from anon, authenticated;
grant select on public.flappy_leaderboard to anon, authenticated;
drop policy if exists "Public leaderboard reads" on public.flappy_leaderboard;
create policy "Public leaderboard reads" on public.flappy_leaderboard
  for select to anon, authenticated using (true);

-- A narrowly scoped function permits score submission without granting table writes.
create or replace function public.submit_flappy_score(player_name text, new_score integer)
returns void language plpgsql security definer set search_path = '' as $$
declare
  clean_name text := btrim(regexp_replace(player_name, '\s+', ' ', 'g'));
begin
  if clean_name is null or char_length(clean_name) not between 1 and 24
     or new_score is null or new_score not between 0 and 1000000 then
    raise exception 'Invalid name or score';
  end if;
  insert into public.flappy_leaderboard as existing (name_key, name, high_score)
  values (lower(clean_name), clean_name, new_score)
  on conflict (name_key) do update
    set high_score = greatest(existing.high_score, excluded.high_score);
end;
$$;
revoke all on function public.submit_flappy_score(text, integer) from public;
grant execute on function public.submit_flappy_score(text, integer) to anon, authenticated;
