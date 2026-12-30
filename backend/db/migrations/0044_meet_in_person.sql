-- Meeting in person: a third way, next to Google Meet and the phone, and where to meet. A weekly
-- call stays a call, so `weekly_calls` is left as it is.
alter table moments drop constraint moments_way_check;

alter table moments
  add constraint moments_way_check check (way in ('meet', 'phone', 'in_person')),
  -- {"kind": "named" | "near" | "my_home" | "their_home" | "open", "words": ...}, from the side of
  -- the one who asked. Only a meeting has one.
  add column place jsonb,
  add constraint moments_place_check check (place is null or way = 'in_person');
