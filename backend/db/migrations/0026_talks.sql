-- When someone last talked to each person in their circle: set by "Yes" to "Did you two talk?",
-- and read when choosing who to suggest next. Never shown as a count of days.
-- Once people(id) exists (Vaishnavi, 0010-0019), add:
--   alter table talks add foreign key (person_id) references people (id) on delete cascade;

create table talks (
  owner_id uuid not null references auth.users (id) on delete cascade,
  person_id uuid not null,
  last_talked_at timestamptz not null,
  primary key (owner_id, person_id)
);

alter table talks enable row level security;
revoke all on talks from anon, authenticated;
grant select on talks to authenticated;
create policy "own talks" on talks for select to authenticated
  using ((select auth.uid()) = owner_id);
