import os
import io
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from flask import Flask, request, jsonify

app = Flask(__name__)

TOKEN = os.environ.get("BOT_TOKEN", "")
API = f"https://api.telegram.org/bot{TOKEN}"
REMOVEBG_KEY = os.environ.get("REMOVEBG_API_KEY", "")

HELP_TEXT = (
    "🖼 *Image Tools Bot — Commands*\n\n"
    "Send any photo + one of these captions:\n\n"
    "• `resize WxH` — Resize image (e.g. `resize 800x600`)\n"
    "• `compress` — Compress image (reduce file size)\n"
    "• `grayscale` — Convert to black & white\n"
    "• `rotate 90` — Rotate image (90/180/270 degrees)\n"
    "• `flip h` or `flip v` — Flip horizontal/vertical\n"
    "• `blur` — Apply blur effect\n"
    "• `sharpen` — Sharpen image\n"
    "• `sticker` — Convert to Telegram sticker (512x512 WebP)\n"
    "• `circle` — Crop to circle with transparent background\n"
    "• `info` — Show image dimensions and metadata\n\n"
    "✅ *Or use commands:*\n"
    "`/sticker` — Reply to an image to convert it\n"
    "`/info` — Reply to an image for metadata\n\n"
    "_Supports JPEG, PNG, WebP, BMP, GIF_"
)


def send(chat_id, text, parse_mode="Markdown"):
    requests.post(f"{API}/sendMessage", json={
        "chat_id": chat_id, "text": text,
        "parse_mode": parse_mode, "disable_web_page_preview": True,
    }, timeout=10)


def action(chat_id, act="upload_photo"):
    requests.post(f"{API}/sendChatAction", json={"chat_id": chat_id, "action": act}, timeout=5)


def get_file_bytes(file_id):
    info = requests.get(f"{API}/getFile", params={"file_id": file_id}, timeout=10).json()
    path = info["result"]["file_path"]
    r = requests.get(f"https://api.telegram.org/file/bot{TOKEN}/{path}", timeout=20)
    return r.content


def send_photo_buf(chat_id, buf, caption="", filename="image.png", mime="image/png"):
    buf.seek(0)
    requests.post(f"{API}/sendDocument",
        data={"chat_id": chat_id, "caption": caption, "parse_mode": "Markdown"},
        files={"document": (filename, buf, mime)},
        timeout=20,
    )


def send_sticker(chat_id, buf):
    buf.seek(0)
    requests.post(f"{API}/sendSticker",
        files={"sticker": ("sticker.webp", buf, "image/webp")},
        data={"chat_id": chat_id},
        timeout=20,
    )


def to_circle(img):
    img = img.convert("RGBA")
    size = min(img.size)
    img = img.crop(((img.width - size)//2, (img.height - size)//2,
                    (img.width + size)//2, (img.height + size)//2))
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size, size), fill=255)
    img.putalpha(mask)
    return img


