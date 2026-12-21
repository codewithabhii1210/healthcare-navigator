import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
import urllib.request

def get(url):
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))

def post(url, payload):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))

ready = get("http://127.0.0.1:8000/api/v1/ml1/readiness")
print("readiness available:", ready["available"])
print("reason_hi:", ready["reason_hi"][:60])

cat = get("http://127.0.0.1:8000/api/v1/ml1/feature-catalog")
mp = next(s for s in cat["state_code"] if s["code"] == 23)
print("MP label:", mp["hi"], "|", mp["en"], "| states:", len(cat["state_code"]))

est = post("http://127.0.0.1:8000/api/v1/ml1/estimate", {
    "age": 45, "sex": 1, "sector": 1, "state_code": 23,
    "facility_category": 3, "ward_category": 0,
    "place_of_hospitalisation": 1, "lang": "hi"})
print("estimate status:", est["status"])
print("reason_hi:", est["reason_hi"][:80])
print("typical (must be null):", est["typical_inr"])
