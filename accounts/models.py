from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLES = [
        ('passenger',  'Passenger'),
        ('conductor',  'Conductor'),
        ('admin',      'Admin'),
    ]
    role  = models.CharField(max_length=20, choices=ROLES, default='passenger')
    phone = models.CharField(max_length=15, unique=True, null=True, blank=True)

    def __str__(self):
        return f'{self.get_full_name() or self.username} ({self.role})'

    @property
    def is_conductor(self):
        return self.role == 'conductor'

    @property
    def is_admin_user(self):
        return self.role == 'admin' or self.is_staff
