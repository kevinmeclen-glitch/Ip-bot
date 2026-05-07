# 🚀 Railway Deployment Guide — 24x7 Free Hosting

## Step 1 — GitHub pe Upload Karo

1. GitHub.com pe account banao (agar nahi hai)
2. New repository banao — naam: `ip-manager-bot`
3. Sab files upload karo (main.py, bot.py, database.py, config.py, etc.)

---

## Step 2 — Railway Account Banao

1. **railway.app** pe jao
2. "Login with GitHub" se login karo
3. Free plan — $5/month credit milta hai (kaafi hai bot ke liye)

---

## Step 3 — Deploy Karo

1. Railway dashboard mein **"New Project"** click karo
2. **"Deploy from GitHub repo"** select karo
3. Apna `ip-manager-bot` repo select karo
4. Railway automatically detect karega aur deploy karega ✅

---

## Step 4 — Environment Variables Set Karo

Railway dashboard → Apna project → **Variables** tab:

| Variable | Value |
|---|---|
| `BOT_TOKEN` | `8649968251:AAHb0zOGaWrUFIYiylI3zPTyEwwuNLwZkcE` |

---

## Step 5 — Done! 🎉

Bot 24x7 Railway pe chalega.
Telegram mein `/start` karo — bot respond karega!

---

## Panel Connection (ryzen-key-panel.lovable.app)

Panel mein jo bhi IP block/allow logic hai, us JavaScript mein ye add karo:

```javascript
// ─── Bot Ko Alert Bhejo ───────────────────────────────────
const RAILWAY_URL = "https://YOUR-APP.up.railway.app";  // Railway URL yahan
const SECRET = "RYZEN_SECRET_2026";

// Blocked IP alert
async function notifyBot(ip, reason = "NOT WHITELISTED") {
  try {
    await fetch(`${RAILWAY_URL}/alert`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Secret": SECRET
      },
      body: JSON.stringify({ ip, reason })
    });
  } catch(e) { console.log("Bot alert failed", e); }
}

// IP Check karo
async function isIPAllowed(ip) {
  try {
    const res = await fetch(`${RAILWAY_URL}/check?ip=${ip}`, {
      headers: { "X-Secret": SECRET }
    });
    const data = await res.json();
    return data.allowed;
  } catch(e) { return false; }
}
```

---

## Helpful Links
- Railway: https://railway.app
- GitHub: https://github.com
- Bot: @IP_KEY_PANEL_BOT
