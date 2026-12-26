-- "Remind me every Sunday", and birthdays. The next one is made when this one rings.
alter table reminders
  add column repeats text check (repeats in ('daily', 'weekdays', 'weekly', 'monthly', 'yearly'));
