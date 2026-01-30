import requests
import sys

BASE_URL = "http://localhost:8000"

def test_export():
    # 1. Get recent sessions
    try:
        response = requests.get(f"{BASE_URL}/sessions")
        response.raise_for_status()
        sessions = response.json().get("sessions", [])
        
        if not sessions:
            print("❌ No sessions found to test export with.")
            # Create a session if none exist
            print("Creating a test session...")
            chat_response = requests.post(f"{BASE_URL}/chat", json={"message": "Test message for export"})
            session_id = chat_response.json().get("session_id")
        else:
            session_id = sessions[0]["session_id"]
            
        print(f"Testing export for session: {session_id}")
        
    except Exception as e:
        print(f"❌ Failed to get/create session: {e}")
        return

    # 2. Try export as PDF
    try:
        url = f"{BASE_URL}/conversations/{session_id}/export?format=pdf"
        print(f"Requesting: {url}")
        
        response = requests.get(url)
        
        if response.status_code != 200:
            print(f"❌ Export failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return
            
        content_type = response.headers.get("content-type")
        print(f"Content-Type: {content_type}")
        
        content = response.content
        if content.startswith(b"%PDF"):
            print("✅ Success! Response is a valid PDF.")
            with open("test_export.pdf", "wb") as f:
                f.write(content)
            print("Saved to test_export.pdf")
        else:
            print(f"❌ Invalid PDF content. Starts with: {content[:20]}")
            
    except Exception as e:
        print(f"❌ Export request failed: {e}")

if __name__ == "__main__":
    test_export()
