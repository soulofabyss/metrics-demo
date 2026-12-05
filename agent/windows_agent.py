import psutil
import os
import requests
import time

API_URL = os.getenv("API_URL",'http://localhost:8000/windows-metrics')  # To be replaced with IP of the linux system in openshift
PUSH_INTERVAL = 5

def collect_metrics():
    return{
            "cpu_percent": psutil.cpu_percent(interval=1),
            "ram_percent": psutil.virtual_memory().percent,
            "disk_occupancy": psutil.disk_usage('C:\\').percent 
    }

def send_windows_metrics():
    while True:
        try:
            metrics_data = collect_metrics()
            print(metrics_data)
            # Send metrics to the API
            response = requests.post(API_URL, json=metrics_data, timeout=3)

            if response.ok:
                print(f"Metrics sent successfully: {metrics_data}")
            else:
                print(f"Failed to send metrics. Status code: {response.status_code} : {response.text}")

        except Exception as e:
            print(f"Error collecting or sending metrics: {e}")

        time.sleep(PUSH_INTERVAL)

if __name__ == '__main__':
    send_windows_metrics()