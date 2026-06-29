#!/bin/bash
set -e

source .venv/bin/activate
export PYTHONPATH=.

echo "Running Alembic migrations..."
alembic upgrade head

echo "Running Pytest suite..."
pytest -v > test_results/pytest_output.log 2>&1 || true

echo "Running Benchmarks..."
python tests/benchmarks/benchmark.py > test_results/benchmark_output.log 2>&1 || true

# Move benchmark report if it exists
mv benchmark_report.md test_results/benchmark_report.md || true

echo "Done running tests and benchmarks."
