from rest_framework import generics, permissions
from rest_framework.response import Response
from django.contrib.auth import login, logout, authenticate
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import User
from .serializers import RegisterSerializer, UserSerializer


# ── REST API ──────────────────────────────────────────────────────────────────

class RegisterView(generics.CreateAPIView):
    queryset           = User.objects.all()
    serializer_class   = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class   = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


# ── Template (HTML) views ─────────────────────────────────────────────────────

def login_view(request):
    if request.user.is_authenticated:
        return redirect('passenger:home')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            # Route by role
            if user.role == 'conductor':
                return redirect('conductor:home')
            elif user.role in ('admin',) or user.is_staff:
                return redirect('admin_panel:dashboard')
            else:
                return redirect('passenger:home')
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'auth/login.html')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('passenger:home')

    if request.method == 'POST':
        username   = request.POST.get('username')
        first_name = request.POST.get('first_name')
        last_name  = request.POST.get('last_name')
        email      = request.POST.get('email')
        phone      = request.POST.get('phone')
        password   = request.POST.get('password')
        password2  = request.POST.get('password2')

        if password != password2:
            messages.error(request, 'Passwords do not match.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken.')
        elif phone and User.objects.filter(phone=phone).exists():
            messages.error(request, 'Phone number already registered.')
        else:
            user = User.objects.create_user(
                username=username, first_name=first_name, last_name=last_name,
                email=email, phone=phone, password=password
            )
            login(request, user)
            messages.success(request, 'Account created! Welcome to Super Metro.')
            return redirect('passenger:home')

    return render(request, 'auth/register.html')


def logout_view(request):
    logout(request)
    return redirect('auth:login')
