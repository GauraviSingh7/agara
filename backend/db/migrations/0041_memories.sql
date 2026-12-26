-- What someone told their agent about the people in their circle, such as "Riya prefers evenings".
-- Numbered from 0040, as Om's first range (0001 to 0009) is full.

create table memories (
  id uuid primary key,
  owner_id uuid not null references auth.users (id) on delete cascade,
  -- Someone in the owner's circle.
  person_id uuid not null,
  -- Their words and what the agent made of them, encrypted with ENCRYPTION_KEY.
  sealed text not null,
  created_at timestamptz not null default now()
);

create index memories_of_person on memories (owner_id, person_id);

-- Private to whoever said it. The person it is about never sees it. Only the server writes.
alter table memories enable row level security;
revoke all on memories from anon, authenticated;
grant select on memories to authenticated;
create policy "only the owner" on memories for select to authenticated
  using (owner_id = (select auth.uid()));
