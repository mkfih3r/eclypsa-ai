"""Focused unit tests for Go recon binary path resolution and safe failure handling.

These tests never execute a real scan and never touch the network:

* path resolution is checked against ``core.paths`` only;
* every subprocess call is mocked;
* when a temporary fake binary is needed it is a local shell stub that prints
  a canned JSON payload and connects to nothing.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import paths
from modules import analyzer
from plugins.recon import NetworkReconPlugin

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestCanonicalPathResolution(unittest.TestCase):
    """The canonical Go binary path must be derived from the source location."""

    def test_project_root_is_repository_root(self):
        self.assertEqual(os.path.abspath(paths.PROJECT_ROOT), PROJECT_ROOT)

    def test_recon_binary_is_bin_recon_under_project_root(self):
        self.assertEqual(paths.RECON_BINARY, os.path.join(PROJECT_ROOT, "bin", "recon"))
        self.assertEqual(paths.BIN_DIR, os.path.join(PROJECT_ROOT, "bin"))

    def test_go_engine_source_path(self):
        self.assertEqual(paths.GO_ENGINE_SRC, os.path.join(PROJECT_ROOT, "engine", "recon.go"))

    def test_paths_are_absolute(self):
        self.assertTrue(os.path.isabs(paths.RECON_BINARY))
        self.assertTrue(os.path.isabs(paths.GO_ENGINE_SRC))

    def test_cwd_does_not_change_paths(self):
        """Resolution must not depend on the current working directory."""
        original_cwd = os.getcwd()
        try:
            os.chdir(tempfile.gettempdir())
            self.assertEqual(paths.RECON_BINARY, os.path.join(PROJECT_ROOT, "bin", "recon"))
        finally:
            os.chdir(original_cwd)

    def test_components_share_one_binary_path(self):
        """analyzer, the CLI entrypoint and the plugin must agree on the path."""
        import eclypsa

        self.assertEqual(analyzer.RECON_BINARY, paths.RECON_BINARY)
        self.assertEqual(eclypsa.RECON_BINARY, paths.RECON_BINARY)
        self.assertEqual(NetworkReconPlugin().go_engine_bin, paths.RECON_BINARY)

    def test_no_legacy_hardcoded_paths_remain(self):
        """Guard against re-introducing ``./bin/recon`` or ``./engine/recon``."""
        targets = [
            os.path.join(PROJECT_ROOT, "modules", "analyzer.py"),
            os.path.join(PROJECT_ROOT, "plugins", "recon.py"),
            os.path.join(PROJECT_ROOT, "eclypsa.py"),
        ]
        for target in targets:
            with open(target, encoding="utf-8") as handle:
                source = handle.read()
            self.assertNotIn("./bin/recon", source, target)
            self.assertNotIn('"./engine/recon"', source, target)


class TestAnalyzerBinaryHandling(unittest.TestCase):
    """check_environment / execute_recon behaviour without running a scan."""

    def test_check_environment_missing_binary(self):
        with mock.patch.object(analyzer, "RECON_BINARY", "/nonexistent/path/to/recon"):
            self.assertFalse(analyzer.check_environment())

    def test_check_environment_executable_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = os.path.join(tmp, "recon")
            with open(fake, "w", encoding="utf-8") as handle:
                handle.write("#!/bin/sh\necho '[]'\n")
            os.chmod(fake, 0o755)
            with mock.patch.object(analyzer, "RECON_BINARY", fake):
                self.assertTrue(analyzer.check_environment())

    def test_check_environment_non_executable_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = os.path.join(tmp, "recon")
            with open(fake, "w", encoding="utf-8") as handle:
                handle.write("not executable\n")
            os.chmod(fake, 0o644)
            with mock.patch.object(analyzer, "RECON_BINARY", fake):
                self.assertFalse(analyzer.check_environment())

    def test_execute_recon_uses_resolved_binary(self):
        completed = subprocess.CompletedProcess(
            args=["recon", "127.0.0.1"], returncode=0,
            stdout='[{"port": 80, "open": true}]', stderr="",
        )
        with mock.patch.object(analyzer.subprocess, "run", return_value=completed) as run_mock:
            output = analyzer.execute_recon("127.0.0.1")

        self.assertEqual(output, '[{"port": 80, "open": true}]')
        invoked = run_mock.call_args[0][0]
        self.assertEqual(invoked, [analyzer.RECON_BINARY, "127.0.0.1"])
        self.assertEqual(run_mock.call_args[1].get("check"), True)

    def test_execute_recon_handles_missing_binary(self):
        with mock.patch.object(analyzer.subprocess, "run", side_effect=FileNotFoundError):
            self.assertIsNone(analyzer.execute_recon("127.0.0.1"))

    def test_execute_recon_handles_permission_error(self):
        with mock.patch.object(analyzer.subprocess, "run", side_effect=PermissionError):
            self.assertIsNone(analyzer.execute_recon("127.0.0.1"))

    def test_execute_recon_handles_non_zero_exit(self):
        error = subprocess.CalledProcessError(returncode=2, cmd=["recon"], stderr="boom")
        with mock.patch.object(analyzer.subprocess, "run", side_effect=error):
            self.assertIsNone(analyzer.execute_recon("127.0.0.1"))

    def test_execute_recon_output_still_json_parsable(self):
        """JSON contract with the Go engine must be unchanged."""
        payload = [{"target": "127.0.0.1", "port": 22, "open": True, "banner": "OpenSSH"}]
        completed = subprocess.CompletedProcess(
            args=["recon", "127.0.0.1"], returncode=0,
            stdout=json.dumps(payload), stderr="",
        )
        with mock.patch.object(analyzer.subprocess, "run", return_value=completed):
            parsed = analyzer.parse_recon_output(analyzer.execute_recon("127.0.0.1"))
        self.assertEqual(parsed, payload)


class TestReconPluginGoEngine(unittest.TestCase):
    """The plugin must use the canonical binary and keep the Python fallback."""

    def test_plugin_go_binary_is_canonical(self):
        self.assertEqual(NetworkReconPlugin().go_engine_bin, paths.RECON_BINARY)

    def test_plugin_uses_go_engine_when_binary_present(self):
        plugin = NetworkReconPlugin()
        payload = [{"target": "127.0.0.1", "port": 80, "open": True}]
        completed = subprocess.CompletedProcess(
            args=["recon", "127.0.0.1"], returncode=0,
            stdout=json.dumps(payload), stderr="",
        )
        with mock.patch("plugins.recon.os.path.exists", return_value=True), \
                mock.patch("plugins.recon.subprocess.run", return_value=completed) as run_mock:
            result = plugin.execute({"target": "127.0.0.1"})

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["engine"], "go")
        self.assertEqual(result["open_ports"], payload)
        self.assertEqual(run_mock.call_args[0][0][0], paths.RECON_BINARY)

    def test_plugin_falls_back_to_python_when_binary_missing(self):
        plugin = NetworkReconPlugin()
        with mock.patch("plugins.recon.os.path.exists", return_value=False), \
                mock.patch("plugins.recon.socket.socket") as socket_mock:
            socket_mock.return_value.__enter__.return_value.connect_ex.return_value = 1
            result = plugin.execute({"target": "127.0.0.1", "ports": [80, 443]})

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["engine"], "python_fallback")
        self.assertEqual(result["discovered"], [])

    def test_plugin_falls_back_when_go_engine_fails(self):
        plugin = NetworkReconPlugin()
        with mock.patch("plugins.recon.os.path.exists", return_value=True), \
                mock.patch("plugins.recon.subprocess.run", side_effect=OSError("exec failed")), \
                mock.patch("plugins.recon.socket.socket") as socket_mock:
            socket_mock.return_value.__enter__.return_value.connect_ex.return_value = 0
            result = plugin.execute({"target": "127.0.0.1", "ports": [80]})

        self.assertEqual(result["engine"], "python_fallback")
        self.assertEqual(result["discovered"], [{"port": 80, "open": True}])

    def test_plugin_falls_back_on_invalid_json(self):
        plugin = NetworkReconPlugin()
        completed = subprocess.CompletedProcess(
            args=["recon", "127.0.0.1"], returncode=0, stdout="not-json", stderr="",
        )
        with mock.patch("plugins.recon.os.path.exists", return_value=True), \
                mock.patch("plugins.recon.subprocess.run", return_value=completed), \
                mock.patch("plugins.recon.socket.socket") as socket_mock:
            socket_mock.return_value.__enter__.return_value.connect_ex.return_value = 1
            result = plugin.execute({"target": "127.0.0.1", "ports": [80]})

        self.assertEqual(result["engine"], "python_fallback")

    def test_plugin_rejects_missing_target(self):
        self.assertEqual(
            NetworkReconPlugin().execute({})["status"], "error"
        )


class TestReconPluginRejectsUnsuccessfulGoExecution(unittest.TestCase):
    """A non-zero Go exit must never be reported as Go-engine success.

    Regression guard for the reviewed defect: the plugin used to parse stdout
    without inspecting the return code, so a partial write before a crash was
    reported as a completed scan. All subprocess/socket calls are mocked; no
    network access and no real scan occurs.
    """

    VALID_LOOKING_JSON = '[{"target": "127.0.0.1", "port": 22, "open": true}]'

    @staticmethod
    def _completed(returncode, stdout="", stderr=""):
        return subprocess.CompletedProcess(
            args=["recon", "127.0.0.1"], returncode=returncode, stdout=stdout, stderr=stderr
        )

    def test_nonzero_exit_with_valid_looking_json_is_not_go_success(self):
        """The core requirement: valid-looking stdout + rc!=0 => fallback."""
        completed = self._completed(
            returncode=1, stdout=self.VALID_LOOKING_JSON, stderr="panic: write after close"
        )
        with mock.patch("plugins.recon.os.path.exists", return_value=True), \
                mock.patch("plugins.recon.subprocess.run", return_value=completed), \
                mock.patch("plugins.recon.socket.socket") as socket_mock:
            socket_mock.return_value.__enter__.return_value.connect_ex.return_value = 1
            with self.assertLogs("NetworkReconPlugin", level="WARNING") as logs:
                result = plugin_result = NetworkReconPlugin().execute({"target": "127.0.0.1"})

        self.assertEqual(result["engine"], "python_fallback")
        self.assertNotIn("open_ports", result)
        self.assertIn("exited with code 1", " ".join(logs.output))
        self.assertNotEqual(plugin_result.get("engine"), "go")

    def test_nonzero_exit_does_not_leak_go_open_ports(self):
        """The parsed-before-check bug specifically: ports must not surface."""
        completed = self._completed(returncode=2, stdout=self.VALID_LOOKING_JSON)
        with mock.patch("plugins.recon.os.path.exists", return_value=True), \
                mock.patch("plugins.recon.subprocess.run", return_value=completed), \
                mock.patch("plugins.recon.socket.socket") as socket_mock:
            socket_mock.return_value.__enter__.return_value.connect_ex.return_value = 1
            with self.assertLogs("NetworkReconPlugin", level="WARNING"):
                result = NetworkReconPlugin().execute({"target": "127.0.0.1"})
        self.assertNotIn(22, [entry.get("port") for entry in result.get("discovered", [])])
        self.assertNotIn("open_ports", result)

    def test_execution_failure_falls_back(self):
        """exec-level failure (OSError) must fall back, not raise."""
        with mock.patch("plugins.recon.os.path.exists", return_value=True), \
                mock.patch("plugins.recon.subprocess.run", side_effect=OSError("exec failed")), \
                mock.patch("plugins.recon.socket.socket") as socket_mock:
            socket_mock.return_value.__enter__.return_value.connect_ex.return_value = 0
            with self.assertLogs("NetworkReconPlugin", level="WARNING") as logs:
                result = NetworkReconPlugin().execute({"target": "127.0.0.1", "ports": [80]})

        self.assertEqual(result["engine"], "python_fallback")
        self.assertEqual(result["discovered"], [{"port": 80, "open": True}])
        self.assertIn("could not be executed", " ".join(logs.output))

    def test_timeout_falls_back(self):
        with mock.patch("plugins.recon.os.path.exists", return_value=True), \
                mock.patch("plugins.recon.subprocess.run",
                           side_effect=subprocess.TimeoutExpired(cmd="recon", timeout=10)), \
                mock.patch("plugins.recon.socket.socket") as socket_mock:
            socket_mock.return_value.__enter__.return_value.connect_ex.return_value = 1
            with self.assertLogs("NetworkReconPlugin", level="WARNING") as logs:
                result = NetworkReconPlugin().execute({"target": "127.0.0.1", "ports": [80]})

        self.assertEqual(result["engine"], "python_fallback")
        self.assertIn("timed out", " ".join(logs.output))

    def test_permission_error_falls_back(self):
        with mock.patch("plugins.recon.os.path.exists", return_value=True), \
                mock.patch("plugins.recon.subprocess.run", side_effect=PermissionError), \
                mock.patch("plugins.recon.socket.socket") as socket_mock:
            socket_mock.return_value.__enter__.return_value.connect_ex.return_value = 1
            with self.assertLogs("NetworkReconPlugin", level="WARNING"):
                result = NetworkReconPlugin().execute({"target": "127.0.0.1", "ports": [80]})
        self.assertEqual(result["engine"], "python_fallback")

    def test_malformed_json_falls_back(self):
        completed = self._completed(returncode=0, stdout='[{"port": 22, "open": tr')
        with mock.patch("plugins.recon.os.path.exists", return_value=True), \
                mock.patch("plugins.recon.subprocess.run", return_value=completed), \
                mock.patch("plugins.recon.socket.socket") as socket_mock:
            socket_mock.return_value.__enter__.return_value.connect_ex.return_value = 1
            with self.assertLogs("NetworkReconPlugin", level="WARNING") as logs:
                result = NetworkReconPlugin().execute({"target": "127.0.0.1", "ports": [80]})

        self.assertEqual(result["engine"], "python_fallback")
        self.assertIn("malformed JSON", " ".join(logs.output))

    def test_non_list_json_falls_back(self):
        completed = self._completed(returncode=0, stdout='{"port": 22}')
        with mock.patch("plugins.recon.os.path.exists", return_value=True), \
                mock.patch("plugins.recon.subprocess.run", return_value=completed), \
                mock.patch("plugins.recon.socket.socket") as socket_mock:
            socket_mock.return_value.__enter__.return_value.connect_ex.return_value = 1
            with self.assertLogs("NetworkReconPlugin", level="WARNING") as logs:
                result = NetworkReconPlugin().execute({"target": "127.0.0.1", "ports": [80]})

        self.assertEqual(result["engine"], "python_fallback")
        self.assertIn("expected a JSON list", " ".join(logs.output))

    def test_successful_exit_zero_still_returns_go_result(self):
        """Positive control: rc==0 + valid list must still be Go success."""
        payload = [{"target": "127.0.0.1", "port": 22, "open": True}]
        completed = self._completed(returncode=0, stdout=json.dumps(payload))
        with mock.patch("plugins.recon.os.path.exists", return_value=True), \
                mock.patch("plugins.recon.subprocess.run", return_value=completed):
            result = NetworkReconPlugin().execute({"target": "127.0.0.1"})

        self.assertEqual(result["engine"], "go")
        self.assertEqual(result["open_ports"], payload)

    def test_exit_code_is_read_not_swallowed(self):
        """The return code must be inspected explicitly (not just via check=)."""
        completed = self._completed(returncode=42, stdout=self.VALID_LOOKING_JSON)
        plugin = NetworkReconPlugin()
        with mock.patch("plugins.recon.os.path.exists", return_value=True), \
                mock.patch("plugins.recon.subprocess.run", return_value=completed):
            parsed = plugin._run_go_engine("127.0.0.1")
        self.assertIsNone(parsed)

    def test_no_network_touched_when_go_engine_rejected(self):
        """socket.socket must only be called by the python fallback path."""
        completed = self._completed(returncode=1, stdout=self.VALID_LOOKING_JSON)
        with mock.patch("plugins.recon.os.path.exists", return_value=True), \
                mock.patch("plugins.recon.subprocess.run", return_value=completed), \
                mock.patch("plugins.recon.socket.socket") as socket_mock:
            socket_mock.return_value.__enter__.return_value.connect_ex.return_value = 1
            with self.assertLogs("NetworkReconPlugin", level="WARNING"):
                NetworkReconPlugin().execute({"target": "127.0.0.1", "ports": [80, 443]})
        self.assertEqual(socket_mock.call_count, 2)


if __name__ == "__main__":
    unittest.main()
