#!/usr/bin/env bash
set -e

echo "Starting Astro Platform development environment..."
docker compose up -d

echo "All services started."
echo "Backend: http://localhost:8000/api/v1/health"
echo "Frontend: http://localhost:5173"
