from django.urls import path
from . import admin_views as v

app_name = 'admin_panel'

urlpatterns = [
    path('dashboard/',       v.dashboard,      name='dashboard'),
    path('demand/',         v.demand_forecast,name='demand'),
    path('pricing/',        v.pricing,        name='pricing'),
    path('routes/',         v.route_optimiser,name='routes'),
    path('maintenance/',    v.maintenance,    name='maintenance'),
    path('sentiment/',      v.sentiment,      name='sentiment'),
    path('fleet/',          v.fleet,          name='fleet'),
]
