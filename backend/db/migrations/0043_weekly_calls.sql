-- "I want to talk to Dadi every Sunday at 6". The asker's agent asks again each week, and the other
-- person says yes each time, or not this week.
create table weekly_calls (
  owner_id uuid not null references auth.users (id) on delete cascade,
  -- Someone in the owner's circle. One weekly call with each person.
  person_id uuid not null,
  minutes integer not null check (minutes between 5 and 240),
  way text not null check (way in ('meet', 'phone')),
  -- The first request. The time agreed there is the time of every week.
  moment_id uuid not null references moments (id) on delete cascade,
  -- The last week that was asked for. Empty until the first one is over.
  asked_for timestamptz,
  created_at timestamptz not null default now(),
  primary key (owner_id, person_id)
);

-- Only the server writes.
alter table weekly_calls enable row level security;
revoke all on weekly_calls from anon, authenticated;
grant select on weekly_calls to authenticated;
create policy "only the owner" on weekly_calls for select to authenticated
  using (owner_id = (select auth.uid()));
