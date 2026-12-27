-- Suggesting places to two people: what each likes, and the sets they have been shown.
-- See app/features/suggestions.

create table suggestion_tastes (
  user_id uuid primary key references auth.users (id) on delete cascade,
  -- Vegetarian, no steps and so on can tell about health and faith, so they are encrypted with
  -- ENCRYPTION_KEY, as memories are.
  sealed_needs text not null,
  favourites text[] not null check (cardinality(favourites) <= 2),
  crossed text,
  price_ceiling smallint not null check (price_ceiling between 0 and 3),
  areas text[] not null,
  -- Kinds resting, and points their answers have moved.
  paused jsonb not null,
  learned jsonb not null,
  updated_at timestamptz not null default now()
);

-- Private to that person: nobody else may even learn that there is a row. Only the server writes.
alter table suggestion_tastes enable row level security;
revoke all on suggestion_tastes from anon, authenticated;
grant select on suggestion_tastes to authenticated;
create policy "only the owner" on suggestion_tastes for select to authenticated
  using (user_id = (select auth.uid()));

create table suggestion_sets (
  id uuid primary key,
  asker_id uuid not null references auth.users (id) on delete cascade,
  -- The other person, in the asker's circle, and their account.
  person_id uuid not null,
  other_id uuid not null references auth.users (id) on delete cascade,
  -- Each card with its score and two fits (not whose), and its reason codes. Never why any other
  -- place was left out: only how many were.
  cards jsonb not null,
  windows jsonb not null,
  expires_at timestamptz not null,
  removed integer not null,
  engine text not null,
  language text not null,
  asked boolean not null default true,
  -- A set that ran out stays 'made' or 'sent' here, and reads as expired.
  state text not null check (state in ('made', 'sent', 'answered')),
  crossed text,
  times jsonb not null,
  -- No foreign key: the moment is made just after the set is marked sent.
  moment_id uuid,
  answer text check (answer in ('yes', 'none_of_these', 'not_this_kind', 'not_now')),
  answered_at timestamptz,
  place_id text,
  chosen_start timestamptz,
  happened boolean,
  created_at timestamptz not null default now(),
  check ((state = 'answered') = (answer is not null))
);

create index suggestion_sets_of_pair on suggestion_sets
  (least(asker_id, other_id), greatest(asker_id, other_id), created_at);

-- Server only, to read as well: the two fits would tell the asker about the other person.
alter table suggestion_sets enable row level security;
revoke all on suggestion_sets from anon, authenticated;