def process_image(img_bytes, operation, param=""):
    img = Image.open(io.BytesIO(img_bytes))
    out_buf = io.BytesIO()
    mime = "image/png"
    filename = "result.png"
    caption = "✅ Done"

    op = operation.lower().strip()

    if op == "compress":
        if img.mode == "RGBA":
            img = img.convert("RGB")
        img.save(out_buf, format="JPEG", quality=60, optimize=True)
        mime = "image/jpeg"
        filename = "compressed.jpg"
        caption = f"✅ Compressed to JPEG (quality 60)"

    elif op.startswith("resize"):
        try:
            dim = (param or op.replace("resize", "").strip()).strip()
            if "x" in dim:
                w, h = map(int, dim.lower().split("x"))
            else:
                w = h = int(dim)
            img = img.resize((w, h), Image.LANCZOS)
            img.save(out_buf, format="PNG")
            caption = f"✅ Resized to {w}×{h}"
        except Exception:
            return None, "❌ Invalid size. Use `resize 800x600` or `resize 512`"

    elif op == "grayscale":
        img = img.convert("L")
        img.save(out_buf, format="PNG")
        caption = "✅ Converted to grayscale"

    elif op.startswith("rotate"):
        try:
            deg = int((param or op.replace("rotate", "").strip()) or "90")
            img = img.rotate(-deg, expand=True)
            img.save(out_buf, format="PNG")
            caption = f"✅ Rotated {deg}°"
        except Exception:
            return None, "❌ Use `rotate 90`, `rotate 180`, or `rotate 270`"

    elif op.startswith("flip"):
        direction = (param or op.replace("flip", "").strip() or "h").lower()
        if direction in ("h", "horizontal"):
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
        else:
            img = img.transpose(Image.FLIP_TOP_BOTTOM)
        img.save(out_buf, format="PNG")
        caption = f"✅ Flipped {'horizontally' if direction in ('h','horizontal') else 'vertically'}"

    elif op == "blur":
        img = img.filter(ImageFilter.GaussianBlur(radius=3))
        img.save(out_buf, format="PNG")
        caption = "✅ Blur applied"

    elif op == "sharpen":
        img = ImageEnhance.Sharpness(img).enhance(2.5)
        img.save(out_buf, format="PNG")
        caption = "✅ Sharpened"

    elif op == "sticker":
        img = img.convert("RGBA")
        img.thumbnail((512, 512), Image.LANCZOS)
        new_img = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
        offset = ((512 - img.width)//2, (512 - img.height)//2)
        new_img.paste(img, offset)
        new_img.save(out_buf, format="WEBP")
        mime = "image/webp"
        filename = "sticker.webp"
        return out_buf, None, True, caption  # sticker flag

    elif op == "circle":
        img = to_circle(img)
        img.save(out_buf, format="PNG")
        caption = "✅ Circle crop (transparent background)"

    elif op == "info":
        w, h = img.size
        mode = img.mode
        fmt = img.format or "Unknown"
        size_kb = len(img_bytes) / 1024
        info_text = (
            f"📐 *Image Info*\n\n"
            f"📏 Size: `{w}×{h}` px\n"
            f"🎨 Mode: `{mode}`\n"
            f"📁 Format: `{fmt}`\n"
            f"📦 File size: `{size_kb:.1f} KB`\n"
            f"🔲 Megapixels: `{w*h/1_000_000:.2f} MP`"
        )
        return None, None, False, info_text

    else:
        return None, f"❌ Unknown operation `{op}`. Send /help for available tools.", False, ""

    out_buf.seek(0)
    return out_buf, filename, False, caption, mime


def process(update):
    msg = update.get("message") or update.get("edited_message")
    if not msg:
        return
    chat_id = msg["chat"]["id"]

    # Check for text commands
    text = msg.get("text", "")
    if text:
        parts = text.split(maxsplit=1)
        cmd = parts[0].lstrip("/").split("@")[0].lower()
        if cmd == "start":
            send(chat_id, "👋 Welcome to *Image Tools Bot*!\n\nSend any image with a caption to transform it.\n\n" + HELP_TEXT)
            return
        if cmd == "help":
            send(chat_id, HELP_TEXT)
            return

    # Handle photo
    photo = msg.get("photo") or (msg.get("reply_to_message") or {}).get("photo")
    document = msg.get("document") or (msg.get("reply_to_message") or {}).get("document")
    caption = (msg.get("caption") or text or "").strip().lower()

    file_id = None
    if photo:
        file_id = sorted(photo, key=lambda p: p["file_size"], reverse=True)[0]["file_id"]
    elif document and document.get("mime_type", "").startswith("image/"):
        file_id = document["file_id"]

    if not file_id:
        if caption and not caption.startswith("/"):
            send(chat_id, "❌ Please send an image with the operation as caption.\n\nSend /help for instructions.")
        return

    if not caption or caption in ("/sticker", "sticker"):
        operation = "sticker" if "sticker" in caption else "info"
    else:
        operation = caption.split()[0].lstrip("/")
        param = " ".join(caption.split()[1:])

    action(chat_id)

    try:
        img_bytes = get_file_bytes(file_id)
        result = process_image(img_bytes, operation, param if "param" in dir() else "")

        if len(result) == 5:
            out_buf, filename, is_sticker, msg_caption, mime = result
        else:
            out_buf, filename, is_sticker, msg_caption = result
            mime = "image/png"

        if out_buf is None:
            send(chat_id, msg_caption)
            return

        if is_sticker:
            send_sticker(chat_id, out_buf)
            send(chat_id, "✅ Sticker created! (512×512 WebP)")
        else:
            send_photo_buf(chat_id, out_buf, msg_caption, filename, mime)
    except Exception as e:
        send(chat_id, f"❌ Error processing image: `{str(e)[:200]}`")


BOT_NAME = "TG Image Tools Bot"
BOT_EMOJI = "🖼"
GITHUB_REPO = "https://github.com/Lord1Egypt/TG-ImageTools-Bot"
ENV_VARS = [('BOT_TOKEN', 'Your token from @BotFather', 'REQUIRED'), ('REMOVEBG_API_KEY', 'Optional: from remove.bg for background removal', 'optional')]


def setup_page_html(host):
    # Renders the 3-step bot setup wizard. BOT_TOKEN is NEVER sent to the browser.
    webhook_url = "https://{}/webhook".format(host)
    has_token = bool(TOKEN)
    ts_style = (
        "background:#0d2818;border:1px solid #238636;color:#3fb950"
        if has_token else
        "background:#2d0000;border:1px solid #b62324;color:#f85149"
    )
    ts_text = "Configured" if has_token else "Not set"
    ts_icon = "OK" if has_token else "MISSING"
    rows = "".join(
        "<tr><td><code>{v}</code></td><td>{d}</td>"
        "<td style='color:{c};font-weight:600'>{r}</td></tr>".format(
            v=v, d=d, r=r,
            c="#3fb950" if r.lower() == "optional" else "#f85149"
        )
        for v, d, r in ENV_VARS
    )
    # Build HTML using string concatenation — avoids CSS { } conflicts with f-strings
    h = ""
    h += "<!DOCTYPE html><html lang='en'>"
    h += "<head><meta charset='UTF-8'>"
    h += "<meta name='viewport' content='width=device-width,initial-scale=1'>"
    h += "<title>" + BOT_EMOJI + " " + BOT_NAME + " Setup</title>"
    h += "<style>"
    h += "*{box-sizing:border-box;margin:0;padding:0}"
    h += "body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#0d1117;color:#c9d1d9;padding:32px 16px}"
    h += ".wrap{max-width:780px;margin:auto}"
    h += "header{text-align:center;padding:32px 0 24px}"
    h += "header h1{font-size:2.2rem;color:#f0f6fc;margin-bottom:8px}"
    h += "header p{color:#8b949e;font-size:1rem}"
    h += ".card{background:#161b22;border:1px solid #30363d;border-radius:12px;padding:28px;margin-bottom:20px}"
    h += ".card h2{font-size:.92rem;color:#8b949e;font-weight:600;text-transform:uppercase;letter-spacing:.06em;margin-bottom:16px;display:flex;align-items:center;gap:10px}"
    h += ".sn{background:#1f6feb;color:#fff;border-radius:50%;width:26px;height:26px;display:inline-flex;align-items:center;justify-content:center;font-size:.8rem;font-weight:700;flex-shrink:0}"
    h += "h3{color:#f0f6fc;font-size:1.05rem;margin:14px 0 8px}"
    h += "p{color:#8b949e;line-height:1.6;margin-bottom:12px}"
    h += ".warn{background:#2d1b00;border:1px solid #bb8009;border-radius:8px;padding:14px;margin:14px 0;color:#e3b341;font-size:.9rem}"
    h += "table{width:100%;border-collapse:collapse;margin:16px 0;font-size:.9rem}"
    h += "th{text-align:left;color:#8b949e;padding:8px 12px;border-bottom:1px solid #30363d;font-weight:600}"
    h += "td{padding:10px 12px;border-bottom:1px solid #21262d;vertical-align:top}"
    h += "td:first-child{font-family:monospace}"
    h += "code{background:#21262d;padding:2px 7px;border-radius:5px;font-family:monospace;font-size:.88rem}"
    h += ".wh{background:#21262d;border:1px solid #30363d;border-radius:8px;padding:12px 16px;margin:14px 0;font-family:monospace;font-size:.9rem;word-break:break-all;color:#79c0ff}"
    h += ".btn{display:inline-flex;align-items:center;gap:8px;padding:11px 22px;border-radius:8px;font-weight:600;font-size:.95rem;cursor:pointer;text-decoration:none;border:none;transition:.15s}"
    h += ".bp{background:#238636;color:#fff} .bp:hover{background:#2ea043}"
    h += ".bs{background:#21262d;color:#c9d1d9;border:1px solid #30363d} .bs:hover{background:#30363d}"
    h += ".bd{background:#b62324;color:#fff} .bd:hover{background:#d1242f}"
    h += ".acts{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px}"
    h += "#result{margin-top:16px;padding:12px 16px;border-radius:8px;display:none}"
    h += ".rok{background:#0d2818;border:1px solid #238636;color:#3fb950}"
    h += ".rerr{background:#2d0000;border:1px solid #b62324;color:#f85149}"
    h += ".badge{display:inline-flex;align-items:center;gap:6px;padding:4px 12px;border-radius:20px;font-size:.82rem;font-weight:600;margin-top:10px}"
    h += ".badge-ok{background:#0d2818;border:1px solid #238636;color:#3fb950}"
    h += ".badge-err{background:#2d0000;border:1px solid #b62324;color:#f85149}"
    h += "footer{text-align:center;margin-top:48px;padding-bottom:32px;color:#484f58;font-size:.88rem}"
    h += "footer a{color:#58a6ff;text-decoration:none}"
    h += "</style></head>"
    h += "<body><div class='wrap'>"

    # Header
    h += "<header>"
    h += "<h1>" + BOT_EMOJI + " " + BOT_NAME + " Setup</h1>"
    h += "<p>Follow the 3 steps below to get your bot running</p>"
    badge_cls = "badge-ok" if has_token else "badge-err"
    badge_icon = "&#x2705;" if has_token else "&#x274C;"
    h += "<div class='badge " + badge_cls + "'>" + badge_icon + " BOT_TOKEN: " + ts_text + "</div>"
    h += "</header>"

    # Step 1 — Env Vars
    h += "<div class='card'>"
    h += "<h2><span class='sn'>1</span>Add Environment Variables in Vercel</h2>"
    h += "<p>Do this <strong>first</strong>. The webhook button below reads your token <strong>server-side only</strong> &mdash; it is never sent to the browser.</p>"
    h += "<div class='warn'>&#x26A0;&#xFE0F; Without setting your env vars in <strong>Vercel &rarr; Settings &rarr; Environment Variables</strong>, the bot will not respond.</div>"
    h += "<table><tr><th>Variable</th><th>Description</th><th>Status</th></tr>"
    h += rows
    h += "</table>"
    h += "<p style='font-size:.88rem;color:#6e7681'>After adding env vars, click <strong>Redeploy</strong> in Vercel (Deployments &rarr; &hellip; &rarr; Redeploy).</p>"
    h += "</div>"

    # Step 2 — Webhook
    h += "<div class='card'>"
    h += "<h2><span class='sn'>2</span>Register the Webhook</h2>"
    h += "<p>Tell Telegram to forward messages to this deployment. Your <code>BOT_TOKEN</code> is read from Vercel env vars server-side &mdash; <strong>never exposed in the browser</strong>.</p>"
    h += "<div class='wh'>&#x1F310; " + webhook_url + "</div>"
    h += "<div class='acts'>"
    h += "<button class='btn bp' onclick=\"doWH(&quot;set&quot;)\">&#x2705; Set Webhook (start bot)</button>"
    h += "<button class='btn bs' onclick=\"doWH(&quot;info&quot;)\">&#x2139;&#xFE0F; Webhook Info</button>"
    h += "<button class='btn bd' onclick=\"doWH(&quot;delete&quot;)\">&#x1F5D1; Delete Webhook</button>"
    h += "</div><div id='result'></div>"
    h += "</div>"

    # Step 3 — Test
    h += "<div class='card'>"
    h += "<h2><span class='sn'>3</span>Test Your Bot</h2>"
    h += "<p>Send <code>/start</code> to your bot on Telegram. It should reply with the welcome message.</p>"
    h += "<h3>&#x1F4CB; Get your Telegram ID</h3>"
    h += "<p><strong>Method 1:</strong> Send <code>/start</code> to your bot &mdash; the welcome message includes info about getting your ID.</p>"
    h += "<p><strong>Method 2 &mdash; @userinfobot:</strong> Open <code>@userinfobot</code> on Telegram and send any message &mdash; it replies instantly with your user ID.</p>"
    h += "</div>"

    # Footer
    h += "<footer>"
    h += "<p>" + BOT_EMOJI + " " + BOT_NAME + " &middot; <a href='" + GITHUB_REPO + "' target='_blank'>View on GitHub</a></p>"
    h += "<p style='margin-top:6px'>Made with &#x2764;&#xFE0F; by <a href='https://github.com/Lord1Egypt' target='_blank'>Lord1Egypt</a></p>"
    h += "</footer>"
    h += "</div>"  # .wrap

    # Inline JS — async webhook registration
    h += "<script>"
    h += "async function doWH(a){"
    h += "const el=document.getElementById('result');"
    h += "el.style.display='block';el.className='';el.textContent='&#x23F3; Working\u2026';"
    h += "try{"
    h += "const r=await fetch('/setup?action='+a);"
    h += "const d=await r.json();"
    h += "el.className=d.ok?'rok':'rerr';"
    h += "el.textContent=d.ok?'\u2705 '+d.message:'\u274C '+d.message;"
    h += "}catch(e){el.className='rerr';el.textContent='\u274C '+e.message;}}"
    h += "</script>"
    h += "</body></html>"
    return h



@app.route("/", methods=["GET"])
def home():
    host = os.environ.get("VERCEL_PROJECT_PRODUCTION_URL") or os.environ.get("VERCEL_URL") or request.host
    return setup_page_html(host)


@app.route("/setup", methods=["GET"])
def setup():
    if not TOKEN:
        return jsonify({"ok": False, "message": "BOT_TOKEN not configured. Add it in Vercel → Settings → Environment Variables, then Redeploy."})
    action_type = request.args.get("action", "set")
    host = os.environ.get("VERCEL_PROJECT_PRODUCTION_URL") or os.environ.get("VERCEL_URL") or request.host
    wh = f"https://{host}/webhook"
    try:
        if action_type == "set":
            r = requests.get(f"{API}/setWebhook", params={"url": wh}, timeout=10).json()
            return jsonify({"ok": r.get("ok", False), "message": f"Webhook set to {wh}" if r.get("ok") else str(r.get("description", r))})
        elif action_type == "delete":
            r = requests.get(f"{API}/deleteWebhook", timeout=10).json()
            return jsonify({"ok": r.get("ok", False), "message": "Webhook deleted" if r.get("ok") else str(r)})
        elif action_type == "info":
            r = requests.get(f"{API}/getWebhookInfo", timeout=10).json()
            info = r.get("result", {})
            return jsonify({"ok": True, "message": f"URL: {info.get('url', 'none')} | Pending: {info.get('pending_update_count', 0)}"})
    except Exception as e:
        return jsonify({"ok": False, "message": str(e)})
    return jsonify({"ok": False, "message": "Unknown action"})


@app.route("/webhook", methods=["POST"])
def webhook():
    u = request.get_json(silent=True)
    if u:
        try:
            process(u)
        except Exception:
            pass
    return jsonify({"ok": True})


handler = app
