# DevOps Guardian: Multi-Agent Deployment & Incident Response Concierge

**DevOps Guardian** is a multi-agent incident detection, diagnosis, and remediation concierge designed to help software engineering teams manage deployment failures and service degradation safely. 

This project was built as a Capstone Project for the **Kaggle 5-Day AI Agents: Intensive Vibe Coding Course with Google** (Track: *Agents for Business*).

---

## 1. Project Overview & Problem Statement

### The Problem
Modern service deployments and infrastructure management are prone to errors (e.g. database connection timeouts, memory exhaustion, resource limits). When these failures occur, engineering teams face two main challenges:
1. **Alert Fatigue:** Noise from dashboard alerts that teams eventually ignore.
2. **Slow Incident Response:** A human engineer has to manually log in, inspect logs, diagnose, and figure out the fix (like rolling back or restarting a service) — which can take hours and cost companies revenue.

### The Solution: DevOps Guardian
DevOps Guardian acts as an automated on-call engineer:
- **Polls Metrics & Detects Anomalies:** Monitors error rates and response latency.
- **Root-Causes via Log Analysis:** Connects to servers via standard protocols to examine log traces.
- **Proposes Safe Remediations:** Recommends targeted fixes (e.g. rollback, restart, scale).
- **Human-in-the-Loop Security Gate:** Strictly intercepts any mutating command and waits for explicit administrator authorization before executing.

---

## 2. Multi-Agent System Architecture

The project is designed using **Google's Agent Development Kit (ADK)**. It structures incident response as a pipeline of cooperating agents, enforcing clear separation of concerns and security boundaries.

```
       [Start]
          │
          ▼
   ┌──────────────┐
   │ MonitorAgent │ ──► Polls metrics, flags anomalies (e.g. error rate >5%)
   └──────┬───────┘
          │ (anomaly detected)
          ▼
   ┌──────────────┐
   │DiagnosisAgent│ ──► Reads server logs via MCP tool, identifies DB Timeout
   └──────┬───────┘
          │ (root cause)
          ▼
   ┌──────────────┐
   │ ActionAgent  │ ──► Selects best remediation (e.g. rollback_deployment)
   └──────┬───────┘
          │ (proposal + risk tier)
          ▼
   ┌──────────────┐
   │SecurityAgent │ ──► Intercepts Medium/High Risk proposals
   └──────┬───────┘     Creates approval gate blocking execution
          │
          ▼
   ┌──────────────┐
   │  Human Gate  │ ──► Admin reviews & approves via CLI command
   └──────┬───────┘
          │ (authorized)
          ▼
    [MCP Execution] ──► Rollback/Restart command executed on cloud resources
```

### Agent Roles & Permissions
1. **Monitor Agent:** Read-only access to metrics. Evaluates system health.
2. **Diagnosis Agent:** Read-only access to logs. Employs `fetch_logs` MCP tool.
3. **Action Agent:** Proposes remediation plans with justification and risk tiers.
4. **Security Agent:** Gatekeeper. Checks policies and implements human-in-the-loop blocking for mutating actions.

---

## 3. Custom Model Context Protocol (MCP) Server

The system integrates with a custom MCP server built using **FastMCP** exposing the following tools to the agents:

### Read-Only Tools (Low Risk)
- `fetch_metrics(service_name: str)`: Pulls CPU, Memory, Latency, and 5xx error stats.
- `fetch_logs(service_name: str, tail_lines: int)`: Pulls log streams for incident diagnostics.

### Remediation Tools (Medium/High Risk)
- `restart_service(service_name: str)`: Restarts container/instance processes.
- `rollback_deployment(service_name: str, target_version: str)`: Reverts to previous stable version.
- `scale_resource(service_name: str, desired_count: int)`: Updates active instance replica counts.

---

## 4. Key Kaggle Course Concepts Mapped to Code

This project demonstrates the practical application of 5 course concepts:

