from django.urls import path
from . import conductor_views as v

app_name = 'conductor'

urlpatterns = [
    path('',               v.conductor_home,    name='home'),
    path('scan/',          v.scan_ticket,       name='scan'),
    path('manifest/',      v.manifest,          name='manifest'),
    path('fraud-alerts/',  v.fraud_alerts,      name='fraud'),
]
