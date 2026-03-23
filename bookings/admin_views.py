from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from django.utils import timezone
from django.db.models import Count, Sum, Avg

from .models import Route, Bus, Trip, Booking, Payment


def admin_required(view_func):
    from functools import wraps
    from django.shortcuts import redirect

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('auth:login')
        if not (request.user.is_staff or request.user.role == 'admin'):
            return redirect('passenger:home')
        return view_func(request, *args, **kwargs)
    return wrapper


@admin_required
def dashboard(request):
    today = timezone.now().date()

    total_bookings  = Booking.objects.filter(created_at__date=today).count()
    total_revenue   = Payment.objects.filter(
        status='completed', created_at__date=today
    ).aggregate(total=Sum('amount'))['total'] or 0
    active_buses    = Bus.objects.filter(status='active').count()
    fraud_count     = 0  # placeholder — wire up to your fraud log

    buses           = Bus.objects.select_related('route', 'driver').order_by('plate_number')

    context = {
        'total_bookings': total_bookings,
        'total_revenue':  total_revenue,
        'active_buses':   active_buses,
        'fraud_count':    fraud_count,
        'buses':          buses,
        'page':           'dashboard',
    }
    return render(request, 'admin_panel/dashboard.html', context)


@admin_required
def demand_forecast(request):
    # Aggregate bookings per hour for today
    from django.db.models.functions import TruncHour
    hourly = (
        Booking.objects
        .filter(created_at__date=timezone.now().date())
        .annotate(hour=TruncHour('created_at'))
        .values('hour')
        .annotate(count=Count('id'))
        .order_by('hour')
    )
    routes = Route.objects.filter(is_active=True)
    context = {
        'hourly': list(hourly),
        'routes': routes,
        'page':   'demand',
    }
    return render(request, 'admin_panel/demand.html', context)


@admin_required
def pricing(request):
    routes = Route.objects.filter(is_active=True)
    trips  = Trip.objects.filter(
        departure_time__gte=timezone.now(),
        status__in=['scheduled', 'boarding']
    ).select_related('route' , 'bus').order_by('departure_time')[:20]
    context = {'routes': routes, 'trips': trips, 'page': 'pricing'}
    return render(request, 'admin_panel/pricing.html', context)


@admin_required
def route_optimiser(request):
    routes = Route.objects.filter(is_active=True)
    context = {'routes': routes, 'page': 'routes'}
    return render(request, 'admin_panel/routes.html', context)


@admin_required
def maintenance(request):
    buses = Bus.objects.select_related('route', 'driver').order_by('-maintenance_risk_score')
    context = {'buses': buses, 'page': 'maintenance'}
    return render(request, 'admin_panel/maintenance.html', context)


@admin_required
def sentiment(request):
    context = {'page': 'sentiment'}
    return render(request, 'admin_panel/sentiment.html', context)


@admin_required
def fleet(request):
    buses = Bus.objects.select_related('route', 'driver').order_by('status', 'plate_number')
    context = {'buses': buses, 'page': 'fleet'}
    return render(request, 'admin_panel/fleet.html', context)

@admin_required
def sentiment(request):
    context = {
        'sentiment_topics': [
            {'label': 'Punctuality', 'score': 72, 'quality': 'good'},
            {'label': 'Cleanliness', 'score': 85, 'quality': 'good'},
            {'label': 'Staff',       'score': 79, 'quality': 'good'},
            {'label': 'Pricing',     'score': 54, 'quality': 'warn'},
            {'label': 'App/Booking', 'score': 88, 'quality': 'good'},
        ]
    }
    return render(request, 'admin_panel/sentiment.html', context)    
