"""
AQMPS Views
Air Quality Monitoring and Prediction System
Ayushi Prajapati | 245810694042 | MCA Sem IV | GTU
"""
import io
import base64
import csv
import json
from datetime import datetime, timedelta

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse, HttpResponse
from django.db.models import Avg, Max, Min, Count

from .models import Station, AQIRecord, PredictionResult, UserProfile, MLModelLog, get_aqi_color
from .data_sources import CPCBDataSource, OpenAQDataSource
import math

# Try to import matplotlib, but don't fail if it's not available
try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    import numpy as np
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    plt = None
    mdates = None
    np = None


def chart_to_base64(fig):
    """Convert matplotlib figure to base64 string"""
    if not MATPLOTLIB_AVAILABLE or plt is None:
        return None
    buf = io.BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight', dpi=100,
                facecolor='#1a1a2e', edgecolor='none')
    buf.seek(0)
    encoded = base64.b64encode(buf.read()).decode('utf-8')
    plt.close(fig)
    return encoded


def get_aqi_badge_class(category):
    classes = {
        'Good': 'badge-good',
        'Satisfactory': 'badge-satisfactory',
        'Moderate': 'badge-moderate',
        'Poor': 'badge-poor',
        'Very Poor': 'badge-very-poor',
        'Severe': 'badge-severe',
    }
    return classes.get(category, 'badge-secondary')


def get_health_instructions(category):
    """Get health instructions and alert details based on AQI category"""
    instructions = {
        'Good': {
            'level': 'Good',
            'color': 'success',
            'icon': 'bi-check-circle',
            'alert': False,
            'title': 'Air Quality is Good',
            'description': 'You can enjoy outdoor activities freely.',
            'instructions': [
                'Outdoor air quality is satisfactory',
                'No restrictions on outdoor activities',
                'Ideal for running, cycling, or sports',
            ]
        },
        'Satisfactory': {
            'level': 'Satisfactory',
            'color': 'info',
            'icon': 'bi-info-circle',
            'alert': False,
            'title': 'Air Quality is Satisfactory',
            'description': 'Minor relaxation can be experienced by sensitive people.',
            'instructions': [
                'Outdoor air quality is acceptable',
                'Sensitive groups may experience slight issues',
                'Consider limiting intense outdoor activities if sensitive',
            ]
        },
        'Moderate': {
            'level': 'Moderate',
            'color': 'warning',
            'icon': 'bi-exclamation-circle',
            'alert': True,
            'title': 'Air Quality is Moderate',
            'description': 'Members of sensitive groups may experience health effects.',
            'instructions': [
                'Reduce prolonged or heavy outdoor exertion',
                'Children, elderly, and people with respiratory issues should limit outdoor activities',
                'Consider wearing N95 masks if outdoor activities are necessary',
                'Keep a rescue inhaler available if you have asthma',
            ]
        },
        'Poor': {
            'level': 'Poor',
            'color': 'danger',
            'icon': 'bi-exclamation-triangle-fill',
            'alert': True,
            'title': 'Air Quality is Poor',
            'description': 'Members of healthy groups begin to experience health effects.',
            'instructions': [
                'Avoid outdoor activities, especially strenuous ones',
                'Wear N95/N99 masks if you must go outside',
                'Keep indoor air clean with air purifiers',
                'Increase water intake and consume antioxidant-rich foods',
                'Seek immediate medical help if experiencing severe symptoms',
                'Consider staying indoors as much as possible',
            ]
        },
        'Very Poor': {
            'level': 'Very Poor',
            'color': 'danger',
            'icon': 'bi-exclamation-triangle-fill',
            'alert': True,
            'title': 'Air Quality is Very Poor',
            'description': 'Serious health effects on the general population.',
            'instructions': [
                'AVOID all outdoor activities',
                'Wear N99 or P100 masks if moving outside',
                'Keep windows and doors closed',
                'Use indoor air purifiers and HEPA filters',
                'Increase indoor air exchange by using AC with recirculation',
                'Stay indoors as much as possible',
                'Consult a doctor if experiencing respiratory distress',
                'Avoid strenuous activities even indoors',
            ]
        },
        'Severe': {
            'level': 'Severe',
            'color': 'danger',
            'icon': 'bi-exclamation-triangle-fill',
            'alert': True,
            'title': 'Air Quality is Severe - Health Alert',
            'description': 'Severe health hazard - the entire population is at risk.',
            'instructions': [
                'STAY INDOORS - Avoid all outdoor activities',
                'Use N99 or P100 masks if you MUST go outside (extremely harmful)',
                'Keep all doors and windows completely sealed',
                'Use air purifiers with HEPA and activated carbon filters',
                'Avoid opening windows even briefly',
                'Limit physical activity to absolute minimum',
                'Consume plenty of fluids and nutritious food',
                'SEEK MEDICAL ATTENTION if experiencing any respiratory issues',
                'Consider wearing masks indoors as well',
            ]
        }
    }
    return instructions.get(category, instructions['Moderate'])


