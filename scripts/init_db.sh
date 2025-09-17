#!/bin/bash

# Database initialization and migration script

set -e

echo "🚀 Initializing Telefantasy Bot Database..."

# Wait for database to be ready
echo "⏳ Waiting for database to be ready..."
until pg_isready -h postgres -p 5432 -U telefantasy_user; do
  echo "Database is unavailable - sleeping"
  sleep 2
done

echo "✅ Database is ready!"

# Run migrations
echo "🔄 Running database migrations..."
cd /app
alembic upgrade head

echo "✅ Database initialization complete!"
