<div align="center">
<img src="assets/eclypsa-banner.png" alt="ECLYPSA AI Banner" width="100%">

<br/>

# 🛡️ ECLYPSA AI

**Autonomous, Privacy-First & High-Performance AI Platform for Security & Automation**

[![Version](https://img.shields.io/badge/version-v0.0.1--alpha-blue.svg)](https://github.com/eclypsa-ai/eclypsa-ai/releases) [![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/) [![Go](https://img.shields.io/badge/Go-1.22+-00ADD8?style=flat&logo=go&logoColor=white)](https://golang.org/) [![Docker](https://img.shields.io/badge/Docker-Config%20Included-2496ED?style=flat&logo=docker&logoColor=white)](https://www.docker.com/) [![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

[Architecture](#-system-architecture) • [Quick Start](#-quick-start) • [Docker Deployment](#-docker-deployment) • [Plugin Development](#-developing-plugins) • [Contributing](#-contributing)

</div>

---

## 👁️ Overview

**ECLYPSA AI** is a modular, privacy-focused open-source AI platform engineered for security automation, high-speed reconnaissance, and autonomous task execution. By coupling a pythonic **ReAct (Reasoning + Acting) Agent Loop** with a **high-performance Go execution engine**, ECLYPSA AI bridges the gap between local/cloud LLM intelligence and low-latency system-level operations.

Designed to operate seamlessly on-premises with local models (**Ollama / Llama 3**) or via cloud providers (**OpenAI / Groq**), ECLYPSA AI ensures complete data privacy for security research and offensive automation pipelines.

---

## ✨ Key Features

- 🧠 **Autonomous ReAct Engine:** Built-in reasoning loop allowing agents to evaluate tasks, plan multi-step actions, execute tools, and reflect on observations.
- ⚡ **Go-Powered High-Speed Subsystem:** Multithreaded TCP port scanner and network banner grabber compiled natively in Go for near-zero latency.
- 🔌 **Dynamic Plugin Architecture:** Hot-swappable, isolated plugin loader allowing easy extension with custom security skills and tools.
- 🔒 **Privacy-First & Local LLM Native:** First-class support for offline local execution via Ollama (`llama3`, `mistral`, etc.) without telemetry leaking.
- 🌐 **Embedded Control Center & REST API:** Native HTTP/REST API gateway and lightweight web dashboard for real-time task monitoring and telemetry.
- 🐳 **Multi-Stage Containerized Architecture:** Dockerfile and Docker Compose configuration provisioning both the core platform and an isolated local LLM environment out of the box.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[ECLYPSA Control Center<br/>Web Dashboard / CLI] -->|REST / CLI| B[ECLYPSA Core Engine]

    subgraph Core Engine Subsystem
        B --> C[API Gateway]
        B --> D[ReAct Agent Loop]
        B --> E[Config / Env Manager]
    end

    D --> F[Agent / Plugin Bridge]
    F --> G[Security Skills & Plugins<br/>Go Native Engine / Python]
    F --> H[Universal LLM Backends<br/>Ollama / OpenAI / Groq]

```

## 📁 Repository Structure

```text

eclypsa-ai/
├── agent/                  # Agent Framework (ReAct Engine, LLM Providers, Bridge)
│   ├── bridge.py           # Maps dynamic plugins to executable agent tools
│   ├── context.py          # Execution session context & step memory
│   ├── executor.py         # Base task executor
│   ├── llm.py              # Universal LLM Provider Interface (Ollama / OpenAI)
│   └── react.py            # ReAct (Reasoning & Acting) decision loop
├── api/                    # REST API & Web Dashboard Subsystem
│   └── server.py           # Native HTTP Server with Embedded Control Center
├── cli/                    # Command-Line Tooling
│   └── main.py             # CLI Entrypoint for agent execution & management
├── core/                   # Core Engine Subsystem
│   ├── config.py           # Configuration parser & env loader
│   └── engine.py           # System lifecycle, logging & health management
├── engine/                 # Native High-Performance Go Modules
│   └── recon.go            # Multithreaded TCP port scanner
├── plugins/                # Modular Skill System
│   ├── base.py             # Base abstract plugin interface
│   ├── loader.py           # Dynamic plugin discovery & loader
│   └── recon.py            # Network reconnaissance plugin
├── tests/                  # Unit Test Suite
│   ├── test_config.py      # Configuration tests
│   └── test_engine.py      # Core engine tests
├── scripts/                # Utility & Automation Scripts
│   └── setup.sh            # Automated project setup script
├── Dockerfile              # Multi-stage production container build
├── docker-compose.yml      # Orchestration for Core Engine & Ollama LLM
├── Makefile                # Build, test, and automation task runner
└── requirements.txt        # Python dependency manifest

```
## 🚀 Quick Start
### Prerequisites
 * **Python 3.11+** (required)
 * **Go 1.22+** (required to compile the native recon engine locally via `make build-go`)
 * **GNU Make** (optional, but recommended — used by `make build-go`, `make test`)
 * **Ollama** (Recommended for local model inference)
### Local Installation
 1. **Clone the repository:**
   ```bash
   git clone https://github.com/mkfih3r/eclypsa-ai.git
   cd eclypsa-ai

   ```
 2. **Run automated setup** (creates `.venv`, installs `requirements.txt`):
   ```bash
   chmod +x scripts/setup.sh
   ./scripts/setup.sh

   ```
   The setup script verifies the Python and Go versions and exits non-zero if
   Python is below 3.11 or Go is below 1.22. For a Python-only environment
   without a Go toolchain, run `ECLYPSA_SKIP_GO_CHECK=1 ./scripts/setup.sh`.
 3. **Install Python dependencies manually** (equivalent to what setup does):
   ```bash
   python -m pip install -r requirements.txt

   ```
 4. **Compile the Go engine module** (produces `bin/recon`):
   ```bash
   make build-go

   ```
   `make build-go` runs `go build -o bin/recon engine/recon.go` and creates
   `bin/` automatically. `make build` currently performs the same Go build.
 5. **Verify environment via test suite:**
   ```bash
   make test

   ```
### Build Targets
| Target | Behaviour |
| :--- | :--- |
| `make build-go` | Compiles `engine/recon.go` into the canonical runtime binary `bin/recon`. Fails with a non-zero exit code if the Go build fails. |
| `make build` | Builds all core binaries. Currently delegates to `build-go` (the Go recon engine is the only binary target). |
| `make test` | Runs **both** unit test suites (`tests/` and `modules/tests/`) in one aggregated recipe. Both suites always execute, even if the first fails; the target exits non-zero if either suite fails. |
| `make verify-test-aggregation` | Self-check proving the `make test` aggregation semantics (core-fails, modules-fails, both-pass) using local fake interpreters. No network, no dependencies. |
| `make setup` | Runs `scripts/setup.sh`. |
| `make clean` | Removes `bin/`, `.venv/`, build artifacts and `__pycache__` directories. |

The Go recon engine is always resolved from the project source location
(`bin/recon` relative to the repository root, see `core/paths.py`), never from
the current working directory.
## 💻 Usage & CLI Interface
### Running Autonomous Security Tasks
Execute tasks using the local **Ollama** provider:
```bash
python -m cli.main agent --task "Perform a network port recon scan on target 127.0.0.1 and summarize open ports." --provider ollama --model llama3

```
Execute tasks using **OpenAI**:
```bash
python -m cli.main agent --task "Analyze target 192.168.1.1 for open services." --provider openai --api-key YOUR_API_KEY --model gpt-4o

```
### Launching API & Web Dashboard
Start the integrated REST API Gateway and Dashboard Control Center:
```bash
python -m api.server

```
Navigate to http://localhost:8080 in your browser to access the **ECLYPSA Operational Dashboard**.
## 🐳 Docker Deployment
Create the `Dockerfile`/`docker-compose.yml` configuration to deploy ECLYPSA AI along with a fully local Ollama LLM container:
```bash
# Build and spin up containers
docker-compose up --build -d

# Check running services
docker ps

```
Access the dashboard at http://localhost:8080.

> **Note:** The Docker configuration is provided in this repository but the
> container build has not been validated as part of the current development
> cycle. Treat the commands above as documented intent and verify them in your
> own environment.
## 🔌 Developing Plugins
Adding custom tools to ECLYPSA AI is straightforward. Create a new .py file in the plugins/ directory extending BasePlugin:
```python
from plugins.base import BasePlugin
from typing import Dict, Any, Optional

class CustomScannerPlugin(BasePlugin):
    def __init__(self):
        super().__init__(name="custom_scanner", version="1.0.0")

    def initialize(self, config: Optional[Dict[str, Any]] = None) -> bool:
        self.is_enabled = True
        return True

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        target = payload.get("target", "localhost")
        # Custom scanning logic here...
        return {"status": "success", "result": f"Scanned {target}"}

    def shutdown(self) -> None:
        pass

```
The AgentPluginBridge will automatically discover and register your plugin as an executable tool for the ReAct Agent on startup!
## 🧪 Testing
Two suites exist: `tests/` (core) and `modules/tests/` (analyzer/recon).
Both run through the Makefile, and **test failures fail the target** — there is
no failure suppression:
```bash
# Run both suites (both always execute; non-zero exit if either fails)
make test

# Run one suite at a time
make test-core      # tests/
make test-modules   # modules/tests/

# Prove the aggregation semantics (core-fails / modules-fails / both-pass)
make verify-test-aggregation

# Direct Python invocation (from the repository root)
python -m unittest discover -s tests -t . -p "test_*.py"
python -m unittest discover -s modules/tests -t . -p "test_*.py"

```

> **Note:** `tests/test_config.py` and `tests/test_engine.py` require the
> `PyYAML` dependency from `requirements.txt`. Install dependencies first:
> `python -m pip install -r requirements.txt`. Without it those two modules
> error with `ModuleNotFoundError: No module named 'yaml'` and `make test`
> exits non-zero — this is intended, not hidden.
## 🤝 Contributing
Contributions are welcome! Please follow these steps:
 1. Fork the repository.
 2. Create your feature branch (git checkout -b feature/AmazingFeature).
 3. Commit your changes (git commit -m 'Add some AmazingFeature').
 4. Push to the branch (git push origin feature/AmazingFeature).
 5. Open a Pull Request.
Please refer to CODE_OF_CONDUCT.md and CONTRIBUTING.md for detailed guidelines.

## 💖 Sponsor / Donations
If you find **ECLYPSA AI** useful and want to support its development, you can sponsor via **Binance Crypto / Binance Pay**:

| Network / Method | Address / ID |
| :--- | :--- |
| **Binance Pay ID** | `560787034` |
| **USDT (TRC20)** | `0x2f44EDC56d3c972F49015C0932c1b39A97cB2F7f` |
| **USDT / BNB (BEP20)** | `0x2f44edc56d3c972f49015c0932c1b39a97cb2f7f` |

## 📄 License
Distributed under the **MIT License**. See LICENSE for more information.
<div align="center">
<sub>Built with precision for security researchers, penetration testers, and AI engineers.</sub>
</div>
```

```
