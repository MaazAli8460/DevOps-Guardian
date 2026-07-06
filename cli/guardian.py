import os
import sys
import click
import asyncio
import json

# Add parent directory to sys.path to allow imports from agents.orchestrator
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agents.orchestrator import DevOpsGuardianOrchestrator, PENDING_ACTION_FILE

orchestrator = DevOpsGuardianOrchestrator()

# Helper to format styles
def print_header(title: str):
    click.echo(click.style(f"\n=== {title} ===", fg="cyan", bold=True))

def print_success(message: str):
    click.echo(click.style(f"[SUCCESS] {message}", fg="green", bold=True))

def print_warning(message: str):
    click.echo(click.style(f"[WARNING] {message}", fg="yellow", bold=True))

def print_error(message: str):
    click.echo(click.style(f"[ERROR] {message}", fg="red", bold=True))

def print_info(message: str):
    click.echo(click.style(f"[INFO] {message}", fg="white"))


@click.group()
def cli():
    """DevOps Guardian: Multi-Agent Deployment & Incident Response Concierge."""
    pass


@cli.command()
def status():
    """Displays the status of tracked services and any pending approvals."""
    print_header("DevOps Guardian Status")
    
    # Tracked services health status (simulated read)
    click.echo(click.style("\nTracked Services:", bold=True))
    click.echo(f"  - {click.style('web-api', fg='yellow')} : status={click.style('unhealthy', fg='red')} active_version=v1.2.0-deploy-failure")
    click.echo(f"  - {click.style('worker-process', fg='yellow')} : status={click.style('healthy', fg='green')} active_version=v1.1.5")
    
    # Check pending approvals
    if os.path.exists(PENDING_ACTION_FILE):
        try:
            with open(PENDING_ACTION_FILE, "r") as f:
                pending = json.load(f)
            click.echo(click.style("\nPending Security Approvals:", bold=True))
            click.echo(f"  [{click.style(pending['id'], fg='red', bold=True)}] "
                       f"Action: {click.style(pending['action'], fg='yellow')} "
                       f"on Service: {click.style(pending['service_name'], fg='cyan')}")
            click.echo(f"  Risk Tier: {click.style(pending['risk_tier'].upper(), fg='red', bold=True)}")
            click.echo(f"  Justification: {pending['justification']}")
            click.echo(f"  Run '{click.style(f'guardian approve --id {pending['id']}', fg='green')}' to authorize this action.")
        except Exception:
            print_error("Failed to read pending action file.")
    else:
        click.echo(click.style("\nNo pending security approvals.", fg="green"))
    click.echo("")


@cli.command()
@click.option("--service", default="web-api", help="Name of the service to diagnose.")
def diagnose(service):
    """Triggers the multi-agent incident response pipeline on a target service."""
    print_header(f"Running Multi-Agent Diagnostics for '{service}'")
    
    # Run the orchestrator pipeline asynchronously
    result = asyncio.run(orchestrator.run_diagnose_flow(service))
    
    print_header("Diagnostics Results Summary")
    if result["status"] == "healthy":
        print_success(result["message"])
    elif result["status"] == "blocked":
        print_warning(f"Incident detected on '{result['service']}'!")
        print_error(f"Execution of '{result['proposed_action']}' was BLOCKED by Security Agent.")
        print_info(f"Reason: {result['message']}")
        click.echo(f"  Use pending action ID: {click.style(result['pending_id'], fg='red', bold=True)}")
        click.echo(f"  Approve it using: {click.style(f'guardian approve --id {result['pending_id']}', fg='green', bold=True)}")
    elif result["status"] == "resolved":
        print_success(f"Incident resolved automatically!")
        print_info(f"Action Executed: {result['action_executed']}")
        print_info(f"Outcome: {result['outcome']}")
    click.echo("")


@cli.command()
@click.option("--id", "action_id", required=True, help="The pending action ID to approve.")
def approve(action_id):
    """Approves a pending mutating action and executes it via the MCP server."""
    print_header(f"Approving Security Gate Action: {action_id}")
    
    # Execute the action
    result = asyncio.run(orchestrator.execute_approved_action(action_id))
    
    if result["status"] == "error":
        print_error(result["message"])
    else:
        print_success(f"Action authorized successfully!")
        print_info(f"Service: {result['service_name']}")
        print_info(f"Action executed: {result['action']}")
        print_success(f"Execution outcome: {result['outcome']}")
    click.echo("")


if __name__ == "__main__":
    cli()
