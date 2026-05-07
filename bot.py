import logging
import asyncio
import secrets
import string
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, ContextTypes,
    CallbackQueryHandler
)
from database import Database
import config

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

db = Database()

# ─── Owner-only decorator ────────────────────────────────────────────────────
def owner_only(func):
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        if user_id not in db.get_authorized_users() and user_id != config.OWNER_ID:
            await update.message.reply_text(
                "❌ *Access Denied!*\nYou are not authorized to use this bot.",
                parse_mode="Markdown"
            )
            return
        return await func(update, context)
    wrapper.__name__ = func.__name__
    return wrapper

# ─── /start ──────────────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = (
        f"👋 *Welcome, {user.first_name}!*\n\n"
        "🛡️ *IP KEY PANEL BOT*\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "Manage IP access, bans & license keys for your panel.\n\n"
        "📌 Type /help to see all commands.\n"
        f"🔗 Panel: [Open Panel]({config.PANEL_URL})"
    )
    keyboard = [
        [InlineKeyboardButton("📋 IP List", callback_data="iplist"),
         InlineKeyboardButton("🚫 Ban List", callback_data="banlist")],
        [InlineKeyboardButton("🔑 Keys", callback_data="keylist"),
         InlineKeyboardButton("❓ Help", callback_data="help")],
        [InlineKeyboardButton("🌐 Open Panel", url=config.PANEL_URL)]
    ]
    await update.message.reply_text(
        text, parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
        disable_web_page_preview=True
    )

# ─── /help ───────────────────────────────────────────────────────────────────
async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "🛡️ *IP Manager Bot — All Commands*\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "📌 *Whitelist Commands:*\n"
        "• `/ip <address>` — Whitelist an IP\n"
        "• `/ipdel <address>` — Remove from whitelist\n"
        "• `/iplist` — Show all whitelisted IPs\n\n"
        "🚫 *Ban Commands:*\n"
        "• `/ban <ip> [hours] [reason]` — Ban an IP\n"
        "  _Example:_ `/ban 1.2.3.4 24 Suspicious`\n"
        "  _Example:_ `/ban 1.2.3.4` _(permanent)_\n"
        "• `/unban <ip>` — Remove ban\n"
        "• `/banlist` — Show all banned IPs\n\n"
        "👤 *Access Control:*\n"
        "• `/setip_access <chat_id>` — Give bot access to a user\n"
        "• `/revokeaccess <chat_id>` — Revoke user access\n\n"
        "🔑 *Key Management:*\n"
        "• `/genkey [prefix] [days]` — Generate random key\n"
        "  _Example:_ `/genkey RYZEN 30`\n"
        "• `/customkey <key> [days]` — Add custom key\n"
        "  _Example:_ `/customkey MYKEY-001 7`\n"
        "• `/keylist` — Show all keys\n"
        "• `/delkey <key>` — Delete a key\n"
        "• `/checkkey <key>` — Check key status\n\n"
        "📊 *Info:*\n"
        "• `/status` — Bot & panel status\n"
        "• `/start` — Main menu\n"
        "• `/help` — This message"
    )
    await update.message.reply_text(text, parse_mode="Markdown")

# ─── /ip <address> ───────────────────────────────────────────────────────────
@owner_only
async def whitelist_ip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "❗ *Usage:* `/ip <address>`\n_Example:_ `/ip 192.168.1.1`",
            parse_mode="Markdown"
        )
        return
    ip = context.args[0].strip()
    if not validate_ip(ip):
        await update.message.reply_text("❌ *Invalid IP address format!*", parse_mode="Markdown")
        return
    if db.is_banned(ip):
        await update.message.reply_text(
            f"⚠️ IP `{ip}` is currently *BANNED*.\nUnban first with `/unban {ip}`",
            parse_mode="Markdown"
        )
        return
    if db.is_whitelisted(ip):
        await update.message.reply_text(f"ℹ️ IP `{ip}` is *already whitelisted*.", parse_mode="Markdown")
        return
    db.add_whitelist(ip, update.effective_user.id)
    await update.message.reply_text(
        f"✅ *IP Whitelisted!*\n\n"
        f"📍 IP: `{ip}`\n"
        f"👤 Added by: {update.effective_user.first_name}\n"
        f"🕐 Time: {now_ist()}",
        parse_mode="Markdown"
    )

