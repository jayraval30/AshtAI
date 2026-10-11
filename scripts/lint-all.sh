#!/usr/bin/env bash
set -e

echo "Running linters across all projects..."

echo "==> Linting Frontend..."
if [ -d "frontend/node_modules" ]; then
  (cd frontend && npm run lint --if-present)
fi

echo "==> Checking Calc Service formatting/linting..."
if command -v ruff &> /dev/null; then
  ruff check calc-service
fi

echo "==> Checking AI Service formatting/linting..."
if command -v ruff &> /dev/null; then
  ruff check ai-service
fi

echo "All linting checks finished."
