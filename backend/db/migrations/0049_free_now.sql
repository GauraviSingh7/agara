-- One short offer per direction. Only the server can check for a return offer.
create table free_now (
  owner_id uuid not null references auth.users (id) on delete cascade,
  other_id uuid not null references auth.users (id) on delete cascade,
  until timestamptz not null,
  primary key (owner_id, other_id),
  check (owner_id <> other_id)
);

create index free_now_expiry on free_now (until);
alter table free_now enable row level security;
revoke all on free_now from anon, authenticated;
