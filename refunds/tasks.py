"""
Celery tasks for refund processing.
"""
from celery import shared_task
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_cancellation_refund(self, booking_id):
    """
    Cancel a booking and initiate M-Pesa B2C refund if applicable.
    """
    from bookings.models import Booking
    from .models import Refund
    from .policy import calculate_refund

    try:
        booking = Booking.objects.select_related(
            'trip', 'payment'
        ).get(id=booking_id)
    except Booking.DoesNotExist:
        logger.error(f'Booking {booking_id} not found.')
        return

    if booking.status != 'confirmed':
        logger.warning(f'Booking {booking_id} is not confirmed. Skipping.')
        return

    # Calculate refund amount
    refund_pct, reason = calculate_refund(booking)
    payment = getattr(booking, 'payment', None)
    paid_amount = float(payment.amount) if payment else 0
    refund_amount = round((refund_pct / 100) * paid_amount, 2)

    # Mark booking as cancelled
    booking.status       = 'cancelled'
    booking.cancelled_at = timezone.now()
    booking.save()

    # Free the seat
    if booking.seat:
        booking.seat.is_booked = False
        booking.seat.save()

    # Restore seat count
    booking.trip.available_seats += 1
    booking.trip.save()

    # Create refund record
    phone = (payment.phone if payment else None) or booking.passenger.phone or ''
    refund = Refund.objects.create(
        booking=booking,
        amount=refund_amount,
        refund_percent=refund_pct,
        phone=phone,
        reason=reason,
        status='pending' if refund_amount > 0 else 'completed',
    )

    logger.info(f'Refund created: {refund} — {reason}')

    # Trigger M-Pesa B2C if there's money to refund
    if refund_amount > 0 and phone:
        send_mpesa_b2c_refund.delay(refund.id)

    # Send SMS notification
    from notifications.tasks import send_sms
    sms_msg = (
        f'Super Metro: Booking {booking.booking_ref} cancelled. '
        f'{reason} '
        f'{"KES " + str(int(refund_amount)) + " will be sent to your M-Pesa." if refund_amount > 0 else "No refund applicable."}'
    )
    if phone:
        send_sms.delay(phone, sms_msg)


@shared_task(bind=True, max_retries=3)
def send_mpesa_b2c_refund(self, refund_id):
    """
    Send M-Pesa B2C payment for a refund.
    """
    from .models import Refund
    from .mpesa import initiate_b2c

    try:
        refund = Refund.objects.select_related('booking__passenger').get(id=refund_id)
    except Refund.DoesNotExist:
        return

    refund.status = 'processing'
    refund.save()

    result = initiate_b2c(
        phone=refund.phone,
        amount=int(refund.amount),
        remarks=f'Refund for {refund.booking.booking_ref}',
        occasion=f'SuperMetro Refund {refund.id}',
    )

    if result.get('ResponseCode') == '0':
        refund.conversation_id = result.get('ConversationID', '')
        refund.save()
        logger.info(f'B2C initiated for refund {refund.id}: {result}')
    else:
        refund.status = 'failed'
        refund.save()
        logger.error(f'B2C failed for refund {refund.id}: {result}')
        raise self.retry(countdown=60)


@shared_task
def process_trip_cancellation_refunds(trip_id):
    """
    Admin cancels entire trip → auto-refund all passengers 100%.
    """
    from bookings.models import Trip, Booking

    try:
        trip = Trip.objects.get(id=trip_id)
    except Trip.DoesNotExist:
        return

    trip.status = 'cancelled'
    trip.save()

    confirmed_bookings = Booking.objects.filter(trip=trip, status='confirmed')
    for booking in confirmed_bookings:
        process_cancellation_refund.delay(booking.id)

    logger.info(f'Trip {trip_id} cancelled — {confirmed_bookings.count()} refunds queued.')
