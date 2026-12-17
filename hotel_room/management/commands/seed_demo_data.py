from django.core.management.base import BaseCommand
from hotel_room.models import Hotel, Room


class Command(BaseCommand):
    help = "Create clearly-labelled sample hotels and rooms for local development."

    def handle(self, *args, **options):
        properties = [
            ("The Aster Grand", [
                ("AG-101", "delux", 3499, True, True, True, True),
                ("AG-204", "standard", 2499, True, True, False, True),
                ("AG-305", "family", 4999, True, True, True, True),
            ]),
            ("Solstice Retreat", [
                ("SR-110", "business", 3999, True, True, False, True),
                ("SR-212", "delux", 3699, True, True, True, True),
            ]),
            ("The Meridian House", [
                ("MH-008", "standard", 2299, True, False, False, True),
                ("MH-016", "family", 4799, True, True, True, True),
            ]),
        ]

        created_rooms = 0
        for hotel_name, rooms in properties:
            hotel, _ = Hotel.objects.get_or_create(name=hotel_name)
            for number, style, price, wifi, ac, balcony, tv in rooms:
                _, created = Room.objects.update_or_create(
                    room_number=number,
                    defaults={
                        "hotel": hotel,
                        "style": style,
                        "booking_price": price,
                        "is_wifi": wifi,
                        "is_ac": ac,
                        "is_balcony": balcony,
                        "is_tv": tv,
                        "is_smoking": False,
                    },
                )
                created_rooms += int(created)

        self.stdout.write(self.style.SUCCESS(
            f"Sample inventory ready: {Hotel.objects.count()} properties, "
            f"{Room.objects.count()} rooms ({created_rooms} newly created)."
        ))
