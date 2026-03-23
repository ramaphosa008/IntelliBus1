# Super Metro AI Booking Platform 🚌

A Django + HTML/CSS full-stack web app for Super Metro SACCO — Nairobi's AI-powered bus booking system.

## Quick Start (Day 1)

```bash
cd backend

# Option A — One command
chmod +x setup.sh && ./setup.sh

# Option B — Manual
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then edit .env
python manage.py makemigrations accounts bookings refunds notifications
python manage.py migrate
python manage.py seed
python manage.py runserver
```

## URLs

| URL | Description |
|-----|-------------|
| `http://localhost:8000/` | Passenger interface |
| `http://localhost:8000/conductor/` | Conductor interface |
| `http://localhost:8000/admin-panel/` | Admin panel |
| `http://localhost:8000/admin/` | Django admin |
| `http://localhost:8000/api/` | REST API (JSON) |
| `http://localhost:8000/auth/login/` | Login page |

## Demo Credentials

| Role | Username | Password |
|------|----------|----------|
| Passenger | `jane.otieno` | `pass123` |
| Conductor | `james.kariuki` | `conductor123` |
| Admin | `admin` | `admin123` |

## Running All Services (4 terminals)

```bash
# Terminal 1 — Django
source .venv/bin/activate && python manage.py runserver

# Terminal 2 — Celery worker (async tasks: refunds, SMS)
source .venv/bin/activate && celery -A core worker -l info

# Terminal 3 — Celery beat (scheduled tasks)
source .venv/bin/activate && celery -A core beat -l info

# Terminal 4 — (optional) Redis server if not running
redis-server
```

## Project Structure

```
backend/
├── core/                   ← Django project (settings, urls, celery)
├── accounts/               ← Custom User model + auth views
├── bookings/               ← Routes, buses, trips, seats, bookings
│   ├── models.py           ← All core models
│   ├── views.py            ← REST API viewsets
│   ├── template_views.py   ← Passenger HTML views
│   ├── conductor_views.py  ← Conductor HTML views
│   ├── admin_views.py      ← Admin panel HTML views
│   ├── fraud.py            ← AI Feature #5: fraud detection logic
│   └── management/commands/seed.py ← Demo data seeder
├── refunds/                ← Refund policy, M-Pesa B2C, Celery tasks
│   ├── models.py
│   ├── policy.py           ← Refund tier calculator
│   ├── mpesa.py            ← Daraja API (STK Push + B2C)
│   └── tasks.py            ← Celery async refund tasks
├── notifications/          ← SMS via Africa's Talking
│   └── tasks.py
├── templates/              ← All HTML templates
│   ├── base.html           ← Master layout (sidebar + topbar)
│   ├── auth/               ← Login, register
│   ├── passenger/          ← Home, search, book, confirm, track, refund, chatbot
│   ├── conductor/          ← Home, scan, manifest, fraud
│   └── admin_panel/        ← Dashboard, demand, pricing, routes, maintenance, etc.
├── .env.example
├── requirements.txt
├── manage.py
└── setup.sh
```

## REST API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/routes/` | List all routes |
| GET | `/api/trips/?origin=Kencom&date=2026-03-11` | Search trips |
| GET | `/api/trips/{id}/` | Trip detail with seats |
| GET | `/api/seats/?trip={id}` | Seat availability |
| POST | `/api/bookings/` | Create booking |
| GET | `/api/bookings/` | My bookings |
| POST | `/api/bookings/{id}/cancel/` | Cancel + refund |
| POST | `/api/bookings/{id}/scan_qr/` | Conductor scan |
| GET | `/api/refunds/` | My refunds |
| POST | `/api/auth/login/` | JWT token |
| POST | `/api/auth/register/` | Register |

## 10 AI Features — Where They Live

| # | Feature | File |
|---|---------|------|
| 1 | Demand Forecasting | `admin_views.py` → `demand_forecast()` |
| 2 | Dynamic Pricing | `bookings/models.py` → `Trip.fare_override` |
| 3 | Seat Recommender | `bookings/models.py` → `Seat.is_ai_recommended` |
| 4 | Delay Predictor | `bookings/models.py` → `Trip.predicted_delay_minutes` |
| 5 | Fraud Detection | `bookings/fraud.py` → `check_fraud()` |
| 6 | Chatbot NLP | `templates/passenger/chatbot.html` |
| 7 | Sentiment Analysis | `admin_views.py` → `sentiment()` |
| 8 | Predictive Maintenance | `bookings/models.py` → `Bus.maintenance_risk_score` |
| 9 | Route Optimisation | `admin_views.py` → `route_optimiser()` |
| 10 | No-Show Predictor | `bookings/models.py` → `Booking.ai_no_show_prob` |

## Day 2 Checklist

- [ ] Connect M-Pesa STK push in `refunds/mpesa.py`  
- [ ] Wire Africa's Talking SMS in `notifications/tasks.py`  
- [ ] Add `africastalking` to requirements.txt  
- [ ] Switch `DATABASES` to PostgreSQL  
- [ ] Train and integrate demand forecasting model  
- [ ] Connect Google Maps Traffic API for delay predictor  
- [ ] Add WebSocket support with Django Channels  
