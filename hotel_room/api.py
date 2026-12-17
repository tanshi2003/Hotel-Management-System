import json
import logging
from html import escape
from datetime import date
from uuid import uuid4

from django.contrib.auth import authenticate
from django.conf import settings
from django.core import signing
from django.core.mail import EmailMultiAlternatives
from django.contrib.auth import get_user_model
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from .models import Hotel, Room
from room_booking.models import Booking, BookingHistory
from user_profile.models import Person

logger = logging.getLogger(__name__)
ACTIVE_STATUSES = ("requested", "pending", "confirmed", "checked-in")
ROOM_GALLERIES = {
    "standard": [
        {"url": "https://images.unsplash.com/photo-1611892440504-42a792e24d32?auto=format&fit=crop&w=1500&q=88", "label": "Bedroom"},
        {"url": "https://images.unsplash.com/photo-1620626011761-996317b8d101?auto=format&fit=crop&w=1500&q=88", "label": "Private bathroom"},
        {"url": "https://images.unsplash.com/photo-1564078516393-cf04bd966897?auto=format&fit=crop&w=1500&q=88", "label": "Seating and room details"},
        {"url": "https://images.unsplash.com/photo-1564501049412-61c2a3083791?auto=format&fit=crop&w=1500&q=88", "label": "Hotel exterior"},
    ],
    "delux": [
        {"url": "https://images.unsplash.com/photo-1611892440504-42a792e24d32?auto=format&fit=crop&w=1500&q=88", "label": "Deluxe bedroom"},
        {"url": "https://images.unsplash.com/photo-1584622650111-993a426fbf0a?auto=format&fit=crop&w=1500&q=88", "label": "Marble bathroom"},
        {"url": "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=1500&q=88", "label": "Lounge and room details"},
        {"url": "https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=1500&q=88", "label": "Pool and property"},
    ],
    "family": [
        {"url": "https://images.unsplash.com/photo-1564078516393-cf04bd966897?auto=format&fit=crop&w=1500&q=88", "label": "Family sleeping area"},
        {"url": "https://images.unsplash.com/photo-1620626011761-996317b8d101?auto=format&fit=crop&w=1500&q=88", "label": "Family bathroom"},
        {"url": "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=1500&q=88", "label": "Additional sitting space"},
        {"url": "https://images.unsplash.com/photo-1564501049412-61c2a3083791?auto=format&fit=crop&w=1500&q=88", "label": "Hotel grounds"},
    ],
    "business": [
        {"url": "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=1500&q=88", "label": "Business suite"},
        {"url": "https://images.unsplash.com/photo-1584622650111-993a426fbf0a?auto=format&fit=crop&w=1500&q=88", "label": "Ensuite bathroom"},
        {"url": "https://images.unsplash.com/photo-1611892440504-42a792e24d32?auto=format&fit=crop&w=1500&q=88", "label": "Bedroom details"},
        {"url": "https://images.unsplash.com/photo-1564501049412-61c2a3083791?auto=format&fit=crop&w=1500&q=88", "label": "Property exterior"},
    ],
}


def _body(request):
    try:
        value = json.loads(request.body or "{}")
        return value if isinstance(value, dict) else None
    except (ValueError, UnicodeDecodeError):
        return None




def _person_for(user):
    if not user:
        return None
    try:
        return user.person
    except Person.DoesNotExist:
        return None


def _api_user(request):
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    try:
        payload = signing.loads(header[7:].strip(), salt="haven.api.auth", max_age=43200)
        return get_user_model().objects.select_related("person").get(pk=payload.get("uid"), is_active=True)
    except Exception:
        return None


def _issue_token(user):
    return signing.dumps({"uid": user.pk}, salt="haven.api.auth")