# ─── /ipdel <address> ────────────────────────────────────────────────────────
@owner_only
async def remove_whitelist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❗ *Usage:* `/ipdel <address>`", parse_mode="Markdown")
        return
    ip = context.args[0].strip()
    if not db.is_whitelisted(ip):
        await update.message.reply_text(f"❌ IP `{ip}` is not in whitelist.", parse_mode="Markdown")
        return
    db.remove_whitelist(ip)
    await update.message.reply_text(
        f"🗑️ *IP Removed from Whitelist*\n📍 IP: `{ip}`",
        parse_mode="Markdown"
    )

# ─── /iplist ─────────────────────────────────────────────────────────────────
@owner_only
async def iplist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ips = db.get_whitelist()
    if not ips:
        await update.message.reply_text("📋 *Whitelist is empty.*", parse_mode="Markdown")
        return
    lines = ["✅ *Whitelisted IPs:*\n━━━━━━━━━━━━━━━━"]
    for i, (ip, added_by, added_at) in enumerate(ips, 1):
        lines.append(f"`{i}.` `{ip}` — _{added_at}_")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

# ─── /ban <ip> [hours] [reason] ──────────────────────────────────────────────
@owner_only
async def ban_ip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "❗ *Usage:* `/ban <ip> [hours] [reason]`\n"
            "_Example:_ `/ban 1.2.3.4 24 Suspicious`\n"
            "_Example:_ `/ban 1.2.3.4` (permanent)",
            parse_mode="Markdown"
        )
        return
    ip = context.args[0].strip()
    if not validate_ip(ip):
        await update.message.reply_text("❌ *Invalid IP address!*", parse_mode="Markdown")
        return
    hours = None
    reason = "No reason provided"
    if len(context.args) >= 2:
        try:
            hours = int(context.args[1])
            reason = " ".join(context.args[2:]) if len(context.args) > 2 else reason
        except ValueError:
            reason = " ".join(context.args[1:])
    # Remove from whitelist if present
    if db.is_whitelisted(ip):
        db.remove_whitelist(ip)
    db.add_ban(ip, update.effective_user.id, hours, reason)
    expiry = f"{hours} hours" if hours else "Permanent"
    await update.message.reply_text(
        f"🚫 *IP Banned!*\n\n"
        f"📍 IP: `{ip}`\n"
        f"📝 Reason: _{reason}_\n"
        f"⏳ Duration: `{expiry}`\n"
        f"🕐 Time: {now_ist()}",
        parse_mode="Markdown"
    )

# ─── /unban <ip> ─────────────────────────────────────────────────────────────
@owner_only
async def unban_ip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❗ *Usage:* `/unban <ip>`", parse_mode="Markdown")
        return
    ip = context.args[0].strip()
    if not db.is_banned(ip):
        await update.message.reply_text(f"ℹ️ IP `{ip}` is not banned.", parse_mode="Markdown")
        return
    db.remove_ban(ip)
    await update.message.reply_text(
        f"✅ *IP Unbanned!*\n📍 IP: `{ip}`",
        parse_mode="Markdown"
    )

# ─── /banlist ─────────────────────────────────────────────────────────────────
@owner_only
async def banlist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    bans = db.get_bans()
    if not bans:
        await update.message.reply_text("📋 *No IPs are banned.*", parse_mode="Markdown")
        return
    lines = ["🚫 *Banned IPs:*\n━━━━━━━━━━━━━━━━"]
    for i, (ip, reason, expires_at, banned_at) in enumerate(bans, 1):
        exp = f"Expires: {expires_at}" if expires_at else "Permanent"
        lines.append(f"`{i}.` `{ip}`\n    📝 {reason}\n    ⏳ {exp}")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

# ─── /setip_access <chat_id> ──────────────────────────────────────────────────
@owner_only
async def set_access(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "❗ *Usage:* `/setip_access <telegram_chat_id>`\n"
            "_Grants a user access to use this bot._",
            parse_mode="Markdown"
        )
        return
    try:
        target_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ Invalid Chat ID!", parse_mode="Markdown")
        return
    db.add_authorized_user(target_id)
    await update.message.reply_text(
        f"✅ *Access Granted!*\n👤 Chat ID: `{target_id}` can now use the bot.",
        parse_mode="Markdown"
    )
    # Notify the user
    try:
        await context.bot.send_message(
            chat_id=target_id,
            text=f"🎉 *Access Granted!*\nYou now have access to IP Manager Bot.\nType /start to begin.",
            parse_mode="Markdown"
        )
    except Exception:
        pass

