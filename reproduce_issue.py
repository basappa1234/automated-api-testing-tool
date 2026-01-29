import requests
import json

url = "http://localhost:8000/execute-test-cases"
payload = {
    "endpoint": "https://jsonplaceholder.typicode.com/posts/1",
    "method": "GET",
    "headers": {},
    "body": {},
    "testing_level": "Basic"
}

try:
    print(f"Sending request to {url}...")
    response = requests.post(url, json=payload)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text[:200]}...")
    
    if response.status_code == 200:
        print("Request successful.")
    else:
        print("Request failed.")
        
except Exception as e:
    print(f"Error: {e}")
