#!/bin/bash
# ╔══════════════════════════════════════════════╗
# ║  Super Metro — One-Command Setup Script      ║
# ║  Run from the backend/ directory             ║
# ╚══════════════════════════════════════════════╝
set -e

echo ""
echo "═══════════════════════════════════════════"
echo "  🚌 Super Metro AI Booking Platform Setup"
echo "═══════════════════════════════════════════"
echo ""

# 1. Virtual environment
echo "→ Creating virtual environment..."
python3 -m venv .venv
source .venv/bin/activate

# 2. Dependencies
echo "→ Installing dependencies..."
pip install -r requirements.txt -q

# 3. .env file
if [ ! -f .env ]; then
  echo "→ Creating .env from example..."
  cp .env.example .env
  echo "  ⚠  Edit .env with your M-Pesa and Africa's Talking credentials."
fi

# 4. Migrations
echo "→ Running database migrations..."
python manage.py makemigrations accounts bookings refunds notifications
python manage.py migrate

# 5. Static files
echo "→ Collecting static files..."
python manage.py collectstatic --noinput --clear 2>/dev/null || true

# 6. Seed data
echo "→ Seeding database with demo data..."
python manage.py seed

echo ""
echo "═══════════════════════════════════════════"
echo "  ✅ Setup complete!"
echo ""
echo "  Start the server:"
echo "    source .venv/bin/activate"
echo "    python manage.py runserver"
echo ""
echo "  Start Celery (in a separate terminal):"
echo "    source .venv/bin/activate"
echo "    celery -A core worker -l info"
echo ""
echo "  URLs:"
echo "    http://localhost:8000/          → Passenger"
echo "    http://localhost:8000/conductor/ → Conductor"
echo "    http://localhost:8000/admin-panel/ → Admin Panel"
echo "    http://localhost:8000/admin/    → Django Admin"
echo "    http://localhost:8000/api/      → REST API"
echo ""
echo "  Credentials (from seed):"
echo "    Passenger: jane.otieno / pass123"
echo "    Conductor: james.kariuki / conductor123"
echo "    Admin:     admin / admin123"
echo "═══════════════════════════════════════════"
