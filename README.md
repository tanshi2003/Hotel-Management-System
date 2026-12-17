# Sunset Point Hotel | Hotel Management System

A full-stack hotel discovery, reservation and operations platform with a cinematic, responsive guest experience. The public website is branded **Sunset Point Hotel**, with **Voyage AI** as its travel concierge.

**Live website:** https://tanshi2003.github.io/Hotel-Management-System/  
**Repository:** https://github.com/tanshi2003/Hotel-Management-System

The frontend is a statically exported Next.js application hosted on GitHub Pages. Django runs separately as the API and business-logic backend.

---

## Features

### Guest experience
- Responsive hotel landing page with cinematic imagery, animated details and custom branding.
- Browse room inventory loaded from the Django API.
- Search by property or room type, filter room categories and check date availability.
- View room details, amenities, nightly rates and room photo galleries.
- Register and sign in to a customer account.
- Submit reservation requests after the backend validates room availability.
- Receive a unique reservation reference and look up a reservation using the reference and booking email.
- View reservations associated with a signed-in customer.
- Manage a personal profile, including name, email, phone number and optional address details.
- Change the account password after verifying the current password.
- Chat with **Voyage AI** for room information, booking guidance and travel suggestions.

### Employee operations
- Dedicated employee portal for authorized staff.
- Dashboard with booking, guest and room metrics.
- Review reservations and update their booking status.
- Add room inventory and properties.
- Update room nightly rates.

### Administrator operations
- Separate administrator sign-in and dashboard.
- View high-level booking, room, customer and employee metrics.
- Full CRUD management for room inventory, employee accounts, customer accounts and reservations.
- Create manager and receptionist accounts, edit contact details and roles, reset account passwords, deactivate accounts, or remove records where safe.

> **Booking note:** Submitting a reservation creates a request for staff review. It is not an online payment or an automatically confirmed reservation. Payment processing is not implemented.

---

## Tech stack

| Area | Technology |
|---|---|
| Frontend | Next.js 15, React 19, TypeScript |
| UI and icons | CSS, Google Fonts, Lucide React |
| Frontend deployment | GitHub Pages, GitHub Actions |
| Backend | Python, Django 5.2 |
| Database | PostgreSQL using `DATABASE_URL`; SQLite for local development |
| AI concierge | Gemini API, called server-side by Django |
| Production server | Gunicorn, WhiteNoise |

## Architecture

```text
Guest browser
    |
    v
Next.js static frontend (GitHub Pages)
    |
    | HTTPS API requests
    v
Django backend (Render)
    |
    +---- PostgreSQL database
    |
    +---- Gemini API (Voyage AI)
```

The frontend is statically exported. Django, database access and AI requests run on the backend. Keep database credentials, Django secrets and Gemini API keys out of frontend code and GitHub Pages.

---

## Project structure

```text
Hotel-Management-System/
├── frontend/
│   ├── app/
│   │   ├── page.tsx          # Guest website and interactive portals
│   │   ├── globals.css       # Responsive styles and animations
│   │   ├── layout.tsx        # Metadata and root layout
│   │   └── icon.svg          # Site favicon
│   ├── public/
│   ├── .env.example
│   ├── next.config.ts
│   └── package.json
├── hotel_room/
│   ├── api.py                # Guest, staff, admin and AI API handlers
│   └── management/
│       └── commands/
│           └── seed_demo_data.py
├── room_booking/
├── user_profile/
├── hotel_management/
├── .github/
│   └── workflows/
│       ├── deploy-pages.yml
│       └── backend-check.yml
├── manage.py
└── requirements.txt
```

---

## Run locally

### Requirements
- Python 3.11 or newer recommended.
- Node.js 20 or newer and npm.
- PostgreSQL for a local PostgreSQL setup, or SQLite for basic local development.

### 1. Set up the Django backend

From the repository root, create and activate a virtual environment.

**Windows PowerShell**
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

$env:DEBUG = "True"
python manage.py migrate --run-syncdb
python manage.py seed_demo_data
python manage.py runserver
```

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export DEBUG=True
python manage.py migrate --run-syncdb
python manage.py seed_demo_data
python manage.py runserver
```

The Django API will be available at:

`http://127.0.0.1:8000`

The demo seeder creates sample hotel properties and rooms for development. Replace the sample inventory with your own property data before using the system operationally.

### 2. Set up the frontend

Open a second terminal:

```bash
cd frontend
npm install
```

Copy `.env.example` to `.env.local` and keep the local API URL:

```env
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
```

Start Next.js:

```bash
npm run dev
```

Open:

`http://localhost:3000`

### 3. Configure Voyage AI (optional)

Set the Gemini API key in the **Django backend environment**, not in the frontend:

**Windows PowerShell**
```powershell
$env:TRAVEL_AI_API_KEY = "YOUR_GEMINI_API_KEY"
$env:TRAVEL_AI_MODEL = "gemini-2.5-flash-lite"
```

**macOS / Linux**
```bash
export TRAVEL_AI_API_KEY="YOUR_GEMINI_API_KEY"
export TRAVEL_AI_MODEL="gemini-2.5-flash-lite"
```

Restart Django after changing environment variables. The backend uses fast local responses for common booking questions and calls Gemini for requests that need generated answers. If the AI key is not configured, the regular hotel and booking features can still be used.

---

## Production deployment

