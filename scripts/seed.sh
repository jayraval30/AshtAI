#!/usr/bin/env bash
set -e

echo "Seeding database..."
docker compose exec -T postgres psql -U astro -d astro_db < db/seed/dev_user.sql
echo "Database seeding complete."
