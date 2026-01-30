
import requests
import json

BASE_URL = "http://localhost:8000"

def test_multitenancy():
    print("🚀 Starting Multi-Tenant Verification...")

    # 1. Check Health
    try:
        resp = requests.get(f"{BASE_URL}/health")
        print(f"✅ Health Check: {resp.status_code}")
    except Exception as e:
        print(f"❌ Backend not running? {e}")
        return

    # 2. Create Company A
    company_a = "compA"
    print(f"\n🏢 Creating Company '{company_a}'...")
    resp = requests.post(f"{BASE_URL}/admin/companies?company_name={company_a}")
    if resp.status_code == 200:
        print(f"✅ Created {company_a}")
    else:
        print(f"⚠️ Failed to create {company_a}: {resp.text}")

    # 3. Chat with Company A (should be empty but working)
    print(f"\n💬 Chatting with '{company_a}'...")
    payload = {"message": "Hello, who are you?", "session_id": "test-session-a"}
    resp = requests.post(f"{BASE_URL}/{company_a}/chat", json=payload)
    if resp.status_code == 200:
        print(f"✅ Response from {company_a}: {resp.json().get('response')[:50]}...")
    else:
        print(f"❌ Chat failed: {resp.text}")

    # 4. Create Company B
    company_b = "compB"
    print(f"\n🏢 Creating Company '{company_b}'...")
    requests.post(f"{BASE_URL}/admin/companies?company_name={company_b}")
    
    # 5. List Companies
    resp = requests.get(f"{BASE_URL}/admin/companies")
    companies = resp.json().get("companies", [])
    if company_a in companies and company_b in companies:
        print(f"✅ Both companies listed: {companies}")
    else:
        print(f"⚠️ Company list check failed: {companies}")

    print("\n✅ Verification Script Complete!")

if __name__ == "__main__":
    test_multitenancy()
