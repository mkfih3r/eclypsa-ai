#!/usr/bin/env bash
# Wrapper for the 'make test' aggregation self-check.
# Delegates to the Python driver so the logic is testable and readable.
set -e
cd "$(dirname "$0")/.."
exec python3 scripts/verify_test_aggregation.py
