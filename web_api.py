import os
import json
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import asyncio
from dotenv import load_dotenv
from agents.orchestrator import DevOpsGuardianOrchestrator, PENDING_ACTION_FILE

load_dotenv()

app = FastAPI(title="DevOps Guardian API")

orchestrator = DevOpsGuardianOrchestrator()

class DiagnoseRequest(BaseModel):
    service_name: str

class ApproveRequest(BaseModel):
    action_id: str

@app.get("/api/status")
async def get_status():
    if os.path.exists(PENDING_ACTION_FILE):
        try:
            with open(PENDING_ACTION_FILE, "r") as f:
                pending = json.load(f)
            return {"pending_action": pending}
        except Exception:
            return {"pending_action": None}
    return {"pending_action": None}

@app.post("/api/diagnose")
async def diagnose_service(req: DiagnoseRequest):
    # Run in a background task or await directly.
    # Since orchestrator logic is async, we can just await it.
    try:
        result = await orchestrator.run_diagnose_flow(req.service_name)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/approve/{action_id}")
async def approve_action(action_id: str):
    try:
        result = await orchestrator.execute_approved_action(action_id)
        if result.get("status") == "error":
            raise HTTPException(status_code=400, detail=result.get("message"))
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Mount static files last so API routes take precedence
os.makedirs("static", exist_ok=True)
app.mount("/", StaticFiles(directory="static", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    print("Starting DevOps Guardian Web Dashboard on http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
