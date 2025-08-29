import json
import os
import hmac
import hashlib
import requests
from flask import Flask, request, abort

APP_PORT = int(os.getenv("PORT", "8000"))
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "change-me")
IG_ID = os.getenv("IG_ID", "")
IG_ACCESS_TOKEN = os.getenv("IG_ACCESS_TOKEN", "")
APP_SECRET = os.getenv("APP_SECRET", "")

SHAPE_API_BASE = os.getenv("SHAPE_API_BASE", "https://api.shape.inc")
SHAPE_API_KEY = os.getenv("SHAPE_API_KEY", "")
SHAPE_MODEL = os.getenv("SHAPE_MODEL", "shape-gpt")

app = Flask(__name__)

# Helper function to get IG user ID from username
def get_igid_by_username(username: str) -> str:
    """Fetch IG user ID from username using Instagram Graph API."""
    if not IG_ACCESS_TOKEN:
        raise RuntimeError("Missing IG_ACCESS_TOKEN.")
    url = f"https://graph.facebook.com/v20.0/{username}?fields=id&access_token={IG_ACCESS_TOKEN}"
    r = requests.get(url, timeout=20)
    if r.status_code >= 400:
        raise RuntimeError(f"IG username lookup {r.status_code}: {r.text}")
    data = r.json()
    return data.get("id")

# Debug route to send a message to a user by IG username
@app.post("/debug/send")
def debug_send():
    data = request.get_json(force=True)
    username = data.get("username")
    text = data.get("text", "Hello from debug!")
    if not username:
        return {"error": "Missing username"}, 400
    try:
        igid = get_igid_by_username(username)
        if not igid:
            return {"error": "Could not find IG user ID for username"}, 404
        send_text(igid, text)
        return {"success": True, "sent_to": username, "igid": igid, "text": text}, 200
    except Exception as e:
        return {"error": str(e)}, 500
import os
import hmac
import hashlib
import requests
from flask import Flask, request, abort

APP_PORT = int(os.getenv("PORT", "8000"))
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "change-me")
IG_ID = os.getenv("IG_ID", "")
IG_ACCESS_TOKEN = os.getenv("IG_ACCESS_TOKEN", "")
APP_SECRET = os.getenv("APP_SECRET", "")

SHAPE_API_BASE = os.getenv("SHAPE_API_BASE", "https://api.shape.inc")
SHAPE_API_KEY = os.getenv("SHAPE_API_KEY", "")
SHAPE_MODEL = os.getenv("SHAPE_MODEL", "shape-gpt")
 # BOT_NAME and SYSTEM_PROMPT removed

app = Flask(__name__)

@app.get("/webhook")
def verify():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge, 200
    return "Verification failed", 403

def verify_signature(raw_body: bytes) -> bool:
    if not APP_SECRET:
        return True
    sig = request.headers.get("X-Hub-Signature-256", "")
    if not sig.startswith("sha256="):
        return False
    sent = sig.split("=", 1)[1]
    digest = hmac.new(APP_SECRET.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(digest, sent)

@app.post("/webhook")
def receive():
    raw = request.get_data()
    if not verify_signature(raw):
        abort(403)

    payload = request.get_json(silent=True) or {}
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            msgs = value.get("messages", [])
            for m in msgs:
                sender_id = m.get("from") if isinstance(m.get("from"), str) else (m.get("from", {}) or {}).get("id")
                text = m.get("text") or (m.get("message", {}) or {}).get("text", "")
                if not sender_id:
                    continue
                try:
                    reply = call_shape_llm(text or "Hi!", sender_id)
                except Exception as e:
                    print("Shape API error:", e)
                    reply = "Sorry—I'm having trouble right now. Please try again."
                try:
                    send_text(sender_id, reply)
                except Exception as e:
                    print("Send error:", e)
    return "ok", 200

def send_text(recipient_igid: str, text: str):
    if not (IG_ID and IG_ACCESS_TOKEN):
        raise RuntimeError("Missing IG_ID or IG_ACCESS_TOKEN.")
    url = f"https://graph.facebook.com/v20.0/{IG_ID}/messages"
    payload = {"recipient": {"id": recipient_igid}, "message": {"text": text}, "messaging_type": "RESPONSE"}
    r = requests.post(url, params={"access_token": IG_ACCESS_TOKEN}, json=payload, timeout=20)
    if r.status_code >= 400:
        raise RuntimeError(f"Send API {r.status_code}: {r.text}")

def call_shape_llm(user_text: str, user_id: str) -> str:
    if not SHAPE_API_KEY:
        raise RuntimeError("Missing SHAPE_API_KEY")
    url = SHAPE_API_BASE.rstrip('/') + "/v1/chat/completions"
    headers = {"Authorization": f"Bearer {SHAPE_API_KEY}", "Content-Type": "application/json"}
    body = {"model": SHAPE_MODEL, "messages": [{"role": "user", "content": user_text}], "user": str(user_id), "temperature": 0.7}
    resp = requests.post(url, headers=headers, json=body, timeout=30)
    if resp.status_code >= 400:
        raise RuntimeError(f"Shape HTTP {resp.status_code}: {resp.text}")
    data = resp.json()
    try:
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return (data.get("text") or data.get("output") or "I'm here! (Could not parse model response.)")

@app.get("/")
def home():
    return "IG Login webhook is live ✅", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=APP_PORT)
