import os
import time
import requests

API_URL = os.getenv("API_URL","http://api:8000")

while True:
    try:
        start = time.time()
        response = requests.get(f"{API_URL}/hello", timeout=2)
        elaspsed_ms = (time.time() - start) *1000
        print(f"status={response.status_code} time={elaspsed_ms}ms", flush=True)
    except requests.exceptions.RequestException as error:
        print(f"request failed:{error}", flush=True)
    time.sleep(2)
