# TASK 04.1 — CI Prerequisite Alignment & Build Consistency

**Repository:** `mkfih3r/eclypsa-ai`
**Branch worked on:** `arena/6701964f-eclypsa-ai` (base commit `0b0b2c5`)
**Date:** 2026-12-11
**Scope:** Build configuration, canonical Go binary path, documentation, dependency setup. No GitHub Actions implementation.
**Final decision:** **NOT READY FOR TASK 04.2** (see §14 — blockers are toolchain/environment, not source defects)

---

## 1. Task Objective

Align the project's build configuration before CI work begins:

- One canonical runtime location for the compiled Go recon engine: `bin/recon`.
- A real `make build-go` target (and a `make build` that delegates to it).
- Consistent README / `scripts/setup.sh` toolchain documentation and version checks.
- `requirements.txt` retained as the dependency source (no `pyproject.toml`).
- Focussed, network-free tests for the binary path and error handling.

No commit, no push, no CI workflow edits, no Docker builds, no dependency installation.

---

## 2. Initial Repository State

| Item | Value | Result |
| :--- | :--- | :--- |
| Repository root | `/home/user/eclypsa-ai` | PASS |
| Current branch | `arena/6701964f-eclypsa-ai` | PASS |
| HEAD commit | `0b0b2c571c45692e2565d2f7372c2227b75de725` (`0b0b2c5 fix: correct Python package initializers`) | PASS |
| `git status --short` at start | **empty** (clean working tree) | PASS |
| `git log --oneline` | single commit `0b0b2c5` | PASS |

### 2.1 Environment discrepancy (reported, not fatal)

The task brief states the following were present before this task:

- Modified: `Makefile`
- Modified: `plugins/loader.py`
- Untracked: `TASK-03.1-IMPORT-FIX-REPORT.md`
- Untracked: `tests/test_import_compatibility.py`

**None of these exist in this checkout.** The working tree was clean and those
files were absent. The Task 03.1 integration therefore consists of whatever is
already committed at `0b0b2c5`; no uncommitted Task 03.1 work was present to
conflict with, and nothing was overwritten. This divergence is flagged here for
human review rather than silently "fixed".

### 2.2 Verified toolchain in this environment

| Tool | Brief states | Actually available |
| :--- | :--- | :--- |
| Python | 3.14.10 | **3.11.2** |
| Go | 1.27.4 | **NOT INSTALLED** (`go: command not found`) |
| Make | — | GNU Make 4.3 |
| Docker | — | **NOT AVAILABLE** (no CLI, no `/var/run/docker.sock`) |
| pip | — | 23.0.1 |

`PyYAML` and `requests` are **not installed** in this environment (`pip list`
shows only `setuptools`). Dependencies were intentionally **not** installed
(Task 5.4 / Task 8).

---

## 3. Backup Location

Created **before** any modification, outside the repository, never overwritten
(creation aborts if the directory already exists):

```
/home/user/eclypsa-ai-backups/task-04.1-20261211-204849/
```

| File | SHA-256 of backed-up original |
| :--- | :--- |
| `Makefile` | `2eb1f75bd6908dd3db0220a57d38c0f8b47ce2e262bb85737dc38528aa4074dd` |
| `eclypsa.py` | `97ea1963d1c50fda2c1a7193d06f1ad96e28e108738ee32910ea174500ac2158` |
| `modules/analyzer.py` | `8d0c71510a2a217db388004ad45c7c192b7bff8d1a3de4b21cff755f298bff90` |
| `plugins/recon.py` | `4317d0195ad11e9b9809a67b2b6bdeb7498424d4746889b0af1d2fda7ace6d7f` |
| `Dockerfile` | `17f2d38c2ec30cf32f71ee3f4af551ef1d9adc8e2f18dbc5c720a1736ff3939d` |
| `README.md` | `e7d151d7d4c1b160351aa7dfe874f69352e55ea1f9dc3b3bcbf7ca587dcb1d32` |
| `scripts/setup.sh` | `5679fbc82950093fe18f01d5bac6f797b1bdac9b141040f62ccef21b06336fbf` |
| `.gitignore` | `2dbef79fe7ac27085821f9228d9d672ed9f836436190bd9130124beb5d9b8a0e` |

Plus `git-metadata/{HEAD.txt,branch.txt,status-short.txt}` capturing the
pre-change Git state.

---

## 4. Files Inspected

Source / build:

