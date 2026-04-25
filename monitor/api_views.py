"""
AQMPS REST API Views — Django REST Framework
Ayushi Prajapati | 245810694042 | MCA Sem IV | GTU
"""
from rest_framework import serializers, viewsets, generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticatedOrReadOnly, AllowAny
from rest_framework.response import Response
from django.db.models import Avg

from .models import Station, AQIRecord, PredictionResult


# ─── Serializers ───────────────────────────────────────────────────────────

class StationSerializer(serializers.ModelSerializer):
    latest_aqi = serializers.SerializerMethodField()
    latest_category = serializers.SerializerMethodField()

    class Meta:
        model = Station
        fields = ['id', 'name', 'city', 'state', 'latitude', 'longitude',
                  'is_active', 'latest_aqi', 'latest_category']

    def get_latest_aqi(self, obj):
        return obj.latest_aqi()

    def get_latest_category(self, obj):
        return obj.latest_category()


class AQIRecordSerializer(serializers.ModelSerializer):
    city = serializers.CharField(source='station.city', read_only=True)

    class Meta:
        model = AQIRecord
        fields = ['id', 'station', 'city', 'timestamp', 'aqi_value',
                  'pm25', 'pm10', 'no2', 'so2', 'co', 'o3', 'category']


class PredictionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PredictionResult
        fields = ['id', 'station', 'predicted_aqi', 'predicted_category',
                  'predicted_at', 'input_pm25', 'input_pm10',
                  'input_no2', 'input_so2', 'input_co', 'model_version']


# ─── ViewSets ──────────────────────────────────────────────────────────────

class StationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Station.objects.filter(is_active=True)
    serializer_class = StationSerializer
    permission_classes = [AllowAny]


class AQIRecordViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AQIRecordSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = AQIRecord.objects.select_related('station').order_by('-timestamp')
        city = self.request.query_params.get('city')
        if city:
            qs = qs.filter(station__city__icontains=city)
        return qs[:100]


# ─── Prediction Endpoint ───────────────────────────────────────────────────

@api_view(['POST'])
@permission_classes([AllowAny])
def predict_api(request):
    """
    POST /api/predict/
    Body: { pm25, pm10, no2, so2, co }
    Returns: { predicted_aqi, category, model_version }
    """
    try:
        pm25 = float(request.data.get('pm25', 0))
        pm10 = float(request.data.get('pm10', 0))
        no2 = float(request.data.get('no2', 0))
        so2 = float(request.data.get('so2', 0))
        co = float(request.data.get('co', 0))
    except (TypeError, ValueError):
        return Response({'error': 'Invalid numeric input.'}, status=status.HTTP_400_BAD_REQUEST)

    if pm25 < 0 or pm10 < 0:
        return Response({'error': 'PM2.5 and PM10 must be >= 0.'}, status=status.HTTP_400_BAD_REQUEST)

    from ml_model.ml_engine import predict_aqi
    from .models import get_aqi_category

    predicted = predict_aqi(pm25, pm10, no2, so2, co)
    category = get_aqi_category(predicted)

    PredictionResult.objects.create(
        predicted_aqi=predicted,
        input_pm25=pm25,
        input_pm10=pm10,
        input_no2=no2,
        input_so2=so2,
        input_co=co,
        model_version='v1.0'
    )

    return Response({
        'predicted_aqi': predicted,
        'category': category,
        'model_version': 'v1.0',
        'input': {'pm25': pm25, 'pm10': pm10, 'no2': no2, 'so2': so2, 'co': co}
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def latest_aqi(request):
    """GET /api/aqi/latest/?city=X"""
    city = request.query_params.get('city', '')
    if not city:
        return Response({'error': 'city parameter required'}, status=400)

    record = AQIRecord.objects.filter(
        station__city__icontains=city
    ).order_by('-timestamp').first()

    if not record:
        return Response({'error': f'No data found for city: {city}'}, status=404)

    return Response(AQIRecordSerializer(record).data)


@api_view(['GET'])
@permission_classes([AllowAny])
def aqi_history(request):
    """GET /api/aqi/history/?city=X"""
    city = request.query_params.get('city', '')
    records = AQIRecord.objects.select_related('station').order_by('-timestamp')
    if city:
        records = records.filter(station__city__icontains=city)
    records = records[:50]
    return Response(AQIRecordSerializer(records, many=True).data)
