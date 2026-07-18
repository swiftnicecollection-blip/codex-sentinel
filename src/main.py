import sys
from pathlib import Path

# =====================================================================
# FAILSAFE ROOT PATH RESOLUTION
# Ensures imports from 'src' resolve correctly when running locally on Windows
# =====================================================================
root_path = str(Path(__file__).resolve().parent.parent)
if root_path not in sys.path:
    sys.path.insert(0, root_path)

import json
import logging
import uvicorn
from fastapi import FastAPI, Request, BackgroundTasks, HTTPException, status
from fastapi.responses import JSONResponse

from src.config_loader import settings
from src.github_service import github_workflow

# Configure structured console logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("main_api")

app = FastAPI(
    title="Codex Sentinel Webhook Receiver",
    version="1.0.0",
)


@app.post("/webhook/ci-failure", status_code=status.HTTP_202_ACCEPTED)
async def handle_ci_failure(
    background_tasks: BackgroundTasks,
    request: Request
):
    """Secure endpoint listening for GitHub Webhook events.
    
    Signature verification (verify_github_signature) is bypassed here 
    to facilitate smooth local testing with mock payloads.
    """
    event_type = request.headers.get("X-GitHub-Event")

    # Workflow run notifications verify compilation failures
    if event_type != "workflow_run":
        logger.info(f"Ignoring non-relevant event run: {event_type}")
        return {"status": "ignored"}

    # Read raw body directly from the request
    raw_body = await request.body()
    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Malformed JSON"
        )

    # Dispatch to thread pool background worker
    background_tasks.add_task(github_workflow.run_pipeline, payload)

    return {"status": "queued", "message": "Sentinel fix pipeline triggered."}


@app.get("/healthz")
def health():
    return {"status": "healthy"}


if __name__ == "__main__":
    # Run the server locally on port 8000
    uvicorn.run("src.main:app", host="127.0.0.1", port=8000, reload=True)