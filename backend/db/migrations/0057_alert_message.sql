-- The card in the chat that a bell line goes with, so that pressing it opens the chat there.
alter table alerts add column message_id uuid;
