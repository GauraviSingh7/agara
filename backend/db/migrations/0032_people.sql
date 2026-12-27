-- The people someone wants to talk to. Each row is one person as their owner knows them, and says
-- nothing about whether that person has an account.

create table people (
  id uuid primary key,
  owner_id uuid not null references auth.users (id) on delete cascade,
  nickname text not null check (char_length(nickname) between 1 and 40),
  -- What they read and hear.
  language text not null,
  -- Only as the owner set it. Hindi verbs change with the person.
  gender text check (gender in ('Male', 'Female')),
  -- With its country code. On WhatsApp or not, as the next column says.
  phone text,
  -- False for someone with a basic phone. They are called, and never sent a link.
  has_whatsapp boolean not null,
  -- How often the owner would like to talk to them.
  rhythm text not null check (rhythm in ('daily', 'weekly', 'fortnightly', 'monthly')),
  created_at timestamptz not null default now()
);

create index people_by_owner on people (owner_id, created_at);

-- Private to the owner. The person never sees what they are called here. Only the server writes.
alter table people enable row level security;
revoke all on people from anon, authenticated;
grant select on people to authenticated;
create policy "only the owner" on people for select to authenticated
  using (owner_id = (select auth.uid()));
