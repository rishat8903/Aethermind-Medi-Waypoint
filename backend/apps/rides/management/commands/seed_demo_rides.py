"""Idempotently seed verified Bangladesh medical transport drivers across all 8 divisions."""
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db.models import Q

from apps.directory.models import Area
from apps.rides.models import RideDriver

# (area_search, name, name_bn, phone, vehicle_type, vehicle_model, plate, wheelchair, oxygen, rating, trips)
SEED_DRIVERS = [
    # Savar Upazila (demo patient's local hub — all 4 vehicle classes!)
    ("Savar", "Md. Kamal Hossain", "মো. কামাল হোসেন", "+8801712-441101", "cng", "Bajaj RE Compact CNG", "Dhaka Metro-Th 14-8821", False, False, "4.92", 142),
    ("Savar", "Md. Rafiqul Islam", "মো. রফিকুল ইসলাম", "+8801712-441102", "car", "Toyota Axio Hybrid AC", "Dhaka Metro-Ga 35-4910", True, False, "4.95", 218),
    ("Savar", "Abdul Halim Mia", "আব্দুল হালিম মিয়া", "+8801712-441103", "microbus", "Toyota Noah Medical Family", "Dhaka Metro-Cha 52-7743", True, False, "4.88", 96),
    ("Savar", "Nurul Amin", "নুরুল আমিন", "+8801712-441104", "ambulance", "Toyota HiAce Medical Ambulance", "Dhaka Metro-Chha 71-2209", True, True, "4.97", 311),

    # Dhaka District / Metro
    ("Dhaka", "Sohel Rana", "সোহেল রানা", "+8801815-220301", "cng", "Bajaj RE Green CNG", "Dhaka Metro-Th 15-6104", False, False, "4.84", 185),
    ("Dhaka", "Mizanur Rahman", "মিজানুর রহমান", "+8801815-220302", "car", "Toyota Premio AC", "Dhaka Metro-Ga 41-9025", True, False, "4.93", 264),
    ("Dhaka", "Jahangir Alam", "জাহাঙ্গীর আলম", "+8801815-220303", "microbus", "Toyota HiAce Super GL", "Dhaka Metro-Cha 56-1388", True, False, "4.89", 149),
    ("Dhaka", "Habibur Rahman", "হাবিবুর রহমান", "+8801815-220304", "ambulance", "HiAce ICU Support Ambulance", "Dhaka Metro-Chha 71-9940", True, True, "4.96", 402),

    # Tangail District (Dhaka Division)
    ("Tangail", "Shahidul Islam", "শহিদুল ইসলাম", "+8801716-310401", "cng", "Bajaj RE CNG", "Tangail-Th 11-3420", False, False, "4.81", 74),
    ("Tangail", "Faruk Ahmed", "ফারুক আহমেদ", "+8801716-310402", "car", "Toyota Fielder AC", "Tangail-Ga 12-5509", True, False, "4.87", 112),
    ("Tangail", "Liton Mia", "লিটন মিয়া", "+8801716-310403", "ambulance", "Nissan Caravan Ambulance", "Tangail-Chha 71-0412", True, True, "4.91", 89),

    # Chattogram Division
    ("Chattogram", "Mohammad Yusuf", "মোহাম্মদ ইউসুফ", "+8801819-550101", "cng", "Bajaj RE CNG", "Chattogram Metro-Th 13-4812", False, False, "4.86", 156),
    ("Chattogram", "Didarul Alam", "দিদারুল আলম", "+8801819-550102", "car", "Toyota Allion AC", "Chattogram Metro-Ga 28-6401", True, False, "4.91", 203),
    ("Chattogram", "Nazim Uddin", "নাজিম উদ্দিন", "+8801819-550103", "microbus", "Toyota Noah X", "Chattogram Metro-Cha 51-3318", True, False, "4.85", 87),
    ("Chattogram", "Saiful Islam", "সাইফুল ইসলাম", "+8801819-550104", "ambulance", "HiAce Medical Ambulance", "Chattogram Metro-Chha 71-5520", True, True, "4.94", 245),

    # Sylhet Division
    ("Sylhet", "Badrul Haque", "বদরুল হক", "+8801711-620101", "cng", "Bajaj RE CNG", "Sylhet Metro-Th 12-7790", False, False, "4.83", 98),
    ("Sylhet", "Shafiqur Rahman", "শফিকুর রহমান", "+8801711-620102", "car", "Toyota Axio AC", "Sylhet Metro-Ga 19-4120", True, False, "4.90", 131),
    ("Sylhet", "Kamrul Hasan", "কামরুল হাসান", "+8801711-620103", "ambulance", "HiAce Oxygen Ambulance", "Sylhet Metro-Chha 71-1180", True, True, "4.95", 177),

    # Rajshahi Division
    ("Rajshahi", "Azizul Haque", "আজিজুল হক", "+8801715-730101", "cng", "Bajaj RE CNG", "Rajshahi Metro-Th 11-9045", False, False, "4.82", 83),
    ("Rajshahi", "Tariqul Islam", "তারিকুল ইসলাম", "+8801715-730102", "car", "Toyota Corolla AC", "Rajshahi Metro-Ga 17-3321", True, False, "4.88", 124),
    ("Rajshahi", "Anwar Hossain", "আনোয়ার হোসেন", "+8801715-730103", "microbus", "Toyota Noah", "Rajshahi Metro-Cha 51-8204", True, False, "4.86", 65),
    ("Rajshahi", "Monirul Islam", "মনিরুল ইসলাম", "+8801715-730104", "ambulance", "HiAce Medical Ambulance", "Rajshahi Metro-Chha 71-3044", True, True, "4.93", 162),

    # Khulna Division
    ("Khulna", "Sheikh Mahmud", "শেখ মাহমুদ", "+8801714-840101", "cng", "Bajaj RE CNG", "Khulna Metro-Th 11-5621", False, False, "4.84", 104),
    ("Khulna", "Ariful Islam", "আরিফুল ইসলাম", "+8801714-840102", "car", "Toyota Fielder AC", "Khulna Metro-Ga 15-7812", True, False, "4.89", 138),
    ("Khulna", "Mostafizur Rahman", "মোস্তাফিজুর রহমান", "+8801714-840103", "ambulance", "HiAce Medical Ambulance", "Khulna Metro-Chha 71-6290", True, True, "4.92", 149),

    # Barishal Division
    ("Barishal", "Delwar Hossain", "দেলোয়ার হোসেন", "+8801718-910101", "cng", "Bajaj RE CNG", "Barishal Metro-Th 11-2308", False, False, "4.80", 67),
    ("Barishal", "Zakir Hossain", "জাকির হোসেন", "+8801718-910102", "car", "Toyota Axio AC", "Barishal Metro-Ga 13-6190", True, False, "4.87", 94),
    ("Barishal", "Imran Khan", "ইমরান খান", "+8801718-910103", "ambulance", "HiAce Oxygen Ambulance", "Barishal Metro-Chha 71-1892", True, True, "4.91", 118),

    # Rangpur Division
    ("Rangpur", "Shariful Islam", "শরিফুল ইসলাম", "+8801719-150101", "cng", "Bajaj RE CNG", "Rangpur Metro-Th 11-4470", False, False, "4.81", 71),
    ("Rangpur", "Masud Rana", "মাসুদ রানা", "+8801719-150102", "car", "Toyota Probox AC", "Rangpur Metro-Ga 14-8103", True, False, "4.86", 109),
    ("Rangpur", "Harun-or-Rashid", "হারুন-অর-রশিদ", "+8801719-150103", "ambulance", "HiAce Medical Ambulance", "Rangpur Metro-Chha 71-4091", True, True, "4.93", 136),

    # Mymensingh Division
    ("Mymensingh", "Abul Kashem", "আবুল কাশেম", "+8801713-260101", "cng", "Bajaj RE CNG", "Mymensingh-Th 11-7012", False, False, "4.82", 79),
    ("Mymensingh", "Mofizul Islam", "মফিজুল ইসলাম", "+8801713-260102", "car", "Toyota Axio AC", "Mymensingh-Ga 12-9034", True, False, "4.88", 115),
    ("Mymensingh", "Rashidul Islam", "রাশিদুল ইসলাম", "+8801713-260103", "microbus", "Toyota Noah Family", "Mymensingh-Cha 51-2088", True, False, "4.87", 63),
    ("Mymensingh", "Sajjad Hossain", "সাজ্জাদ হোসেন", "+8801713-260104", "ambulance", "HiAce Oxygen Ambulance", "Mymensingh-Chha 71-7715", True, True, "4.94", 154),
]


