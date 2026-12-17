# Staywise Next.js application

This is the new Next.js application layer for the Hotel Management System. The existing Django application and the first Voyage AI foundation remain preserved on their own branches while the migration proceeds.

## Stack

- Next.js 16 App Router + React 19 + TypeScript
- Supabase PostgreSQL, Auth and Row Level Security
- Gemini API for Voyage AI (server-side only)

## Setup

```bash
cd web
cp .env.example .env.local
npm install
npm run dev
```

Configure the environment variables in `.env.local`. Use a dedicated hotel Supabase project. Do not reuse the connected portfolio or restaurant projects without explicit approval. Never commit `.env.local`.

## Routes

- `/`: public room catalogue
- `/login` and `/signup`: guest authentication
- `/my-bookings`: authenticated guest reservations
- `/travel`: Voyage AI concierge
- `GET /api/rooms?checkIn=YYYY-MM-DD&checkOut=YYYY-MM-DD&guests=2`: availability search
- `POST /api/bookings`: create a 15-minute pending reservation hold
- `GET /api/bookings`: current guest's bookings
- `POST /api/bookings/:id/cancel`: cancel an eligible booking (24-hour cutoff)
- `POST /api/assistant/chat`: authenticated Gemini travel chat

## Database

The reviewed schema draft is at `../supabase/schema/hotel_booking_core.sql`. It includes hotels, room types, rooms, guest profiles, reservations, overlap protection, RLS and persistent Voyage AI conversations. It is deliberately not applied to any connected Supabase project yet.

The schema requires explicit Data API grants for new public tables, and enables RLS on every table. The booking API uses the server-only Supabase secret after verifying the user's JWT. It calculates the price from the database and ignores client-supplied totals. A PostgreSQL exclusion constraint is the final concurrency guard for overlapping active room reservations.

After choosing the dedicated project, install the Supabase CLI and create a migration with `supabase migration new hotel_booking_core`; place the reviewed SQL into that generated migration, link the selected project, apply it, run the verification queries and review Supabase security advisors.

## Environment variables

See `.env.example`. The publishable key is the only key exposed to the browser. `SUPABASE_SECRET_KEY` and `GEMINI_API_KEY` are server-only secrets.

## Deployment

Run as a standard Node.js application with `npm run build` and `npm run start`. Choose a Node host that supports Next.js App Router and server route handlers; GitHub Pages alone cannot run these backend routes.

## Current limitations

This is a backend foundation, not a production payment system. It does not yet include payment capture/refunds, hotel staff administration, housekeeping, final cancellation policy configuration, live Maps/Places/weather integrations, or email/SMS notifications. A reservation is pending until the payment and hotel confirmation workflow is implemented. Cancellation of a paid reservation flags refund review but does not issue a refund.
