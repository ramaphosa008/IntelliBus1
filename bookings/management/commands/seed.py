"""
python manage.py seed

Populates the database with:
  - 5 Super Metro routes
  - 5 buses
  - 3 days of trips (every 1–2 hours, 5am–7pm)
  - Seats for every trip (42 per bus)
  - 1 admin user, 1 conductor user, 3 sample passengers
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta, date, time, datetime


class Command(BaseCommand):
    help = 'Seed the database with Super Metro demo data'

    def add_arguments(self, parser):
        parser.add_argument('--flush', action='store_true',
                            help='Delete all existing data before seeding')

    def handle(self, *args, **options):
        from bookings.models import Route, Bus, Trip, Seat
        from accounts.models import User

        if options['flush']:
            self.stdout.write('  ⚠  Flushing existing data...')
            Trip.objects.all().delete()
            Bus.objects.all().delete()
            Route.objects.all().delete()

        self.stdout.write(self.style.MIGRATE_HEADING('\n── SUPER METRO SEED ──'))

        # ── Users ──────────────────────────────────────────────────────────
        self.stdout.write('  → Creating users...')

        admin, _ = User.objects.get_or_create(
            username='admin',
            defaults={
                'first_name': 'Super', 'last_name': 'Admin',
                'email': 'admin@supermetro.co.ke',
                'phone': '0700000001', 'role': 'admin',
                'is_staff': True, 'is_superuser': True,
            }
        )
        admin.set_password('admin123')
        admin.save()
        self.stdout.write(f'    ✓ Admin: admin / admin123')

        conductor, _ = User.objects.get_or_create(
            username='james.kariuki',
            defaults={
                'first_name': 'James', 'last_name': 'Kariuki',
                'email': 'james@supermetro.co.ke',
                'phone': '0711000001', 'role': 'conductor',
            }
        )
        conductor.set_password('conductor123')
        conductor.save()
        self.stdout.write(f'    ✓ Conductor: james.kariuki / conductor123')

        passengers_data = [
            ('jane.otieno',   'Jane',   'Otieno',   '0712345678', 'pass123'),
            ('peter.kamau',   'Peter',  'Kamau',    '0723456789', 'pass123'),
            ('mary.wanjiku',  'Mary',   'Wanjiku',  '0734567890', 'pass123'),
        ]
        for uname, fn, ln, phone, pw in passengers_data:
            u, _ = User.objects.get_or_create(
                username=uname,
                defaults={'first_name': fn, 'last_name': ln,
                          'phone': phone, 'role': 'passenger'}
            )
            u.set_password(pw)
            u.save()
            self.stdout.write(f'    ✓ Passenger: {uname} / {pw}')

        # ── Routes ─────────────────────────────────────────────────────────
        self.stdout.write('  → Creating routes...')
        routes_data = [
            ('Kencom–Kikuyu',      'Kencom',   'Kikuyu',      22,  80,  True),
            ('Kencom–Kawangware',  'Kencom',   'Kawangware',   8,  60,  True),
            ('Archives–Rongai',    'Archives', 'Rongai',      30, 100,  True),
            ('Kencom–Ngong',       'Kencom',   'Ngong',       28, 100,  True),
            ('GPO–Kikuyu',         'GPO',      'Kikuyu',      23,  80,  True),
        ]
        routes = []
        for name, origin, dest, dist, fare, sched in routes_data:
            r, created = Route.objects.get_or_create(
                origin=origin, destination=dest,
                defaults={
                    'name': name, 'distance_km': dist,
                    'base_fare': fare, 'is_scheduled': sched
                }
            )
            routes.append(r)
            flag = '(new)' if created else '(exists)'
            self.stdout.write(f'    ✓ {name} {flag}')

        # ── Buses ──────────────────────────────────────────────────────────
        self.stdout.write('  → Creating buses...')
        buses_data = [
            ('KBZ 234X', routes[0], conductor, 42, 0.12),
            ('KCA 445T', routes[1], conductor, 42, 0.52),
            ('KDA 123S', routes[2], conductor, 42, 0.08),
            ('KBP 567R', routes[3], conductor, 42, 0.05),
            ('KCB 789T', routes[4], conductor, 42, 0.35),
        ]
        buses = []
        for plate, route, driver, cap, risk in buses_data:
            b, created = Bus.objects.get_or_create(
                plate_number=plate,
                defaults={
                    'route': route, 'driver': driver,
                    'capacity': cap, 'maintenance_risk_score': risk,
                    'engine_temp': 88 + risk * 20,
                    'brake_wear':  risk * 100,
                }
            )
            buses.append(b)
            flag = '(new)' if created else '(exists)'
            self.stdout.write(f'    ✓ {plate} {flag}')

        # ── Trips & Seats ──────────────────────────────────────────────────
        self.stdout.write('  → Creating trips and seats for next 3 days...')
        departure_hours = [6, 7, 8, 9, 11, 14, 16, 17, 18]
        seat_rows    = range(1, 11)
        seat_letters = ['A', 'B', 'C', 'D']
        trip_count   = 0
        seat_count   = 0

        today = timezone.now().date()

        for day_offset in range(3):
            trip_date = today + timedelta(days=day_offset)
            for bus in buses:
                for hour in departure_hours:
                    naive_dt = datetime.combine(trip_date, time(hour, 0))
                    aware_dt = timezone.make_aware(naive_dt)

                    trip, t_created = Trip.objects.get_or_create(
                        bus=bus, departure_time=aware_dt,
                        defaults={
                            'route': bus.route,
                            'available_seats': bus.capacity,
                            'predicted_delay_minutes': 0,
                        }
                    )

                    if t_created:
                        trip_count += 1
                        # Generate seats
                        seats_to_create = [
                            Seat(trip=trip, seat_number=f'{row}{letter}')
                            for row in seat_rows
                            for letter in seat_letters
                        ]
                        # AI-recommend seat 5A on every trip as example
                        for s in seats_to_create:
                            if s.seat_number == '5A':
                                s.is_ai_recommended = True
                        Seat.objects.bulk_create(seats_to_create, ignore_conflicts=True)
                        seat_count += len(seats_to_create)

        self.stdout.write(f'    ✓ {trip_count} trips created, {seat_count} seats generated')

        self.stdout.write(self.style.SUCCESS(
            f'\n✅  Seed complete!\n'
            f'   Superuser:   admin / admin123\n'
            f'   Conductor:   james.kariuki / conductor123\n'
            f'   Passenger:   jane.otieno / pass123\n'
            f'   Django admin: http://localhost:8000/admin/\n'
            f'   Passenger UI: http://localhost:8000/\n'
            f'   Conductor UI: http://localhost:8000/conductor/\n'
            f'   Admin panel:  http://localhost:8000/admin-panel/\n'
        ))
