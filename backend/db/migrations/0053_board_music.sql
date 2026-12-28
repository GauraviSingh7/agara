-- Music on the board: songs and albums, as one kind. And a name for whom any item is for ("a song to
-- play for Dadi", "a film to watch with Nana"), which is only free words, as the name of a person in the
-- circle is never looked up here.

alter table board_items drop constraint board_items_kind_check;
alter table board_items
  add constraint board_items_kind_check check (kind in ('film', 'book', 'outing', 'music'));

alter table board_items
  add column dedicated_to text check (char_length(dedicated_to) <= 60);
