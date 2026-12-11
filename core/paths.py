"""Single source of truth for project-level filesystem locations.

Every path here is derived from the location of this source file, so it stays
correct no matter what the current working directory is. Python components
must import these constants instead of hardcoding relative paths such as
``./bin/recon`` or ``./engine/recon``.
"""

import os

# <project root>/core/paths.py -> <project root>
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BIN_DIR = os.path.join(PROJECT_ROOT, "bin")

# Canonical runtime location of the compiled Go recon engine.
RECON_BINARY = os.path.join(BIN_DIR, "recon")

# Source file compiled by ``make build-go``.
GO_ENGINE_SRC = os.path.join(PROJECT_ROOT, "engine", "recon.go")
