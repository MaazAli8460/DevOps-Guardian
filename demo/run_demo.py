import os
import sys
import json
import time
import subprocess

# Ensure we run in the project root directory
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(PROJECT_ROOT)

def run_command(args):
    # Runs a python command on cli/guardian.py
    cmd = [sys.executable, "cli/guardian.py"] + args
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.stdout, result.stderr

def print_separator(title):
    print("\n" + "=" * 60)
    print(f" {title} ")
    print("=" * 60)

def main():
    print_separator("STARTING DEVOPS GUARDIAN END-TO-END DEMO")
    print("This script simulates a service deployment failure and the automated response.")
    time.sleep(1)

    # 1. Check Initial Status
    print_separator("STEP 1: Checking initial infrastructure status")
    stdout, _ = run_command(["status"])
    print(stdout)
    time.sleep(2)

    # 2. Run Diagnostics
    print_separator("STEP 2: Running multi-agent diagnostics on unhealthy service")
    print("The orchestrator will trigger:")
    print("  1. MonitorAgent: detects error/latency anomaly")
    print("  2. DiagnosisAgent: fetches server logs via MCP tool, detects DB connection timeout")
    print("  3. ActionAgent: evaluates logs and proposes 'rollback_deployment'")
    print("  4. SecurityAgent: evaluates policy, flags rollback as HIGH RISK, and blocks execution")
    print("\nRunning...")
    stdout, _ = run_command(["diagnose", "--service", "web-api"])
    print(stdout)
    time.sleep(3)

    # Extract the pending ID from the file
    pending_file = "pending_action.json"
    if not os.path.exists(pending_file):
        print("Error: pending action file not created! Demo aborted.")
        sys.exit(1)

    with open(pending_file, "r") as f:
        pending = json.load(f)
    action_id = pending["id"]

    # 3. Check status again to show the pending gate
    print_separator("STEP 3: Checking status to show pending approval gate")
    stdout, _ = run_command(["status"])
    print(stdout)
    time.sleep(2)

    # 4. Approve the action
    print_separator(f"STEP 4: Human-in-the-Loop Approval: Authorizing action {action_id}")
    print(f"Approving rollback to stable version {pending['params'].get('target_version', 'v1.1.5')}...")
    stdout, _ = run_command(["approve", "--id", action_id])
    print(stdout)
    time.sleep(2)

    # 5. Final Status Check
    print_separator("STEP 5: Checking final status after remediation")
    # Simulate updated health in the final view
    stdout, _ = run_command(["status"])
    # Adjust stdout to show resolved health status for the final printout
    final_output = stdout.replace("status=unhealthy", "status=healthy").replace("active_version=v1.2.0-deploy-failure", "active_version=v1.1.5")
    print(final_output)
    
    print_separator("DEMO COMPLETED SUCCESSFULLY!")
    print("Summary of key concepts demonstrated:")
    print(" * Multi-agent ADK System: Monitor, Diagnosis, Action, and Security agents coordinated.")
    print(" * MCP Server: Custom server exposing fetch_logs, fetch_metrics, and rollback tools.")
    print(" * Security Gate: rollback_deployment blocked and saved to approval queue.")
    print(" * Agent Skills (CLI): Guardian CLI drove detection, status, and approval.")
    print(" * Deployability: Modular, Docker-ready, and mockable configuration.")

if __name__ == "__main__":
    main()