def fetch_live_city_data(city_name):
    """Fetch live pollutant and AQI data for a city, preferring CPCB then OpenAQ."""
    if not city_name:
        return None

    cpcb = CPCBDataSource()
    data = cpcb.fetch_city_aqi(city_name)
    if data and data.get('aqi_value') is not None:
        return data

    openaq = OpenAQDataSource()
    return openaq.fetch_city_aqi(city_name)


def forecast_next_two_hours(pm25, pm10, no2, so2, co):
    """Generate a simple 2-hour AQI forecast from pollutant values."""
    from ml_model.ml_engine import predict_aqi
    from .models import get_aqi_category

    valid_values = [v for v in [pm25, pm10, no2, so2, co] if v is not None]
    if not valid_values:
        return []

    # Trend based on current pollutant loading: positive = worsening, negative = improving
    trend = 0.0
    if pm25 is not None and pm25 > 0:
        trend += (pm25 - 35) / 35.0
    if pm10 is not None and pm10 > 0:
        trend += (pm10 - 60) / 60.0
    if no2 is not None and no2 > 0:
        trend += (no2 - 40) / 40.0
    if so2 is not None and so2 > 0:
        trend += (so2 - 20) / 20.0
    if co is not None and co > 0:
        trend += (co - 1.0) / 1.0

    trend = trend / 5.0
    forecast = []

    for hour in [1, 2]:
        multiplier = 1.0 + (trend * 0.04 * hour)
        pm25_h = max(0, min(500, pm25 * multiplier))
        pm10_h = max(0, min(600, pm10 * multiplier))
        no2_h = max(0, min(200, no2 * multiplier))
        so2_h = max(0, min(100, so2 * multiplier))
        co_h = max(0, min(20, co * multiplier))

        aqi_pred = predict_aqi(pm25_h, pm10_h, no2_h, so2_h, co_h)
        forecast.append({
            'hour': hour,
            'time': (timezone.now() + timedelta(hours=hour)).strftime('%H:%M'),
            'aqi': aqi_pred,
            'category': get_aqi_category(aqi_pred),
            'pm25': round(pm25_h, 1),
            'pm10': round(pm10_h, 1),
            'no2': round(no2_h, 1),
            'so2': round(so2_h, 1),
            'co': round(co_h, 2),
        })

    return forecast


# ─────────────────────────────────────────────
# Dashboard
# ─────────────────────────────────────────────

def dashboard(request):
    stations = Station.objects.filter(is_active=True)
    station_data = []

    for station in stations:
        latest = station.aqirecord_set.order_by('-timestamp').first()
        if latest:
            station_data.append({
                'station': station,
                'record': latest,
                'color': get_aqi_color(latest.category),
                'badge': get_aqi_badge_class(latest.category),
            })

    # Stats
    total_stations = stations.count()
    total_records = AQIRecord.objects.count()
    avg_aqi = AQIRecord.objects.aggregate(Avg('aqi_value'))['aqi_value__avg'] or 0
    severe_count = AQIRecord.objects.filter(
        category__in=['Poor', 'Very Poor', 'Severe'],
        timestamp__gte=timezone.now() - timedelta(hours=24)
    ).count()

    # Recent predictions
    recent_predictions = PredictionResult.objects.order_by('-predicted_at')[:5]

    # Get worst AQI category across all stations for health alert
    worst_category = 'Good'
    
    # Check categories from existing station_data (already fetched above)
    if station_data:
        categories_order = ['Severe', 'Very Poor', 'Poor', 'Moderate', 'Satisfactory', 'Good']
        for category in categories_order:
            for item in station_data:
                if item['record'].category == category:
                    worst_category = category
                    break
            if worst_category != 'Good':
                break
    
    health_alert = get_health_instructions(worst_category)

    context = {
        'station_data': station_data,
        'total_stations': total_stations,
        'total_records': total_records,
        'avg_aqi': round(avg_aqi, 1),
        'severe_count': severe_count,
        'recent_predictions': recent_predictions,
        'health_alert': health_alert,
        'page_title': 'AQI Dashboard',
    }
    return render(request, 'monitor/dashboard.html', context)


