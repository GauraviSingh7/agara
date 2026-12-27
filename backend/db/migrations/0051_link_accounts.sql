-- Linking two accounts. One person sends an invite, the other answers it, and the first confirms.
-- Only then does each one's row for the other say which account it is.

alter table people add column linked_id uuid references auth.users (id) on delete set null;
alter table people add check (linked_id <> owner_id);
-- One row for each account someone is linked to, so that it is always clear who asked.
create unique index people_linked_once on people (owner_id, linked_id) where linked_id is not null;
create index people_by_linked on people (linked_id) where linked_id is not null;

create table people_invites (
  id uuid primary key,
  owner_id uuid not null references auth.users (id) on delete cascade,
  -- Who it is for, in the owner's circle. A new invite takes the place of the last.
  person_id uuid not null unique references people (id) on delete cascade,
  -- Never the link itself, so nobody who reads this table can use it.
  token_hash text not null unique,
  expires_at timestamptz not null,
  created_at timestamptz not null default now(),
  -- Set once, by the first to answer. The owner then says whether it is the right person.
  answered_by uuid references auth.users (id) on delete cascade,
  -- The owner, in the circle of the one who answered.
  answered_person uuid unique references people (id) on delete cascade,
  check ((answered_by is null) = (answered_person is null)),
  check (answered_by <> owner_id)
);

create index people_invites_by_owner on people_invites (owner_id);
create index people_invites_by_answer on people_invites (answered_by);

-- Only the server reads or writes.
alter table people_invites enable row level security;
revoke all on people_invites from anon, authenticated;
