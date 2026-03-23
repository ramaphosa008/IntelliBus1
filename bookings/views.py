from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from django.utils import timezone
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction

from .models import Route, Trip, Seat, Booking, Payment
from .serializers import (
    RouteSerializer, TripSerializer, TripListSerializer,
    SeatSerializer, BookingSerializer, PaymentSerializer
)


# ── API ViewSets ──────────────────────────────────────────────────────────────

class RouteViewSet(viewsets.ReadOnlyModelViewSet):
    queryset           = Route.objects.filter(is_active=True)
    serializer_class   = RouteSerializer
    permission_classes = [permissions.AllowAny]


class TripViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = Trip.objects.filter(
            departure_time__gte=timezone.now()
        ).select_related('route', 'bus').prefetch_related('seats')

        route_id = self.request.query_params.get('route')
        date     = self.request.query_params.get('date')
        origin   = self.request.query_params.get('origin')
        dest     = self.request.query_params.get('destination')

        if route_id: qs = qs.filter(route_id=route_id)
        if date:     qs = qs.filter(departure_time__date=date)
        if origin:   qs = qs.filter(route__origin__icontains=origin)
        if dest:     qs = qs.filter(route__destination__icontains=dest)

        return qs.order_by('departure_time')

    def get_serializer_class(self):
        if self.action == 'list':
            return TripListSerializer
        return TripSerializer


class SeatViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class   = SeatSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        trip_id = self.request.query_params.get('trip')
        qs = Seat.objects.all()
        if trip_id:
            qs = qs.filter(trip_id=trip_id)
        return qs.order_by('seat_number')


class BookingViewSet(viewsets.ModelViewSet):
    serializer_class   = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(
            passenger=self.request.user
        ).select_related('trip__route', 'seat').order_by('-created_at')

    @transaction.atomic
    def perform_create(self, serializer):
        trip = serializer.validated_data['trip']
        seat = serializer.validated_data.get('seat')

        if seat and seat.is_booked:
            raise ValidationError({'seat': 'This seat is already booked.'})
        if trip.available_seats <= 0:
            raise ValidationError({'trip': 'This trip is fully booked.'})

        booking = serializer.save(passenger=self.request.user)

        if seat:
            seat.is_booked = True
            seat.save()

        trip.available_seats = max(0, trip.available_seats - 1)
        trip.save()

        booking.generate_qr()
        booking.save()

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        from refunds.tasks import process_cancellation_refund
        booking = self.get_object()
        if booking.status != 'confirmed':
            return Response(
                {'error': 'Only confirmed bookings can be cancelled.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        process_cancellation_refund.delay(booking.id)
        return Response({'message': 'Cancellation initiated. Refund processing via M-Pesa.'})

    @action(detail=True, methods=['post'])
    def scan_qr(self, request, pk=None):
        """Called by conductor app to validate a QR scan."""
        from .fraud import check_fraud
        booking = self.get_object()

        fraud_result = check_fraud(booking, request)
        if fraud_result['is_fraud']:
            return Response(
                {'fraud': True, 'reason': fraud_result['reason']},
                status=status.HTTP_400_BAD_REQUEST
            )

        booking.qr_scanned   = True
        booking.qr_scanned_at = timezone.now()
        booking.save()
        return Response({'valid': True, 'passenger': booking.passenger.get_full_name()})