def _send_login_notification(user, role):
    """Send a branded sign-in confirmation without interrupting authentication."""
    recipient = (getattr(user, "email", "") or "").strip()
    if not recipient:
        logger.warning("Login notification skipped: account %s has no email.", user.pk)
        return False

    name = getattr(_person_for(user), "name", "") or getattr(user, "get_full_name", lambda: "")() or "there"
    safe_name = escape(name)
    safe_email = escape(recipient)
    role_label = escape(role.title())
    signed_in_at = timezone.localtime().strftime("%d %B %Y at %I:%M %p %Z")
    subject = "A successful sign-in to your Sunset Point Hotel account"
    text_body = (
        f"Hello {name},\n\n"
        "We're pleased to let you know that your Sunset Point Hotel account was signed in successfully.\n\n"
        f"Account: {recipient}\n"
        f"Account type: {role.title()}\n"
        f"Sign-in time: {signed_in_at}\n\n"
        "If this was you, no action is needed. If you don't recognise this activity, "
        "please contact the hotel team and change your account password.\n\n"
        "Thank you for choosing Sunset Point Hotel.\n"
        "Warm regards,\nSunset Point Hotel Team"
    )
    html_body = f"""
    <div style="margin:0;background:#f3f1e9;padding:36px 14px;font-family:Arial,sans-serif;color:#243b32">
      <div style="max-width:600px;margin:0 auto;background:#fffefa;border:1px solid #e8e2d4">
        <div style="padding:28px 34px;background:#203d34;color:#fff8e9">
          <div style="font-family:Georgia,serif;font-size:25px;letter-spacing:2px">SUNSET POINT</div>
          <div style="margin-top:6px;font-size:10px;letter-spacing:3px;color:#e5d4b0">HOTEL</div>
        </div>
        <div style="padding:34px">
          <div style="font-size:11px;letter-spacing:2px;color:#a18759;font-weight:bold">ACCOUNT SECURITY NOTIFICATION</div>
          <h1 style="font-family:Georgia,serif;font-size:30px;font-weight:normal;margin:16px 0;color:#203d34">Welcome back, {safe_name}.</h1>
          <p style="font-size:15px;line-height:1.7;color:#58665e">Your Sunset Point Hotel account was signed in successfully. We're glad to have you with us.</p>
          <div style="margin:24px 0;padding:18px 20px;background:#f6f4ed;border-left:3px solid #c8ad7b">
            <div style="font-size:11px;color:#8b806a;letter-spacing:1px;margin-bottom:8px">SIGN-IN DETAILS</div>
            <p style="margin:7px 0;font-size:14px"><strong>Account:</strong> {safe_email}</p>
            <p style="margin:7px 0;font-size:14px"><strong>Account type:</strong> {role_label}</p>
            <p style="margin:7px 0;font-size:14px"><strong>Time:</strong> {escape(signed_in_at)}</p>
          </div>
          <p style="font-size:14px;line-height:1.7;color:#58665e">If this was you, there's nothing else you need to do. If you don't recognise this sign-in, please change your password and contact our team.</p>
          <p style="font-size:14px;line-height:1.7;color:#58665e;margin-top:28px">Thank you,<br><strong style="color:#203d34">Sunset Point Hotel Team</strong></p>
        </div>
        <div style="padding:17px 34px;background:#f6f4ed;color:#8a928a;font-size:11px">This is an automatic account security message. Please do not reply with your password.</div>
      </div>
    </div>
    """
    if settings.EMAIL_BACKEND.endswith("console.EmailBackend"):
        logger.warning("SMTP is not configured; sign-in email for %s was not delivered.", recipient)
        return False

    try:
        message = EmailMultiAlternatives(
            subject=subject,
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient],
        )
        message.attach_alternative(html_body, "text/html")
        message.send(fail_silently=False)
        return True
    except Exception:
        logger.exception("Could not send sign-in notification to %s.", recipient)
        return False



def _staff_user(request):
    user = _api_user(request)
    role = getattr(_person_for(user), "account_type", "") if user else ""
    return user if user and (user.is_superuser or user.is_admin or role in ("admin", "manager", "receptionist")) else None


def _admin_user(request):
    user = _api_user(request)
    role = getattr(_person_for(user), "account_type", "") if user else ""
    return user if user and (user.is_superuser or user.is_admin or role == "admin") else None


@csrf_exempt
@require_POST
def customer_register(request):
    data = _body(request) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    phone = str(data.get("phone", "")).strip()
    password = str(data.get("password", ""))
    if not name or len(name) > 64 or "@" not in email or len(phone) < 7 or len(phone) > 16 or len(password) < 8:
        return JsonResponse({"error": "Enter your name, valid email, phone, and a password with at least 8 characters."}, status=400)
    User = get_user_model()
    if User.objects.filter(email=email).exists():
        return JsonResponse({"error": "An account with this email already exists. Please sign in."}, status=409)
    with transaction.atomic():
        person = Person.objects.filter(email=email).first()
        if person:
            if person.account_type != "guest":
                return JsonResponse({"error": "This email is already associated with a staff account."}, status=409)
            person.name, person.phone = name, phone
            person.save(update_fields=["name", "phone"])
        else:
            person = Person.objects.create(name=name, email=email, phone=phone, account_type="guest")
        user = User.objects.create_user(email=email, password=password, person=person, is_guest=True)
    return JsonResponse({"token": _issue_token(user), "name": name, "email": email, "role": "customer"}, status=201)


@csrf_exempt
@require_POST
def customer_login(request):
    data = _body(request) or {}
    email = str(data.get("email", "")).strip().lower()
    user = authenticate(request, email=email, password=data.get("password", ""))
    if not user or not user.is_active or not user.is_guest or user.is_staff or user.is_admin or user.is_superuser:
        return JsonResponse({"error": "Invalid customer credentials."}, status=401)
    email_sent = _send_login_notification(user, "Customer")
    return JsonResponse({"token": _issue_token(user), "name": getattr(_person_for(user), "name", user.email), "email": user.email, "role": "customer", "login_email_sent": email_sent})


@require_GET
def customer_bookings(request):
    user = _api_user(request)
    if not user or not user.person_id or not user.is_guest:
        return JsonResponse({"error": "Customer sign-in required."}, status=401)
    bookings = Booking.objects.filter(person_id=user.person_id).prefetch_related("bookinghistory_set__room__hotel").order_by("-pk")
    rows = []
    for booking in bookings:
        for stay in booking.bookinghistory_set.select_related("room__hotel"):
            rows.append({"reference": booking.reservation_number, "status": booking.booking_status,
                "hotel": stay.room.hotel.name if stay.room else "", "room": stay.room.room_number if stay.room else "",
                "check_in": stay.check_in.isoformat(), "check_out": stay.check_out.isoformat(), "total": stay.total_price})
    return JsonResponse({"bookings": rows})