### Frontend: GitHub Pages

The workflow `.github/workflows/deploy-pages.yml` builds the Next.js static export and deploys `frontend/out` to GitHub Pages when frontend files are pushed to `main`.

1. Open the repository's **Settings → Pages**.
2. Set the build and deployment source to **GitHub Actions**.
3. Push changes to `main`. The workflow installs dependencies, runs the TypeScript check and builds the static site.
4. The workflow uses the repository base path `/Hotel-Management-System`.

Live URL:

https://tanshi2003.github.io/Hotel-Management-System/

The backend URL is supplied to the frontend build through `NEXT_PUBLIC_API_BASE_URL` in the workflow. Update that value if the backend host changes.

### Backend: Render or another Django host

Deploy the Django application separately from the static frontend. Configure the following environment variables on the backend service:

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Strong, private Django signing secret |
| `DEBUG` | Set to `False` in production |
| `ALLOWED_HOSTS` | Comma-separated backend hostnames |
| `DATABASE_URL` | PostgreSQL connection string |
| `FRONTEND_ORIGINS` | Allowed frontend origin, e.g. `https://tanshi2003.github.io` |
| `TRAVEL_AI_API_KEY` | Gemini API key; can also use `GEMINI_API_KEY` |
| `TRAVEL_AI_MODEL` | Gemini model name, recommended `gemini-2.5-flash-lite` |
| `SMTP_EMAIL_HOST` | SMTP server hostname for sign-in emails |
| `SMTP_EMAIL_PORT` | SMTP port, usually `587` |
| `SMTP_EMAIL_HOST_USER` | SMTP account username |
| `SMTP_EMAIL_HOST_PASSWORD` | SMTP account password or app password |
| `SMTP_EMAIL_USE_TLS` | Use STARTTLS, normally `True` |
| `SMTP_EMAIL_TIMEOUT` | SMTP timeout in seconds, default `10` |
| `DEFAULT_FROM_EMAIL` | Verified sender address shown to recipients |

After deploying backend changes, run:

```bash
python manage.py migrate --run-syncdb
```

Create the first administrator with:

```bash
python manage.py createsuperuser
```

Use the administrator portal to create employee accounts. Employees use the Employee Portal on the public website.

**Security:** Never commit production secrets, database URLs, passwords or API keys. Use your hosting provider's environment-variable settings.

---

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/catalog/` | Room catalogue, search and availability filters |
| GET | `/api/rooms/<id>/` | Room details |
| POST | `/api/auth/register/` | Customer registration |
| POST | `/api/auth/login/` | Customer sign-in |
| GET | `/api/customer/bookings/` | Signed-in customer's bookings |
| GET | `/api/customer/profile/` | Retrieve the signed-in customer profile |
| POST | `/api/customer/profile/update/` | Update name, email, phone and address details |
| POST | `/api/customer/password/` | Change password after current-password verification |
| POST | `/api/bookings/` | Submit a reservation request |
| POST | `/api/bookings/lookup/` | Look up a reservation |
| POST | `/api/assistant/chat/` | Voyage AI concierge |
| POST | `/api/staff/login/` | Employee sign-in |
| GET | `/api/staff/dashboard/` | Employee dashboard |
| POST | `/api/staff/bookings/<reference>/` | Update reservation status |
| POST | `/api/staff/rooms/` | Add a room/property |
| POST | `/api/staff/rooms/<id>/` | Update room details and nightly rate |
| POST | `/api/admin/login/` | Administrator sign-in |
| GET | `/api/admin/dashboard/` | Administrator metrics and employee list |
| POST | `/api/admin/employees/` | Create an employee account |
| PATCH / DELETE | `/api/admin/employees/<id>/` | Update or delete an employee account |
| POST | `/api/admin/customers/` | Create a customer account |
| PATCH / DELETE | `/api/admin/customers/<id>/` | Update or delete a customer account |
| POST | `/api/admin/rooms/` | Create a room |
| PATCH / DELETE | `/api/admin/rooms/<id>/` | Update or delete a room (rooms with reservation history are protected) |
| PATCH / DELETE | `/api/admin/bookings/<reference>/` | Update a reservation status or delete a reservation |

After a successful customer, employee or administrator sign-in, the backend sends a branded HTML and plain-text security confirmation to the account email address. Configure the SMTP environment variables above on the backend host to deliver messages. Without SMTP configuration, Django uses its console email backend for local development. An email delivery failure is logged and does not block a valid sign-in.

Customer, employee and administrator access uses Django-signed tokens with a twelve-hour maximum age. The frontend stores customer sign-in tokens in browser local storage until sign-out or expiry. Admin-only CRUD routes require an administrator token. Customer profile routes require the matching signed-in customer token. Cross-origin requests allow only the configured frontend origin and the required HTTP methods. Employees cannot access administrator CRUD operations.

---

## Development checks

Frontend TypeScript check and production build:

```bash
cd frontend
npm run lint
npm run build
```

Backend checks:

```bash
python manage.py check
```

GitHub Actions runs the frontend deployment workflow and backend checks on the relevant pushes to `main`.

---

## Current limitations

- Online payment gateway integration is not included.
- Reservation requests require staff review before confirmation.
- The frontend is static; all protected operations and AI requests depend on the separately deployed Django API.
- Demo inventory is intended for development and should be replaced with verified hotel data.