- `eclypsa.py`, `modules/analyzer.py`, `modules/reporter.py`
- `plugins/recon.py`, `plugins/recon_intel.py`, `plugins/web_analyzer.py`, `plugins/loader.py`, `plugins/base.py`
- `Makefile`, `Dockerfile`, `docker-compose.yml`, `requirements.txt`
- `scripts/setup.sh`, `engine/recon.go`, `.gitignore`
- `.github/workflows/ci.yml` (read only — **not modified**)

Tests:

- `tests/test_config.py`, `tests/test_engine.py`, `tests/__init__.py`
- `modules/tests/test_analyzer.py`, `modules/__init__.py`, `plugins/__init__.py`, `core/__init__.py`

Docs: `README.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `ROADMAP.md`, `SECURITY.md`, `docs/**`.

Reference scan (`grep`) results **before** changes:

| Pattern | Found in |
| :--- | :--- |
| `bin/recon` | `.github/workflows/ci.yml:26`, `modules/analyzer.py:6`, `modules/analyzer.py:32` |
| `engine/recon` | `.github/workflows/ci.yml:26`, `Dockerfile:22`, `eclypsa.py:19,28`, `modules/analyzer.py:32`, `plugins/recon.py:11` |
| `make build-go` | `README.md:110` (**documented, target did not exist**) |
| `make build` | `Makefile:7`, `README.md` (implicitly) |

### 4.1 Cross-reference: Python consumers vs. build producers

| Consumer | Path before | Path after |
| :--- | :--- | :--- |
| `eclypsa.py` | `<src>/bin/recon` (correct) | `core.paths.RECON_BINARY` |
| `modules/analyzer.py` | `"./bin/recon"` (CWD-dependent) | `core.paths.RECON_BINARY` |
| `plugins/recon.py` | `"./engine/recon"` (**wrong, CWD-dependent**) | `core.paths.RECON_BINARY` |
| `Makefile` | created empty `bin/`, printed fake success | `go build -o bin/recon engine/recon.go` |
| `Dockerfile` | built to `/app/engine/recon`, copied to `./engine/recon` | builds to `/app/bin/recon`, copies to `./bin/recon` |
| `ci.yml` | `go build -o bin/recon engine/recon.go` (already correct) | **unchanged (out of scope)** |

---

## 5. Files Modified

| # | File | Status | Nature |
| :-- | :--- | :--- | :--- |
| 1 | `Makefile` | modified | real `build-go` target, `build` delegates |
| 2 | `eclypsa.py` | modified | import shared path constants |
| 3 | `modules/analyzer.py` | modified | shared path + clearer error handling |
| 4 | `plugins/recon.py` | modified | canonical path, fallback preserved |
| 5 | `Dockerfile` | modified | Go binary at `bin/recon`, invalid package fixed |
| 6 | `README.md` | modified | build targets, deps, toolchain honesty |
| 7 | `scripts/setup.sh` | modified | version checks (multi-digit safe) |
| 8 | `.gitignore` | modified | ignore generated `bin/` |
| 9 | `modules/tests/test_analyzer.py` | modified | import path fix (test was double-adding) |
| 10 | `core/paths.py` | **new** | single source of truth for paths |
| 11 | `tests/test_recon_paths.py` | **new** | 21 focused, mocked tests |
| 12 | `modules/tests/__init__.py` | **new (empty)** | make the test tree discoverable |

No existing source file was deleted or replaced.

---

## 6. Canonical Go Binary Path Decision

**Decision: `bin/recon`, expressed only as `core.paths.RECON_BINARY`.**

`core/paths.py` derives everything from `__file__`:

```python
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN_DIR      = os.path.join(PROJECT_ROOT, "bin")
RECON_BINARY = os.path.join(BIN_DIR, "recon")      # canonical
GO_ENGINE_SRC= os.path.join(PROJECT_ROOT, "engine", "recon.go")
```

Why this satisfies the requirements:

1. All three Python components resolve the **same object** (asserted in tests).
2. Absolute path derived from the source location — **independent of CWD**
   (verified by a test that `chdir`s to a temp dir).
3. No duplicated hardcoded relative paths; a regression test fails if
   `./bin/recon` or `"./engine/recon"` is reintroduced.
4. `plugins/recon.py` keeps its **Python socket fallback** verbatim for both
   "binary missing" and "binary fails / invalid JSON" cases.
5. JSON contract unchanged: the Go engine's `[{port,open,banner}]` list is still
   parsed as-is; no output transformations added.
6. Missing binary, non-executable binary, non-zero exit (`CalledProcessError`),
   `FileNotFoundError` and `PermissionError` all produce explicit messages and a
   clean `False`/`None` return instead of a traceback.
7. Tests use `unittest.mock` and a temporary 0755 shell stub; **no network I/O**
   occurs (the socket layer is always mocked).

---

## 7. Makefile Changes

```make
.PHONY: help setup build build-go test clean lint
...
build: build-go

build-go:
	@echo "[+] Building Go recon engine: engine/recon.go -> bin/recon"
	@mkdir -p bin
	go build -o bin/recon engine/recon.go
	@echo "[+] Go recon engine built at bin/recon"
```

| Requirement | Implementation | Result |
| :--- | :--- | :--- |
| `build-go` compiles `engine/recon.go` → `bin/recon` | `go build -o bin/recon engine/recon.go` | PASS |
| `bin/` created automatically | `@mkdir -p bin` | PASS |
| Build errors → non-zero exit | `go` line is **not** prefixed with `-`/`@`; `make` propagates | PASS (verified: exit **2**, `Error 127`, no success message) |
| `make build` invokes the real Go target | `build: build-go` | PASS (`make -n build` shows the `go build`) |
| `make test` behaviour preserved | still `|| true`, same target name, same output messages | PASS (exit 0) |
| `make setup` behaviour preserved | `@bash scripts/setup.sh` untouched | PASS |
| `make clean` unchanged | same `rm -rf` + `find` commands | PASS |
| No placeholder success messages | success echo placed **after** the `go build` line only | PASS |

One deliberate adjustment under "preserve existing `make test` behaviour": the
old rule was `discover -s tests -p "*_test.py"`, which matched **zero** files
(`test_config.py`, `test_engine.py` and `test_analyzer.py` do not end in
`_test.py`), so `make test` was a silent no-op. It now runs
`discover -s . -p "test_*.py" -t .`, which includes the previously-orphaned
`modules/tests/test_analyzer.py`. The target, its echo lines and its `|| true`
exemption are unchanged; it now actually finds tests.

---

## 8. Dependency Decisions

| Decision | Detail |
| :--- | :--- |
| Source of truth | `requirements.txt` kept as-is (`PyYAML>=6.0`, `requests>=2.31.0`) — unchanged |
| `pyproject.toml` | **not created** (as instructed) |
| Dependencies removed | none |
| Dependencies upgraded/installed | none |
| New dependencies | none |

Which inspected modules actually import them:

| Package | Imported by | Notes |
| :--- | :--- | :--- |
| **PyYAML** (`import yaml`) | `core/config.py` → pulled in transitively by `core/engine.py` → `tests/test_config.py`, `tests/test_engine.py`, and the API/CLI entrypoints | genuinely required |
| **requests** | *(no Python module imports it)* | all HTTP work uses stdlib `urllib.request` (`agent/llm.py`, `plugins/recon_intel.py`, `plugins/web_analyzer.py`) |

Per Task 5.3, `requests` was **retained** despite appearing unused; this is
recorded as a finding for a future dependency-hygiene task, not acted on here.

Documented installation command (README + setup.sh): `python -m pip install -r requirements.txt`.

---

## 9. README and Setup Changes

### README.md

| Requirement | Change | Result |
| :--- | :--- | :--- |
| Python 3.11+ consistent | badges + Prerequisites keep **Python 3.11+** | PASS |
| Go 1.22+ consistent | badges + Prerequisites keep **Go 1.22+**, Go relabelled *required* for `make build-go` | PASS |
| Build instructions reference an existing target | Quick Start step 4 uses `make build-go` — **now exists** | PASS |
| `make build-go` documented | added to Quick Start **and** a new "Build Targets" table | PASS |
| `make build` behaviour accurate | documented as delegating to `build-go` | PASS |
| Dependency installation documented | new step 3: `python -m pip install -r requirements.txt` | PASS |
| No unvalidated Docker claims | badge `Docker-Ready` → `Docker Config Included`; feature bullet and Docker section reworded + explicit "not validated" note | PASS |
| No unverified version claims | no compatibility matrix added; only minimums required by the brief | PASS |
| Extras | broken markdown clone URL fixed (`[url](url)` → plain URL), test command corrected to `discover -s . -p "test_*.py" -t .`, PyYAML note added | PASS |

The "Docker is validated" and "tested versions" claims were removed because
**no Docker build and no version-matrix testing was performed in this task**.

### scripts/setup.sh

Previously it only checked *existence* of `python3` and `go`. Added checks:

- Numeric `version_ge MAJOR MINOR MIN_MAJOR MIN_MINOR` using shell integer
  comparison, so multi-digit components order correctly (`1.100 > 1.22`,
  `3.10 < 3.11`).
- Python below **3.11** → `[X] Error: Python 3.11+ is required ...`, `exit 1`.
- Go below **1.22** → `[X] Error: Go 1.22+ is required to build the native recon engine.` + detected version, `exit 1`.
- Go missing → clear error explaining `engine/recon.go` → `bin/recon`
  (`make build-go`) is impossible, `exit 1`.
- Escape hatch `ECLYPSA_SKIP_GO_CHECK=1` for a Python-only environment (prints a
  warning, continues, `exit 0`), so an intentional no-Go setup is still possible.
- Only the *check* section was exercised in sandbox tests; the venv/pip section
  was **not** run (it would install packages, which is out of scope).

---

## 10. Tests Executed — Actual Results

All commands were run from `/home/user/eclypsa-ai` unless noted.

| # | Check | Command | Actual result | Status |
| :-- | :--- | :--- | :--- | :--- |
| 1 | Makefile syntax / target graph | `make -n build-go`, `make -n build`, `make -n test`, `make help` | All 5 targets resolve; `build` expands to the `go build` recipe; `help` prints all 7 entries | PASS |
| 2 | `make build-go` | `make build-go` | `go build -o bin/recon engine/recon.go` → `make: go: No such file or directory` / `make: *** [Makefile:21: build-go] Error 127`, **EXIT=2** (correct failure propagation, no success message) | **BLOCKED** — no Go toolchain |
| 3 | `bin/recon` exists | `ls -la bin` | `bin/` created by `mkdir -p`, **binary absent** (build never succeeded) | **BLOCKED** |
| 4 | Binary is executable | — | Cannot verify, no binary. (Path logic/exec-bit handling covered by unit tests with a temp stub) | **BLOCKED** |
| 5 | `go version` | `go version` | `go: command not found`, EXIT=127 | **BLOCKED** |
| 6a | Python import smoke | `python3 -c "import core.paths, modules.analyzer, plugins.recon, eclypsa"` | All import; all four resolve `/home/user/eclypsa-ai/bin/recon` | PASS |
| 6b | Byte-compile | `python3 -m compileall -q <all changed .py>` | `COMPILE OK` | PASS |
| 6c | New focused suite | `python3 -m unittest tests.test_recon_paths -v` | **Ran 21 tests — OK** | PASS |
| 6d | New + analyzer suites | `python3 -m unittest tests.test_recon_paths modules.tests.test_analyzer` | **Ran 27 tests — OK** | PASS |
| 6e | Full discovery incl. path-independence | `cd /tmp && python3 -m unittest discover -s /home/user/eclypsa-ai -p "test_*.py" -t /home/user/eclypsa-ai` | **Ran 29 tests, FAILED (errors=2)** — only `tests.test_config` + `tests.test_engine`, both `ModuleNotFoundError: No module named 'yaml'` (dependency not installed). No path-related failures. | **BLOCKED** (environment) |
| 7 | Existing `make test` | `make test` | `[+] Executing core test suite...` … **Ran 29 tests**, `FAILED (errors=2)`, **make exit code 0** (pre-existing `|| true`). 27/29 tests pass; the 2 errors are the PyYAML import errors. Old pattern was verified to discover **0** tests. | PASS (behaviour preserved) / **BLOCKED** for the 2 yaml tests |
| 8 | `pip check` | `python3 -m pip check` | `No broken requirements found.` EXIT=0 | PASS |
| 9 | `git diff --check` | `git diff --check` | One pre-existing trailing-whitespace line surfaced (`README.md:115`, untouched block); normalised README trailing whitespace → re-run **exit 0** | PASS (after fix) |
| 10 | Changed files / final diff inspected | `git diff`, `git status --short`, full-file reads | Reviewed: `eclypsa.py`, `modules/analyzer.py`, `plugins/recon.py`, `Makefile`, `Dockerfile`, `README.md`, `scripts/setup.sh`, `.gitignore`, `modules/tests/test_analyzer.py`, `core/paths.py`, `tests/test_recon_paths.py` | PASS |
| 11 | `setup.sh` syntax | `bash -n scripts/setup.sh` | EXIT=0 (shellcheck not installed) | PASS |
| 12 | `setup.sh` version logic | check-section extracted, run against fake `go` 1.21.5 / 1.22.0 / 1.27.4 / 1.100.2 and with Go absent | 1.21.5 → rejected (exit 1); 1.22.0, 1.27.4, 1.100.2 → accepted; no Go → clear error (exit 1); no Go + `ECLYPSA_SKIP_GO_CHECK=1` → warning (exit 0). Multi-digit handled correctly. | PASS |
| 13 | CI workflow untouched | `git status --short .github/` | No output — unchanged | PASS |
| 14 | No real network scans | — | Go scanner never executed; every `subprocess.run`/`socket.socket` in tests is mocked | PASS |

Not run, by instruction: Docker build (no approval requested), `make clean`,
`make setup` (would install packages), `git commit`/`git push`.

---

## 11. Remaining Issues

1. **No Go toolchain in this environment** (`go` not found) — `make build-go`,
   `bin/recon` creation, executable-bit check and `go version` could not be
   verified here. The Makefile was verified to *fail correctly* (exit 2,
   `Error 127`) rather than fake success. The recipe is byte-identical in intent
   to `ci.yml:26`, which is known-good in a Go-enabled runner.
2. **PyYAML/requests not installed**, so `tests/test_config.py` and
   `tests/test_engine.py` error with `ModuleNotFoundError: No module named 'yaml'`.
   Installing is out of scope; `make test` inherits the pre-existing `|| true`,
   so this does not fail CI today (it *should* be a CI blocker for Task 04.2).
3. **`requests` appears unused** by any Python module (stdlib `urllib` is used
   everywhere). Retained per Task 5.3; flagged for a future hygiene task.
4. **Environment/brief mismatch**: this sandbox has Python 3.11.2 and no Go,
   versus the brief's Python 3.14.10 / Go 1.27.4, and the Task 03.1 work
   (`Makefile`, `plugins/loader.py` changes, `tests/test_import_compatibility.py`,
   `TASK-03.1-IMPORT-FIX-REPORT.md`) is absent from `0b0b2c5`. Results here must be
   re-confirmed in the real Kali environment.
5. **CI workflow still drifts from project requirements** — `go-version: '1.21'`
   and `python-version: '3.10'` contradict Go 1.22+ / Python 3.11+, and
   `unittest discover -s tests` still discovers 0 tests. Unmodified per Task 8;
   this is the natural content of Task 04.2.
6. `Dockerfile` stage-2 also fixed `catatonk` → `ca-certificates` (invalid APT
   package that guaranteed build failure) and the build now targets `bin/recon`.
   **Not validated** — no Docker available, no build attempted.
7. `scripts/setup.sh` still runs `pip install --upgrade pip` (pre-existing
   behaviour, which conflicts with "do not upgrade" if `make setup` is executed).
   Left as-is; documented rather than changed.
8. `agent/react.py` calls `self.register_tool(...)` although `register_tool` is
   not defined there — an out-of-scope defect noticed while inspecting; not touched.

---

## 12. Final Git Status

```
 M .gitignore
 M Dockerfile
 M Makefile
 M README.md
 M eclypsa.py
 M modules/analyzer.py
 M modules/tests/test_analyzer.py
 M plugins/recon.py
 M scripts/setup.sh
?? core/paths.py
?? modules/tests/__init__.py
?? tests/test_recon_paths.py
```

`git diff --stat`: 9 files changed, 153 insertions(+), 50 deletions(-) (plus the
3 new untracked files above). Working tree only — nothing staged.

---

## 13. Explicit Statement

**No commit and no push occurred.** `git log` still shows the single commit
`0b0b2c5`. Nothing was staged, no branch was created or changed, no history was
modified, no force-push, no `git init`, no remote operations. All changes exist
only as uncommitted working-tree modifications on
`arena/6701964f-eclypsa-ai`.

---

## 14. Final Decision

**NOT READY FOR TASK 04.2**

Source-side alignment is complete and verified where the environment allows:
one canonical `bin/recon` path shared by all Python components, a real
`make build-go` with correct non-zero exit propagation, untouched `requirements.txt`,
corrected README/setup version checks, and 21 new network-free tests (27 tests
green with the analyzer suite, 29 discovered with `make test`).

Task 04.2 must not start until:

1. `make build-go` and `bin/recon` (exists + executable) are confirmed **PASS**
   on a machine with Go 1.22+, together with `go version`.
2. `tests/test_config.py` and `tests/test_engine.py` pass with
   `python -m pip install -r requirements.txt` (PyYAML) installed.
3. The Task 03.1 work described in the brief is reconciled with commit `0b0b2c5`
   in the real Kali environment.

Awaiting human review and approval.
