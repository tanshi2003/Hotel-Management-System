from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.utils.dateparse import parse_date

from .models import Room
from room_booking.models import BookingHistory


ROOM_IMAGES = {
    "standard": "https://images.unsplash.com/photo-1611892440504-42a792e24d32?auto=format&fit=crop&w=1200&q=85",
    "delux": "https://images.unsplash.com/photo-1611892440504-42a792e24d32?auto=format&fit=crop&w=1200&q=85",
    "family": "https://images.unsplash.com/photo-1564078516393-cf04bd966897?auto=format&fit=crop&w=1200&q=85",
    "business": "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=1200&q=85",
}


@require_GET
def catalog(request):
    """Public room catalogue consumed by the Next.js guest experience."""
    rooms = Room.objects.select_related("hotel").all().order_by("hotel__name", "booking_price")

    query = request.GET.get("q", "").strip()
    style = request.GET.get("style", "").strip().lower()
    raw_check_in = request.GET.get("check_in", "").strip()
    raw_check_out = request.GET.get("check_out", "").strip()
    check_in = parse_date(raw_check_in)
    check_out = parse_date(raw_check_out)

    if query:
        rooms = rooms.filter(hotel__name__icontains=query) | rooms.filter(style__icontains=query)
    if style in {"standard", "delux", "family", "business"}:
        rooms = rooms.filter(style=style)

    if raw_check_in or raw_check_out:
        if not check_in or not check_out or check_out <= check_in:
            return JsonResponse({"error": "Enter a valid check-in and check-out date range."}, status=400)
        active_statuses = ("requested", "pending", "confirmed", "checked-in")
        unavailable_ids = BookingHistory.objects.filter(
            check_in__lt=check_out,
            check_out__gt=check_in,
            reservation_number__booking_status__in=active_statuses,
        ).values_list("room_id", flat=True)
        rooms = rooms.exclude(id__in=unavailable_ids)

    results = []
    for room in rooms:
        amenities = [
            label for enabled, label in (
                (room.is_wifi, "Wi-Fi"),
                (room.is_ac, "Air conditioning"),
                (room.is_balcony, "Balcony"),
                (room.is_tv, "Smart TV"),
            ) if enabled
        ]
        results.append({
            "id": room.id,
            "hotel": room.hotel.name,
            "room_number": room.room_number,
            "style": room.get_style_display(),
            "style_key": room.style,
            "price_per_night": room.booking_price,
            "amenities": amenities,
            "image_url": ROOM_IMAGES.get(room.style, ROOM_IMAGES["standard"]),
        })

    return JsonResponse({"count": len(results), "rooms": results})