# ─── /revokeaccess <chat_id> ─────────────────────────────────────────────────
@owner_only
async def revoke_access(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❗ *Usage:* `/revokeaccess <chat_id>`", parse_mode="Markdown")
        return
    try:
        target_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ Invalid Chat ID!", parse_mode="Markdown")
        return
    db.remove_authorized_user(target_id)
    await update.message.reply_text(
        f"🔒 *Access Revoked!*\n👤 Chat ID: `{target_id}` removed.",
        parse_mode="Markdown"
    )

# ─── KEY MANAGEMENT ──────────────────────────────────────────────────────────
@owner_only
async def gen_key(update: Update, context: ContextTypes.DEFAULT_TYPE):
    prefix = context.args[0].upper() if context.args else "RYZEN"
    days = None
    if len(context.args) >= 2:
        try:
            days = int(context.args[1])
        except ValueError:
            pass
    random_part = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(12))
    key = f"{prefix}-{random_part[:4]}-{random_part[4:8]}-{random_part[8:]}"
    db.add_key(key, days, update.effective_user.id)
    expiry = f"{days} days" if days else "Lifetime"
    await update.message.reply_text(
        f"🔑 *New Key Generated!*\n\n"
        f"🗝️ Key: `{key}`\n"
        f"⏳ Validity: `{expiry}`\n"
        f"🕐 Created: {now_ist()}\n\n"
        f"_Share this key with your user._",
        parse_mode="Markdown"
    )

@owner_only
async def custom_key(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "❗ *Usage:* `/customkey <key> [days]`\n_Example:_ `/customkey MYKEY-001 30`",
            parse_mode="Markdown"
        )
        return
    key = context.args[0].upper()
    days = None
    if len(context.args) >= 2:
        try:
            days = int(context.args[1])
        except ValueError:
            pass
    if db.key_exists(key):
        await update.message.reply_text(f"⚠️ Key `{key}` already exists!", parse_mode="Markdown")
        return
    db.add_key(key, days, update.effective_user.id)
    expiry = f"{days} days" if days else "Lifetime"
    await update.message.reply_text(
        f"✅ *Custom Key Added!*\n\n"
        f"🗝️ Key: `{key}`\n"
        f"⏳ Validity: `{expiry}`\n"
        f"🕐 Created: {now_ist()}",
        parse_mode="Markdown"
    )

@owner_only
async def keylist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keys = db.get_keys()
    if not keys:
        await update.message.reply_text("🔑 *No keys found.*", parse_mode="Markdown")
        return
    lines = ["🔑 *All Keys:*\n━━━━━━━━━━━━━━━━"]
    for i, (key, days, status, created_at, used_by) in enumerate(keys, 1):
        status_icon = "✅" if status == "active" else "❌"
        exp = f"{days}d" if days else "∞"
        used = f"Used by: `{used_by}`" if used_by else "Unused"
        lines.append(f"`{i}.` {status_icon} `{key}`\n    ⏳ {exp} | {used}")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

