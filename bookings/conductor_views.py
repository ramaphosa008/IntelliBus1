from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.db.models import F, ExpressionWrapper, IntegerField

from .models import Trip, Booking
from .fraud import check_fraud


def conductor_required(view_func):
    """Decorator: user must be authenticated and have conductor or admin role."""
    from functools import wraps
    from django.shortcuts import redirect

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('auth:login')
        if request.user.role not in ('conductor', 'admin') and not request.user.is_staff:
            return redirect('passenger:home')
        return view_func(request, *args, **kwargs)
    return wrapper


@conductor_required
def conductor_home(request):
    today = timezone.localdate()
    today_trips = Trip.objects.filter(
        departure_time__date=today,
        bus__driver=request.user
    ).annotate(
        booked_seats=ExpressionWrapper(
            F('bus__capacity') - F('available_seats'),
            output_field=IntegerField()
        )
    ).select_related('bus', 'route')

    return render(request, 'conductor/home.html', {'today_trips': today_trips})


@conductor_required
def scan_ticket(request):
    result = None

    if request.method == 'POST':
        booking_ref = request.POST.get('booking_ref', '').strip()
        # Strip "BK-" prefix if present
        booking_id  = booking_ref.replace('BK-', '').lstrip('0') or '0'

        try:
            booking     = Booking.objects.select_related('passenger', 'trip', 'seat').get(id=int(booking_id))
            fraud_check = check_fraud(booking, request)

            if fraud_check['is_fraud']:
                result = {'status': 'fraud', 'reason': fraud_check['reason'], 'booking': booking}
            else:
                booking.qr_scanned    = True
                booking.qr_scanned_at = timezone.now()
                booking.save()
                result = {'status': 'valid', 'booking': booking}
        except (Booking.DoesNotExist, ValueError):
            result = {'status': 'not_found', 'booking_ref': booking_ref}

    context = {'result': result, 'page': 'scan'}
    return render(request, 'conductor/scan.html', context)


@conductor_required
def manifest(request):
    trip_id = request.GET.get('trip')
    trip    = None
    bookings = []

    today_trips = Trip.objects.filter(
        bus__driver=request.user,
        departure_time__date=timezone.now().date(),
    ).select_related('route')

    if trip_id:
        trip = get_object_or_404(Trip, id=trip_id)
        bookings = Booking.objects.filter(
            trip=trip
        ).select_related('passenger', 'seat').order_by('seat__seat_number')

    context = {
        'trip':        trip,
        'bookings':    bookings,
        'today_trips': today_trips,
        'page':        'manifest',
    }
    return render(request, 'conductor/manifest.html', context)


@conductor_required
def fraud_alerts(request):
    # Flagged bookings: scanned more than once (same QR used twice pattern)
    from django.db.models import Count
    recent_frauds = Booking.objects.filter(
        status='confirmed',
        qr_scanned=True,
    ).select_related('passenger', 'trip__route').order_by('-qr_scanned_at')[:20]

    context = {
        'recent_frauds': recent_frauds,
        'page': 'fraud',
    }
    return render(request, 'conductor/fraud.html', context)
