"""
webhook_server.py
─────────────────
Ek chhota sa FastAPI server jo panel/nginx se blocked IP alerts receive karta hai
aur Telegram bot ko notify karta hai.

Panel ya Nginx se yahan POST request bhejo:
  POST http://YOUR_SERVER_IP:5055/alert
  Headers: X-Secret: RYZEN_SECRET_2026
  Body: { "ip": "1.2.3.4", "reason": "NOT WHITELISTED" }

Check karne ke liye (GET):
  GET http://YOUR_SERVER_IP:5055/check?ip=1.2.3.4
  Headers: X-Secret: RYZEN_SECRET_2026
"""

import asyncio
import threading
import uvicorn
from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.responses import JSONResponse
from database import Database
import config

db = Database()
app_api = FastAPI(title="IP Manager Webhook")

# Global reference to telegram app (set in bot.py at startup)
telegram_app = None

def set_telegram_app(app):
    global telegram_app
    telegram_app = app

# ─── Alert Endpoint ───────────────────────────────────────────────────────────
@app_api.post("/alert")
async def receive_alert(request: Request, x_secret: str = Header(default=None)):
    if x_secret != config.WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    data = await request.json()
    ip = data.get("ip", "Unknown")
    reason = data.get("reason", "NOT WHITELISTED")

    # Check if already whitelisted or banned
    if db.is_whitelisted(ip):
        return JSONResponse({"status": "allowed", "ip": ip})

    # Send Telegram alert
    if telegram_app:
        asyncio.run_coroutine_threadsafe(
            send_alert(ip, reason),
            telegram_app.bot._loop if hasattr(telegram_app.bot, '_loop') else asyncio.get_event_loop()
        )
    return JSONResponse({"status": "blocked", "ip": ip, "alerted": True})

# ─── IP Check Endpoint ────────────────────────────────────────────────────────
@app_api.get("/check")
async def check_ip(ip: str, x_secret: str = Header(default=None)):
    if x_secret != config.WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    if db.is_banned(ip):
        return JSONResponse({"status": "banned", "ip": ip, "allowed": False})
    if db.is_whitelisted(ip):
        return JSONResponse({"status": "whitelisted", "ip": ip, "allowed": True})
    return JSONResponse({"status": "unknown", "ip": ip, "allowed": False})

# ─── Key Validate Endpoint ────────────────────────────────────────────────────
@app_api.get("/validate-key")
async def validate_key(key: str, x_secret: str = Header(default=None)):
    if x_secret != config.WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")
    info = db.get_key_info(key.upper())
    if not info:
        return JSONResponse({"valid": False, "reason": "Key not found"})
    key_val, days, status, created_at, used_by = info
    if status != "active":
        return JSONResponse({"valid": False, "reason": f"Key is {status}"})
    return JSONResponse({"valid": True, "key": key_val, "days": days, "created_at": created_at})

# ─── Alert Sender ─────────────────────────────────────────────────────────────
async def send_alert(ip: str, reason: str):
    from datetime import datetime, timezone, timedelta
    ist = timezone(timedelta(hours=5, minutes=30))
    time_str = datetime.now(ist).strftime("%d %b %Y, %I:%M %p IST")
    msg = (
        f"🚨 *Blocked Access Attempt*\n\n"
        f"📍 IP: `{ip}`\n"
        f"❌ Reason: 🚫 {reason}\n"
        f"🕐 Time: {time_str}\n\n"
        f"Use `/ip {ip}` to whitelist or `/ban {ip}` to ban."
    )
    if telegram_app:
        all_users = [config.OWNER_ID] + db.get_authorized_users()
        for chat_id in all_users:
            try:
                await telegram_app.bot.send_message(
                    chat_id=chat_id,
                    text=msg,
                    parse_mode="Markdown"
                )
            except Exception as e:
                print(f"Alert failed for {chat_id}: {e}")

# ─── Runner ───────────────────────────────────────────────────────────────────
def run_webhook_server():
    uvicorn.run(app_api, host="0.0.0.0", port=config.WEBHOOK_PORT, log_level="warning")

def start_webhook_in_background():
    t = threading.Thread(target=run_webhook_server, daemon=True)
    t.start()
    print(f"✅ Webhook server running on port {config.WEBHOOK_PORT}")
