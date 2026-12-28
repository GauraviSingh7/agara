-- The board: films, books and outings someone wants to get to, or has been to. Everyone they are
-- linked with sees an item, unless they keep it to themselves.

create table board_items (
  id uuid primary key,
  owner_id uuid not null references auth.users (id) on delete cascade,
  kind text not null check (kind in ('film', 'book', 'outing')),
  title text not null check (char_length(title) between 1 and 120),
  -- Who made it, and when.
  byline text check (char_length(byline) <= 120),
  year smallint,
  -- The address of its poster or cover, on Wikipedia or Open Library.
  picture text check (char_length(picture) <= 500 and picture like 'https://%'),
  -- As the owner pasted it. Never opened by the server.
  link text check (char_length(link) <= 500 and link like 'https://%'),
  is_private boolean not null default false,
  state text not null default 'want' check (state in ('want', 'done')),
  rating smallint check (rating between 1 and 5),
  review text check (char_length(review) <= 500),
  created_at timestamptz not null default now()
);

create index board_items_by_owner on board_items (owner_id, created_at desc);

-- Who else would like to do it too.
create table board_me_too (
  item_id uuid not null references board_items (id) on delete cascade,
  user_id uuid not null references auth.users (id) on delete cascade,
  primary key (item_id, user_id)
);

create index board_me_too_by_user on board_me_too (user_id);

-- Only the server reads or writes.
alter table board_items enable row level security;
alter table board_me_too enable row level security;
revoke all on board_items, board_me_too from anon, authenticated;
