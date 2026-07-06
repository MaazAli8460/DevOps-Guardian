# DevOps Guardian: Security Architecture & Policy Guidelines

Security is a primary design criterion in DevOps Guardian. Because AI agents are capable of executing system commands, we must establish rigid boundaries to prevent unauthorized mutations, prompt injection exploits, or accidental service destruction.

---

## 1. Principle of Least Privilege (PoLP)

DevOps Guardian separates read-only operations from write-only/remediation operations. Different agents run with separate API access:

- **Monitor Agent:** Read-only access. It can only read high-level health signals (e.g., metric aggregates like CPU, RAM, or latency metrics).
- **Diagnosis Agent:** Read-only access. It can fetch server logs using the `fetch_logs` tool, but has no ability to write files or invoke terminal commands on the host.
- **Action Agent:** Proposing role only. It generates proposals for remediations (restarts, rollbacks, scaling) but **cannot** call mutating tools directly.
- **Security Agent:** Gatekeeper. Intercepts proposal payloads, classifies them into risk tiers, and halts execution if policies are violated.

---

## 2. Human-in-the-Loop Approval Gate

Any mutating operation is classified into a **Risk Tier**:

- **Low Risk:** (e.g., fetching metrics or listing active versions). Executed automatically.
- **Medium Risk:** (e.g., `restart_service`, `scale_resource`). Resets state or alters count. Intercepted by the Security Agent and requires confirmation.
- **High Risk:** (e.g., `rollback_deployment`). Reverts application code releases. Blocks execution, logs an audit entry, and generates a unique Action ID (e.g., `ACT-F82379`) saved to a pending state file.

An administrator must manually inspect the justification and run the approval command:
```bash
python cli/guardian.py approve --id ACT-XXXXXX
```
Only after this command runs does the orchestrator load the state and call the mutating tool on the MCP server.

---

## 3. Auditing & Traceability

Every action is fully logged. When an incident is processed:
1. The Monitor Agent records the anomalous metrics.
2. The Diagnosis Agent records the parsed exception trace.
3. The Action Agent logs the reasoning behind the proposed fix.
4. The Security Agent logs why the block occurred.
5. The final approval event logs the timestamp of the administrator's signature.

---

## 4. Production Deployment Guidelines

If deploying DevOps Guardian to a live environment (e.g., AWS EC2 or Google Cloud Run):

### No Hardcoded Secrets
All credentials (e.g., `GEMINI_API_KEY`, AWS tokens) must reside in environment variables or cloud secret managers (like AWS Secrets Manager or GCP Secret Manager).

### Scoped IAM Policies
Do not grant the MCP server wildcard admin access (`*`). The IAM role or credentials used by the MCP server should be scoped to a narrow set of resource-level actions:
- `ssm:SendCommand` (limited to specific document targets)
- `lambda:InvokeFunction` (limited to specific remediation functions)
- `ecs:UpdateService` (limited to specific target clusters)
