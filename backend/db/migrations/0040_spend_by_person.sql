-- What each person's use of Sarvam cost today, so that one of them cannot use up everyone's limit.
-- Numbered from 0040, as Om's first range (0001 to 0009) is full.

create table ai_spend_by_person (
  day date not null,
  user_id uuid not null references auth.users (id) on delete cascade,
  paise integer not null check (paise >= 0),
  primary key (day, user_id)
);

-- Server only: row rules are on, and there is no policy that lets anyone in.
alter table ai_spend_by_person enable row level security;
revoke all on ai_spend_by_person from anon, authenticated;