@owner_only
async def del_key(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❗ *Usage:* `/delkey <key>`", parse_mode="Markdown")
        return
    key = context.args[0].upper()
    if not db.key_exists(key):
        await update.message.reply_text(f"❌ Key `{key}` not found.", parse_mode="Markdown")
        return
    db.delete_key(key)
    await update.message.reply_text(f"🗑️ Key `{key}` deleted.", parse_mode="Markdown")

@owner_only
async def check_key(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❗ *Usage:* `/checkkey <key>`", parse_mode="Markdown")
        return
    key = context.args[0].upper()
    info = db.get_key_info(key)
    if not info:
        await update.message.reply_text(f"❌ Key `{key}` not found.", parse_mode="Markdown")
        return
    key_val, days, status, created_at, used_by = info
    expiry = f"{days} days" if days else "Lifetime"
    status_icon = "✅ Active" if status == "active" else "❌ Inactive"
    await update.message.reply_text(
        f"🔍 *Key Info:*\n\n"
        f"🗝️ `{key_val}`\n"
        f"📊 Status: {status_icon}\n"
        f"⏳ Validity: `{expiry}`\n"
        f"📅 Created: _{created_at}_\n"
        f"👤 Used by: `{used_by or 'Nobody'}`",
        parse_mode="Markdown"
    )

# ─── /status ─────────────────────────────────────────────────────────────────
@owner_only
async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    wl_count = len(db.get_whitelist())
    ban_count = len(db.get_bans())
    key_count = len(db.get_keys())
    auth_count = len(db.get_authorized_users())
    await update.message.reply_text(
        f"📊 *Bot Status*\n━━━━━━━━━━━━━━━━\n\n"
        f"✅ Whitelisted IPs: `{wl_count}`\n"
        f"🚫 Banned IPs: `{ban_count}`\n"
        f"🔑 Total Keys: `{key_count}`\n"
        f"👥 Authorized Users: `{auth_count}`\n\n"
        f"🌐 Panel: [Open]({config.PANEL_URL})\n"
        f"🕐 Time: {now_ist()}",
        parse_mode="Markdown",
        disable_web_page_preview=True
    )

# ─── Callback buttons ─────────────────────────────────────────────────────────
async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "iplist":
        ips = db.get_whitelist()
        if not ips:
            await query.message.reply_text("📋 *Whitelist is empty.*", parse_mode="Markdown")
        else:
            lines = ["✅ *Whitelisted IPs:*\n━━━━━━━━━━━━━━━━"]
            for i, (ip, _, added_at) in enumerate(ips, 1):
                lines.append(f"`{i}.` `{ip}` — _{added_at}_")
            await query.message.reply_text("\n".join(lines), parse_mode="Markdown")
    elif query.data == "banlist":
        bans = db.get_bans()
        if not bans:
            await query.message.reply_text("📋 *No IPs are banned.*", parse_mode="Markdown")
        else:
            lines = ["🚫 *Banned IPs:*\n━━━━━━━━━━━━━━━━"]
            for i, (ip, reason, expires_at, _) in enumerate(bans, 1):
                exp = expires_at if expires_at else "Permanent"
                lines.append(f"`{i}.` `{ip}` — {reason}\n    ⏳ {exp}")
            await query.message.reply_text("\n".join(lines), parse_mode="Markdown")
    elif query.data == "keylist":
        keys = db.get_keys()
        if not keys:
            await query.message.reply_text("🔑 *No keys found.*", parse_mode="Markdown")
        else:
            lines = ["🔑 *All Keys:*\n━━━━━━━━━━━━━━━━"]
            for i, (key, days, status, created_at, used_by) in enumerate(keys, 1):
                status_icon = "✅" if status == "active" else "❌"
                exp = f"{days}d" if days else "∞"
                lines.append(f"`{i}.` {status_icon} `{key}` | {exp}")
            await query.message.reply_text("\n".join(lines), parse_mode="Markdown")
    elif query.data == "help":
        await help_cmd(update, context)

# ─── Alert sender (called from webhook server) ────────────────────────────────
async def send_blocked_alert(app, ip: str, reason: str = "NOT WHITELISTED"):
    msg = (
        f"🚨 *Blocked Access Attempt*\n\n"
        f"📍 IP: `{ip}`\n"
        f"❌ Reason: 🚫 {reason}\n"
        f"🕐 Time: {now_ist()}\n\n"
        f"Use `/ip {ip}` to whitelist or `/ban {ip}` to ban."
    )
    for chat_id in [config.OWNER_ID] + db.get_authorized_users():
        try:
            await app.bot.send_message(chat_id=chat_id, text=msg, parse_mode="Markdown")
        except Exception as e:
            logger.error(f"Alert failed for {chat_id}: {e}")

# ─── Utilities ────────────────────────────────────────────────────────────────
def validate_ip(ip: str) -> bool:
    import re
    pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
    if not re.match(pattern, ip):
        return False
    parts = ip.split('.')
    return all(0 <= int(p) <= 255 for p in parts)

def now_ist() -> str:
    from datetime import timezone, timedelta
    ist = timezone(timedelta(hours=5, minutes=30))
    return datetime.now(ist).strftime("%d %b %Y, %I:%M %p IST")

# ─── Main ─────────────────────────────────────────────────────────────────────
def main():
    app = Application.builder().token(config.BOT_TOKEN).build()
    # Commands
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

    logger.info("🤖 IP Manager Bot started!")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