@require_GET
def customer_profile(request):
    user = _api_user(request)
    if not user or not user.is_guest or not user.person_id:
        return JsonResponse({"error": "Customer sign-in required."}, status=401)
    person = user.person
    address = getattr(person, "address", None)
    return JsonResponse({
        "name": person.name, "email": user.email, "phone": person.phone,
        "city": address.city if address else "", "country": address.country if address else "",
        "zip_code": str(address.zip_code) if address else "",
    })


@csrf_exempt
@require_POST
def customer_update_profile(request):
    user = _api_user(request)
    if not user or not user.is_guest or not user.person_id:
        return JsonResponse({"error": "Customer sign-in required."}, status=401)
    data = _body(request) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    phone = str(data.get("phone", "")).strip()
    city = str(data.get("city", "")).strip()
    country = str(data.get("country", "")).strip()
    zip_code = str(data.get("zip_code", "")).strip()
    if not name or len(name) > 64 or "@" not in email or len(phone) < 7 or len(phone) > 16:
        return JsonResponse({"error": "Enter a valid name, email and phone number."}, status=400)
    if (city or country or zip_code) and (not city or not country or not zip_code.isdigit()):
        return JsonResponse({"error": "Enter city, country and a numeric postal code together."}, status=400)
    if get_user_model().objects.exclude(pk=user.pk).filter(email=email).exists() or Person.objects.exclude(pk=user.person_id).filter(email=email).exists():
        return JsonResponse({"error": "That email address is already in use."}, status=409)
    with transaction.atomic():
        person = user.person
        person.name, person.email, person.phone = name, email, phone
        person.save(update_fields=["name", "email", "phone"])
        if user.email != email:
            user.email = email
            user.save(update_fields=["email"])
        from user_profile.models import Address
        if city or country or zip_code:
            Address.objects.update_or_create(person=person, defaults={"city": city, "country": country, "zip_code": int(zip_code)})
        else:
            Address.objects.filter(person=person).delete()
    return JsonResponse({"profile": {"name": name, "email": email, "phone": phone, "city": city, "country": country, "zip_code": zip_code}})


@csrf_exempt
@require_POST
def customer_change_password(request):
    user = _api_user(request)
    if not user or not user.is_guest:
        return JsonResponse({"error": "Customer sign-in required."}, status=401)
    data = _body(request) or {}
    current = str(data.get("current_password", ""))
    new = str(data.get("new_password", ""))
    if len(new) < 8:
        return JsonResponse({"error": "Your new password must contain at least 8 characters."}, status=400)
    if not user.check_password(current):
        return JsonResponse({"error": "Your current password is incorrect."}, status=400)
    user.set_password(new)
    user.save(update_fields=["password"])
    return JsonResponse({"updated": True})


@csrf_exempt
@require_POST
def admin_login(request):
    data = _body(request) or {}
    user = authenticate(request, username=str(data.get("email", "")).strip().lower(), password=data.get("password", ""))
    if not user or not user.is_active or not (user.is_superuser or user.is_admin):
        return JsonResponse({"error": "Invalid administrator credentials."}, status=401)
    email_sent = _send_login_notification(user, "Administrator")
    return JsonResponse({"authenticated": True, "token": _issue_token(user),
        "name": getattr(_person_for(user), "name", user.email), "role": "admin", "login_email_sent": email_sent})


@require_GET
def admin_dashboard(request):
    user = _admin_user(request)
    if not user:
        return JsonResponse({"error": "Administrator access required."}, status=403)
    User = get_user_model()
    staff_rows = []
    for employee in User.objects.filter(is_staff=True, is_admin=False, is_superuser=False).select_related("person").order_by("email"):
        staff_rows.append({"id": employee.pk, "name": employee.person.name if employee.person else "",
            "email": employee.email, "phone": employee.person.phone if employee.person else "",
            "role": employee.person.account_type if employee.person else "staff", "is_active": employee.is_active})
    customer_rows = []
    for customer in User.objects.filter(is_guest=True).select_related("person").order_by("email"):
        customer_rows.append({"id": customer.pk, "name": customer.person.name if customer.person else "",
            "email": customer.email, "phone": customer.person.phone if customer.person else "", "is_active": customer.is_active})
    booking_rows = []
    for booking in Booking.objects.select_related("person").prefetch_related("bookinghistory_set__room__hotel").order_by("-pk")[:250]:
        stay = booking.bookinghistory_set.select_related("room__hotel").first()
        booking_rows.append({"reference": booking.reservation_number, "guest": booking.person.name if booking.person else "Guest",
            "email": booking.person.email if booking.person else "", "status": booking.booking_status,
            "hotel": stay.room.hotel.name if stay and stay.room else "", "room": stay.room.room_number if stay and stay.room else "",
            "check_in": stay.check_in.isoformat() if stay and stay.check_in else "",
            "check_out": stay.check_out.isoformat() if stay and stay.check_out else "", "total": stay.total_price if stay else 0})
    rooms = [_room(room) for room in Room.objects.select_related("hotel").order_by("hotel__name", "room_number")]
    return JsonResponse({"name": getattr(_person_for(user), "name", user.email), "staff": staff_rows,
        "customers": customer_rows, "bookings": booking_rows, "rooms": rooms,
        "stats": {"customers": len(customer_rows), "employees": len(staff_rows),
                  "bookings": Booking.objects.count(), "rooms": len(rooms)}})


