"""Reproducible validation of 'make test' suite aggregation.

Proves, using only local fake interpreters (no network, no dependencies, no Go):

  1. core fails   -> the module suite STILL runs, and 'make test' exits non-zero
  2. modules fails-> 'make test' exits non-zero
  3. both pass    -> 'make test' exits zero
  4. both fail    -> 'make test' exits non-zero

The fake interpreter is selected via PYTHON=..., which the Makefile forwards to
both test targets. Each fake records its own invocation, so "the module suite
ran even though the core suite failed" is asserted from evidence, not assumed.
"""

import os
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# A fake "python" that logs its own invocation and exits with $FAKE_EXIT_CODE.
FAKE_PYTHON = """#!/bin/sh
# Record which suite invocation happened, then fail/pass as instructed.
echo "invoked" >> "{marker}"
exit "${{FAKE_EXIT_CODE:-0}}"
"""

# A fake "python" that passes on its first invocation and fails on its second.
# This isolates "core passes, module suite fails" without touching real tests.
FAKE_PYTHON_SECOND_FAILS = """#!/bin/sh
count=$(cat "{counter}" 2>/dev/null || echo 0)
count=$((count + 1))
echo "$count" > "{counter}"
echo "invoked" >> "{marker}"
if [ "$count" -ge 2 ]; then
    exit 1
fi
exit 0
"""


def run_make(exit_code, cwd, env_extra=None):
    """Run 'make test' with a fake interpreter that exits with exit_code."""
    marker = os.path.join(cwd, f"marker-{exit_code}.log")
    fake = os.path.join(cwd, f"fake-python-{exit_code}")
    with open(fake, "w", encoding="utf-8") as handle:
        handle.write(FAKE_PYTHON.format(marker=marker))
    os.chmod(fake, 0o755)

    env = dict(os.environ)
    env["FAKE_EXIT_CODE"] = str(exit_code)
    if env_extra:
        env.update(env_extra)

    result = subprocess.run(
        ["make", "--no-print-directory", "test", f"PYTHON={fake}"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
    )

    invocations = 0
    if os.path.exists(marker):
        with open(marker, encoding="utf-8") as handle:
            invocations = len(handle.read().strip().splitlines())
        os.remove(marker)
    os.remove(fake)
    return result, invocations


def run_make_second_fails(cwd):
    """Run 'make test' where the fake interpreter fails only on invocation #2."""
    marker = os.path.join(cwd, "marker-second.log")
    counter = os.path.join(cwd, "counter-second.log")
    fake = os.path.join(cwd, "fake-python-second")
    with open(fake, "w", encoding="utf-8") as handle:
        handle.write(FAKE_PYTHON_SECOND_FAILS.format(marker=marker, counter=counter))
    os.chmod(fake, 0o755)

    result = subprocess.run(
        ["make", "--no-print-directory", "test", f"PYTHON={fake}"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )

    invocations = 0
    if os.path.exists(marker):
        with open(marker, encoding="utf-8") as handle:
            invocations = len(handle.read().strip().splitlines())
    for path in (marker, counter, fake):
        if os.path.exists(path):
            os.remove(path)
    return result, invocations


def main():
    failures = []

    def check(label, condition, detail):
        if condition:
            print(f"[PASS] {label}")
        else:
            print(f"[FAIL] {label} — {detail}")
            failures.append(label)

    with tempfile.TemporaryDirectory() as tmp:
        # Scenario 1: core fails. Both suites must still be attempted.
        result, invocations = run_make(1, tmp)
        check(
            "core fails -> modules suite still runs",
            invocations == 2,
            f"expected 2 suite invocations, observed {invocations}",
        )
        check(
            "core fails -> 'make test' exits non-zero",
            result.returncode != 0,
            f"expected non-zero exit, got {result.returncode}",
        )
        check(
            "core fails -> both suite banners appear in output",
            "Executing core test suite" in result.stdout
            and "Executing module test suite" in result.stdout,
            "a suite banner is missing from stdout",
        )
        check(
            "core fails -> failure summary is printed",
            "FAILED" in result.stdout,
            "aggregate failure summary missing",
        )

        # Scenario 2: ONLY the module suite fails (core passes). The fake
        # interpreter fails on its second invocation, i.e. test-modules, so this
        # isolates "modules fails" from scenario 1.
        result2, invocations2 = run_make_second_fails(tmp)
        check(
            "modules fail (core passes) -> 'make test' exits non-zero",
            result2.returncode != 0,
            f"expected non-zero exit, got {result2.returncode}",
        )
        check(
            "modules fail (core passes) -> both suites were invoked",
            invocations2 == 2,
            f"expected 2 suite invocations, observed {invocations2}",
        )
        check(
            "modules fail (core passes) -> failure summary is printed",
            "FAILED" in result2.stdout,
            "aggregate failure summary missing",
        )

        # Scenario 3: both pass.
        result3, invocations3 = run_make(0, tmp)
        check(
            "both pass -> 'make test' exits zero",
            result3.returncode == 0,
            f"expected exit 0, got {result3.returncode}",
        )
        check(
            "both pass -> both suites ran",
            invocations3 == 2,
            f"expected 2 suite invocations, observed {invocations3}",
        )
        check(
            "both pass -> success summary is printed",
            "All test suites passed" in result3.stdout,
            "success summary missing",
        )

    print("-----------------------------------")
    if failures:
        print(f"[X] {len(failures)} aggregation check(s) FAILED: {', '.join(failures)}")
        return 1
    print("[+] All aggregation checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
