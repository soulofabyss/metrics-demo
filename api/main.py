import os
import random
import time
from fastapi import FastAPI, Response
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter ,Histogram, generate_latest, Gauge
from pydantic import BaseModel, Field

app = FastAPI()

# failure levers
FAIL_RATE = float(os.getenv("FAIL_RATE","0"))
EXTRA_LATENCY = float(os.getenv("EXTRA_LATENCY","0"))


# Metrics
REQUEST_COUNT = Counter(
    "api_requests_total", "Total requests to the api", ["endpoint", "status" ]
)
REQUEST_LATENCEY = Histogram(
    "api_request_latency_seconds", "request latency in seconds", ["endpoint"]
)

WINDOWS_CPU = Gauge("windows_cpu_percent","CPU usage of the Windows host")
WINDOWS_RAM = Gauge("windows_ram_percent","RAM usage of the Windows host")
WINDOWS_DISK = Gauge("windows_disk_percent","Disk usage usage of the Windows host")
WINDOWS_LAST_PUSH = Gauge("last_push_seconds","Time of last push")


class MetricsMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"] == "/metrics":
            await self.app(scope, receive, send)
            return
        start = time.time()
        status = {"code": 500}
        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                status["code"] = message["status"]
            await send(message)
        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            REQUEST_COUNT.labels(scope["path"], str(status["code"])).inc()
            REQUEST_LATENCEY.labels(scope["path"]).observe(time.time() - start)

app.add_middleware(MetricsMiddleware)

class WindowsMetrics(BaseModel):
    cpu_percent: float = Field(ge=0, le=100)
    ram_percent: float = Field(ge=0, le=100)
    disk_occupancy: float = Field(ge=0, le=100)
        
@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/health")
def health():
    return{"status":"ok"}

@app.get("/hello")
def hello():
    if EXTRA_LATENCY > 0:
        time.sleep(EXTRA_LATENCY)

    if random.random() < FAIL_RATE:
        return JSONResponse({"error": "injected failure"}, status_code= 500)
    return{"m":"yoooo"}

@app.post("/windows-metrics")
def receive_windows_metrics(data: WindowsMetrics):
    WINDOWS_CPU.set(data.cpu_percent)
    WINDOWS_RAM.set(data.ram_percent)
    WINDOWS_DISK.set(data.disk_occupancy)
    WINDOWS_LAST_PUSH.set_to_current_time()
    return {"status":"ok"}