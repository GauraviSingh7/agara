alter table alerts drop constraint alerts_kind_check;
alter table alerts add constraint alerts_kind_check
  check (kind in ('linked', 'board', 'reply', 'moved', 'cancelled', 'talked', 'weekly'));

-- Remember who proposed the move until the new time is agreed.
alter table moments add column moved_by uuid;
