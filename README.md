# Haven | Hotel & Travel Management Platform

Haven is being rebuilt as a full hotel and travel management product. The repository keeps its existing Django business domain while introducing a Next.js guest experience.

## Product architecture

- **Frontend:** Next.js 15, React 19, TypeScript
- **Backend:** Django 5.2
- **Database:** SQLite for local development; PostgreSQL is supported through `DATABASE_URL` and Neon is the planned hosted database
- **AI:** Gemini-powered Voyage AI foundation in Django
- **Authentication:** Django accounts currently exist; Auth.js integration is a planned frontend milestone

## Run the Django backend

From the repository root:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

Django runs at http://127.0.0.1:8000.

## Run the Next.js frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:3000.

The Next.js route at `/api/catalog` proxies requests to Django, so the browser does not need cross-origin API access. Set `DJANGO_API_URL` when the backend is not running at `http://127.0.0.1:8000`.

## Current working functionality

- Responsive guest-facing Haven landing and room discovery experience
- Room catalogue is loaded from Django's database, not hardcoded in the frontend
- Search by hotel name and room style
- Filter by room category
- Date-range availability filtering against active booking records
- Local shortlist/favourites
- A management command to create sample local inventory

Sample inventory is development data, not real hotel inventory. The booking checkout, payment processing, Auth.js sign-in, management dashboard APIs, and live Voyage AI user interface are subsequent implementation milestones. The AI backend foundation already exists under `travel_assistant/`.

## Existing Django application

The existing apps remain in place: `hotel_room`, `room_booking`, `user_profile`, `management`, and `travel_assistant`. The original Django templates remain available while the new frontend is developed.
