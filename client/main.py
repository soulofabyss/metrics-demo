import os
import time
import requests
from prometheus_client import Counter ,Histogram, start_http_server

API_URL = os.getenv("API_URL","http://api:8000")
REQUESTS_TOTAL = Counter(
    "client_requests_total", "Requests sent", ["result"]
)
RESPONSE_TIME = Histogram(
    "client_response_time_in_seconds", "Time api took to respond"
)
start_http_server(8001)

while True:
    try:
        start = time.time()
        response = requests.get(f"{API_URL}/hello", timeout=2)
        elaspsed = (time.time() - start) 
        RESPONSE_TIME.observe(elaspsed)
        REQUESTS_TOTAL.labels("success" if response.ok else "error").inc()
        print(f"status={response.status_code} time={elaspsed * 1000}ms", flush=True)
    except requests.exceptions.RequestException as error:
        REQUESTS_TOTAL.labels("failure").inc()
        print(f"request failed:{error}", flush=True)
    time.sleep(2)
