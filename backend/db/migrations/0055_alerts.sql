-- The bell: "Om accepted your invite", "Om put Piku on their board". Each is said once.

create table alerts (
  id uuid primary key,
  owner_id uuid not null references auth.users (id) on delete cascade,
  kind text not null check (kind in ('linked', 'board')),
  -- The other one, in the owner's circle. Not a foreign key, as the demo circle is not in
  -- `people`: a line for someone no longer in the circle is not shown.
  person_id uuid not null,
  -- The invite or the board item. Not a foreign key: the line is hidden once the item is gone.
  about_id uuid not null,
  title text check (char_length(title) <= 120),
  read_at timestamptz,
  created_at timestamptz not null default now(),
  unique (owner_id, kind, about_id)
);

create index alerts_by_owner on alerts (owner_id, created_at desc);

-- Only the server reads or writes.
alter table alerts enable row level security;
revoke all on alerts from anon, authenticated;
