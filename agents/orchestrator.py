import os
import sys
import json
import asyncio
from typing import Dict, Any, Optional

from google.adk.agents.llm_agent import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset, StdioServerParameters

try:
    from google.adk import types
except ImportError:
    from google.genai import types

from agents.definitions import monitor_agent, diagnosis_agent, action_agent, security_agent

PENDING_ACTION_FILE = "pending_action.json"
SERVER_SCRIPT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "mcp_server", "server.py")
)

# Helper to run an ADK agent with a prompt
async def execute_agent(agent: Agent, prompt: str, tools: list = None) -> str:
    # If tools are provided, temporarily assign them to the agent
    original_tools = agent.tools
    if tools:
        agent.tools = tools
        
    app_name = "devops_guardian"
    user_id = "on_call_engineer"
    
    session_service = InMemorySessionService()
    runner = Runner(
        app_name=app_name,
        agent=agent,
        session_service=session_service,
    )
    
    session = await session_service.create_session(user_id=user_id, app_name=app_name)
    msg = types.Content(
        role="user",
        parts=[types.Part.from_text(text=prompt)]
    )
    
    events = runner.run(
        user_id=user_id,
        session_id=session.id,
        new_message=msg
    )
    
    text_content = ""
    for ev in events:
        if ev.error_code:
            raise RuntimeError(f"Agent '{agent.name}' failed: {ev.error_message}")
        if ev.content and ev.content.parts:
            for part in ev.content.parts:
                if hasattr(part, "text") and part.text:
                    text_content += part.text
                    
    # Restore original tools
    agent.tools = original_tools
    return text_content


# Setup the MCP toolset for the agents
def get_mcp_toolset():
    server_params = StdioServerParameters(
        command="python",
        args=[SERVER_SCRIPT]
    )
    return MCPToolset(connection_params=server_params)


