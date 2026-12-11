#!/usr/bin/env bash

# Exit immediately if a command exits with a non-zero status
set -e

# Minimum supported versions (must match README.md)
MIN_PYTHON_MAJOR=3
MIN_PYTHON_MINOR=11
MIN_GO_MAJOR=1
MIN_GO_MINOR=22

echo "=========================================="
echo "   ECLYPSA AI - Foundation Environment Setup"
echo "=========================================="

# version_ge MAJOR MINOR MIN_MAJOR MIN_MINOR
# Numeric comparison, so multi-digit components (3.10, 3.11, 1.100) order correctly.
version_ge() {
    local major="$1" minor="$2" min_major="$3" min_minor="$4"
    if [ "$major" -gt "$min_major" ]; then
        return 0
    fi
    if [ "$major" -lt "$min_major" ]; then
        return 1
    fi
    [ "$minor" -ge "$min_minor" ]
}

# Check Python Version
if command -v python3 &> /dev/null; then
    PY_MAJOR=$(python3 -c 'import sys; print(sys.version_info[0])')
    PY_MINOR=$(python3 -c 'import sys; print(sys.version_info[1])')
    if version_ge "$PY_MAJOR" "$PY_MINOR" "$MIN_PYTHON_MAJOR" "$MIN_PYTHON_MINOR"; then
        echo "[✓] Python detected: v${PY_MAJOR}.${PY_MINOR} (minimum ${MIN_PYTHON_MAJOR}.${MIN_PYTHON_MINOR})"
    else
        echo "[X] Error: Python ${MIN_PYTHON_MAJOR}.${MIN_PYTHON_MINOR}+ is required (found v${PY_MAJOR}.${PY_MINOR})."
        exit 1
    fi
else
    echo "[X] Error: Python 3 is required."
    exit 1
fi

# Check Go Version (required to compile the native recon engine: make build-go)
GO_REQUIRED=1
if [ "${ECLYPSA_SKIP_GO_CHECK:-0}" = "1" ]; then
    GO_REQUIRED=0
fi

if command -v go &> /dev/null; then
    # go version prints e.g. "go version go1.27.4 linux/amd64"
    GO_RAW=$(go version | awk '{print $3}')
    GO_NUM=${GO_RAW#go}
    GO_MAJOR=${GO_NUM%%.*}
    GO_REST=${GO_NUM#*.}
    GO_MINOR=$(printf '%s' "${GO_REST%%.*}" | tr -cd '0-9')
    GO_MAJOR=$(printf '%s' "$GO_MAJOR" | tr -cd '0-9')
    GO_MINOR=${GO_MINOR:-0}

    if version_ge "$GO_MAJOR" "$GO_MINOR" "$MIN_GO_MAJOR" "$MIN_GO_MINOR"; then
        echo "[✓] Go detected: $GO_RAW (minimum go${MIN_GO_MAJOR}.${MIN_GO_MINOR})"
    else
        echo "[X] Error: Go ${MIN_GO_MAJOR}.${MIN_GO_MINOR}+ is required to build the native recon engine."
        echo "    Detected: $GO_RAW"
        exit 1
    fi
else
    if [ "$GO_REQUIRED" = "1" ]; then
        echo "[X] Error: Go ${MIN_GO_MAJOR}.${MIN_GO_MINOR}+ was not found, but it is required to compile"
        echo "    engine/recon.go into bin/recon (make build-go)."
        echo "    Install Go ${MIN_GO_MAJOR}.${MIN_GO_MINOR}+, or re-run with ECLYPSA_SKIP_GO_CHECK=1"
        echo "    for a Python-only environment."
        exit 1
    else
        echo "[!] Warning: Go not detected (ECLYPSA_SKIP_GO_CHECK=1). 'make build-go' will not work."
    fi
fi

# Create Virtual Environment if not exists
if [ ! -d ".venv" ]; then
    echo "[+] Creating Python virtual environment (.venv)..."
    python3 -m venv .venv
fi

# Activate Virtual Environment
source .venv/bin/activate

echo "[+] Upgrading pip..."
pip install --upgrade pip

echo "[+] Installing core development tools..."
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
fi

echo "=========================================="
echo " [✓] Environment setup successfully completed!"
echo " Activate virtualenv using: source .venv/bin/activate"
echo " Compile the Go engine with: make build-go"
echo "=========================================="
