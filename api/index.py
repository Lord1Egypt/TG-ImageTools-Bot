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
    webhook_url = f"https://{host}/webhook"
    has_token = bool(TOKEN)
    rows = "".join(f"<tr><td><code>{v}</code></td><td>{d}</td><td style=\'color:#f85149;font-weight:600\'>{r}</td></tr>" for v, d, r in ENV_VARS)
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{BOT_EMOJI} {BOT_NAME} Setup</title>
<style>*{box-sizing:border-box;margin:0;padding:0}body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#0d1117;color:#c9d1d9;padding:32px 16px}
.wrap{max-width:780px;margin:auto}header{text-align:center;padding:32px 0 24px}header h1{font-size:2.2rem;color:#f0f6fc;margin-bottom:8px}
.card{background:#161b22;border:1px solid #30363d;border-radius:12px;padding:28px;margin-bottom:20px}
.card h2{font-size:.95rem;color:#8b949e;font-weight:600;text-transform:uppercase;letter-spacing:.05em;margin-bottom:16px;display:flex;align-items:center;gap:10px}
.sn{background:#1f6feb;color:#fff;border-radius:50%;width:26px;height:26px;display:inline-flex;align-items:center;justify-content:center;font-size:.8rem;font-weight:700;flex-shrink:0}
p{color:#8b949e;line-height:1.6;margin-bottom:12px}.warn{background:#2d1b00;border:1px solid #bb8009;border-radius:8px;padding:14px;margin:14px 0;color:#e3b341;font-size:.9rem}
table{width:100%;border-collapse:collapse;margin:16px 0;font-size:.9rem}th{text-align:left;color:#8b949e;padding:8px 12px;border-bottom:1px solid #30363d;font-weight:600}
td{padding:10px 12px;border-bottom:1px solid #21262d;vertical-align:top}code{background:#21262d;padding:2px 7px;border-radius:5px;font-family:monospace;font-size:.88rem}
.wh{background:#21262d;border:1px solid #30363d;border-radius:8px;padding:12px 16px;margin:14px 0;font-family:monospace;font-size:.9rem;word-break:break-all;color:#79c0ff}
.btn{display:inline-flex;align-items:center;gap:8px;padding:11px 22px;border-radius:8px;font-weight:600;font-size:.95rem;cursor:pointer;text-decoration:none;border:none;transition:.2s}
.bp{background:#238636;color:#fff}.bp:hover{background:#2ea043}.bs{background:#21262d;color:#c9d1d9;border:1px solid #30363d}.bs:hover{background:#30363d}
.bd{background:#b62324;color:#fff}.bd:hover{background:#d1242f}.acts{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px}
#result{margin-top:16px;padding:12px 16px;border-radius:8px;display:none}
.rok{background:#0d2818;border:1px solid #238636;color:#3fb950}.rerr{background:#2d0000;border:1px solid #b62324;color:#f85149}
footer{text-align:center;margin-top:48px;color:#484f58;font-size:.88rem}footer a{color:#58a6ff;text-decoration:none}
.ts{padding:4px 10px;border-radius:12px;font-size:.8rem;font-weight:600;{'background:#0d2818;border:1px solid #238636;color:#3fb950' if has_token else 'background:#2d0000;border:1px solid #b62324;color:#f85149'}}</style></head>
<body><div class="wrap"><header><h1>{BOT_EMOJI} {BOT_NAME} Setup</h1><p>Follow the 3 steps below to get your bot running</p>
<p style="margin-top:8px">BOT_TOKEN: <span class="ts">{'✅ Configured' if has_token else '❌ Not set'}</span></p></header>
<div class="card"><h2><span class="sn">1</span>Add Environment Variables in Vercel</h2>
<p>Do this <strong>first</strong>. Add env vars in Vercel so the bot can send replies.</p>
<div class="warn">⚠️ Without setting your env vars in Vercel → Settings → Environment Variables, the bot will not respond.</div>
<table><tr><th>Variable</th><th>Description</th><th>Status</th></tr>{rows}</table>
<p style="font-size:.88rem">After adding env vars, click <strong>Redeploy</strong> in Vercel (Deployments → ⋯ → Redeploy).</p></div>
<div class="card"><h2><span class="sn">2</span>Register the Webhook</h2>
<p>Click Set Webhook to tell Telegram to forward messages to this deployment.</p>
<div class="wh">🌐 {webhook_url}</div>
<div class="acts">
<button class="btn bp" onclick="doWH('set')">✅ Set Webhook</button>
<button class="btn bs" onclick="doWH('info')">ℹ️ Info</button>
<button class="btn bd" onclick="doWH('delete')">🗑 Delete</button>
</div><div id="result"></div></div>
<div class="card"><h2><span class="sn">3</span>Test Your Bot</h2>
<p>Send <code>/start</code> to your bot on Telegram. It should reply with the welcome message.</p>
<p>Need your Telegram ID? Open <code>@userinfobot</code> on Telegram — it replies with your ID instantly.</p></div>
<footer><p>{BOT_EMOJI} {BOT_NAME} · <a href="{GITHUB_REPO}" target="_blank">GitHub</a></p>
<p style="margin-top:6px">Made with ❤️ by <a href="https://github.com/Lord1Egypt" target="_blank">Lord1Egypt</a></p></footer>
</div><script>
async function doWH(a){const el=document.getElementById('result');el.style.display='block';el.className='';el.textContent='⏳ Working…';
try{const r=await fetch('/setup?action='+a);const d=await r.json();el.className=d.ok?'rok':'rerr';el.textContent=d.ok?'✅ '+d.message:'❌ '+d.message;}
catch(e){el.className='rerr';el.textContent='❌ '+e.message;}}
</script></body></html>"""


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
