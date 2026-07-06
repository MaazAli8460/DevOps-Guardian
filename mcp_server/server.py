import os
import sys
import logging
from typing import Dict, Any, List
from mcp.server.fastmcp import FastMCP

# Setup logging to sys.stderr so stdio transport isn't corrupted
logging.basicConfig(level=logging.INFO, stream=sys.stderr)
logger = logging.getLogger("mcp_server")

# Initialize FastMCP Server
mcp = FastMCP("DevOps Guardian MCP Server")

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))

def load_service_data(service_name: str) -> Dict[str, Any]:
    file_path = os.path.join(DATA_DIR, f"{service_name}.json")
    if not os.path.exists(file_path):
        return None
    try:
        import json
        with open(file_path, "r") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load {file_path}: {e}")
        return None

def save_service_data(service_name: str, data: Dict[str, Any]):
    file_path = os.path.join(DATA_DIR, f"{service_name}.json")
    try:
        import json
        with open(file_path, "w") as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        logger.error(f"Failed to save {file_path}: {e}")

@mcp.tool()
def fetch_metrics(service_name: str) -> Dict[str, Any]:
    """
    Fetches performance metrics (CPU, Memory, Error Rates, Latency) for a target service.
    
    Args:
        service_name (str): The name of the service to fetch metrics for (e.g. 'web-api', 'worker-process').
    """
    logger.info(f"fetch_metrics called for service: {service_name}")
    service = load_service_data(service_name)
    if not service:
        return {"status": "error", "message": f"Service '{service_name}' not found."}
    
    return {
        "status": "success",
        "service_name": service_name,
        "active_version": service.get("active_version", "unknown"),
        "metrics": service.get("metrics", {})
    }


@mcp.tool()
def fetch_logs(service_name: str, tail_lines: int = 15) -> Dict[str, Any]:
    """
    Retrieves the latest logs for a target service to diagnose failures.
    
    Args:
        service_name (str): The name of the service to fetch logs for (e.g. 'web-api').
        tail_lines (int): Number of log lines to retrieve from the end of the log buffer.
    """
    logger.info(f"fetch_logs called for service: {service_name}, tail_lines: {tail_lines}")
    service = load_service_data(service_name)
    if not service:
        return {"status": "error", "message": f"Service '{service_name}' not found."}
    
    logs = service.get("logs", [])
    selected_logs = logs[-tail_lines:] if len(logs) > tail_lines else logs
    return {
        "status": "success",
        "service_name": service_name,
        "logs": selected_logs
    }


@mcp.tool()
def restart_service(service_name: str) -> Dict[str, Any]:
    """
    Restarts the service container/instances to clear state (Medium Risk).
    
    Args:
        service_name (str): The name of the service to restart.
    """
    logger.info(f"restart_service called for service: {service_name}")
    service = load_service_data(service_name)
    if not service:
        return {"status": "error", "message": f"Service '{service_name}' not found."}
    
    # Simulate restart
    service["status"] = "healthy"
    if "metrics" in service:
        service["metrics"]["error_rate_5xx"] = 0.0
        service["metrics"]["request_latency_ms"] = 35.0
    
    if "logs" not in service:
        service["logs"] = []
        
    service["logs"].append(
        f"[2026-07-06 22:05:00] SYSTEM: Service was restarted by DevOps Guardian Action Agent."
    )
    service["logs"].append(
        f"[2026-07-06 22:05:06] INFO GET /healthz 200 OK (latency: 8ms)"
    )
    
    save_service_data(service_name, service)
    
    return {
        "status": "success",
        "message": f"Service '{service_name}' restarted successfully.",
        "new_service_status": service
    }


@mcp.tool()
def rollback_deployment(service_name: str, target_version: str = None) -> Dict[str, Any]:
    """
    Rolls back the deployment to the previous stable release version (High Risk).
    
    Args:
        service_name (str): The name of the service to rollback.
        target_version (str): The target version to rollback to (e.g. 'v1.1.5'). If not specified, rolls back to previous version.
    """
    logger.info(f"rollback_deployment called for service: {service_name}, target: {target_version}")
    service = load_service_data(service_name)
    if not service:
        return {"status": "error", "message": f"Service '{service_name}' not found."}
    
    rollback_to = target_version or service.get("previous_version", "unknown-version")
    
    # Perform rollback simulation
    old_version = service.get("active_version", "unknown")
    service["active_version"] = rollback_to
    service["previous_version"] = old_version
    service["status"] = "healthy"
    service["metrics"] = {
        "cpu_utilization": 32.5,
        "memory_utilization": 58.1,
        "error_rate_5xx": 0.0,
        "request_latency_ms": 28.0
    }
    if "logs" not in service:
        service["logs"] = []
        
    service["logs"].append(
        f"[2026-07-06 22:06:00] SYSTEM: Deployment rolled back from {old_version} to {rollback_to} by DevOps Guardian."
    )
    
    save_service_data(service_name, service)
    
    return {
        "status": "success",
        "message": f"Service '{service_name}' successfully rolled back from {old_version} to {rollback_to}.",
        "new_service_status": service
    }


@mcp.tool()
def scale_resource(service_name: str, desired_count: int) -> Dict[str, Any]:
    """
    Scales the replica/instance count for a target service (Medium Risk).
    
    Args:
        service_name (str): The name of the service to scale.
        desired_count (int): The new count of instances/replicas.
    """
    logger.info(f"scale_resource called for service: {service_name}, count: {desired_count}")
    service = load_service_data(service_name)
    if not service:
        return {"status": "error", "message": f"Service '{service_name}' not found."}
    
    old_count = service.get("desired_count", 1)
    service["desired_count"] = desired_count
    service["current_count"] = desired_count
    
    if "logs" not in service:
        service["logs"] = []
        
    service["logs"].append(
        f"[2026-07-06 22:07:00] SYSTEM: Scaled service '{service_name}' from {old_count} to {desired_count} instances."
    )
    
    save_service_data(service_name, service)
    
    return {
        "status": "success",
        "message": f"Service '{service_name}' scaled from {old_count} to {desired_count} instances.",
        "desired_count": desired_count,
        "current_count": desired_count
    }


if __name__ == "__main__":
    # Standard stdio execution
    mcp.run()
