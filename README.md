# Hotel Management System

A hotel and travel management platform evolving from the original Django application into a modern Next.js + Supabase product with a Gemini-powered travel concierge.

## Architecture

- **Frontend and application APIs:** Next.js 16 App Router, React 19 and TypeScript in `web/`
- **Database and identity:** Supabase PostgreSQL, Supabase Auth and Row Level Security
- **AI:** Gemini API for Voyage AI, called only from server-side route handlers
- **Legacy application:** Existing Django implementation remains in the repository during the migration

## Current application features

The original Django project includes room discovery, guest profiles, wishlist-based reservation requests, booking history and a hotel management area.

The new Next.js foundation includes:
- Public room catalogue and availability search API
- Guest sign-up/sign-in using Supabase Auth
- Guest booking history
- Server-side reservation creation with database-priced totals and a 15-minute pending hold
- Cancellation endpoint with a 24-hour cutoff and refund-review flag
- Voyage AI travel chat with persistent conversations

## Run the Next.js application

```bash
cd web
cp .env.example .env.local
npm install
npm run dev
```

Set the Supabase URL, publishable key, server-only secret key and Gemini API key in `web/.env.local`. Never commit secrets.

## Database setup

The schema draft is in `supabase/schema/hotel_booking_core.sql`. It contains hotel inventory, room types, rooms, guest profiles, reservations, overlap protection, RLS policies and Voyage AI conversation storage.

The schema has not been applied to a Supabase project. The connected Supabase account currently has separate portfolio and restaurant projects; do not use either for hotel data without explicit project selection.

After a dedicated hotel project is selected:
1. Create a Supabase migration using the Supabase CLI.
2. Review and apply the SQL schema.
3. Verify table grants, RLS policies, booking exclusion constraint and auth profile trigger.
4. Run Supabase security/performance checks.
5. Add hotel seed data and configure Next.js environment variables.

## Existing Django application

The original Django project remains available at the repository root, including its templates, room catalog, booking lifecycle and management pages. It is not removed while the Next.js application is brought up to feature parity.

## Important limitations

The current Next.js slice is a foundation, not a complete production hotel system. Payment capture/refunds, staff administration, housekeeping, hotel-side booking confirmation, cancellation policy configuration, live maps/places/weather and notification integrations remain future phases. A pending booking hold is not a paid or confirmed reservation.

GitHub Pages can host only the static showcase. The Next.js app requires a Node.js host that supports server route handlers. See [web/README.md](web/README.md).
