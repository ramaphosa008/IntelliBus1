from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView


import accounts
from bookings.views import RouteViewSet, TripViewSet, BookingViewSet, SeatViewSet
from accounts.views import RegisterView, ProfileView, login_view, register_view, logout_view
from refunds.views import RefundViewSet, MpesaB2CResultView, MpesaB2CTimeoutView

# ── API router ────────────────────────────────────────────────────────────────
router = DefaultRouter()
router.register(r'routes',   RouteViewSet,   basename='routes')
router.register(r'trips',    TripViewSet,    basename='trips')
router.register(r'seats',    SeatViewSet,    basename='seats')
router.register(r'bookings', BookingViewSet, basename='bookings')
router.register(r'refunds',  RefundViewSet,  basename='refunds')

urlpatterns = [
    # Django admin
    path('admin/', admin.site.urls),

    # ── REST API ──────────────────────────────────────────────────────────────
    path('api/', include(router.urls)),

    # Auth (JWT)
    path('api/auth/login/',    TokenObtainPairView.as_view(), name='token_obtain'),
    path('api/auth/refresh/',  TokenRefreshView.as_view(),   name='token_refresh'),
    path('api/auth/register/', RegisterView.as_view(),       name='register'),
    path('api/auth/profile/',  ProfileView.as_view(),        name='profile'),

    # M-Pesa webhooks (no auth — Safaricom hits these)
    path('api/mpesa/b2c/result/',  MpesaB2CResultView.as_view(),  name='mpesa_b2c_result'),
    path('api/mpesa/b2c/timeout/', MpesaB2CTimeoutView.as_view(), name='mpesa_b2c_timeout'),
            # urls.py
    path('auth/logout/', accounts.views.logout_view, name='logout'),
    # ── HTML Template Views ───────────────────────────────────────────────────
    path('', include('bookings.template_urls')),
    path('auth/', include('accounts.template_urls')),
    path('conductor/', include('bookings.conductor_urls')),
    path('admin-panel/', include('bookings.admin_urls')),


]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,  document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
