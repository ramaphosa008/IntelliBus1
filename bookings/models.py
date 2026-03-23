from django.db import models
from django.utils import timezone
from accounts.models import User
import qrcode
import uuid
from io import BytesIO
from django.core.files import File


class Route(models.Model):
    name         = models.CharField(max_length=100)
    origin       = models.CharField(max_length=100)
    destination  = models.CharField(max_length=100)
    distance_km  = models.DecimalField(max_digits=6, decimal_places=2)
    base_fare    = models.DecimalField(max_digits=8, decimal_places=2)
    is_scheduled = models.BooleanField(default=True, help_text='False = turn-by-turn digital pass')
    is_active    = models.BooleanField(default=True)
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['origin', 'destination']

    def __str__(self):
        return f'{self.origin} → {self.destination}'


class Bus(models.Model):
    STATUS = [
        ('active',      'Active'),
        ('maintenance', 'Maintenance'),
        ('retired',     'Retired'),
    ]
    plate_number = models.CharField(max_length=20, unique=True)
    capacity     = models.PositiveIntegerField(default=42)
    route        = models.ForeignKey(
        Route, on_delete=models.SET_NULL, null=True, blank=True, related_name='buses'
    )
    driver       = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='driven_buses', limit_choices_to={'role': 'conductor'}
    )
    status       = models.CharField(max_length=20, choices=STATUS, default='active')

    # IoT sensor readings — used by Predictive Maintenance AI
    engine_temp   = models.FloatField(null=True, blank=True, help_text='Celsius')
    brake_wear    = models.FloatField(null=True, blank=True, help_text='Percentage 0-100')
    tyre_pressure = models.FloatField(null=True, blank=True, help_text='PSI')
    mileage_km    = models.FloatField(default=0)
    last_service  = models.DateField(null=True, blank=True)

    # Predictive maintenance AI output
    maintenance_risk_score = models.FloatField(
        null=True, blank=True, help_text='AI failure probability 0-1'
    )

    class Meta:
        verbose_name_plural = 'Buses'
        ordering = ['plate_number']

    def __str__(self):
        return self.plate_number

    @property
    def health_percent(self):
        if self.maintenance_risk_score is None:
            return 100
        return round((1 - self.maintenance_risk_score) * 100, 1)


class Trip(models.Model):
    STATUS = [
        ('scheduled',  'Scheduled'),
        ('boarding',   'Boarding'),
        ('en_route',   'En Route'),
        ('completed',  'Completed'),
        ('cancelled',  'Cancelled'),
    ]
    bus             = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name='trips')
    route           = models.ForeignKey(Route, on_delete=models.CASCADE, related_name='trips')
    departure_time  = models.DateTimeField()
    actual_departure= models.DateTimeField(null=True, blank=True)
    arrival_time    = models.DateTimeField(null=True, blank=True)
    available_seats = models.PositiveIntegerField()
    status          = models.CharField(max_length=20, choices=STATUS, default='scheduled')

    # AI Dynamic Pricing override
    fare_override   = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True,
        help_text='AI sets this. Blank = use route base_fare'
    )

    # AI Delay Predictor output
    predicted_delay_minutes = models.IntegerField(
        default=0, help_text='AI predicted delay in minutes'
    )

    class Meta:
        ordering = ['departure_time']

    def __str__(self):
        return f'{self.route} @ {self.departure_time:%Y-%m-%d %H:%M}'

    @property
    def fare(self):
        return self.fare_override if self.fare_override is not None else self.route.base_fare

    @property
    def occupancy_percent(self):
        total  = self.bus.capacity
        booked = total - self.available_seats
        return round((booked / total) * 100, 1) if total else 0

    @property
    def predicted_arrival(self):
        from datetime import timedelta
        base = self.arrival_time or (self.departure_time + timedelta(minutes=45))
        return base + timedelta(minutes=self.predicted_delay_minutes)

    @property
    def booked_seats(self):
        return self.bus.capacity - self.available_seats


class Seat(models.Model):
    trip        = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name='seats')
    seat_number = models.CharField(max_length=5)   # e.g. "14A"
    is_booked   = models.BooleanField(default=False)
    is_ai_recommended = models.BooleanField(default=False)

    class Meta:
        unique_together = ('trip', 'seat_number')
        ordering = ['seat_number']

    def __str__(self):
        return f'{self.trip} — Seat {self.seat_number}'


class Booking(models.Model):
    STATUS = [
        ('confirmed',           'Confirmed'),
        ('cancelled',           'Cancelled'),
        ('no_show',             'No Show'),
        ('reschedule_offered',  'Reschedule Offered'),
        ('rescheduled',         'Rescheduled'),
    ]
    passenger         = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    trip              = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name='bookings')
    seat              = models.ForeignKey(Seat, on_delete=models.SET_NULL, null=True, blank=True)
    status            = models.CharField(max_length=30, choices=STATUS, default='confirmed')
    qr_code           = models.ImageField(upload_to='qr_codes/', blank=True)
    qr_scanned        = models.BooleanField(default=False)
    qr_scanned_at     = models.DateTimeField(null=True, blank=True)
    qr_scan_bus       = models.ForeignKey(
        Bus, on_delete=models.SET_NULL, null=True, blank=True, related_name='scanned_bookings'
    )
    reschedule_count  = models.PositiveSmallIntegerField(default=0)
    ai_no_show_prob   = models.FloatField(
        null=True, blank=True, help_text='AI predicted no-show probability 0-1'
    )
    created_at        = models.DateTimeField(auto_now_add=True)
    cancelled_at      = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'BK-{self.id:04d} · {self.passenger} · {self.trip}'

    def generate_qr(self):
        """Generate a QR code image for this booking."""
        qr_data = (
            f'SUPERMETRO|{self.id}|'
            f'{self.passenger.phone or self.passenger.username}|'
            f'{self.trip.id}|'
            f'{self.seat.seat_number if self.seat else "UNASSIGNED"}'
        )
        img = qrcode.make(qr_data)
        buf = BytesIO()
        img.save(buf, format='PNG')
        self.qr_code.save(f'booking_{self.id}.png', File(buf), save=False)

    @property
    def booking_ref(self):
        return f'BK-{self.id:04d}'


class Payment(models.Model):
    STATUS = [
        ('pending',   'Pending'),
        ('completed', 'Completed'),
        ('failed',    'Failed'),
        ('refunded',  'Refunded'),
    ]
    booking       = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='payment')
    amount        = models.DecimalField(max_digits=10, decimal_places=2)
    phone         = models.CharField(max_length=15)
    mpesa_code    = models.CharField(max_length=50, blank=True,
                                     help_text='M-Pesa transaction confirmation code')
    checkout_id   = models.CharField(max_length=100, blank=True,
                                     help_text='Daraja STK push CheckoutRequestID')
    status        = models.CharField(max_length=20, choices=STATUS, default='pending')
    created_at    = models.DateTimeField(auto_now_add=True)
    confirmed_at  = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Payment BK-{self.booking_id:04d} · KES {self.amount} · {self.status}'
