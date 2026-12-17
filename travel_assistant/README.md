# Voyage AI travel assistant

This Django app adds a guest-authenticated travel concierge API to the Hotel Management System.

## Endpoints

- `GET/POST /api/travel/conversations/`: list or create conversations.
- `GET /api/travel/conversations/<uuid>/messages/`: load conversation history.
- `POST /api/travel/conversations/<uuid>/chat/`: send a message and receive an assistant reply.

All endpoints require an authenticated Django session. Conversation access is scoped to the signed-in user. Chat input is limited to 4,000 characters and provider history is limited to the most recent 16 messages.

## Configuration

Set these environment variables on the backend host:

- `TRAVEL_AI_PROVIDER=gemini`
- `TRAVEL_AI_API_KEY=<Gemini API key>`
- `TRAVEL_AI_MODEL=gemini-2.5-flash`

The provider key is only read server-side and must never be placed in templates or browser JavaScript. If no key is configured, chat requests return HTTP 503 with a setup message. Provider errors are returned without exposing credentials.

## Local setup

Install requirements, set the environment variables, run `python manage.py migrate`, and start Django with `python manage.py runserver`.

## Current limitations

Voyage AI can help draft travel plans from guest-provided details. It does not yet have live map/places, weather, activity inventory, pricing, or booking tools. It must not claim live availability or complete a hotel reservation. Those capabilities will be added as separately validated integrations.