@csrf_exempt
@require_POST
def admin_create_employee(request):
    user = _admin_user(request)
    if not user:
        return JsonResponse({"error": "Administrator access required."}, status=403)
    data = _body(request) or {}
    name, email, phone = (str(data.get(k, "")).strip() for k in ("name", "email", "phone"))
    email = email.lower()
    role, password = str(data.get("role", "receptionist")), str(data.get("password", ""))
    if not name or "@" not in email or len(phone) < 7 or len(password) < 8 or role not in ("manager", "receptionist"):
        return JsonResponse({"error": "Provide valid employee details, role and a password of at least 8 characters."}, status=400)
    User = get_user_model()
    if User.objects.filter(email=email).exists() or Person.objects.filter(email=email).exists():
        return JsonResponse({"error": "An account with this email already exists."}, status=409)
    with transaction.atomic():
        person = Person.objects.create(name=name, email=email, phone=phone, account_type=role)
        employee = User.objects.create_user(email=email, password=password, person=person, is_staff=True,
            is_manager=role == "manager", is_receptionist=role == "receptionist")
    return JsonResponse({"id": employee.pk, "email": employee.email, "role": role}, status=201)

@csrf_exempt
@require_POST
def admin_create_customer(request):
    if not _admin_user(request):
        return JsonResponse({"error": "Administrator access required."}, status=403)
    data = _body(request) or {}
    name, email, phone = (str(data.get(k, "")).strip() for k in ("name", "email", "phone"))
    email = email.lower()
    password = str(data.get("password", ""))
    if not name or len(name) > 64 or "@" not in email or len(phone) < 7 or len(phone) > 16 or len(password) < 8:
        return JsonResponse({"error": "Provide a name, valid email and phone, and a password of at least 8 characters."}, status=400)
    User = get_user_model()
    if User.objects.filter(email=email).exists() or Person.objects.filter(email=email).exists():
        return JsonResponse({"error": "An account with this email already exists."}, status=409)
    with transaction.atomic():
        person = Person.objects.create(name=name, email=email, phone=phone, account_type="guest")
        customer = User.objects.create_user(email=email, password=password, person=person, is_guest=True)
    return JsonResponse({"id": customer.pk, "name": name, "email": email}, status=201)


@csrf_exempt
@require_http_methods(["PATCH", "DELETE"])
def admin_manage_employee(request, employee_id):
    admin = _admin_user(request)
    if not admin:
        return JsonResponse({"error": "Administrator access required."}, status=403)
    User = get_user_model()
    employee = User.objects.filter(pk=employee_id, is_staff=True).select_related("person").first()
    if not employee:
        return JsonResponse({"error": "Employee not found."}, status=404)
    if employee.pk == admin.pk or employee.is_superuser or employee.is_admin:
        return JsonResponse({"error": "Administrator accounts are protected from employee management actions."}, status=403)
    if request.method == "DELETE":
        person = employee.person
        employee.delete()
        if person: person.delete()
        return JsonResponse({"deleted": True})
    data = _body(request) or {}
    person = employee.person
    name, email, phone = str(data.get("name", "")).strip(), str(data.get("email", "")).strip().lower(), str(data.get("phone", "")).strip()
    role = str(data.get("role", getattr(person, "account_type", "receptionist")))
    if not name or "@" not in email or len(phone) < 7 or len(phone) > 16 or role not in ("manager", "receptionist"):
        return JsonResponse({"error": "Enter valid employee details and role."}, status=400)
    if User.objects.exclude(pk=employee.pk).filter(email=email).exists() or Person.objects.exclude(pk=person.pk if person else 0).filter(email=email).exists():
        return JsonResponse({"error": "That email address is already in use."}, status=409)
    if person:
        person.name, person.email, person.phone, person.account_type = name, email, phone, role
        person.save(update_fields=["name", "email", "phone", "account_type"])
    employee.email = email
    employee.is_manager, employee.is_receptionist = role == "manager", role == "receptionist"
    if "is_active" in data: employee.is_active = bool(data["is_active"])
    if data.get("password"):
        if len(str(data["password"])) < 8: return JsonResponse({"error": "Password must contain at least 8 characters."}, status=400)
        employee.set_password(str(data["password"]))
    employee.save()
    return JsonResponse({"updated": True})


