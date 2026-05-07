"""
main.py — Railway pe 24x7 chalta hai
"""
import logging
import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from telegram.ext import Application, CommandHandler, CallbackQueryHandler
import config

logging.basicConfig(format='%(asctime)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

class KeepAlive(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"IP Manager Bot is alive! 🛡️")
    def log_message(self, *args):
        pass

def start_keepalive():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(("0.0.0.0", port), KeepAlive)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    print(f"✅ Keep-alive server on port {port}")

def main():
    print("🤖 IP Manager Bot starting...")

    from bot import (
        start, help_cmd, whitelist_ip, remove_whitelist, iplist,
        ban_ip, unban_ip, banlist, set_access, revoke_access,
        gen_key, custom_key, keylist, del_key, check_key,
        status, callback_handler
    )

    token = os.environ.get("BOT_TOKEN", config.BOT_TOKEN)
    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("ip", whitelist_ip))
    app.add_handler(CommandHandler("ipdel", remove_whitelist))
    app.add_handler(CommandHandler("iplist", iplist))
    app.add_handler(CommandHandler("ban", ban_ip))
    app.add_handler(CommandHandler("unban", unban_ip))
    app.add_handler(CommandHandler("banlist", banlist))
    app.add_handler(CommandHandler("setip_access", set_access))
    app.add_handler(CommandHandler("revokeaccess", revoke_access))
    app.add_handler(CommandHandler("genkey", gen_key))
    app.add_handler(CommandHandler("customkey", custom_key))
    app.add_handler(CommandHandler("keylist", keylist))
    app.add_handler(CommandHandler("delkey", del_key))
    app.add_handler(CommandHandler("checkkey", check_key))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CallbackQueryHandler(callback_handler))

    start_keepalive()

    print(f"✅ Bot live! Panel: {config.PANEL_URL}")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
