#!/bin/bash

# Exit on error
set -e

echo "🚀 Starting Django backend setup..."

# Wait for PostgreSQL to be ready
echo "⏳ Waiting for PostgreSQL to be ready..."
while ! nc -z $DB_HOST $DB_PORT; do
  sleep 0.5
done
echo "✅ PostgreSQL is ready!"

# Migrations are committed to the repo and only applied here.
# Create new migrations during development and commit them; never at container start.

# Run migrations
echo "📦 Running database migrations..."
python manage.py migrate --noinput

# Optional superuser: created only when all three variables are provided
# (never with built-in credentials). Uses Django's DJANGO_SUPERUSER_* support.
if [ -n "${DJANGO_SUPERUSER_EMAIL:-}" ] && [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ] && [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
  echo "👤 Ensuring superuser ${DJANGO_SUPERUSER_EMAIL} exists..."
  python manage.py createsuperuser --noinput || echo "ℹ️  createsuperuser did not create a user (it may already exist; see the message above)"
else
  echo "ℹ️  No DJANGO_SUPERUSER_* variables set; skipping superuser creation"
fi

# Collect static files (without input)
echo "📁 Collecting static files..."
python manage.py collectstatic --noinput --clear || echo "⚠️  Static files collection skipped"

echo "🎉 Setup complete! Starting Django server..."
echo ""
echo "  Django Admin: http://localhost:8000/chatbot-admin/"
echo ""

# Execute the main command (from Dockerfile CMD or docker-compose command)
exec "$@"
