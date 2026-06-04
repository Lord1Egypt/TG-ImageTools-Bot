<div align="center">

# 🖼 TG Image Tools Bot

**Resize, compress, convert, rotate, blur and create stickers — complete image toolkit**

[![Deploy to Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/Lord1Egypt/TG-ImageTools-Bot&env=BOT_TOKEN,REMOVEBG_API_KEY&envDescription=BOT_TOKEN%20is%20required.%20REMOVEBG_API_KEY%20is%20optional%20for%20background%20removal%20feature.&envLink=https%3A//github.com/Lord1Egypt/TG-ImageTools-Bot%23configuration&project-name=tg-imagetools-bot&repository-name=tg-imagetools-bot)

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python)](https://github.com/Lord1Egypt/TG-ImageTools-Bot)
[![Pillow](https://img.shields.io/badge/Pillow-Powered-3794A4)](https://github.com/Lord1Egypt/TG-ImageTools-Bot)
[![Vercel](https://img.shields.io/badge/Vercel-Deploy-000000?logo=vercel)](https://github.com/Lord1Egypt/TG-ImageTools-Bot)

</div>

---

## ✨ Features

| Feature | Details |
|---------|---------|
| 🖼 Image Resize | Resize to any dimensions with Lanczos resampling |
| 📦 Compression | Reduce file size with JPEG optimization |
| 🎨 Filters | Grayscale, blur, sharpen |
| 🔄 Transform | Rotate and flip in any direction |
| 📌 Sticker Maker | 512×512 WebP stickers for Telegram |
| ⭕ Circle Crop | Profile picture-style circular crop |

---

## 🚀 One-Click Deploy

> Click the button — Vercel will ask for your configuration, then deploy instantly.

[![Deploy to Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/Lord1Egypt/TG-ImageTools-Bot&env=BOT_TOKEN,REMOVEBG_API_KEY&envDescription=BOT_TOKEN%20is%20required.%20REMOVEBG_API_KEY%20is%20optional%20for%20background%20removal%20feature.&envLink=https%3A//github.com/Lord1Egypt/TG-ImageTools-Bot%23configuration&project-name=tg-imagetools-bot&repository-name=tg-imagetools-bot)

After deploying, visit `https://your-app.vercel.app` to see the setup wizard and register your Telegram webhook.

---

## 🤖 Commands

| Command | Description |
|---------|-------------|
| `Send photo + `resize 800x600`` | Resize image to dimensions |
| `Send photo + `compress`` | Compress to smaller JPEG |
| `Send photo + `grayscale`` | Convert to black & white |
| `Send photo + `rotate 90`` | Rotate 90/180/270 degrees |
| `Send photo + `flip h`` | Flip horizontal or vertical |
| `Send photo + `blur`` | Apply Gaussian blur |
| `Send photo + `sharpen`` | Sharpen image |
| `Send photo + `sticker`` | Convert to Telegram sticker (512×512 WebP) |
| `Send photo + `circle`` | Circular crop with transparent background |
| `Send photo + `info`` | Show dimensions and file info |

---

## ⚙️ Configuration

| Variable | Description | Required |
|----------|-------------|----------|
| `BOT_TOKEN` | Your token from @BotFather | ✅ REQUIRED |
| `REMOVEBG_API_KEY` | Optional: from remove.bg for background removal | optional |

### Getting your Bot Token
1. Open Telegram → start a chat with [@BotFather](https://t.me/BotFather)
2. Send `/newbot` and follow the prompts
3. Copy the token (format: `123456:ABC-DEF1234...`)

---

## 🛠️ Manual Deploy

```bash
git clone https://github.com/Lord1Egypt/TG-ImageTools-Bot
cd TG-ImageTools-Bot
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your tokens
```

Deploy with Vercel CLI:
```bash
npm i -g vercel
vercel --prod
```

Then visit `https://your-app.vercel.app` → click **Set Webhook**.

---

## 📁 Project Structure

```
TG-ImageTools-Bot/
├── api/
│   ├── __init__.py
│   └── index.py       # Flask webhook handler + setup page
├── requirements.txt
├── runtime.txt        # python-3.11
├── vercel.json        # Vercel build config
└── .env.example
```

---

## ⚠️ Notes

All image processing happens server-side using Pillow. Maximum input image size is 20 MB. Large images may take longer to process.

---

<div align="center">

Made with ❤️ by [Lord1Egypt](https://github.com/Lord1Egypt)

⭐ If this bot helped you, star the repo!

</div>
