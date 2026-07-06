document.addEventListener('DOMContentLoaded', () => {
    const diagnoseBtn = document.getElementById('diagnoseBtn');
    const serviceInput = document.getElementById('serviceInput');
    const resultsPanel = document.getElementById('resultsPanel');
    const resultContent = document.getElementById('resultContent');
    const loadingIndicator = document.getElementById('loadingIndicator');
    
    const approvalPanel = document.getElementById('approvalPanel');
    const pendingActionName = document.getElementById('pendingActionName');
    const pendingService = document.getElementById('pendingService');
    const pendingRiskTier = document.getElementById('pendingRiskTier');
    const pendingMessage = document.getElementById('pendingMessage');
    const approveBtn = document.getElementById('approveBtn');
    const rejectBtn = document.getElementById('rejectBtn');

    let currentPendingId = null;

    // Check status on load
    checkStatus();

    async function checkStatus() {
        try {
            const res = await fetch('/api/status');
            const data = await res.json();
            if (data.pending_action) {
                showApprovalPanel(data.pending_action);
            }
        } catch (e) {
            console.error('Error fetching status:', e);
        }
    }

    diagnoseBtn.addEventListener('click', async () => {
        const service = serviceInput.value.trim();
        if (!service) return;

        // UI Reset
        resultsPanel.classList.remove('hidden');
        approvalPanel.classList.add('hidden');
        resultContent.innerHTML = '';
        loadingIndicator.classList.remove('hidden');
        diagnoseBtn.disabled = true;

        try {
            const res = await fetch('/api/diagnose', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ service_name: service })
            });
            const data = await res.json();
            
            loadingIndicator.classList.add('hidden');
            
            if (data.status === 'blocked') {
                showApprovalPanel({
                    id: data.pending_id,
                    action: data.proposed_action,
                    service_name: data.service,
                    risk_tier: data.risk_tier,
                    security_message: data.message
                });
                resultContent.innerHTML = `<p class="success-text">Diagnosis complete. Action requires approval.</p>`;
            } else if (data.status === 'resolved') {
                resultContent.innerHTML = `
                    <p class="success-text">Issue Resolved Automatically.</p>
                    <p><strong>Action Executed:</strong> ${data.action_executed}</p>
                    <p><strong>Outcome:</strong> ${data.outcome}</p>
                `;
            } else if (data.status === 'healthy') {
                resultContent.innerHTML = `<p class="success-text">Service is healthy. No anomalies detected.</p>`;
            } else {
                resultContent.innerHTML = `<p>Status: ${data.status}</p>`;
            }
        } catch (e) {
            loadingIndicator.classList.add('hidden');
            resultContent.innerHTML = `<p style="color: var(--accent-red);">Error: ${e.message}</p>`;
        } finally {
            diagnoseBtn.disabled = false;
        }
    });

    function showApprovalPanel(pending) {
        currentPendingId = pending.id;
        pendingActionName.textContent = pending.action;
        pendingService.textContent = pending.service_name;
        pendingRiskTier.textContent = pending.risk_tier;
        pendingMessage.textContent = pending.security_message;
        approvalPanel.classList.remove('hidden');
        approvalPanel.scrollIntoView({ behavior: 'smooth' });
    }

    approveBtn.addEventListener('click', async () => {
        if (!currentPendingId) return;
        
        approveBtn.disabled = true;
        approveBtn.textContent = 'Approving...';

        try {
            const res = await fetch(`/api/approve/${currentPendingId}`, { method: 'POST' });
            const data = await res.json();
            
            approvalPanel.classList.add('hidden');
            resultsPanel.classList.remove('hidden');
            
            if (data.status === 'completed') {
                resultContent.innerHTML = `
                    <p class="success-text">Action Approved & Executed successfully!</p>
                    <p><strong>Outcome:</strong> ${data.outcome}</p>
                `;
            } else {
                resultContent.innerHTML = `<p style="color: var(--accent-red);">Error: ${data.message}</p>`;
            }
        } catch (e) {
            alert(`Approval failed: ${e.message}`);
        } finally {
            approveBtn.disabled = false;
            approveBtn.textContent = 'Approve & Execute';
            currentPendingId = null;
        }
    });

    rejectBtn.addEventListener('click', () => {
        approvalPanel.classList.add('hidden');
        resultsPanel.classList.remove('hidden');
        resultContent.innerHTML = `<p>Action rejected by administrator. System left as is.</p>`;
        // In a real app, we might want an API endpoint to delete the pending action file
        currentPendingId = null;
    });
});
