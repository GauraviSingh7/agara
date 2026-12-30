-- A call to watch a film together on Google Meet, booked from the board. Kept with the call and not
-- as a link to the board, so that it still says what it is for once the film is taken off.
alter table moments
  add column watching text,
  add constraint moments_watching_check
    check (watching is null or (way = 'meet' and char_length(watching) between 1 and 120));
