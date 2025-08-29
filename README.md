# IG Login Webhook + Shape Bot (Flask)

How to create a webhook for **Instagram API with Instagram Login** and reply via Shape model.

## Steps
1) Run: `pip install -r requirements.txt` then `gunicorn -w 1 -b 0.0.0.0:8000 app:app`
2) (Local) `ngrok http 8000` → copy https URL
3) In Meta dashboard → API setup with Instagram login:
   - Callback URL: `https://YOUR-URL/webhook`
   - Verify token: same as `VERIFY_TOKEN`
   - Verify & save
4) Put `IG_ID` and `IG_ACCESS_TOKEN` in `.env` and restart
5) DM your IG from another account → bot replies

Notes: Uses `/{IG_ID}/messages` and the 24h window.
