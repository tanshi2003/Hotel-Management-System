from django.contrib import admin
from django.urls import path, include
from hotel_room.api import catalog

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/catalog/', catalog, name='public-room-catalog'),
    path('', include('root_app.urls')),
    path('hms/home/', include('root_app.urls')),
    path('hms/rooms/', include('hotel_room.urls')),
    path('hms/user/', include(('user_profile.urls', 'user_profile'))),
    path('hms/room-booking/', include('room_booking.urls')),
    path('hms/management/', include('management.urls')),
    path('api/travel/', include('travel_assistant.urls')),
]