| Key Concept | Implementation Location | Description |
| :--- | :--- | :--- |
| **Multi-Agent System (ADK)** | [agents/definitions.py](file:///C:/Users/maaza/.gemini/antigravity/scratch/devops-guardian/agents/definitions.py) | Monitor, Diagnosis, Action, and Security agents built with `google.adk.agents.llm_agent.Agent`. |
| **MCP Server** | [mcp_server/server.py](file:///C:/Users/maaza/.gemini/antigravity/scratch/devops-guardian/mcp_server/server.py) | Python FastMCP server exposing metrics, logs, and remediation APIs to LLM clients. |
| **Security Features** | [agents/orchestrator.py](file:///C:/Users/maaza/.gemini/antigravity/scratch/devops-guardian/agents/orchestrator.py#L90-L120) | Human-in-the-loop validation gate. All mutating actions are blocked until manual CLI sign-off. |
| **Agent Skills (CLI)** | [cli/guardian.py](file:///C:/Users/maaza/.gemini/antigravity/scratch/devops-guardian/cli/guardian.py) | Stylized Click CLI exposing `status`, `diagnose`, and `approve` entry points. |
| **Deployability** | `Dockerfile` & Mock Fallbacks | Docker-ready package structure. Includes high-fidelity mock fallbacks when API keys are absent. |

---

## 5. Quick Start & Setup Instructions

### Prerequisites
- Python 3.10+ (tested on Python 3.14)
- Pip

### Installation
1. Clone or open the project folder.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy the `.env.example` file to `.env`:
   ```bash
   copy .env.example .env
   ```
4. (Optional) Provide your Gemini API key:
   ```env
   GEMINI_API_KEY=AIzaSy...
   ```
   *Note: If no API key is provided, the system automatically runs in a high-fidelity Mock Mode, displaying identical traces and execution outputs for demonstration purposes.*

---

## 6. Running the Project

You can interact with DevOps Guardian in three ways: the Web Dashboard (Recommended), the CLI, or the automated Demo script.

### 1. Web Dashboard (Recommended)

Start the modern web dashboard (FastAPI backend + Vanilla JS frontend):

```bash
uvicorn web_api:app --reload
```
Then, open `http://localhost:8000` in your web browser. You can click "Diagnose Service" to trigger the multi-agent flow and interact with the Human-in-the-Loop Security Gate via the UI.

### 2. Command Line Interface (CLI)

Use the CLI to check status or diagnose a service manually:

```bash
# Check system status
python -m cli.guardian status

# Trigger diagnostics for a service
python -m cli.guardian diagnose --service web-api

# Approve a pending remediation action
python -m cli.guardian approve --action-id ACT-123456
```

### 3. Automated Demo Simulation

Run a simulated outage to watch the agents interact automatically:

```bash
python -m demo.run_demo
```

---

## Kaggle Capstone Project (Agents for Business)

This project was built for the **AI Agents: Intensive Vibe Coding Capstone Project (July 2026)**.

**Track:** Agents for Business  
**Key Features Demonstrated:**
- **Multi-Agent Systems:** Uses the Agent Development Kit (ADK) to coordinate four specialized agents.
- **MCP Servers:** A FastMCP server provides external tools (`fetch_logs`, `scale_resource`, etc.).
- **Agent Skills & Edge Cases:** Agents have specific instructions to handle missing metrics and inconclusive logs.
- **Security Features:** A dedicated Security Agent blocks high-risk mutating actions, enforcing a Human-in-the-Loop (HITL) approval gate.
- **Web Interface:** A FastAPI backend and modern vanilla JS frontend provide an intuitive admin dashboard.

---

## 7. Run the End-to-End Simulation Demo
To see the entire lifecycle play out automatically in one command, run:
```bash
python demo/run_demo.py
```
This executes initial status checking, runs multi-agent diagnosis, captures the security block, approves the action, and verifies successful resolution.
