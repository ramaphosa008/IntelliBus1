from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db import transaction

from .models import Route, Trip, Seat, Booking, Payment


def home(request):
    if not request.user.is_authenticated:
        return redirect('auth:login')

    upcoming = []
    if request.user.is_authenticated:
        upcoming = Booking.objects.filter(
            passenger=request.user,
            status='confirmed',
            trip__departure_time__gte=timezone.now()
        ).select_related('trip__route', 'seat').order_by('trip__departure_time')[:5]

    context = {
        'upcoming': upcoming,
        'routes':   Route.objects.filter(is_active=True),
        'page':     'home',
    }
    return render(request, 'passenger/home.html', context)


@login_required
def search_trips(request):
    trips  = []
    routes = Route.objects.filter(is_active=True)

    origin = request.GET.get('origin', '')
    dest   = request.GET.get('destination', '')
    date   = request.GET.get('date', timezone.now().date().isoformat())

    if origin or dest:
        trips = Trip.objects.filter(
            status='scheduled',
            departure_time__date=date,
            departure_time__gte=timezone.now(),
        ).select_related('route', 'bus').order_by('departure_time')

        if origin: trips = trips.filter(route__origin__icontains=origin)
        if dest:   trips = trips.filter(route__destination__icontains=dest)

    context = {
        'trips':  trips,
        'routes': routes,
        'origin': origin,
        'dest':   dest,
        'date':   date,
        'page':   'search',
    }
    return render(request, 'passenger/search.html', context)


@login_required
def book_trip(request, trip_id):
    trip  = get_object_or_404(Trip, id=trip_id, status='scheduled')
    seats = trip.seats.all().order_by('seat_number')

    if request.method == 'POST':
        seat_id = request.POST.get('seat_id')
        phone   = request.POST.get('phone', request.user.phone or '')

        seat = None
        if seat_id:
            seat = get_object_or_404(Seat, id=seat_id, trip=trip, is_booked=False)

        with transaction.atomic():
            booking = Booking.objects.create(
                passenger=request.user,
                trip=trip,
                seat=seat,
            )
            if seat:
                seat.is_booked = True
                seat.save()
            trip.available_seats = max(0, trip.available_seats - 1)
            trip.save()
            booking.generate_qr()
            booking.save()

            Payment.objects.create(
                booking=booking,
                amount=trip.fare + 5,  # +5 booking fee
                phone=phone,
                status='pending',
            )

        messages.success(request, f'Booking {booking.booking_ref} created! Complete payment below.')
        return redirect('passenger:confirm', booking_id=booking.id)

    context = {
        'trip':  trip,
        'seats': seats,
        'page':  'book',
    }
    return render(request, 'passenger/book.html', context)


@login_required
def confirm_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, passenger=request.user)
    context = {
        'booking': booking,
        'page':    'confirm',
    }
    return render(request, 'passenger/confirm.html', context)


@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(
        passenger=request.user
    ).select_related('trip__route', 'seat').order_by('-created_at')
    context = {'bookings': bookings, 'page': 'bookings'}
    return render(request, 'passenger/bookings.html', context)


@login_required
def track_trip(request, trip_id):
    trip = get_object_or_404(Trip, id=trip_id)
    context = {'trip': trip, 'page': 'track'}
    return render(request, 'passenger/track.html', context)


@login_required
def request_refund(request, booking_id):
    from refunds.tasks import process_cancellation_refund
    booking = get_object_or_404(Booking, id=booking_id, passenger=request.user)

    if request.method == 'POST':
        if booking.status != 'confirmed':
            messages.error(request, 'This booking cannot be cancelled.')
        else:
            process_cancellation_refund.delay(booking.id)
            messages.success(request, 'Cancellation submitted. Refund will arrive on M-Pesa shortly.')
            return redirect('passenger:bookings')

    context = {'booking': booking, 'page': 'refund'}
    return render(request, 'passenger/refund.html', context)


@login_required
def chatbot(request):
    return render(request, 'passenger/chatbot.html', {'page': 'chatbot'})
