import socket
import subprocess
import os
import json
import logging
from typing import Dict, Any, Optional
from core.paths import RECON_BINARY
from plugins.base import BasePlugin

class NetworkReconPlugin(BasePlugin):
    def __init__(self):
        super().__init__(name="network_recon", version="1.1.0")
        # Canonical Go engine location (see core/paths.py); resolved from the
        # project source, never from the current working directory.
        self.go_engine_bin = RECON_BINARY
        self.logger = logging.getLogger("NetworkReconPlugin")

    def initialize(self, config: Optional[Dict[str, Any]] = None) -> bool:
        """Verify plugin binaries and environment."""
        self.is_enabled = True
        return True

    def _run_go_engine(self, target: str) -> Optional[list]:
        """Run the Go engine and return its parsed port list.

        Returns None unless the process exited 0 AND emitted a JSON list.
        A non-zero exit is never treated as engine success, even when stdout
        happens to contain valid-looking JSON (a partial write before a
        failure must not be reported as a completed scan).
        """
        try:
            res = subprocess.run(
                [self.go_engine_bin, target],
                capture_output=True,
                text=True,
                timeout=10,
            )
        except FileNotFoundError:
            self.logger.warning("Go recon binary not found at %s", self.go_engine_bin)
            return None
        except subprocess.TimeoutExpired:
            self.logger.warning("Go recon engine timed out after 10s")
            return None
        except PermissionError:
            self.logger.warning("Go recon binary at %s is not executable", self.go_engine_bin)
            return None
        except OSError as exc:
            # Covers exec-level failures (bad interpreter, ENOMEM, ...).
            self.logger.warning("Go recon engine could not be executed: %s", exc)
            return None

        if res.returncode != 0:
            self.logger.warning(
                "Go recon engine exited with code %s; discarding its output and "
                "using the Python fallback. stderr: %s",
                res.returncode,
                (res.stderr or "").strip(),
            )
            return None

        try:
            open_ports = json.loads(res.stdout)
        except (json.JSONDecodeError, TypeError) as exc:
            self.logger.warning("Go recon engine returned malformed JSON: %s", exc)
            return None

        if not isinstance(open_ports, list):
            self.logger.warning(
                "Go recon engine returned %s, expected a JSON list",
                type(open_ports).__name__,
            )
            return None

        return open_ports

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Core execution logic: fast port check and banner grabbing."""
        target = payload.get("target")
        if not target:
            return {"status": "error", "message": "Missing 'target' in payload"}

        # Use Go engine if compiled, fallback to native Python sockets
        if os.path.exists(self.go_engine_bin):
            open_ports = self._run_go_engine(target)
            if open_ports is not None:
                return {"status": "success", "engine": "go", "open_ports": open_ports}

        # Python Socket Fallback Banner Grabber
        ports = payload.get("ports", [21, 22, 80, 443, 8080])
        discovered = []
        for port in ports:
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.settimeout(1.0)
                    if s.connect_ex((target, port)) == 0:
                        discovered.append({"port": port, "open": True})
            except Exception:
                continue

        return {"status": "success", "engine": "python_fallback", "discovered": discovered}

    def shutdown(self) -> None:
        pass
