from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import StationViewSet, AQIRecordViewSet, predict_api, latest_aqi, aqi_history

router = DefaultRouter()
router.register(r'stations', StationViewSet, basename='station')
router.register(r'records', AQIRecordViewSet, basename='record')

urlpatterns = [
    path('', include(router.urls)),
    path('predict/', predict_api, name='api_predict'),
    path('aqi/latest/', latest_aqi, name='api_latest'),
    path('aqi/history/', aqi_history, name='api_history'),
]
