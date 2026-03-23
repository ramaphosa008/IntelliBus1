from django.contrib import admin
from .models import Route, Bus, Trip, Seat, Booking, Payment


@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display  = ('name', 'origin', 'destination', 'base_fare', 'is_scheduled', 'is_active')
    list_filter   = ('is_active', 'is_scheduled')
    search_fields = ('name', 'origin', 'destination')


@admin.register(Bus)
class BusAdmin(admin.ModelAdmin):
    list_display  = ('plate_number', 'route', 'driver', 'status', 'capacity', 'maintenance_risk_score')
    list_filter   = ('status',)
    search_fields = ('plate_number',)


class SeatInline(admin.TabularInline):
    model  = Seat
    extra  = 0
    fields = ('seat_number', 'is_booked', 'is_ai_recommended')


@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):
    list_display  = ('__str__', 'status', 'available_seats', 'fare',
                     'predicted_delay_minutes', 'occupancy_percent')
    list_filter   = ('status', 'route')
    search_fields = ('bus__plate_number',)
    inlines       = [SeatInline]
    readonly_fields = ('occupancy_percent', 'fare')


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display  = ('booking_ref', 'passenger', 'trip', 'seat', 'status',
                     'qr_scanned', 'created_at')
    list_filter   = ('status', 'qr_scanned')
    search_fields = ('passenger__username', 'passenger__phone')
    readonly_fields = ('qr_code', 'booking_ref')


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display  = ('__str__', 'status', 'mpesa_code', 'created_at')
    list_filter   = ('status',)
    search_fields = ('mpesa_code', 'phone')
