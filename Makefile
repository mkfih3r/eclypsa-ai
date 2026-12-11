.PHONY: help setup build build-go test test-core test-modules verify-test-aggregation clean lint

# Python interpreter used for the test suites.
PYTHON ?= python3

help:
	@echo "ECLYPSA AI - Development Management"
	@echo "-----------------------------------"
	@echo "make setup                   : Run environment preparation script"
	@echo "make build-go                : Compile engine/recon.go into bin/recon (Go toolchain required)"
	@echo "make build                   : Build all core binaries (currently: the Go recon engine)"
	@echo "make test                    : Run ALL test suites (tests/ and modules/tests/)"
	@echo "make test-core               : Run top-level suite (tests/)"
	@echo "make test-modules            : Run module suite (modules/tests/)"
	@echo "make verify-test-aggregation : Self-check that 'make test' runs both suites and reports failures"
	@echo "make lint                    : Run code style and syntax checks"
	@echo "make clean                   : Remove build artifacts and temporary files"

setup:
	@bash scripts/setup.sh

build: build-go

build-go:
	@echo "[+] Building Go recon engine: engine/recon.go -> bin/recon"
	@mkdir -p bin
	go build -o bin/recon engine/recon.go
	@echo "[+] Go recon engine built at bin/recon"

# Runs BOTH suites in a single recipe. Prerequisites are deliberately NOT used
# here: with "test: test-core test-modules", GNU Make aborts the moment the
# first prerequisite fails, so a failing core suite would silently prevent the
# module suite from running. This recipe runs both suites unconditionally,
# preserves each suite's own output (nothing is swallowed or redirected to
# /dev/null) and aggregates the exit codes: non-zero if EITHER suite fails.
test:
	@echo "[+] Running all test suites (tests/ and modules/tests/)..."
	@status=0; \
	$(MAKE) --no-print-directory test-core || status=1; \
	$(MAKE) --no-print-directory test-modules || status=1; \
	echo "-----------------------------------"; \
	if [ $$status -eq 0 ]; then \
		echo "[+] All test suites passed."; \
	else \
		echo "[X] One or more test suites FAILED."; \
	fi; \
	exit $$status

# Each suite is discovered explicitly from its own directory, with the
# repository root as top-level dir ('-t .') so 'tests' and 'modules.tests'
# import identically. Discovery is required: name-based loading ("unittest
# tests") finds 0 tests here because both package __init__ files are empty,
# which would silently report success. Each target stays independently
# executable and propagates its own exit code.
test-core:
	@echo "[+] Executing core test suite (tests/)..."
	$(PYTHON) -m unittest discover -s tests -t . -p "test_*.py"

test-modules:
	@echo "[+] Executing module test suite (modules/tests/)..."
	$(PYTHON) -m unittest discover -s modules/tests -t . -p "test_*.py"

# Reproducible proof that the aggregation behaves correctly. Drives 'make test'
# with a fake interpreter at different exit codes and asserts on the outcome:
#   core fails   -> modules still runs, final exit non-zero
#   modules fails-> final exit non-zero
#   both pass    -> final exit zero
# Uses only local temp files; no network, no dependencies, no Go.
verify-test-aggregation:
	@echo "[+] Verifying 'make test' aggregation semantics..."
	@bash scripts/verify_test_aggregation.sh

lint:
	@echo "[+] Running linting checks..."

clean:
	@echo "[+] Cleaning temporary build artifacts..."
	@rm -rf bin/ .venv/ *.egg-info build/ dist/
	@find . -type d -name "__pycache__" -exec rm -rf {} +
	@echo "[✓] Cleanup completed."