# ─────────────────────────────────────────────
# City Detail
# ─────────────────────────────────────────────

def city_detail(request, city):
    stations = Station.objects.filter(city__iexact=city, is_active=True)
    if not stations.exists():
        messages.error(request, f"No stations found for city: {city}")
        return redirect('dashboard')

    station = stations.first()
    records = AQIRecord.objects.filter(
        station__city__iexact=city
    ).order_by('-timestamp')[:168]  # last 7 days hourly

    # AQI Trend Chart
    trend_chart = None
    if records and MATPLOTLIB_AVAILABLE:
        dates = [r.timestamp for r in reversed(list(records))]
        aqi_vals = [r.aqi_value for r in reversed(list(records))]

        try:
            fig, ax = plt.subplots(figsize=(10, 4))
            fig.patch.set_facecolor('#1a1a2e')
            ax.set_facecolor('#16213e')

            ax.plot(dates, aqi_vals, color='#00d4ff', linewidth=2, label='AQI')
            ax.fill_between(dates, aqi_vals, alpha=0.3, color='#00d4ff')

            # AQI threshold lines
            ax.axhline(y=50, color='#00b050', linestyle='--', alpha=0.5, linewidth=1, label='Good (50)')
            ax.axhline(y=100, color='#ffff00', linestyle='--', alpha=0.5, linewidth=1, label='Satisfactory (100)')
            ax.axhline(y=200, color='#ff9900', linestyle='--', alpha=0.5, linewidth=1, label='Moderate (200)')
            ax.axhline(y=300, color='#ff0000', linestyle='--', alpha=0.5, linewidth=1, label='Poor (300)')

            ax.set_xlabel('Date/Time', color='white', fontsize=10)
            ax.set_ylabel('AQI Value', color='white', fontsize=10)
            ax.set_title(f'AQI Trend — {city}', color='white', fontsize=13, fontweight='bold')
            ax.tick_params(colors='white')
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%d %b'))
            fig.autofmt_xdate()
            ax.legend(loc='upper right', fontsize=8, facecolor='#1a1a2e', labelcolor='white')
            ax.grid(axis='y', alpha=0.2, color='white')
            for spine in ax.spines.values():
                spine.set_edgecolor('#333')
            trend_chart = chart_to_base64(fig)
        except Exception as e:
            print(f"Error creating trend chart: {e}")

    # Pollutant Bar Chart
    pollutant_chart = None
    latest = records.first() if records else None
    if latest and MATPLOTLIB_AVAILABLE:
        pollutants = ['PM2.5', 'PM10', 'NO2', 'SO2', 'CO']
        values = [
            latest.pm25 or 0,
            latest.pm10 or 0,
            latest.no2 or 0,
            latest.so2 or 0,
            (latest.co or 0) * 10
        ]
        colors_bar = ['#ff6b6b', '#ffa07a', '#98d8c8', '#87ceeb', '#dda0dd']

        try:
            fig2, ax2 = plt.subplots(figsize=(8, 4))
            fig2.patch.set_facecolor('#1a1a2e')
            ax2.set_facecolor('#16213e')

            bars = ax2.bar(pollutants, values, color=colors_bar, width=0.5, edgecolor='white', linewidth=0.5)
            for bar, val in zip(bars, values):
                ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1,
                         f'{val:.1f}', ha='center', va='bottom', color='white', fontsize=9)

            ax2.set_title(f'Pollutant Levels — {city} (Latest)', color='white', fontsize=12, fontweight='bold')
            ax2.set_ylabel('Concentration (µg/m³)', color='white')
            ax2.tick_params(colors='white')
            ax2.grid(axis='y', alpha=0.2, color='white')
            for spine in ax2.spines.values():
                spine.set_edgecolor('#333')
            pollutant_chart = chart_to_base64(fig2)
        except Exception as e:
            print(f"Error creating pollutant chart: {e}")

    context = {
        'city': city,
        'station': station,
        'records': records[:10],
        'latest': latest,
        'trend_chart': trend_chart,
        'pollutant_chart': pollutant_chart,
        'color': get_aqi_color(latest.category) if latest else '#888',
        'badge': get_aqi_badge_class(latest.category) if latest else '',
        'page_title': f'AQI — {city}',
    }
    return render(request, 'monitor/city_detail.html', context)