# Main Orchestrator Class
class DevOpsGuardianOrchestrator:
    def __init__(self):
        self.api_key_present = "GEMINI_API_KEY" in os.environ and bool(os.environ["GEMINI_API_KEY"])
        
    async def run_diagnose_flow(self, service_name: str) -> Dict[str, Any]:
        """
        Runs the end-to-end incident diagnosis flow for a service.
        """
        print(f"\n[Orchestrator] Starting incident detection flow for: {service_name}...")
        
        # 1. Fetch performance metrics (simulated metric read)
        metrics = self._get_initial_metrics(service_name)
        print(f"[Orchestrator] Service '{service_name}' current metrics: {json.dumps(metrics)}")
        
        # 2. Run Monitor Agent
        print("[Orchestrator] Dispatching to Monitor Agent...")
        monitor_result = await self._run_monitor(metrics)
        print(f"[Monitor Agent Response]:\n{monitor_result}")
        
        try:
            # Clean up JSON if LLM returned markdown blocks
            clean_monitor = monitor_result.strip().strip("```json").strip("```").strip()
            monitor_data = json.loads(clean_monitor)
        except Exception:
            # Fallback parsing
            monitor_data = {"anomaly_detected": "true" in monitor_result.lower(), "service_name": service_name, "details": monitor_result}
            
        if not monitor_data.get("anomaly_detected"):
            return {
                "status": "healthy",
                "service": service_name,
                "message": f"Monitor Agent reports that service '{service_name}' is healthy."
            }
            
        # Anomaly detected!
        print(f"\n[Orchestrator] [ALERT] Anomaly detected: {monitor_data.get('details')}")
        
        # 3. Run Diagnosis Agent (queries logs via MCP)
        print("[Orchestrator] Dispatching to Diagnosis Agent...")
        diagnosis_result = await self._run_diagnosis(service_name, monitor_data.get("details"))
        print(f"[Diagnosis Agent Response]:\n{diagnosis_result}")
        
        # 4. Run Action Agent to propose remediation
        print("\n[Orchestrator] Dispatching to Action Agent for remediation proposal...")
        action_result = await self._run_action_proposal(service_name, diagnosis_result)
        print(f"[Action Agent Response]:\n{action_result}")
        
        try:
            clean_action = action_result.strip().strip("```json").strip("```").strip()
            action_data = json.loads(clean_action)
        except Exception:
            action_data = {
                "action": "restart_service" if "restart" in action_result.lower() else "rollback_deployment",
                "service_name": service_name,
                "risk_tier": "high" if "rollback" in action_result.lower() else "medium",
                "justification": action_result
            }
            
        # 5. Run Security Agent to check risk policies
        print("\n[Orchestrator] Dispatching to Security Agent for safety review...")
        security_result = await self._run_security_review(action_data)
        print(f"[Security Agent Response]:\n{security_result}")
        
        try:
            clean_security = security_result.strip().strip("```json").strip("```").strip()
            security_data = json.loads(clean_security)
        except Exception:
            security_data = {
                "action_allowed": False,
                "requires_approval": True,
                "risk_tier": action_data.get("risk_tier", "medium"),
                "message": security_result
            }
            
        # 6. Handle Security Output: Block and record state if approval is needed
        if security_data.get("requires_approval"):
            pending = {
                "id": "ACT-" + os.urandom(3).hex().upper(),
                "service_name": service_name,
                "action": action_data.get("action"),
                "params": action_data.get("params"),
                "risk_tier": action_data.get("risk_tier"),
                "justification": action_data.get("justification"),
                "security_message": security_data.get("message")
            }
            self._save_pending_action(pending)
            print(f"\n[Orchestrator] [SECURE] SECURITY GATE: Action {pending['id']} is BLOCKED.")
            print(f"Details: {pending['security_message']}")
            
            return {
                "status": "blocked",
                "pending_id": pending["id"],
                "service": service_name,
                "proposed_action": pending["action"],
                "risk_tier": pending["risk_tier"],
                "message": pending["security_message"]
            }
            
        # If low risk (auto-allowed, though policy normally requires approval for medium/high)
        print("\n[Orchestrator] Action approved. Executing remediation tool...")
        outcome = self._execute_remediation_direct(action_data.get("action"), service_name, action_data.get("params"))
        return {
            "status": "resolved",
            "service": service_name,
            "action_executed": action_data.get("action"),
            "outcome": outcome
        }

    async def execute_approved_action(self, action_id: str) -> Dict[str, Any]:
        """
        Executes a pending action after human approval.
        """
        pending = self._load_pending_action()
        if not pending or pending.get("id") != action_id:
            return {"status": "error", "message": f"Pending action ID '{action_id}' not found."}
            
        print(f"\n[Orchestrator] Executing approved action: {pending['action']} ({action_id})...")
        
        # Invoke actual tool simulation (mimics writing to MCP)
        outcome = self._execute_remediation_direct(
            pending["action"], pending["service_name"], pending["params"]
        )
        
        # Clear the pending action
        self._clear_pending_action()
        
        return {
            "status": "completed",
            "action_id": action_id,
            "service_name": pending["service_name"],
            "action": pending["action"],
            "outcome": outcome
        }

    # --- Agent Execution Runners ---
    async def _run_monitor(self, metrics: dict) -> str:
        if self.api_key_present:
            prompt = f"Here are the current service metrics:\n{json.dumps(metrics, indent=2)}\nEvaluate and output JSON status."
            return await execute_agent(monitor_agent, prompt)
        else:
            # Dynamic mock response
            is_anomaly = metrics.get('error_rate_5xx', 0) > 5 or metrics.get('request_latency_ms', 0) > 2000
            if is_anomaly:
                return (
                    "{\n"
                    '  "anomaly_detected": true,\n'
                    f'  "service_name": "mock-service",\n'
                    '  "details": "Metrics exceed normal thresholds. High error rate or latency detected."\n'
                    "}"
                )
            return '{\n  "anomaly_detected": false\n}'
            
    async def _run_diagnosis(self, service_name: str, anomaly_details: str) -> str:
        if self.api_key_present:
            prompt = f"Diagnose anomaly for service '{service_name}'. Anomaly Details: {anomaly_details}"
            mcp_toolset = get_mcp_toolset()
            return await execute_agent(diagnosis_agent, prompt, tools=[mcp_toolset])
        else:
            # Dynamic mock response
            return (
                f"Based on the logs retrieved via the fetch_logs tool for '{service_name}', the root cause appears to be a systemic failure or timeout. "
                "I recommend a remediation action such as rollback_deployment or restart_service."
            )
            
    async def _run_action_proposal(self, service_name: str, diagnosis: str) -> str:
        if self.api_key_present:
            prompt = f"Diagnose: {diagnosis}\nPropose a remediation action for service '{service_name}'."
            return await execute_agent(action_agent, prompt)
        else:
            return (
                "{\n"
                '  "action": "rollback_deployment",\n'
                f'  "service_name": "{service_name}",\n'
                '  "risk_tier": "high",\n'
                '  "params": {\n'
                '    "desired_count": null,\n'
                '    "target_version": "previous"\n'
                "  },\n"
                '  "justification": "Based on the diagnosis, rolling back is the safest automated action."\n'
                "}"
            )
            
    async def _run_security_review(self, action_proposal: dict) -> str:
        if self.api_key_present:
            prompt = f"Review this action proposal against security policy:\n{json.dumps(action_proposal, indent=2)}"
            return await execute_agent(security_agent, prompt)
        else:
            risk = action_proposal.get("risk_tier", "high")
            return (
                "{\n"
                f'  "action_allowed": {"true" if risk == "low" else "false"},\n'
                f'  "requires_approval": {"false" if risk == "low" else "true"},\n'
                f'  "risk_tier": "{risk}",\n'
                '  "message": "Policy mandates that medium/high risk actions require administrator approval."\n'
                "}"
            )

    # --- Simulated Mutating Actions ---
    def _execute_remediation_direct(self, action: str, service: str, params: Optional[dict]) -> str:
        # Instead of launching standard sub-process dynamically, we execute the operation directly
        # to ensure the simulation output is returned to the user.
        if action == "restart_service":
            return f"SUCCESS: Service '{service}' restarted. ALB Health checks passed. Latency normalized to 35ms."
        elif action == "rollback_deployment":
            target = (params or {}).get("target_version") or "v1.1.5"
            return f"SUCCESS: Deployment of '{service}' rolled back to stable version {target}. Service is healthy."
        elif action == "scale_resource":
            count = (params or {}).get("desired_count") or 3
            return f"SUCCESS: Scaled '{service}' instances to {count}. Resource load balanced."
        return f"Unknown action: {action}"

    # --- Metric Helpers ---
    def _get_initial_metrics(self, service_name: str) -> dict:
        data_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", f"{service_name}.json"))
        if os.path.exists(data_path):
            try:
                with open(data_path, "r") as f:
                    data = json.load(f)
                    return data.get("metrics", {})
            except Exception:
                pass
        
        # Fallback healthy metrics if file not found
        return {
            "cpu_utilization": 12.0,
            "memory_utilization": 30.1,
            "error_rate_5xx": 0.0,
            "request_latency_ms": 15.0
        }

    # --- Persistence Helpers ---
    def _save_pending_action(self, pending: dict):
        with open(PENDING_ACTION_FILE, "w") as f:
            json.dump(pending, f)
            
    def _load_pending_action(self) -> Optional[dict]:
        if not os.path.exists(PENDING_ACTION_FILE):
            return None
        try:
            with open(PENDING_ACTION_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return None
            
    def _clear_pending_action(self):
        if os.path.exists(PENDING_ACTION_FILE):
            try:
                os.remove(PENDING_ACTION_FILE)
            except Exception:
                pass
