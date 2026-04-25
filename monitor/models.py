"""
AQMPS Models
Air Quality Monitoring and Prediction System
Ayushi Prajapati | 245810694042 | MCA Sem IV | GTU
"""
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Station(models.Model):
    """Monitoring station model"""
    name = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    latitude = models.FloatField()
    longitude = models.FloatField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['city', 'name']

    def __str__(self):
        return f"{self.name} - {self.city}"

    def latest_aqi(self):
        record = self.aqirecord_set.order_by('-timestamp').first()
        return record.aqi_value if record else None

    def latest_category(self):
        record = self.aqirecord_set.order_by('-timestamp').first()
        return record.category if record else 'Unknown'


AQI_CATEGORIES = [
    ('Good', 'Good'),
    ('Satisfactory', 'Satisfactory'),
    ('Moderate', 'Moderate'),
    ('Poor', 'Poor'),
    ('Very Poor', 'Very Poor'),
    ('Severe', 'Severe'),
]


def get_aqi_category(aqi):
    if aqi <= 50:
        return 'Good'
    elif aqi <= 100:
        return 'Satisfactory'
    elif aqi <= 200:
        return 'Moderate'
    elif aqi <= 300:
        return 'Poor'
    elif aqi <= 400:
        return 'Very Poor'
    else:
        return 'Severe'


def get_aqi_color(category):
    colors = {
        'Good': '#00b050',
        'Satisfactory': '#92d050',
        'Moderate': '#ffff00',
        'Poor': '#ff9900',
        'Very Poor': '#ff0000',
        'Severe': '#c00000',
    }
    return colors.get(category, '#cccccc')


class AQIRecord(models.Model):
    """AQI measurement record"""
    DATA_SOURCES = [
        ('seeded', 'Seeded (Sample Data)'),
        ('cpcb', 'CPCB (Live)'),
        ('openaq', 'OpenAQ (Live)'),
    ]
    
    station = models.ForeignKey(Station, on_delete=models.CASCADE)
    timestamp = models.DateTimeField(default=timezone.now)
    aqi_value = models.FloatField()
    pm25 = models.FloatField(null=True, blank=True)
    pm10 = models.FloatField(null=True, blank=True)
    no2 = models.FloatField(null=True, blank=True)
    so2 = models.FloatField(null=True, blank=True)
    co = models.FloatField(null=True, blank=True)
    o3 = models.FloatField(null=True, blank=True)
    category = models.CharField(max_length=30, choices=AQI_CATEGORIES, default='Moderate')
    data_source = models.CharField(max_length=20, choices=DATA_SOURCES, default='seeded')

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.station.city} | AQI {self.aqi_value} | {self.timestamp.strftime('%d-%m-%Y %H:%M')}"

    def save(self, *args, **kwargs):
        self.category = get_aqi_category(self.aqi_value)
        super().save(*args, **kwargs)


class PredictionResult(models.Model):
    """ML prediction result"""
    station = models.ForeignKey(Station, on_delete=models.CASCADE, null=True, blank=True)
    predicted_aqi = models.FloatField()
    predicted_category = models.CharField(max_length=30, default='Moderate')
    predicted_at = models.DateTimeField(default=timezone.now)
    input_pm25 = models.FloatField()
    input_pm10 = models.FloatField()
    input_no2 = models.FloatField(default=0)
    input_so2 = models.FloatField(default=0)
    input_co = models.FloatField(default=0)
    model_version = models.CharField(max_length=20, default='v1.0')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-predicted_at']

    def __str__(self):
        return f"Prediction: AQI {self.predicted_aqi:.1f} ({self.predicted_category}) at {self.predicted_at.strftime('%d-%m-%Y %H:%M')}"

    def save(self, *args, **kwargs):
        self.predicted_category = get_aqi_category(self.predicted_aqi)
        super().save(*args, **kwargs)


class UserProfile(models.Model):
    """Extended user profile"""
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    city = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=15, blank=True)
    email_alerts = models.BooleanField(default=False)
    alert_threshold = models.FloatField(default=200)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Profile: {self.user.username}"


class MLModelLog(models.Model):
    """ML model version tracking"""
    version = models.CharField(max_length=20)
    rmse = models.FloatField(null=True, blank=True)
    mae = models.FloatField(null=True, blank=True)
    r2_score = models.FloatField(null=True, blank=True)
    trained_at = models.DateTimeField(default=timezone.now)
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-trained_at']

    def __str__(self):
        return f"Model {self.version} | RMSE={self.rmse} | R²={self.r2_score}"
