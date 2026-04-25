from django.contrib import admin
from .models import Station, AQIRecord, PredictionResult, UserProfile, MLModelLog


@admin.register(Station)
class StationAdmin(admin.ModelAdmin):
    list_display = ['name', 'city', 'state', 'is_active']
    list_filter = ['state', 'is_active']
    search_fields = ['name', 'city']


@admin.register(AQIRecord)
class AQIRecordAdmin(admin.ModelAdmin):
    list_display = ['station', 'aqi_value', 'category', 'timestamp']
    list_filter = ['category', 'station__city']
    search_fields = ['station__city']
    date_hierarchy = 'timestamp'


@admin.register(PredictionResult)
class PredictionResultAdmin(admin.ModelAdmin):
    list_display = ['predicted_aqi', 'predicted_category', 'input_pm25', 'input_pm10', 'predicted_at']
    list_filter = ['predicted_category']
    date_hierarchy = 'predicted_at'


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'city', 'email_alerts']


@admin.register(MLModelLog)
class MLModelLogAdmin(admin.ModelAdmin):
    list_display = ['version', 'rmse', 'mae', 'r2_score', 'trained_at', 'is_active']