def _resolve_area(name_hint: str):
    # Prefer upazila, then district, then division
    for level in ("upazila", "district", "division"):
        found = Area.objects.filter(level=level).filter(
            Q(name_en__iexact=name_hint) | Q(name_en__istartswith=f"{name_hint} ")
        ).first()
        if found:
            return found
    return Area.objects.filter(name_en__icontains=name_hint).first()


class Command(BaseCommand):
    help = "Seed verified Medi-Ride transport drivers across Bangladesh areas (idempotent)."

    def handle(self, *args, **options):
        created = 0
        updated = 0
        for row in SEED_DRIVERS:
            area_hint, name, name_bn, phone, vtype, model, plate, wc, ox, rating, trips = row
            area = _resolve_area(area_hint)
            _, was_created = RideDriver.objects.update_or_create(
                vehicle_plate=plate,
                defaults={
                    "name": name,
                    "name_bn": name_bn,
                    "phone": phone,
                    "vehicle_type": vtype,
                    "vehicle_model": model,
                    "area": area,
                    "wheelchair_accessible": wc,
                    "oxygen_equipped": ox,
                    "verified": True,
                    "active": True,
                    "rating_avg": Decimal(rating),
                    "trips_completed": trips,
                },
            )
            if was_created:
                created += 1
            else:
                updated += 1
        self.stdout.write(
            self.style.SUCCESS(f"Medi-Ride drivers ready: {created} created, {updated} updated (total {RideDriver.objects.count()}).")
        )
