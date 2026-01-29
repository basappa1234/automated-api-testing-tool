
import requests
import json
import time

url = "http://localhost:8000/execute-ai-ui-tests"
payload = {
    "url": "http://localhost:5173",
    "testing_level": "Basic"
}

print(f"Sending request to {url}...")
try:
    start = time.time()
    response = requests.post(url, json=payload, timeout=60)
    duration = time.time() - start
    print(f"Request took {duration:.2f}s")
    
    if response.status_code == 200:
        print("✅ Success!")
        print(json.dumps(response.json(), indent=2))
    else:
        print(f"❌ Failed with status {response.status_code}")
        print(response.text)
except Exception as e:
    print(f"❌ Exception: {e}")
