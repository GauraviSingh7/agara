-- The bell also rings for a yes to a call or a meeting.
alter table alerts drop constraint alerts_kind_check;
alter table alerts add constraint alerts_kind_check
  check (kind in (
    'linked', 'board', 'reply', 'agreed', 'moved', 'cancelled', 'talked', 'weekly'
  ));
