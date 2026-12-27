-- Whether someone has told us what they like. An answer to a suggestion also makes a row of
-- tastes, and that is not the same as having said anything.
alter table suggestion_tastes add column said boolean not null default false;

-- A meeting looks up whether places are on offer for it each time it is answered.
create index suggestion_sets_of_moment on suggestion_sets (moment_id);