@csrf_exempt
@require_http_methods(["PATCH", "DELETE"])
def admin_manage_customer(request, customer_id):
    if not _admin_user(request):
        return JsonResponse({"error": "Administrator access required."}, status=403)
    User = get_user_model()
    customer = User.objects.filter(pk=customer_id, is_guest=True).select_related("person").first()
    if not customer:
        return JsonResponse({"error": "Customer not found."}, status=404)
    if request.method == "DELETE":
        person = customer.person
        customer.delete()
        if person: person.delete()
        return JsonResponse({"deleted": True})
    data = _body(request) or {}
    person = customer.person
    name, email, phone = str(data.get("name", "")).strip(), str(data.get("email", "")).strip().lower(), str(data.get("phone", "")).strip()
    if not name or "@" not in email or len(phone) < 7 or len(phone) > 16:
        return JsonResponse({"error": "Enter valid customer name, email and phone."}, status=400)
    if User.objects.exclude(pk=customer.pk).filter(email=email).exists() or Person.objects.exclude(pk=person.pk if person else 0).filter(email=email).exists():
        return JsonResponse({"error": "That email address is already in use."}, status=409)
    if person:
        person.name, person.email, person.phone = name, email, phone
        person.save(update_fields=["name", "email", "phone"])
    customer.email = email
    if "is_active" in data: customer.is_active = bool(data["is_active"])
    if data.get("password"):
        if len(str(data["password"])) < 8: return JsonResponse({"error": "Password must contain at least 8 characters."}, status=400)
        customer.set_password(str(data["password"]))
    customer.save()
    return JsonResponse({"updated": True})


@csrf_exempt
@require_POST
def admin_create_room(request):
    if not _admin_user(request):
        return JsonResponse({"error": "Administrator access required."}, status=403)
    data = _body(request) or {}
    hotel_name, number = str(data.get("hotel", "")).strip(), str(data.get("room_number", "")).strip()
    style = str(data.get("style", "standard")).strip()
    try: price = int(data.get("price_per_night", 0))
    except (TypeError, ValueError): price = 0
    if not hotel_name or len(hotel_name) > 32 or not number or len(number) > 10 or style not in {"standard", "delux", "family", "business"} or price <= 0:
        return JsonResponse({"error": "Enter a property, unique room number, room type and positive nightly rate."}, status=400)
    if Room.objects.filter(room_number=number).exists():
        return JsonResponse({"error": "That room number already exists."}, status=409)
    hotel, _ = Hotel.objects.get_or_create(name=hotel_name)
    room = Room.objects.create(hotel=hotel, room_number=number, style=style, booking_price=price,
        is_wifi=bool(data.get("is_wifi")), is_ac=bool(data.get("is_ac")),
        is_balcony=bool(data.get("is_balcony")), is_tv=bool(data.get("is_tv")))
    return JsonResponse({"room": _room(room)}, status=201)


@csrf_exempt
@require_http_methods(["PATCH", "DELETE"])
def admin_manage_room(request, room_id):
    if not _admin_user(request):
        return JsonResponse({"error": "Administrator access required."}, status=403)
    from django.shortcuts import get_object_or_404
    room = get_object_or_404(Room.objects.select_related("hotel"), pk=room_id)
    if request.method == "DELETE":
        if BookingHistory.objects.filter(room=room).exists():
            return JsonResponse({"error": "This room has reservation history. Keep it for records and mark it unavailable in your operations process instead."}, status=409)
        hotel = room.hotel
        room.delete()
        if not hotel.room_set.exists(): hotel.delete()
        return JsonResponse({"deleted": True})
    data = _body(request) or {}
    hotel_name = str(data.get("hotel", room.hotel.name)).strip()
    number = str(data.get("room_number", room.room_number)).strip()
    style = str(data.get("style", room.style)).strip()
    try: price = int(data.get("price_per_night", room.booking_price))
    except (TypeError, ValueError): return JsonResponse({"error": "Enter a valid nightly rate."}, status=400)
    if not hotel_name or len(hotel_name) > 32 or not number or len(number) > 10 or style not in {"standard", "delux", "family", "business"} or price <= 0:
        return JsonResponse({"error": "Enter valid room details and a positive nightly rate."}, status=400)
    if Room.objects.exclude(pk=room.pk).filter(room_number=number).exists():
        return JsonResponse({"error": "That room number already exists."}, status=409)
    old_hotel = room.hotel
    hotel, _ = Hotel.objects.get_or_create(name=hotel_name)
    room.hotel, room.room_number, room.style, room.booking_price = hotel, number, style, price
    for field in ("is_wifi", "is_ac", "is_balcony", "is_tv"):
        if field in data: setattr(room, field, bool(data[field]))
    room.save()
    if old_hotel.pk != hotel.pk and not old_hotel.room_set.exists(): old_hotel.delete()
    return JsonResponse({"room": _room(room)})


@csrf_exempt
@require_http_methods(["PATCH", "DELETE"])
def admin_manage_booking(request, reference):
    if not _admin_user(request):
        return JsonResponse({"error": "Administrator access required."}, status=403)
    from django.shortcuts import get_object_or_404
    booking = get_object_or_404(Booking, reservation_number=reference)
    if request.method == "DELETE":
        booking.delete()
        return JsonResponse({"deleted": True})
    data = _body(request) or {}
    status = str(data.get("status", ""))
    allowed = {"requested", "pending", "confirmed", "checked-in", "checked-out", "canceled", "abandoned"}
    if status not in allowed:
        return JsonResponse({"error": "Invalid booking status."}, status=400)
    from room_booking.lifecycle import transition_booking
    from django.core.exceptions import ValidationError
    try:
        transition_booking(booking, status, "admin")
    except ValidationError:
        return JsonResponse({"error": "That status change is not allowed from the current booking state."}, status=409)
    return JsonResponse({"reference": reference, "status": booking.booking_status})


