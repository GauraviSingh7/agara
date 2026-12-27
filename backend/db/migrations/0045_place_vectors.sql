-- Numbers that stand for what a public place is like, to search by meaning. Never anything about
-- a person: see app/features/places/embed.py.
--
-- They need pgvector. Supabase has it; the plain Postgres used locally and in tests does not.
-- Where it is missing this does nothing, and the plain search answers. A database that gains
-- pgvector later needs a new file to make the table.
do $$ begin
  if not exists (select from pg_available_extensions where name = 'vector') then
    return;
  end if;
  -- Supabase keeps its add-ons in a schema of their own.
  if exists (select from pg_namespace where nspname = 'extensions') then
    create extension if not exists vector with schema extensions;
    set local search_path = public, extensions;
  else
    create extension if not exists vector;
  end if;
  create table place_vectors (
    place_id text not null,
    -- Vectors from different models can't be compared.
    model text not null,
    -- A mark of the text the vector was made from, to see when a place's facts have changed.
    text_hash text not null,
    embedding vector not null,
    primary key (place_id, model)
  );
  -- Only the server reads or writes.
  alter table place_vectors enable row level security;
  revoke all on place_vectors from anon, authenticated;
end $$;
