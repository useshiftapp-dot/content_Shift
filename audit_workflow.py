import requests
import json
import time

print("=== SHIFT APP AUDIT ===")

# 1. Test Backend Health
try:
    print("\n[1/3] Testing Backend Connection...")
    r = requests.get('http://localhost:8080/health')
    if r.status_code == 200:
        print("✅ Backend is UP")
    else:
        print(f"❌ Backend returned {r.status_code}")
        exit(1)
except Exception as e:
    print(f"❌ Backend connection failed: {e}")
    exit(1)

# 2. Test Content Generation & Publish
print("\n[2/3] Testing Generation & Publish API...")
payload = {
    "input_text": "Audit automatique du dimanche. Je vérifie que tout le pipeline fonctionne de A à Z : React vers FastAPI vers Typefully.",
    "content_type": "Daily Log"
}

start_time = time.time()
try:
    r = requests.post('http://localhost:8080/api/generate-and-publish', json=payload)
    duration = time.time() - start_time
    
    if r.status_code == 200:
        data = r.json()
        if data.get('success'):
            print(f"✅ API Success ({duration:.2f}s)")
            print(f"  > Draft ID: {data.get('draft_id')}")
            print(f"  > Tag: {data.get('tag')}")
            print(f"  > Tweets generated: {len(data.get('tweets'))}")
            print(f"  > Content Preview: {data.get('tweets')[0][:50]}...")
        else:
            print("❌ API returned success=False")
            print(data)
    else:
        print(f"❌ API Error {r.status_code}")
        print(r.text)

except Exception as e:
    print(f"❌ API Request Failed: {e}")

print("\n=== AUDIT COMPLETE ===")
