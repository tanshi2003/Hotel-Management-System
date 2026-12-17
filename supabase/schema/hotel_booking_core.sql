-- Staywise hotel booking core.
-- Review this schema before creating a Supabase migration for the dedicated hotel project.
-- Uses explicit grants because newly created public tables are not automatically exposed
-- through Supabase Data API on current projects.

create extension if not exists btree_gist with schema extensions;

create schema if not exists private;
revoke all on schema private from public, anon, authenticated;

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text not null default '',
  phone text,
  role text not null default 'guest' check (role in ('guest','receptionist','manager','admin')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create or replace function private.handle_new_auth_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.profiles (id, display_name, role)
  values (
    new.id,
    coalesce(new.raw_user_meta_data ->> 'display_name', ''),
    'guest'
  )
  on conflict (id) do nothing;
  return new;
end;
$$;

drop trigger if exists on_auth_user_created_profile on auth.users;
create trigger on_auth_user_created_profile
  after insert on auth.users
  for each row execute function private.handle_new_auth_user();
revoke all on function private.handle_new_auth_user() from public, anon, authenticated;

create table if not exists public.hotels (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  slug text not null unique,
  description text,
  address_line text not null,
  city text not null,
  state text,
  country text not null,
  postal_code text,
  phone text,
  email text,
  timezone text not null default 'Asia/Kolkata',
  is_published boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.room_types (
  id uuid primary key default gen_random_uuid(),
  hotel_id uuid not null references public.hotels(id) on delete cascade,
  name text not null,
  description text,
  max_guests smallint not null default 2 check (max_guests between 1 and 12),
  base_nightly_rate numeric(12,2) not null check (base_nightly_rate >= 0),
  currency char(3) not null default 'INR',
  amenities text[] not null default '{}',
  cover_image_url text,
  created_at timestamptz not null default now(),
  unique (hotel_id, name),
  unique (id, hotel_id)
);

create table if not exists public.rooms (
  id uuid primary key default gen_random_uuid(),
  hotel_id uuid not null references public.hotels(id) on delete cascade,
  room_type_id uuid not null,
  room_number text not null,
  floor smallint,
  is_active boolean not null default true,
  maintenance_note text,
  created_at timestamptz not null default now(),
  unique (hotel_id, room_number),
  unique (id, hotel_id),
  constraint rooms_type_matches_hotel foreign key (room_type_id, hotel_id)
    references public.room_types(id, hotel_id) on delete restrict
);

create table if not exists public.bookings (
  id uuid primary key default gen_random_uuid(),
  booking_code text not null unique,
  guest_id uuid not null references auth.users(id) on delete restrict,
  room_id uuid not null references public.rooms(id) on delete restrict,
  check_in date not null,
  check_out date not null,
  guests smallint not null check (guests between 1 and 12),
  nightly_rate_snapshot numeric(12,2) not null check (nightly_rate_snapshot >= 0),
  total_amount numeric(12,2) not null check (total_amount >= 0),
  currency char(3) not null default 'INR',
  status text not null default 'pending'
    check (status in ('pending','confirmed','checked_in','checked_out','cancelled','expired')),
  payment_status text not null default 'unpaid'
    check (payment_status in ('unpaid','pending','paid','failed','refunded','partially_refunded')),
  hold_expires_at timestamptz,
  special_requests text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint bookings_valid_dates check (check_out > check_in),
  constraint bookings_max_stay check (check_out - check_in <= 30)
);

-- The database, not a UI availability check, is the final concurrency guard.
-- Date ranges are half-open [check-in, check-out), so same-day turnover is allowed.
alter table public.bookings
  drop constraint if exists bookings_no_overlapping_active_room_stays;
alter table public.bookings
  add constraint bookings_no_overlapping_active_room_stays
  exclude using gist (
    room_id with =,
    daterange(check_in, check_out, '[)') with &&
  )
  where (status in ('pending','confirmed','checked_in'));

create index if not exists bookings_guest_created_idx on public.bookings (guest_id, created_at desc);
create index if not exists bookings_room_dates_idx on public.bookings (room_id, check_in, check_out);
create index if not exists rooms_hotel_active_idx on public.rooms (hotel_id, is_active);
create index if not exists room_types_hotel_idx on public.room_types (hotel_id);

create table if not exists public.travel_conversations (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null default 'New travel plan',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists travel_conversations_user_updated_idx
  on public.travel_conversations (user_id, updated_at desc);

create table if not exists public.travel_messages (
  id bigint generated always as identity primary key,
  conversation_id uuid not null references public.travel_conversations(id) on delete cascade,
  role text not null check (role in ('user','assistant')),
  content text not null check (char_length(content) between 1 and 12000),
  created_at timestamptz not null default now()
);
create index if not exists travel_messages_conversation_created_idx
  on public.travel_messages (conversation_id, created_at);

create table if not exists public.travel_itineraries (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references public.travel_conversations(id) on delete cascade,
  destination text not null,
  start_date date,
  end_date date,
  travelers smallint not null default 1 check (travelers between 1 and 12),
  budget_amount numeric(12,2) check (budget_amount is null or budget_amount >= 0),
  budget_currency char(3) not null default 'INR',
  interests text[] not null default '{}',
  plan jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  constraint itinerary_valid_dates check (start_date is null or end_date is null or end_date >= start_date)
);

-- Enable RLS on every table in the exposed public schema.
alter table public.profiles enable row level security;
alter table public.hotels enable row level security;
alter table public.room_types enable row level security;
alter table public.rooms enable row level security;
alter table public.bookings enable row level security;
alter table public.travel_conversations enable row level security;
alter table public.travel_messages enable row level security;
alter table public.travel_itineraries enable row level security;

drop policy if exists "Guests read their profile" on public.profiles;
create policy "Guests read their profile" on public.profiles
  for select to authenticated using ((select auth.uid()) = id);
drop policy if exists "Guests update their contact details" on public.profiles;
create policy "Guests update their contact details" on public.profiles
  for update to authenticated using ((select auth.uid()) = id)
  with check ((select auth.uid()) = id);

drop policy if exists "Published hotels are public" on public.hotels;
create policy "Published hotels are public" on public.hotels
  for select to anon, authenticated using (is_published = true);
drop policy if exists "Room types at published hotels are public" on public.room_types;
create policy "Room types at published hotels are public" on public.room_types
  for select to anon, authenticated using (
    exists (select 1 from public.hotels h where h.id = hotel_id and h.is_published = true)
  );
drop policy if exists "Active rooms at published hotels are public" on public.rooms;
create policy "Active rooms at published hotels are public" on public.rooms
  for select to anon, authenticated using (
    is_active = true and exists (
      select 1 from public.hotels h where h.id = hotel_id and h.is_published = true
    )
  );

drop policy if exists "Guests read their own bookings" on public.bookings;
create policy "Guests read their own bookings" on public.bookings
  for select to authenticated using ((select auth.uid()) = guest_id);
-- No client-side insert/update/delete policy: the server booking route uses the
-- server-only Supabase secret after verifying the guest JWT and validating all inputs.

drop policy if exists "Guests manage their own travel conversations" on public.travel_conversations;
create policy "Guests manage their own travel conversations" on public.travel_conversations
  for all to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

drop policy if exists "Guests read messages in their conversations" on public.travel_messages;
create policy "Guests read messages in their conversations" on public.travel_messages
  for select to authenticated using (
    exists (select 1 from public.travel_conversations c
      where c.id = conversation_id and c.user_id = (select auth.uid()))
  );
drop policy if exists "Guests create their own user messages" on public.travel_messages;
create policy "Guests create their own user messages" on public.travel_messages
  for insert to authenticated with check (
    role = 'user' and exists (
      select 1 from public.travel_conversations c
      where c.id = conversation_id and c.user_id = (select auth.uid())
    )
  );

drop policy if exists "Guests manage their own itineraries" on public.travel_itineraries;
create policy "Guests manage their own itineraries" on public.travel_itineraries
  for all to authenticated
  using (exists (
    select 1 from public.travel_conversations c
    where c.id = conversation_id and c.user_id = (select auth.uid())
  ))
  with check (exists (
    select 1 from public.travel_conversations c
    where c.id = conversation_id and c.user_id = (select auth.uid())
  ));

-- Explicit Data API grants are required for newly created public tables.
grant select on public.hotels, public.room_types, public.rooms to anon, authenticated;
grant select on public.profiles, public.bookings, public.travel_conversations,
  public.travel_messages, public.travel_itineraries to authenticated;
grant insert, select, update, delete on public.travel_conversations to authenticated;
grant select, insert on public.travel_messages to authenticated;
grant select, insert, update, delete on public.travel_itineraries to authenticated;
grant update (display_name, phone) on public.profiles to authenticated;
grant all on public.profiles, public.hotels, public.room_types, public.rooms,
  public.bookings, public.travel_conversations, public.travel_messages,
  public.travel_itineraries to service_role;
grant usage, select on sequence public.travel_messages_id_seq to authenticated, service_role;

-- Keep role assignment out of user-editable auth metadata and browser updates.
revoke update (role, id) on public.profiles from authenticated;
