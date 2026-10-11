#!/usr/bin/env bash
set -e

echo "Running tests across Astro Platform..."

echo "==> Running Backend Tests (API, Engine, AI)..."
(cd backend && pytest)

echo "==> Running Evals..."
(cd evals && python runners/run_calc_eval.py)

echo "All tests passed successfully."