def _room(room):
    return {
        "id": room.pk, "hotel": room.hotel.name, "hotel_id": room.hotel_id,
        "room_number": room.room_number, "style": room.get_style_display(),
        "style_key": room.style, "price_per_night": room.booking_price,
        "amenities": [name for enabled, name in (
            (room.is_wifi, "Wi-Fi"), (room.is_ac, "Air conditioning"),
            (room.is_balcony, "Balcony"), (room.is_tv, "Smart TV"),
        ) if enabled], "image_url": ROOM_GALLERIES.get(room.style, ROOM_GALLERIES["standard"])[0]["url"],
        "images": ROOM_GALLERIES.get(room.style, ROOM_GALLERIES["standard"]),
    }


@require_GET
def catalog(request):
    rooms = Room.objects.select_related("hotel").all().order_by("hotel__name", "booking_price")
    query = request.GET.get("q", "").strip()
    style = request.GET.get("style", "").strip().lower()
    if query:
        from django.db.models import Q
        rooms = rooms.filter(Q(hotel__name__icontains=query) | Q(style__icontains=query))
    if style in {"standard", "delux", "family", "business"}:
        rooms = rooms.filter(style=style)
    raw_in, raw_out = request.GET.get("check_in", ""), request.GET.get("check_out", "")
    if raw_in or raw_out:
        check_in, check_out = parse_date(raw_in), parse_date(raw_out)
        if not check_in or not check_out or check_out <= check_in:
            return JsonResponse({"error": "Enter a valid check-in and check-out date range."}, status=400)
        blocked = BookingHistory.objects.filter(
            check_in__lt=check_out, check_out__gt=check_in,
            reservation_number__booking_status__in=ACTIVE_STATUSES,
        ).values_list("room_id", flat=True)
        rooms = rooms.exclude(pk__in=blocked)
    return JsonResponse({"count": rooms.count(), "rooms": [_room(room) for room in rooms]})


@require_GET
def room_detail(request, room_id):
    from django.shortcuts import get_object_or_404
    room = get_object_or_404(Room.objects.select_related("hotel"), pk=room_id)
    return JsonResponse({"room": _room(room)})


@csrf_exempt
@require_POST
def create_booking(request):
    user = _api_user(request)
    if not user or not user.is_guest or not user.person_id:
        return JsonResponse({"error": "Please sign in or create a customer account before booking."}, status=401)
    data = _body(request)
    if not data:
        return JsonResponse({"error": "Send valid booking details."}, status=400)
    room_id = data.get("room_id")
    check_in, check_out = parse_date(str(data.get("check_in", ""))), parse_date(str(data.get("check_out", "")))
    name, email, phone = user.person.name, user.email, user.person.phone
    if not check_in or not check_out or check_out <= check_in or check_in < date.today():
        return JsonResponse({"error": "Choose valid future check-in and check-out dates."}, status=400)
    if not name or len(name) > 64 or "@" not in email or len(phone) < 7 or len(phone) > 16:
        return JsonResponse({"error": "Enter your name, a valid email and phone number."}, status=400)
    try:
        with transaction.atomic():
            room = Room.objects.select_for_update().select_related("hotel").get(pk=int(room_id))
            if BookingHistory.objects.filter(
                room=room, check_in__lt=check_out, check_out__gt=check_in,
                reservation_number__booking_status__in=ACTIVE_STATUSES,
            ).exists():
                return JsonResponse({"error": "This room is no longer available for those dates."}, status=409)
            person = user.person
            nights = (check_out - check_in).days
            total = room.booking_price * nights
            booking = Booking.objects.create(
                person=person, booking_status="requested",
                reservation_number=f"HAV-{uuid4().hex[:10].upper()}",
            )
            booking.rooms.add(room)
            BookingHistory.objects.create(
                reservation_number=booking, room=room, person=person,
                check_in=check_in, check_out=check_out, total_price=total,
            )
        return JsonResponse({
            "reservation_number": booking.reservation_number, "status": booking.booking_status,
            "guest": name, "hotel": room.hotel.name, "room": room.room_number,
            "check_in": check_in.isoformat(), "check_out": check_out.isoformat(),
            "nights": nights, "total": total,
        }, status=201)
    except (Room.DoesNotExist, ValueError, TypeError):
        return JsonResponse({"error": "The selected room could not be found."}, status=404)


@csrf_exempt
@require_POST
def lookup_booking(request):
    data = _body(request) or {}
    code, email = str(data.get("reservation_number", "")).strip(), str(data.get("email", "")).strip().lower()
    booking = Booking.objects.filter(reservation_number__iexact=code, person__email__iexact=email).select_related("person").first()
    if not booking:
        return JsonResponse({"error": "No booking matched that reference and email."}, status=404)
    stays = []
    for stay in booking.bookinghistory_set.select_related("room__hotel"):
        stays.append({"hotel": stay.room.hotel.name if stay.room else "Hotel", "room": stay.room.room_number if stay.room else "", "check_in": stay.check_in.isoformat(), "check_out": stay.check_out.isoformat(), "total": stay.total_price})
    return JsonResponse({"reservation_number": booking.reservation_number, "status": booking.booking_status, "guest": booking.person.name, "stays": stays})


