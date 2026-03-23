"""
Refund Policy — AI Feature (No-Show integration).
Tiers:
  > 60 min before departure  → 100%
  30–60 min before           →  75%
  15–30 min before           →  50%
  < 15 min / no-show         →   0%
  Trip cancelled by operator → 100% (auto, all passengers)
"""
from django.utils import timezone
from datetime import timedelta


def calculate_refund(booking):
    """
    Returns (refund_percent: int, reason: str).
    """
    now        = timezone.now()
    departure  = booking.trip.departure_time
    minutes_to = (departure - now).total_seconds() / 60

    if booking.trip.status == 'cancelled':
        return 100, 'Trip cancelled by Super Metro — full refund.'

    if minutes_to > 60:
        return 100, f'Cancelled {int(minutes_to)} min before departure — full refund.'
    elif minutes_to > 30:
        return 75, f'Cancelled {int(minutes_to)} min before departure — 75% refund.'
    elif minutes_to > 15:
        return 50, f'Cancelled {int(minutes_to)} min before departure — 50% refund.'
    else:
        return 0, f'Cancelled less than 15 min before departure (or no-show) — no refund.'
