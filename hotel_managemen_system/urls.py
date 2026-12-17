from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from hotel_room import api as hotel_api

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/register/', hotel_api.customer_register, name='customer-register'),
    path('api/auth/login/', hotel_api.customer_login, name='customer-login'),
    path('api/customer/bookings/', hotel_api.customer_bookings, name='customer-bookings'),
    path('api/admin/login/', hotel_api.admin_login, name='admin-login'),
    path('api/admin/dashboard/', hotel_api.admin_dashboard, name='admin-dashboard'),
    path('api/admin/employees/', hotel_api.admin_create_employee, name='admin-create-employee'),
    path('api/catalog/', hotel_api.catalog, name='public-room-catalog'),
    path('api/rooms/<int:room_id>/', hotel_api.room_detail, name='public-room-detail'),
    path('api/bookings/', hotel_api.create_booking, name='public-create-booking'),
    path('api/bookings/lookup/', hotel_api.lookup_booking, name='public-booking-lookup'),
    path('api/assistant/chat/', hotel_api.assistant_chat, name='public-assistant-chat'),
    path('api/staff/login/', hotel_api.staff_login, name='staff-login'),
    path('api/staff/dashboard/', hotel_api.staff_dashboard, name='staff-dashboard'),
    path('api/staff/rooms/', hotel_api.staff_create_room, name='staff-create-room'),
    path('api/staff/rooms/<int:room_id>/', hotel_api.staff_update_room, name='staff-update-room'),
    path('api/staff/bookings/<str:reference>/', hotel_api.staff_update_booking, name='staff-update-booking'),
    path('', RedirectView.as_view(url='https://tanshi2003.github.io/Hotel-Management-System/', permanent=False), name='frontend-home'),
    path('hms/home/', include('root_app.urls')),
    path('hms/rooms/', include('hotel_room.urls')),
    path('hms/user/', include(('user_profile.urls', 'user_profile'))),
    path('hms/room-booking/', include('room_booking.urls')),
    path('hms/management/', include('management.urls')),
    path('api/travel/', include('travel_assistant.urls')),
]
