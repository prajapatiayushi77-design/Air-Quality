"""
Management command: seed_data
Seeds sample AQI data for Indian cities
Usage: python manage.py seed_data
"""
import random
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.contrib.auth.models import User
from monitor.models import Station, AQIRecord, MLModelLog, UserProfile, get_aqi_category


CITIES = [
    ('Delhi', 'Delhi', 28.6139, 77.2090),
    ('Mumbai', 'Maharashtra', 19.0760, 72.8777),
    ('Ahmedabad', 'Gujarat', 23.0225, 72.5714),
    ('Bangalore', 'Karnataka', 12.9716, 77.5946),
    ('Chennai', 'Tamil Nadu', 13.0827, 80.2707),
    ('Kolkata', 'West Bengal', 22.5726, 88.3639),
    ('Pune', 'Maharashtra', 18.5204, 73.8567),
    ('Hyderabad', 'Telangana', 17.3850, 78.4867),
]


class Command(BaseCommand):
    help = 'Seed sample AQI data for demonstration'

    def handle(self, *args, **options):
        self.stdout.write("Seeding stations...")
        for city, state, lat, lng in CITIES:
            station, created = Station.objects.get_or_create(
                city=city,
                defaults={
                    'name': f'{city} Air Quality Station',
                    'state': state,
                    'latitude': lat,
                    'longitude': lng,
                    'is_active': True,
                }
            )
            if created:
                self.stdout.write(f"  Created station: {station}")

        self.stdout.write("Seeding AQI records (last 30 days)...")
        base_aqi = {
            'Delhi': 180, 'Mumbai': 120, 'Ahmedabad': 140,
            'Bangalore': 85, 'Chennai': 95, 'Kolkata': 160,
            'Pune': 110, 'Hyderabad': 100,
        }

        count = 0
        for station in Station.objects.all():
            base = base_aqi.get(station.city, 130)
            for day in range(30):
                for hour in range(0, 24, 6):
                    ts = timezone.now() - timedelta(days=day, hours=hour)
                    aqi = max(0, min(500, base + random.gauss(0, 30)))
                    pm25 = aqi * 0.45 + random.gauss(0, 5)
                    pm10 = aqi * 0.7 + random.gauss(0, 8)
                    no2 = aqi * 0.15 + random.gauss(0, 3)
                    so2 = aqi * 0.08 + random.gauss(0, 2)
                    co = aqi * 0.005 + random.gauss(0, 0.1)

                    AQIRecord.objects.get_or_create(
                        station=station,
                        timestamp=ts,
                        defaults={
                            'aqi_value': round(aqi, 1),
                            'pm25': round(max(0, pm25), 2),
                            'pm10': round(max(0, pm10), 2),
                            'no2': round(max(0, no2), 2),
                            'so2': round(max(0, so2), 2),
                            'co': round(max(0, co), 3),
                        }
                    )
                    count += 1

        self.stdout.write(f"  Created {count} AQI records.")

        # Create admin user
        if not User.objects.filter(username='admin').exists():
            admin = User.objects.create_superuser('admin', 'admin@aqmps.com', 'admin123')
            UserProfile.objects.get_or_create(user=admin)
            self.stdout.write("  Created admin user (username: admin, password: admin123)")

        # ML model log
        MLModelLog.objects.get_or_create(
            version='v1.0',
            defaults={
                'rmse': 12.4,
                'mae': 9.1,
                'r2_score': 0.91,
                'notes': 'Random Forest Regressor trained on CPCB/OpenAQ dataset. 5-fold CV.',
                'is_active': True,
            }
        )

        self.stdout.write(self.style.SUCCESS("[OK] Sample data seeded successfully!"))
        self.stdout.write(self.style.SUCCESS("   Run: python manage.py runserver"))
        self.stdout.write(self.style.SUCCESS("   Admin: http://127.0.0.1:8000/admin/ (admin/admin123)"))
