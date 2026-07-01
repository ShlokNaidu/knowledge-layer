from fastapi.testclient import TestClient
from knowledge_service.api.main import app
import json

def test_api():
    client = TestClient(app)
    
    payload = {
        "query": "What is this report about?",
        "limit": 5,
        "filters": {}
    }
    
    print("\n--- Testing POST /api/v1/knowledge/retrieve ---")
    response = client.post("/api/v1/knowledge/retrieve", json=payload)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print("Response Keys:", list(data.keys()))
        print("Metadata:", json.dumps(data.get("metadata"), indent=2))
        print("Context Preview:", data.get("context")[:200] + "...")
    else:
        print(response.text)

    print("\n--- Testing POST /api/v1/knowledge/retrieve/debug ---")
    response = client.post("/api/v1/knowledge/retrieve/debug", json=payload)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print("Response Keys:", list(data.keys()))
        print("Results Count:", len(data.get("results", [])))
        if data.get("results"):
            print("First Result Score:", data["results"][0].get("similarity_score"))
    else:
        print(response.text)

if __name__ == "__main__":
    test_api()
