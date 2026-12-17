# Booking API verification checklist

- Anonymous POST returns 401.
- Invalid JSON, UUID, date range, or guest count returns 400.
- Past check-in and stays longer than 30 nights are rejected.
- Guest capacity is validated against the room type in the database.
- The server computes totals from the database rate; client prices are ignored.
- A 15-minute pending hold is created.
- Expired overlapping pending holds are marked expired before a new insert.
- PostgreSQL exclusion constraint is the final concurrent-booking guard; conflicts return 409.
- GET returns only the signed-in guest's rows through RLS.
- Confirm service-role key is server-only and absent from all NEXT_PUBLIC variables.