# ─────────────────────────────────────────────
# Prediction
# ─────────────────────────────────────────────

def predict_view(request):
    result = None
    form_data = {}
    live_data = None
    forecast_hours = []

    if request.method == 'POST':
        action = request.POST.get('action', 'predict')
        city = request.POST.get('city', '').strip()

        try:
            pm25 = float(request.POST.get('pm25', 0) or 0)
            pm10 = float(request.POST.get('pm10', 0) or 0)
            no2 = float(request.POST.get('no2', 0) or 0)
            so2 = float(request.POST.get('so2', 0) or 0)
            co = float(request.POST.get('co', 0) or 0)

            if action == 'fetch_live' and not city:
                messages.error(request, "Select a city before fetching live data.")
            elif city and (action == 'fetch_live' or (action == 'predict' and pm25 == 0 and pm10 == 0)):
                live_data = fetch_live_city_data(city)
                if live_data:
                    pm25 = float(live_data.get('pm25') or 0)
                    pm10 = float(live_data.get('pm10') or 0)
                    no2 = float(live_data.get('no2') or 0)
                    so2 = float(live_data.get('so2') or 0)
                    co = float(live_data.get('co') or 0)
                else:
                    messages.warning(request, f"Could not fetch live data for {city}. Using manual values.")

            errors = []
            if pm25 < 0: errors.append("PM2.5 must be ≥ 0")
            if pm10 < 0: errors.append("PM10 must be ≥ 0")
            if no2 < 0: errors.append("NO2 must be ≥ 0")
            if so2 < 0: errors.append("SO2 must be ≥ 0")
            if co < 0: errors.append("CO must be ≥ 0")

            if errors:
                for e in errors:
                    messages.error(request, e)
            else:
                from ml_model.ml_engine import predict_aqi
                from .models import get_aqi_category, get_aqi_color

                predicted = predict_aqi(pm25, pm10, no2, so2, co)
                category = get_aqi_category(predicted)
                color = get_aqi_color(category)

                station = None
                if city:
                    station_qs = Station.objects.filter(city__iexact=city)
                    if station_qs.exists():
                        station = station_qs.first()

                PredictionResult.objects.create(
                    station=station,
                    predicted_aqi=predicted,
                    input_pm25=pm25,
                    input_pm10=pm10,
                    input_no2=no2,
                    input_so2=so2,
                    input_co=co,
                    model_version='v1.0',
                    user=request.user if request.user.is_authenticated else None
                )

                result = {
                    'aqi': predicted,
                    'category': category,
                    'color': color,
                    'badge': get_aqi_badge_class(category),
                    'pm25': pm25,
                    'pm10': pm10,
                    'no2': no2,
                    'so2': so2,
                    'co': co,
                }
                forecast_hours = forecast_next_two_hours(pm25, pm10, no2, so2, co)
                form_data = {
                    'pm25': pm25,
                    'pm10': pm10,
                    'no2': no2,
                    'so2': so2,
                    'co': co,
                    'city': city,
                }

                if action == 'fetch_live' and live_data:
                    messages.success(request, f"Live {city} data loaded and AQI predicted: {predicted} — {category}")
                else:
                    messages.success(request, f"Predicted AQI: {predicted} — {category}")

        except ValueError:
            messages.error(request, "Please enter valid numeric values.")

    stations = Station.objects.filter(is_active=True).values_list('city', flat=True).distinct()
    history = PredictionResult.objects.order_by('-predicted_at')[:10]

    context = {
        'result': result,
        'live_data': live_data,
        'forecast_hours': forecast_hours,
        'form_data': form_data,
        'stations': stations,
        'history': history,
        'page_title': 'AQI Prediction',
    }
    return render(request, 'monitor/predict.html', context)


# ─────────────────────────────────────────────
# Analytics / Visualizations
# ─────────────────────────────────────────────

