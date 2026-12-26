-- Whether the user asked for the nudge ("remind me to call Dadi"). Only the ones they didn't ask
-- for count toward the one-a-day limit, so the scheduler reads this every round.
alter table nudges add column asked boolean not null default false;