@csrf_exempt
@require_POST
def assistant_chat(request):
    data = _body(request) or {}
    message = str(data.get("message", "")).strip()
    if not message or len(message) > 4000:
        return JsonResponse({"error": "Write a message (up to 4,000 characters)."}, status=400)

    question = message.lower()
    rooms = list(Room.objects.select_related("hotel").order_by("hotel__name", "booking_price")[:60])
    inventory = [{
        "hotel": room.hotel.name, "room": room.room_number, "style": room.get_style_display(),
        "price": room.booking_price,
        "amenities": [name for enabled, name in (
            (room.is_wifi, "Wi-Fi"), (room.is_ac, "Air conditioning"),
            (room.is_balcony, "Balcony"), (room.is_tv, "Smart TV"),
        ) if enabled],
    } for room in rooms]

    # Answer common hotel questions locally. These responses do not wait for an AI provider.
    if any(word in question for word in ("price", "pricing", "how much", "room options", "show me rooms", "available rooms", "list rooms")):
        lines = [f"- **{row['hotel']}**, {row['style']} (Room {row['room']}): ₹{row['price']:,} per night" for row in inventory[:12]]
        reply = " **Current room rates**\n" + ("\n".join(lines) if lines else "Please contact the hotel for current room rates.") + "\n\nAvailability is confirmed when you submit your dates in the booking form."
        return JsonResponse({"reply": reply})
    if any(word in question for word in ("amenit", "facilities", "wifi", "wi-fi", "air conditioning", "balcony", "tv")):
        lines = [f"- **{row['style']} · Room {row['room']}**: {', '.join(row['amenities']) if row['amenities'] else 'Please contact the hotel to confirm amenities.'}" for row in inventory[:12]]
        return JsonResponse({"reply": "**Room amenities**\n" + ("\n".join(lines) if lines else "Please contact the hotel for amenity details.")})
    if any(word in question for word in ("how do i book", "how to book", "booking process", "reserve a room", "make a booking")):
        return JsonResponse({"reply": "**How to book a stay**\n1. Browse the rooms and select one.\n2. Choose check-in and check-out dates.\n3. Sign in or create your customer account.\n4. Submit your reservation request and save its reference.\n\nThe hotel team confirms the reservation by updating its status."})
    if any(word in question for word in ("availability", "is it available", "are there rooms", "vacancy", "free room")):
        return JsonResponse({"reply": "I can help you check the room options, but availability depends on your dates. Choose your check-in and check-out dates in the **Find a stay** search, then open a room and submit a booking request to check it."})
    if any(word in question for word in ("hello", "hi", "hey", "good morning", "good evening")) and len(question.split()) <= 5:
        return JsonResponse({"reply": "Hello! Welcome to **Sunset Point Hotel**. I can help with room rates, amenities, booking steps and checking availability for your dates. What would you like to know?"})

    from django.conf import settings
    api_key = getattr(settings, "TRAVEL_AI_API_KEY", "")
    configured_model = getattr(settings, "TRAVEL_AI_MODEL", "gemini-2.5-flash-lite")
    model = "gemini-2.5-flash-lite" if configured_model in ("gemini-2.5-flash", "gemini-2.5-flash-lite") else configured_model
    history = data.get("history", [])
    history = history[-2:] if isinstance(history, list) else []
    contents = []
    for item in history:
        if isinstance(item, dict) and item.get("role") in ("user", "assistant") and isinstance(item.get("content"), str):
            contents.append({"role": "user" if item["role"] == "user" else "model", "parts": [{"text": item["content"][:500]}]})
    contents.append({"role": "user", "parts": [{"text": message}]})
    if not api_key:
        return JsonResponse({"reply": "I can answer questions about the room rates, amenities, booking steps and date-based availability here. For anything else, please contact the hotel team."})
    prompt = (
        "You are the concise, helpful customer-service concierge for Sunset Point Hotel. "
        "Answer only hotel and guest-stay questions. Use short, direct answers and simple bullets. "
        "Never invent hotel policies, amenities, prices, location details or live availability. "
        "Use this current room catalogue: " + json.dumps(inventory) +
        ". Availability is checked only by the booking form. A request is not confirmed until the hotel team updates its status. Currency is INR."
    )
    try:
        import requests
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            params={"key": api_key},
            json={
                "system_instruction": {"parts": [{"text": prompt}]},
                "contents": contents,
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 220, "thinkingConfig": {"thinkingBudget": 0}},
            },
            timeout=(2, 8),
        )
        response.raise_for_status()
        parts = response.json().get("candidates", [{}])[0].get("content", {}).get("parts", [])
        reply = "\n".join(part.get("text", "") for part in parts).strip()
        if not reply:
            raise ValueError("Empty response")
        return JsonResponse({"reply": reply})
    except Exception:
        logger.exception("Hotel concierge request failed")
        return JsonResponse({"reply": "I can quickly help with room rates, amenities, booking steps and availability checks. Please try one of those, or contact the hotel team for anything else."})



def _staff(request):
    user = _staff_user(request)
    request.staff_user = user
    return bool(user)


