"""
FastAPI with Background Tasks — ThreadPoolExecutor for sequential processing (V2)

The pipeline is synchronous and blocking. Using ThreadPoolExecutor with
max_workers=1 ensures sequential processing without blocking the FastAPI event loop.
"""

import uuid
import asyncio
import logging
import os
import sys
from typing import List
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI
from pydantic import BaseModel

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from orchestrator.pipeline import run_pipeline

logger = logging.getLogger(__name__)

app      = FastAPI(
    title="Visualia Remotion Pipeline API",
    description="Generate educational videos using AI + Remotion",
    version="2.0.0",
)
executor = ThreadPoolExecutor(max_workers=1)  # Sequential — 16GB RAM constraint
jobs: dict = {}


class VideoRequest(BaseModel):
    topic: str


class BatchRequest(BaseModel):
    topics: List[str]


def _run_job(job_id: str, topic: str):
    """Background task to run the pipeline for a single topic."""
    jobs[job_id]["status"] = "running"
    try:
        result = run_pipeline(job_id=job_id, topic=topic)
        jobs[job_id]["status"] = "done"
        jobs[job_id]["output"] = result
    except Exception as e:
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["error"]  = str(e)
        logger.error(f"[API] ❌ Job {job_id} failed: {e}")


@app.post("/generate")
async def generate_video(req: VideoRequest):
    """Start a single video generation job."""
    job_id = str(uuid.uuid4())
    jobs[job_id] = {"status": "queued", "topic": req.topic, "stage": None}
    loop = asyncio.get_event_loop()
    loop.run_in_executor(executor, _run_job, job_id, req.topic)
    return {"job_id": job_id, "status": "queued"}


@app.post("/batch")
async def batch_generate(req: BatchRequest):
    """Start batch video generation — processed sequentially."""
    job_ids = []
    for topic in req.topics:
        job_id = str(uuid.uuid4())
        jobs[job_id] = {"status": "queued", "topic": topic, "stage": None}
        job_ids.append(job_id)

    async def run_batch():
        loop = asyncio.get_event_loop()
        for jid, topic in zip(job_ids, req.topics):
            await loop.run_in_executor(executor, _run_job, jid, topic)

    asyncio.ensure_future(run_batch())
    return {"job_ids": job_ids, "status": "queued"}


@app.get("/status/{job_id}")
async def get_status(job_id: str):
    """Get the current status of a video generation job."""
    if job_id not in jobs:
        return {"error": "job not found"}
    return jobs[job_id]


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok", "pipeline": "remotion-v2", "version": "2.0.0"}


# CLI entry point
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
