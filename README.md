# Haven | Hotel & Travel Management System

Haven is a hotel discovery, room reservation and hotel-operations platform. The guest frontend is a statically exported Next.js application deployed on **GitHub Pages**. Django remains the API and business-logic backend.

## Product capabilities

### Guest experience
- Browse real hotel room inventory from Django.
- Search by property or room type, filter room categories and check date availability.
- Open room details and review rates and amenities.
- Submit a reservation request. The backend rechecks availability inside a database transaction and creates a unique reservation reference.
- Look up a reservation using its reference and booking email.
- Use the floating Voyage AI chat assistant for room guidance and trip-planning help.

### Staff operations
- Separate employee sign-in for manager and receptionist accounts. Administrator access is handled in its own portal.
- Dashboard metrics for bookings, pending reservations, rooms and guests.
- Review reservations and update their operational status.
- Add rooms and properties, and edit nightly room rates.

Reservation requests are not payment confirmations. Online payment processing is not implemented.

## Architecture

| Layer | Technology |
|---|---|
| Guest and staff UI | Next.js 15, React 19, TypeScript |
| Frontend hosting | GitHub Pages (static export) |
| API and business logic | Django 5.2 |
| Database | PostgreSQL via `DATABASE_URL`, SQLite for local development |
| AI | Gemini API, called server-side by Django |

The static frontend cannot host Django or keep API secrets. The backend must be deployed separately. No Gemini key belongs in frontend code or GitHub Pages build variables.

## Local development

### 1. Start Django

From the repository root, activate your Python virtual environment and install requirements:

```powershell
pip install -r requirements.txt
$env:DEBUG = "True"
python manage.py makemigrations
python manage.py migrate --run-syncdb
python manage.py seed_demo_data
python manage.py runserver
```

Django API: `http://127.0.0.1:8000`

The demo seeder creates sample inventory for local development. Replace it with real hotel data before production.

### 2. Start the Next.js frontend

In a second terminal:

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Open `http://localhost:3000`. The frontend reads `NEXT_PUBLIC_API_BASE_URL` from `.env.local`; the local default is `http://127.0.0.1:8000`.

### 3. Configure Voyage AI locally

Set the key in the Django backend environment, never in the frontend:

```powershell
$env:TRAVEL_AI_API_KEY = "YOUR_GEMINI_API_KEY"
$env:TRAVEL_AI_MODEL = "gemini-2.5-flash"
```

Restart Django after setting environment variables.

## Production configuration

### Django backend host

Configure these environment variables on the backend host:

- `DJANGO_SECRET_KEY`: strong random secret.
- `DEBUG=False`.
- `ALLOWED_HOSTS`: backend host name.
- `DATABASE_URL`: Neon PostgreSQL connection string with SSL.
- `FRONTEND_ORIGINS=https://tanshi2003.github.io`.
- `TRAVEL_AI_API_KEY`: Gemini API key (or `GEMINI_API_KEY`).
- `TRAVEL_AI_MODEL=gemini-2.5-flash`.

Run `python manage.py migrate --run-syncdb` after deploying backend changes. The legacy Django apps do not yet have committed initial migrations, so `--run-syncdb` creates their model tables while applying the Voyage AI migrations. Create the first administrator with `python manage.py createsuperuser`. Sign in at the frontend `/admin/` portal, then create manager and receptionist accounts there. Employees use the separate Employee Portal on the customer website.

### GitHub Pages frontend

A workflow at `.github/workflows/deploy-pages.yml` builds the static Next.js export on pushes to `main` and deploys `frontend/out` to GitHub Pages.

In repository settings, set **Pages → Build and deployment → Source → GitHub Actions**. The workflow uses the repository base path `/Hotel-Management-System` and the configured Django backend URL.

The public frontend URL is:

`https://tanshi2003.github.io/Hotel-Management-System/`

If the backend host changes, update `NEXT_PUBLIC_API_BASE_URL` in the workflow.

## API routes

- `GET /api/catalog/` room catalogue and availability filters.
- `GET /api/rooms/<id>/` room details.
- `POST /api/auth/register/` customer account registration.\n- `POST /api/auth/login/` customer sign-in.\n- `GET /api/customer/bookings/` signed-in customer's reservation history.\n- `POST /api/bookings/` authenticated customer reservation request.
- `POST /api/bookings/lookup/` reservation lookup.
- `POST /api/assistant/chat/` Voyage AI chat.
- `POST /api/staff/login/` employee token sign-in.\n- `POST /api/admin/login/` administrator token sign-in.\n- `GET /api/admin/dashboard/` administrator metrics and employee list.\n- `POST /api/admin/employees/` create a manager or receptionist account.
- `GET /api/staff/dashboard/` staff dashboard data.
- `POST /api/staff/bookings/<reference>/` update booking status.
- `POST /api/staff/rooms/` add a room/property.
- `POST /api/staff/rooms/<id>/` update a room's nightly rate.

Customer, employee and administrator API tokens are signed by Django and expire after twelve hours. Tokens are stored in browser local storage until sign-out or expiry; passwords and Gemini credentials remain on the backend.
