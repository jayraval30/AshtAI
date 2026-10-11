#!/usr/bin/env bash
set -e

echo "Running linters across Astro Platform..."

echo "==> Linting Frontend..."
if [ -d "frontend/node_modules" ]; then
  (cd frontend && npm run lint --if-present)
fi

echo "==> Checking Backend formatting/linting with ruff..."
if command -v ruff &> /dev/null; then
  ruff check backend
fi

echo "==> Checking Backend architectural boundaries with import-linter..."
if command -v lint-imports &> /dev/null; then
  (cd backend && lint-imports)
fi

echo "All linting checks finished."
