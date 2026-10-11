#!/usr/bin/env bash
set -e

echo "Starting Astro Platform development environment..."
docker compose up -d

echo "All services started."
echo "Backend: http://localhost:8080/health"
echo "Calc Service: http://localhost:8001/health"
echo "AI Service: http://localhost:8002/health"
echo "Frontend: http://localhost:5173"
