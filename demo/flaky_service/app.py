"""Demo FastAPI service with controllable latency and error injection."""

from __future__ import annotations

import asyncio
import logging
import time

from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("flaky_service")

app = FastAPI(title="Flaky Demo Service")

_state = {
    "latency_ms": 0,
    "error_mode": False,
    "requests_200": 0,
    "requests_500": 0,
    "latency_sum_s": 0.0,
}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/work")
async def work() -> dict[str, object]:
    start = time.perf_counter()
    if _state["latency_ms"] > 0:
        await asyncio.sleep(_state["latency_ms"] / 1000.0)
    elapsed = time.perf_counter() - start
    _state["latency_sum_s"] += elapsed

    if _state["error_mode"]:
        _state["requests_500"] += 1
        logger.error("Injected 500 error during /work (latency=%.3fs)", elapsed)
        raise HTTPException(status_code=500, detail="Injected internal error")

    _state["requests_200"] += 1
    logger.info("Processed /work ok (latency=%.3fs)", elapsed)
    return {"status": "ok", "latency_s": round(elapsed, 4)}


@app.post("/inject/latency")
def inject_latency(ms: int = 800) -> dict[str, int]:
    _state["latency_ms"] = max(0, min(ms, 10_000))
    logger.warning("Injected latency set to %dms", _state["latency_ms"])
    return {"latency_ms": int(_state["latency_ms"])}


@app.post("/inject/errors")
def inject_errors(enabled: bool = True) -> dict[str, bool]:
    _state["error_mode"] = enabled
    logger.warning("Injected error_mode set to %s", enabled)
    return {"error_mode": bool(_state["error_mode"])}


@app.post("/reset")
def reset() -> dict[str, object]:
    _state["latency_ms"] = 0
    _state["error_mode"] = False
    logger.info("Fault injection reset")
    return {"latency_ms": 0, "error_mode": False}


@app.get("/metrics", response_class=PlainTextResponse)
def metrics() -> str:
    total = int(_state["requests_200"]) + int(_state["requests_500"])
    lines = [
        "# HELP http_requests_total Total HTTP requests handled by flaky_service.",
        "# TYPE http_requests_total counter",
        f'http_requests_total{{app="demo",status="200"}} {_state["requests_200"]}',
        f'http_requests_total{{app="demo",status="500"}} {_state["requests_500"]}',
        "# HELP http_request_duration_seconds_sum Total request duration seconds.",
        "# TYPE http_request_duration_seconds_sum counter",
        f'http_request_duration_seconds_sum{{app="demo"}} {_state["latency_sum_s"]:.6f}',
        "# HELP http_request_duration_seconds_count Total request count.",
        "# TYPE http_request_duration_seconds_count counter",
        f'http_request_duration_seconds_count{{app="demo"}} {total}',
    ]
    return "\n".join(lines) + "\n"
