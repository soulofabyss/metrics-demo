import time
from fastapi import FastAPI, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter ,Histogram, generate_latest

app = FastAPI()
REQUEST_COUNT = Counter(
    "api_requests_total", "Total requests to the api", ["endpoint", "status" ]
)
REQUEST_LATENCEY = Histogram(
    "api_request_latency_seconds", "request latency in seconds", ["endpoint"]
)

#app.mount("/metrics", make_asgi_app())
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
        

# @app.middleware("http")
# async def track_requests(request, call_next):
#     start = time.time()
#     response = await call_next(request)
#     if request.url.path != "/metrics":
#         REQUEST_COUNT.labels(request.url.path, response.status_code).inc()
#         REQUEST_LATENCEY.labels(request.url.path).observe(time.time() - start)
#         return response

@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/health")
def health():
    return{"status":"ok"}

@app.get("/hello")
def hello():
    return{"m":"yoooo"}