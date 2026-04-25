"""
Management command: fetch_live_data
Fetches live AQI data from CPCB and stores in database
Usage: python manage.py fetch_live_data
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from monitor.models import Station, AQIRecord
from monitor.data_sources import CPCBDataSource, OpenAQDataSource
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Fetch live AQI data from CPCB and store in database'

    def handle(self, *args, **options):
        self.stdout.write("=" * 60)
        self.stdout.write(f"Fetching live AQI data at {timezone.now()}")
        self.stdout.write("=" * 60)
        
        # Try CPCB first (official India data)
        self.stdout.write("\n[1] Trying CPCB/WAQI data source...")
        cpcb = CPCBDataSource()
        city_data = cpcb.fetch_all_cities()
        
        # Fallback to OpenAQ if CPCB fails
        if not city_data:
            self.stdout.write("[!] CPCB data unavailable, trying OpenAQ...")
            openaq = OpenAQDataSource()
            city_data = {}
            for city in CPCBDataSource.CPCB_STATIONS.keys():
                data = openaq.fetch_city_aqi(city)
                if data:
                    city_data[city] = data
        
        # Store in database
        self.stdout.write(f"\n[2] Storing {len(city_data)} cities in database...")
        saved_count = 0
        
        for city_name, aqi_data in city_data.items():
            try:
                station = Station.objects.get(city=city_name)
                
                # Determine source (CPCB or OpenAQ)
                source = 'cpcb' if aqi_data.get('source') == 'CPCB/WAQI' else 'openaq'
                
                # Create AQI record
                record, created = AQIRecord.objects.get_or_create(
                    station=station,
                    timestamp=aqi_data['timestamp'],
                    defaults={
                        'aqi_value': aqi_data.get('aqi_value', 0),
                        'pm25': aqi_data.get('pm25'),
                        'pm10': aqi_data.get('pm10'),
                        'no2': aqi_data.get('no2'),
                        'so2': aqi_data.get('so2'),
                        'co': aqi_data.get('co'),
                        'data_source': source,
                    }
                )
                
                if created:
                    saved_count += 1
                    status = "NEW"
                else:
                    status = "EXISTS"
                
                aqi_val = aqi_data.get('aqi_value', 'N/A')
                self.stdout.write(
                    self.style.SUCCESS(f"  [{status}] {city_name}: AQI={aqi_val} (PM2.5={aqi_data.get('pm25', 'N/A')}")
                )
                
            except Station.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f"  [ERROR] Station not found: {city_name}")
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f"  [ERROR] {city_name}: {str(e)}")
                )
        
        self.stdout.write("\n" + "=" * 60)
        self.stdout.write(self.style.SUCCESS(f"[OK] Saved {saved_count} new AQI records"))
        self.stdout.write(f"Running again in 1 hour (automated via APScheduler)")
        self.stdout.write("=" * 60 + "\n")
