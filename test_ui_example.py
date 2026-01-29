
import requests
import time
import sys

def test_ui_endpoint():
    print("Waiting for server to start...")
    # Health check loop
    for i in range(10):
        try:
            r = requests.get("http://127.0.0.1:8000/health")
            if r.status_code == 200:
                print("Server is ready!")
                break
        except:
            time.sleep(1)
            print(".", end="", flush=True)
    else:
        print("Server not responding")
        return

    url = "http://127.0.0.1:8000/execute-ui-test"
    payload = {
        "name": "Verify Example Domain",
        "url": "https://example.com",
        "actions": [],
        "expectations": [
            {"type": "text", "selector": "h1", "value": "Example Domain"}
        ]
    }
    
    print(f"Sending request to {url}...")
    try:
        response = requests.post(url, json=payload, timeout=60)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_ui_endpoint()
