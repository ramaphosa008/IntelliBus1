from django.db import models
from bookings.models import Booking


class Refund(models.Model):
    STATUS = [
        ('pending',    'Pending'),
        ('processing', 'Processing'),
        ('completed',  'Completed'),
        ('failed',     'Failed'),
    ]
    booking          = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='refund')
    amount           = models.DecimalField(max_digits=10, decimal_places=2)
    refund_percent   = models.PositiveSmallIntegerField(help_text='0, 50, 75, or 100')
    phone            = models.CharField(max_length=15)
    mpesa_code       = models.CharField(max_length=50, blank=True)
    conversation_id  = models.CharField(max_length=100, blank=True,
                                        help_text='Daraja B2C ConversationID')
    status           = models.CharField(max_length=20, choices=STATUS, default='pending')
    reason           = models.TextField(blank=True)
    created_at       = models.DateTimeField(auto_now_add=True)
    completed_at     = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'Refund {self.booking.booking_ref} · KES {self.amount} ({self.refund_percent}%) · {self.status}'
