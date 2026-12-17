# Hotel Management System

An evolving Django hotel and travel management platform. The existing application supports room discovery, guest accounts, wishlist-based reservations, booking history and management workflows. The feature branch also introduces **Voyage AI**, a guest-authenticated travel concierge foundation.

## Current capabilities

- Browse room categories and details
- Check room availability for date ranges
- Add rooms and optional services to a wishlist
- Submit reservation requests and view reservation history
- Guest registration, login and profile management
- Role-aware hotel management and booking status transitions
- Django admin for hotel operations
- Voyage AI conversation API with persistent chat history (feature branch)

## Technology

- **Backend:** Python, Django 5.2
- **Frontend:** Django templates, HTML, CSS, JavaScript, Bootstrap
- **Database:** SQLite for local development; PostgreSQL supported through `DATABASE_URL`
- **Deployment:** Gunicorn and WhiteNoise; Render configuration is included
- **AI:** Gemini API through a server-side provider service (optional)

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

## Voyage AI setup (feature branch)

Set these environment variables on the Django backend:

```env
TRAVEL_AI_PROVIDER=gemini
TRAVEL_AI_API_KEY=your_gemini_api_key
TRAVEL_AI_MODEL=gemini-2.5-flash
```

Never expose the provider key in browser JavaScript, templates, or a public repository. For API routes and limitations, see [travel_assistant/README.md](travel_assistant/README.md).

API routes (authenticated session required):

- `GET/POST /api/travel/conversations/`
- `GET /api/travel/conversations/<uuid>/messages/`
- `POST /api/travel/conversations/<uuid>/chat/`

Voyage AI currently drafts travel plans using guest-provided context. It does not yet query live maps, weather, attraction availability, inventory or rates and cannot create or confirm bookings. Those integrations must be connected to trusted services before the assistant can make live claims or perform booking actions.

## GitHub Pages

GitHub Pages publishes only the static showcase in `docs/`. It cannot run Django, authentication, database-backed availability, payments or the AI backend. The live application requires a running Django service and database.

## Project structure

- `hotel_managemen_system/`: Django settings and URL configuration
- `hotel_room/`: hotels, room catalog and availability checks
- `room_booking/`: wishlist, bookings and booking lifecycle
- `user_profile/`: accounts, guests and profiles
- `management/`: hotel operations dashboard and status transitions
- `travel_assistant/`: Voyage AI conversations, itineraries and provider integration
- `templates/` and `static/`: server-rendered interface and assets
- `docs/`: static GitHub Pages showcase
