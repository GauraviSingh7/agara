-- Places are now found by a web search for each set, not picked from a list in the repository.
-- See app/features/places.

-- The places of the set, as they were found, so that sending and picking use what was shown.
alter table suggestion_sets add column places jsonb not null default '[]';

-- Where a person starts from and their city, encrypted with ENCRYPTION_KEY like their needs.
alter table suggestion_tastes add column sealed_home text;
-- The list of areas someone was happy to go to is no longer asked for or read.
alter table suggestion_tastes drop column areas;

-- How many searches each person has started on a day, so that trying again can't run up the bill.
create table place_searches (
  user_id uuid not null references auth.users (id) on delete cascade,
  day date not null,
  searches integer not null,
  primary key (user_id, day)
);

-- Only the server reads or writes.
alter table place_searches enable row level security;
revoke all on place_searches from anon, authenticated;

-- From search by meaning, which is gone. It was only ever made where pgvector was there.
drop table if exists place_vectors;
