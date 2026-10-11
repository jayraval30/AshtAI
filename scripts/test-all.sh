#!/usr/bin/env bash
set -e

echo "Running tests across all projects..."

echo "==> Running Backend Tests..."
(cd backend && mvn test)

echo "==> Running Calc Service Tests..."
(cd calc-service && pytest)

echo "==> Running AI Service Tests..."
(cd ai-service && pytest)

echo "==> Running Evals..."
(cd evals && python runners/run_calc_eval.py)

echo "All tests passed successfully."
