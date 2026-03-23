"""
AI Feature #5 — Fraud & Anomaly Detection
Uses rule-based checks as a stand-in for the Isolation Forest model.
Replace the rule logic with your trained model inference in production.
"""
from django.utils import timezone
from datetime import timedelta


def check_fraud(booking, request=None):
    """
    Check if a QR scan is fraudulent.
    Returns {'is_fraud': bool, 'reason': str}
    """
    # Rule 1: QR already scanned (duplicate use)
    if booking.qr_scanned:
        minutes_ago = None
        if booking.qr_scanned_at:
            minutes_ago = (timezone.now() - booking.qr_scanned_at).seconds // 60
        return {
            'is_fraud': True,
            'reason': f'QR code already scanned {minutes_ago} minutes ago on another bus.'
        }

    # Rule 2: Booking is not confirmed
    if booking.status != 'confirmed':
        return {
            'is_fraud': True,
            'reason': f'Booking status is {booking.status}, not confirmed.'
        }

    # Rule 3: Trip already departed more than 30 minutes ago
    if booking.trip.departure_time:
        late_threshold = booking.trip.departure_time + timedelta(minutes=30)
        if timezone.now() > late_threshold and not booking.trip.status == 'en_route':
            return {
                'is_fraud': True,
                'reason': 'Trip has already departed. This QR is expired.'
            }

    # Rule 4: Velocity check — same passenger scanned 3+ times in 10 minutes
    from bookings.models import Booking
    recent_scans = Booking.objects.filter(
        passenger=booking.passenger,
        qr_scanned=True,
        qr_scanned_at__gte=timezone.now() - timedelta(minutes=10)
    ).count()
    if recent_scans >= 3:
        return {
            'is_fraud': True,
            'reason': f'Velocity alert: passenger scanned {recent_scans} QR codes in the last 10 minutes.'
        }

    return {'is_fraud': False, 'reason': ''}
