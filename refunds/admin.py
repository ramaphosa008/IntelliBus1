from django.contrib import admin
from .models import Refund

@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display  = ('booking', 'amount', 'refund_percent', 'phone', 'status', 'created_at')
    list_filter   = ('status',)
    search_fields = ('booking__id', 'phone', 'mpesa_code')
    readonly_fields = ('created_at', 'completed_at')