def analytics(request):
    # 7-day forecast chart (last 7 days data + 7 day prediction simulation)
    records = AQIRecord.objects.filter(
        timestamp__gte=timezone.now() - timedelta(days=7)
    ).order_by('timestamp')

    # Trend by city
    cities = AQIRecord.objects.values_list('station__city', flat=True).distinct()[:6]
    city_avg = []
    for c in cities:
        avg = AQIRecord.objects.filter(
            station__city=c,
            timestamp__gte=timezone.now() - timedelta(days=30)
        ).aggregate(Avg('aqi_value'))['aqi_value__avg'] or 0
        city_avg.append((c, round(avg, 1)))

    # City comparison bar chart
    if city_avg:
        cnames = [x[0] for x in city_avg]
        cavgs = [x[1] for x in city_avg]
        bar_colors = []
        for v in cavgs:
            from .models import get_aqi_category
            cat = get_aqi_category(v)
            bar_colors.append(get_aqi_color(cat))

        fig3, ax3 = plt.subplots(figsize=(10, 5))
        fig3.patch.set_facecolor('#1a1a2e')
        ax3.set_facecolor('#16213e')
        bars = ax3.bar(cnames, cavgs, color=bar_colors, edgecolor='white', linewidth=0.5)
        for bar, val in zip(bars, cavgs):
            ax3.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1,
                     f'{val}', ha='center', va='bottom', color='white', fontsize=9, fontweight='bold')
        ax3.set_title('Average AQI by City (Last 30 Days)', color='white', fontsize=13, fontweight='bold')
        ax3.set_ylabel('Average AQI', color='white')
        ax3.tick_params(colors='white')
        ax3.grid(axis='y', alpha=0.2, color='white')
        for spine in ax3.spines.values():
            spine.set_edgecolor('#333')
        city_chart = chart_to_base64(fig3)
    else:
        city_chart = None

    # 7-day AQI forecast
    today = timezone.now().date()
    days = [(today - timedelta(days=6 + i)) for i in range(0, -14, -1)]
    day_avgs = []
    for d in days:
        avg = AQIRecord.objects.filter(
            timestamp__date=d
        ).aggregate(Avg('aqi_value'))['aqi_value__avg']
        day_avgs.append(avg)

    real_days = [days[i] for i in range(7) if day_avgs[i] is not None]
    real_vals = [day_avgs[i] for i in range(7) if day_avgs[i] is not None]

    # Simple forecast: last known value + small noise
    last_val = real_vals[-1] if real_vals else 150
    forecast_days = [today + timedelta(days=i + 1) for i in range(7)]
    forecast_vals = [max(0, last_val + np.random.normal(0, 10)) for _ in range(7)]

    if real_vals or forecast_vals:
        fig4, ax4 = plt.subplots(figsize=(10, 4))
        fig4.patch.set_facecolor('#1a1a2e')
        ax4.set_facecolor('#16213e')

        if real_vals:
            ax4.plot(real_days, real_vals, color='#00d4ff', linewidth=2,
                     marker='o', markersize=4, label='Historical AQI')
        ax4.plot(forecast_days, forecast_vals, color='#ff6b6b', linewidth=2,
                 linestyle='--', marker='s', markersize=4, label='7-Day Forecast')

        ax4.set_title('7-Day AQI Forecast', color='white', fontsize=13, fontweight='bold')
        ax4.set_ylabel('AQI', color='white')
        ax4.tick_params(colors='white')
        ax4.legend(facecolor='#1a1a2e', labelcolor='white', fontsize=9)
        ax4.grid(alpha=0.2, color='white')
        for spine in ax4.spines.values():
            spine.set_edgecolor('#333')
        forecast_chart = chart_to_base64(fig4)
    else:
        forecast_chart = None

    # Category distribution pie
    cat_counts = AQIRecord.objects.values('category').annotate(count=Count('id'))
    if cat_counts:
        cat_labels = [c['category'] for c in cat_counts]
        cat_vals = [c['count'] for c in cat_counts]
        cat_colors = [get_aqi_color(c) for c in cat_labels]

        fig5, ax5 = plt.subplots(figsize=(6, 5))
        fig5.patch.set_facecolor('#1a1a2e')
        ax5.set_facecolor('#1a1a2e')
        wedges, texts, autotexts = ax5.pie(
            cat_vals, labels=cat_labels, colors=cat_colors,
            autopct='%1.1f%%', startangle=90, textprops={'color': 'white', 'fontsize': 9}
        )
        for autotext in autotexts:
            autotext.set_color('white')
        ax5.set_title('AQI Category Distribution', color='white', fontsize=12, fontweight='bold')
        pie_chart = chart_to_base64(fig5)
    else:
        pie_chart = None

    context = {
        'city_chart': city_chart,
        'forecast_chart': forecast_chart,
        'pie_chart': pie_chart,
        'city_avg': city_avg,
        'page_title': 'Analytics & Visualizations',
    }
    return render(request, 'monitor/analytics.html', context)


