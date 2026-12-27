-- "Up for a plan?": who switched it on for whom, the presses that are running, and the days they
-- were used. There is never a position here: only a named area or an H3 cell of about 5 square km.

create table nearby_consent (
  owner_id uuid not null references auth.users (id) on delete cascade,
  other_id uuid not null references auth.users (id) on delete cascade,
  -- A row means the owner switched it on for the other, and said they are 18 or older.
  switched_on_at timestamptz not null default now(),
  primary key (owner_id, other_id),
  check (owner_id <> other_id)
);

create table nearby_presses (
  owner_id uuid not null references auth.users (id) on delete cascade,
  other_id uuid not null references auth.users (id) on delete cascade,
  -- One of the two, or neither once the press has been part of a match.
  area text,
  cell text,
  until timestamptz not null,
  primary key (owner_id, other_id),
  check (area is null or cell is null)
);

create index nearby_presses_over on nearby_presses (until);

-- What limits pressing. It has no place in it, and outlives Stop.
create table nearby_press_days (
  owner_id uuid not null references auth.users (id) on delete cascade,
  other_id uuid not null references auth.users (id) on delete cascade,
  day date not null,
  primary key (owner_id, other_id, day)
);

-- Only the server reads or writes. Not even your own rows can be read past it, and there is no
-- way to learn that the other person has one.
alter table nearby_consent enable row level security;
alter table nearby_presses enable row level security;
alter table nearby_press_days enable row level security;
revoke all on nearby_consent, nearby_presses, nearby_press_days from anon, authenticated;