@csrf_exempt
@require_POST
def staff_login(request):
    data = _body(request) or {}
    user = authenticate(request, username=data.get("email", ""), password=data.get("password", ""))
    role = getattr(getattr(user, "person", None), "account_type", "") if user else ""
    if not user or not user.is_active or role not in ("manager", "receptionist") or not user.is_staff:
        return JsonResponse({"error": "Invalid employee credentials or insufficient access."}, status=401)
    role_name = "Administrator" if (user.is_superuser or user.is_admin) else getattr(getattr(user, "person", None), "account_type", "employee")
    email_sent = _send_login_notification(user, role_name)
    return JsonResponse({"authenticated": True, "token": _issue_token(user),
        "name": getattr(getattr(user, "person", None), "name", user.email),
        "role": role_name, "login_email_sent": email_sent})


@require_GET
def staff_dashboard(request):
    if not _staff(request): return JsonResponse({"error": "Staff sign-in required."}, status=401)
    bookings = Booking.objects.select_related("person").prefetch_related("bookinghistory_set__room__hotel").order_by("-pk")[:100]
    rows = []
    for booking in bookings:
        stay = booking.bookinghistory_set.select_related("room__hotel").first()
        rows.append({"reference": booking.reservation_number, "guest": booking.person.name if booking.person else "Guest",
                     "email": booking.person.email if booking.person else "", "status": booking.booking_status,
                     "hotel": stay.room.hotel.name if stay and stay.room else "", "room": stay.room.room_number if stay and stay.room else "",
                     "check_in": stay.check_in.isoformat() if stay and stay.check_in else "",
                     "check_out": stay.check_out.isoformat() if stay and stay.check_out else "",
                     "total": stay.total_price if stay else 0})
    return JsonResponse({"stats": {"bookings": Booking.objects.count(), "pending": Booking.objects.filter(booking_status__in=("requested", "pending")).count(),
        "rooms": Room.objects.count(), "guests": Person.objects.count()},
        "bookings": rows, "rooms": [_room(r) for r in Room.objects.select_related("hotel").all().order_by("hotel__name", "room_number")]})


@csrf_exempt
@require_POST
def staff_update_booking(request, reference):
    if not _staff(request): return JsonResponse({"error": "Staff sign-in required."}, status=401)
    data = _body(request) or {}
    status = str(data.get("status", ""))
    allowed = {"requested", "pending", "confirmed", "checked-in", "checked-out", "canceled"}
    if status not in allowed: return JsonResponse({"error": "Invalid booking status."}, status=400)
    from django.shortcuts import get_object_or_404
    booking = get_object_or_404(Booking, reservation_number=reference)
    from room_booking.lifecycle import transition_booking
    from django.core.exceptions import ValidationError
    person = getattr(request.staff_user, "person", None)
    role = getattr(person, "account_type", "admin")
    if request.staff_user.is_superuser or request.staff_user.is_admin:
        role = "admin"
    try:
        transition_booking(booking, status, role)
    except ValidationError:
        return JsonResponse({"error": "That status change is not allowed from the current booking state."}, status=409)
    return JsonResponse({"reference": reference, "status": booking.booking_status})


@csrf_exempt
@require_POST
def staff_create_room(request):
    if not _staff(request):
        return JsonResponse({"error": "Staff sign-in required."}, status=401)
    data = _body(request) or {}
    hotel_name = str(data.get("hotel", "")).strip()
    number = str(data.get("room_number", "")).strip()
    style = str(data.get("style", "standard")).strip()
    try:
        price = int(data.get("price_per_night", 0))
    except (TypeError, ValueError):
        price = 0
    if not hotel_name or len(hotel_name) > 32 or not number or len(number) > 10 or style not in {"standard", "delux", "family", "business"} or price <= 0:
        return JsonResponse({"error": "Enter a property name, unique room number, valid room type and positive nightly rate."}, status=400)
    hotel, _ = Hotel.objects.get_or_create(name=hotel_name)
    if Room.objects.filter(room_number=number).exists():
        return JsonResponse({"error": "That room number already exists."}, status=409)
    room = Room.objects.create(
        hotel=hotel, room_number=number, style=style, booking_price=price,
        is_wifi=bool(data.get("is_wifi")), is_ac=bool(data.get("is_ac")),
        is_balcony=bool(data.get("is_balcony")), is_tv=bool(data.get("is_tv")),
    )
    return JsonResponse({"room": _room(room)}, status=201)


@csrf_exempt
@require_POST
def staff_update_room(request, room_id):
    if not _staff(request):
        return JsonResponse({"error": "Staff sign-in required."}, status=401)
    from django.shortcuts import get_object_or_404
    room = get_object_or_404(Room, pk=room_id)
    data = _body(request) or {}
    if "price_per_night" in data:
        try:
            price = int(data["price_per_night"])
        except (TypeError, ValueError):
            return JsonResponse({"error": "Enter a valid nightly rate."}, status=400)
        if price <= 0:
            return JsonResponse({"error": "Nightly rate must be positive."}, status=400)
        room.booking_price = price
        room.save(update_fields=["booking_price"])
    return JsonResponse({"room": _room(room)})