# ─────────────────────────────────────────────
# Historical Data
# ─────────────────────────────────────────────

def history_view(request):
    city = request.GET.get('city', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')

    records = AQIRecord.objects.select_related('station').order_by('-timestamp')

    if city:
        records = records.filter(station__city__icontains=city)
    if date_from:
        records = records.filter(timestamp__date__gte=date_from)
    if date_to:
        records = records.filter(timestamp__date__lte=date_to)

    records = records[:200]
    cities = Station.objects.values_list('city', flat=True).distinct()

    context = {
        'records': records,
        'cities': cities,
        'city': city,
        'date_from': date_from,
        'date_to': date_to,
        'page_title': 'Historical AQI Data',
    }
    return render(request, 'monitor/history.html', context)


# ─────────────────────────────────────────────
# Authentication
# ─────────────────────────────────────────────

def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserProfile.objects.get_or_create(user=user)
            login(request, user)
            messages.success(request, f"Welcome, {user.username}! Your account has been created.")
            return redirect('dashboard')
        else:
            for field, errs in form.errors.items():
                for e in errs:
                    messages.error(request, f"{field}: {e}")
    else:
        form = UserCreationForm()

    return render(request, 'monitor/register.html', {'form': form, 'page_title': 'Register'})


# ─────────────────────────────────────────────
# CSV Upload (Admin)
# ─────────────────────────────────────────────

@login_required
def upload_csv(request):
    if not request.user.is_staff:
        messages.error(request, "Admin access required.")
        return redirect('dashboard')

    if request.method == 'POST':
        csv_file = request.FILES.get('csv_file')
        if not csv_file:
            messages.error(request, "Please select a CSV file.")
            return redirect('upload_csv')

        if not csv_file.name.endswith('.csv'):
            messages.error(request, "Only CSV files are allowed.")
            return redirect('upload_csv')

        try:
            decoded = csv_file.read().decode('utf-8')
            reader = csv.DictReader(io.StringIO(decoded))
            required = {'city', 'aqi_value'}
            if not required.issubset(set(reader.fieldnames or [])):
                messages.error(request, f"CSV must have columns: {required}")
                return redirect('upload_csv')

            imported, skipped = 0, 0
            for row in reader:
                city = row.get('city', '').strip()
                try:
                    aqi = float(row.get('aqi_value', 0))
                except:
                    skipped += 1
                    continue

                station, _ = Station.objects.get_or_create(
                    city=city,
                    defaults={'name': f'{city} Station', 'state': row.get('state', 'India'),
                              'latitude': 0, 'longitude': 0}
                )
                AQIRecord.objects.create(
                    station=station,
                    aqi_value=aqi,
                    pm25=float(row.get('pm25') or 0) if row.get('pm25') else None,
                    pm10=float(row.get('pm10') or 0) if row.get('pm10') else None,
                    no2=float(row.get('no2') or 0) if row.get('no2') else None,
                    so2=float(row.get('so2') or 0) if row.get('so2') else None,
                    co=float(row.get('co') or 0) if row.get('co') else None,
                )
                imported += 1

            messages.success(request, f"CSV imported: {imported} records added, {skipped} skipped.")
        except Exception as e:
            messages.error(request, f"Error processing CSV: {str(e)}")

        return redirect('upload_csv')

    return render(request, 'monitor/upload_csv.html', {'page_title': 'Import CSV Data'})


# ─────────────────────────────────────────────
# About
# ─────────────────────────────────────────────

def about(request):
    model_log = MLModelLog.objects.filter(is_active=True).first()
    context = {
        'model_log': model_log,
        'page_title': 'About AQMPS',
    }
    return render(request, 'monitor/about.html', context)
