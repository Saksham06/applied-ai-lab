"""Local read-only service for reviewed aggregate metrics. No arbitrary file selection."""
import json
import logging
from pathlib import Path
from time import perf_counter
from uuid import uuid4
from fastapi import FastAPI, HTTPException, Response
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

app = FastAPI(title="Benchmark reports", version="1.0")
COUNT = Counter("benchmark_requests", "Report requests", ["status"])
TIME = Histogram("benchmark_latency_seconds", "Report response latency")
ROOT = Path("reports")
ALLOWED = {"ads", "credit", "retail", "retrieval", "agents"}


@app.middleware("http")
async def observe(request, call_next):
    start = perf_counter()
    trace = uuid4().hex
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-ID"] = trace
        return response
    finally:
        elapsed = perf_counter()-start
        COUNT.labels(str(status)).inc()
        TIME.observe(elapsed)
        logging.getLogger("uvicorn.error").info(json.dumps(
            {"trace": trace, "status": status, "ms": round(elapsed*1000, 2)}))


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/reports/{case}")
def report(case: str):
    if case not in ALLOWED:
        raise HTTPException(404, "Unknown benchmark")
    path = ROOT / (case+".json")
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 1000000:
        raise HTTPException(503, "Report unavailable")
    try:
        data = json.loads(path.read_text(encoding="utf8"))
        if not isinstance(data, dict) or not isinstance(data.get("results"), dict):
            raise ValueError("Invalid structure")
        return data["results"]
    except (OSError, ValueError):
        raise HTTPException(503, "Invalid report")
