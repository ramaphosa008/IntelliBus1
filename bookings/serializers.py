from rest_framework import serializers
from .models import Route, Bus, Trip, Seat, Booking, Payment


class RouteSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Route
        fields = ['id', 'name', 'origin', 'destination', 'distance_km', 'base_fare', 'is_scheduled']


class BusSerializer(serializers.ModelSerializer):
    health_percent = serializers.ReadOnlyField()

    class Meta:
        model  = Bus
        fields = ['id', 'plate_number', 'capacity', 'status', 'health_percent',
                  'maintenance_risk_score']


class SeatSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Seat
        fields = ['id', 'seat_number', 'is_booked', 'is_ai_recommended']


class TripSerializer(serializers.ModelSerializer):
    route              = RouteSerializer(read_only=True)
    bus                = BusSerializer(read_only=True)
    seats              = SeatSerializer(many=True, read_only=True)
    fare               = serializers.ReadOnlyField()
    occupancy_percent  = serializers.ReadOnlyField()
    predicted_arrival  = serializers.ReadOnlyField()

    class Meta:
        model  = Trip
        fields = [
            'id', 'route', 'bus', 'departure_time', 'arrival_time',
            'available_seats', 'status', 'fare', 'occupancy_percent',
            'predicted_delay_minutes', 'predicted_arrival', 'seats',
        ]


class TripListSerializer(serializers.ModelSerializer):
    """Lighter serializer for lists (no seats)."""
    route             = RouteSerializer(read_only=True)
    fare              = serializers.ReadOnlyField()
    occupancy_percent = serializers.ReadOnlyField()

    class Meta:
        model  = Trip
        fields = [
            'id', 'route', 'departure_time', 'available_seats',
            'status', 'fare', 'occupancy_percent', 'predicted_delay_minutes',
        ]


class BookingSerializer(serializers.ModelSerializer):
    trip    = TripListSerializer(read_only=True)
    seat    = SeatSerializer(read_only=True)
    trip_id = serializers.PrimaryKeyRelatedField(
        queryset=Trip.objects.all(), source='trip', write_only=True
    )
    seat_id = serializers.PrimaryKeyRelatedField(
        queryset=Seat.objects.all(), source='seat', write_only=True, required=False
    )
    booking_ref = serializers.ReadOnlyField()

    class Meta:
        model  = Booking
        fields = [
            'id', 'booking_ref', 'trip', 'trip_id', 'seat', 'seat_id',
            'status', 'qr_code', 'qr_scanned', 'ai_no_show_prob',
            'reschedule_count', 'created_at',
        ]
        read_only_fields = ['status', 'qr_code', 'qr_scanned', 'created_at']


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Payment
        fields = ['id', 'booking', 'amount', 'phone', 'mpesa_code', 'status', 'created_at']
        read_only_fields = ['mpesa_code', 'status', 'created_at']
