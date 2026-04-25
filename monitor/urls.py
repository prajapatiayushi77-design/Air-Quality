from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('city/<str:city>/', views.city_detail, name='city_detail'),
    path('predict/', views.predict_view, name='predict'),
    path('analytics/', views.analytics, name='analytics'),
    path('history/', views.history_view, name='history'),
    path('register/', views.register_view, name='register'),
    path('upload-csv/', views.upload_csv, name='upload_csv'),
    path('about/', views.about, name='about'),
]
