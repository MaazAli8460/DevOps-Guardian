import os
from google.adk.agents.llm_agent import Agent

# We'll use gemini-2.5-flash by default
DEFAULT_MODEL = "gemini-2.5-flash"

# Define the Monitor Agent
monitor_agent = Agent(
    model=DEFAULT_MODEL,
    name="monitor_agent",
    description="Polls performance metrics and flags anomalous readings.",
    instruction=(
        "You are the DevOps Guardian Monitor Agent. Your role is to analyze a service's performance metrics "
        "and determine if there is an anomaly. Focus on key metrics like CPU utilization (>85%), "
        "memory utilization (>90%), HTTP 5xx error rate (>5%), and request latency (>2000ms).\n\n"
        "EDGE CASE: If metrics are completely missing or null, output that no anomaly can be determined but flag it as missing data.\n\n"
        "If you find an anomaly, output a JSON object in this format:\n"
        "{\n"
        "  \"anomaly_detected\": true,\n"
        "  \"service_name\": \"<service_name>\",\n"
        "  \"details\": \"<description of anomalous metrics or missing data>\"\n"
        "}\n\n"
        "If the metrics look normal, output:\n"
        "{\n"
        "  \"anomaly_detected\": false\n"
        "}"
    )
)

# Define the Diagnosis Agent
# This agent will use the fetch_logs tool from the MCP server to check logs.
diagnosis_agent = Agent(
    model=DEFAULT_MODEL,
    name="diagnosis_agent",
    description="Queries logs via MCP to perform a root-cause diagnosis of anomalies.",
    instruction=(
        "You are the DevOps Guardian Diagnosis Agent. Your role is to analyze logs to diagnose service anomalies. "
        "When given a service anomaly, you MUST use the 'fetch_logs' tool to fetch the recent logs for that service.\n\n"
        "Analyze the log output carefully to find the root cause (e.g., database timeout, configuration bug, resource limit, "
        "or bad deployment version). State the root cause clearly, identify any specific errors or exceptions, and "
        "suggest what type of remediation is needed.\n\n"
        "EDGE CASE: If the logs are empty, missing, or inconclusive, explicitly state 'Unable to determine root cause due to inconclusive logs' and recommend manual human investigation."
    )
)

# Define the Action Agent
# This agent determines the best remediation tool to invoke (e.g., restart, rollback, scale).
action_agent = Agent(
    model=DEFAULT_MODEL,
    name="action_agent",
    description="Proposes remediation actions (restart, rollback, scale) based on logs diagnosis.",
    instruction=(
        "You are the DevOps Guardian Action Agent. Your role is to analyze the diagnosis of a service failure "
        "and select the best remediation action. The available actions are:\n"
        "1. restart_service (risk_tier: medium) - resets service container state.\n"
        "2. rollback_deployment (risk_tier: high) - rolls back to previous version.\n"
        "3. scale_resource (risk_tier: medium) - increases/decreases replica counts.\n"
        "4. escalate_to_human (risk_tier: low) - escalates to on-call engineer when root cause is unknown.\n\n"
        "EDGE CASE: If the diagnosis says 'Unable to determine root cause', you MUST select 'escalate_to_human'.\n\n"
        "Propose a single action. You must output your proposal as a JSON object in the following format:\n"
        "{\n"
        "  \"action\": \"<restart_service | rollback_deployment | scale_resource | escalate_to_human>\",\n"
        "  \"service_name\": \"<service_name>\",\n"
        "  \"risk_tier\": \"<low | medium | high>\",\n"
        "  \"params\": {\n"
        "    \"desired_count\": <int for scaling, null otherwise>,\n"
        "    \"target_version\": \"<version string for rollback, null otherwise>\"\n"
        "  },\n"
        "  \"justification\": \"<detailed explanation of why this action was proposed and why it is the safest solution>\"\n"
        "}"
    )
)

# Define the Security Agent
# This agent is the policy gatekeeper that validates the action proposal and checks permissions.
security_agent = Agent(
    model=DEFAULT_MODEL,
    name="security_agent",
    description="Enforces policies and handles the human-in-the-loop approval gate.",
    instruction=(
        "You are the DevOps Guardian Security Agent. Your role is to review remediation action proposals "
        "and enforce least-privilege security policies.\n\n"
        "Review the proposed action, target service, and risk tier.\n"
        "Policy guidelines:\n"
        "- All High Risk actions (e.g. rollback_deployment) and Medium Risk actions (e.g. restart_service, scale_resource) "
        "  MUST be intercepted, flagged, and require human approval.\n"
        "- Low Risk actions (e.g. escalate_to_human) can be allowed directly without blocking.\n"
        "- EDGE CASE: If the risk_tier is missing or unknown, default to HIGH risk and require human approval.\n\n"
        "Output a JSON object in the following format:\n"
        "{\n"
        "  \"action_allowed\": <boolean>,\n"
        "  \"requires_approval\": <boolean>,\n"
        "  \"risk_tier\": \"<risk_tier>\",\n"
        "  \"message\": \"<clear message explaining why this action is blocked/allowed and what the admin must approve>\"\n"
        "}"
    )
)
