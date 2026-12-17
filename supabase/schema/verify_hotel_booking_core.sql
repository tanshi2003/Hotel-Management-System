-- Run after applying hotel_booking_core to the selected dedicated Supabase project.
-- These queries are read-only and should return the expected objects/counts.

-- 1. Every application table has RLS enabled.
select schemaname, tablename, rowsecurity
from pg_tables
where schemaname = 'public'
  and tablename in (
    'profiles','hotels','room_types','rooms','bookings',
    'travel_conversations','travel_messages','travel_itineraries'
  )
order by tablename;

-- 2. The room overlap constraint exists.
select conname, contype, pg_get_constraintdef(oid) as definition
from pg_constraint
where conname = 'bookings_no_overlapping_active_room_stays';

-- 3. Data API grants are explicit.
select grantee, table_name, privilege_type
from information_schema.role_table_grants
where table_schema = 'public'
  and table_name in ('hotels','room_types','rooms','bookings','travel_conversations','travel_messages')
order by table_name, grantee, privilege_type;

-- 4. Owner-scoped policies exist.
select tablename, policyname, roles, cmd, qual, with_check
from pg_policies
where schemaname = 'public'
  and tablename in ('profiles','bookings','travel_conversations','travel_messages','travel_itineraries')
order by tablename, policyname;

-- 5. The auth profile trigger is installed.
select trigger_name, event_object_schema, event_object_table, action_statement
from information_schema.triggers
where trigger_name = 'on_auth_user_created_profile';
