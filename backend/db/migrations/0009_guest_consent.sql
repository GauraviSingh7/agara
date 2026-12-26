-- When a guest agreed that their answer may be kept, and written down by Sarvam. They are asked on
-- each visit, as a link that is passed on can be opened by someone else.
alter table thoughts add column agreed_at timestamptz;

-- How many answers a link has taken, also those that were deleted since. Each one costs money.
alter table guest_links add column replies_taken integer not null default 0
  check (replies_taken >= 0);
