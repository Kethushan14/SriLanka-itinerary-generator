from app import app
import requests

def test_routes():
    base_url = "http://127.0.0.1:5000"
    
    print("Testing routes...")
    
    # Test health endpoint
    try:
        response = requests.get(f"{base_url}/health")
        print(f"Health check: {response.status_code} - {response.json()}")
    except Exception as e:
        print(f"Health check failed: {e}")
    
    # Test home page
    try:
        response = requests.get(base_url)
        print(f"Home page: {response.status_code}")
        print(f"Content type: {response.headers.get('content-type')}")
        print(f"Content length: {len(response.text)} chars")
    except Exception as e:
        print(f"Home page failed: {e}")

if __name__ == "__main__":
    test_routes()