# NAVYA AI IMAGE STUDIO - FREE TIER ONLY
# Cloudflare Workers AI FLUX.1 schnell. No paid-provider fallback.

import base64
import logging
import os
from io import BytesIO

import aiohttp
from pyrogram import filters, types

from ArtistMusic import app

log = logging.getLogger("ArtistMusic.ai_image")
ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
MODEL = "@cf/black-forest-labs/flux-1-schnell"
API_URL = (
    f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/{MODEL}"
    if ACCOUNT_ID else ""
)
TIMEOUT = aiohttp.ClientTimeout(total=150, connect=15)


async def _generate(prompt):
    if not ACCOUNT_ID or not API_TOKEN:
        raise RuntimeError(
            "Free image service setup pending: add CLOUDFLARE_ACCOUNT_ID and "
            "CLOUDFLARE_API_TOKEN in Railway. No paid fallback is enabled."
        )
    if not prompt.strip():
        raise RuntimeError("Please describe the image you want.")

    headers = {
        "Authorization": f"Bearer {API_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {"prompt": prompt[:2048], "steps": 4}

    async with aiohttp.ClientSession(timeout=TIMEOUT) as session:
        async with session.post(API_URL, headers=headers, json=payload) as response:
            data = await response.json(content_type=None)
            if response.status != 200:
                errors = data.get("errors") if isinstance(data, dict) else None
                detail = errors[0].get("message") if errors and isinstance(errors[0], dict) else "Cloudflare Workers AI request failed"
                raise RuntimeError(f"Free image service HTTP {response.status}: {str(detail)[:200]}")

    result = data.get("result") if isinstance(data, dict) else None
    encoded = result.get("image") if isinstance(result, dict) else None
    if not encoded:
        raise RuntimeError("Free image service returned no image")
    try:
        return base64.b64decode(encoded)
    except Exception as exc:
        raise RuntimeError("Free image service returned invalid image data") from exc


async def _send_generated(message, prompt):
    status = await message.reply_text("🎨 Navya free AI image bana rahi hai...")
    try:
        image_bytes = await _generate(prompt)
        await message.reply_photo(
            photo=BytesIO(image_bytes),
            caption=f"✨ Navya AI Image Studio (Free Tier)\n{prompt[:700]}",
        )
        await status.delete()
    except Exception as exc:
        log.warning("Free image generation failed: %s", str(exc)[:220])
        await status.edit_text(
            "❌ Free image generation abhi available nahi hai. "
            "Free quota, Cloudflare setup aur model access check karo. "
            "Koi paid API call nahi ki gayi.\n"
            f"Details: {str(exc)[:220]}"
        )



async def handle_photo_request(message, prompt=""):
    """Understand a Telegram photo with Gemini's eligible free-tier vision model."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        await message.reply_text("❌ GEMINI_API_KEY Railway Variables mein missing hai.")
        return
    status = await message.reply_text("🖼️ Navya photo dekh rahi hai...")
    try:
        media = await app.download_media(message, in_memory=True)
        if media is None:
            raise RuntimeError("Telegram photo download nahi ho paya.")
        raw = media.getvalue() if hasattr(media, "getvalue") else bytes(media)
        encoded = base64.b64encode(raw).decode("ascii")
        question = (prompt or message.caption or "Is photo mein kya dikh raha hai? Hindi mein batao.").strip()
        model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload = {
            "systemInstruction": {"parts": [{"text": "You are Navya, a helpful Hindi/Hinglish assistant. Carefully inspect the uploaded photo and answer the user's question. Do not claim to edit or generate an image."}]},
            "contents": [{"role": "user", "parts": [
                {"text": question[:2000]},
                {"inline_data": {"mime_type": "image/jpeg", "data": encoded}}
            ]}],
            "generationConfig": {"maxOutputTokens": 700, "temperature": 0.5}
        }
        headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
        async with aiohttp.ClientSession(timeout=TIMEOUT) as session:
            async with session.post(url, headers=headers, json=payload) as response:
                data = await response.json(content_type=None)
                if response.status != 200:
                    err = data.get("error", {}) if isinstance(data, dict) else {}
                    detail = err.get("message", "Gemini photo request failed") if isinstance(err, dict) else str(err)
                    raise RuntimeError(f"Gemini photo API HTTP {response.status}: {str(detail)[:180]}")
        candidates = data.get("candidates") or []
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        answer = "\n".join(part.get("text", "") for part in parts if isinstance(part, dict))
        if not answer.strip():
            raise RuntimeError("Gemini returned no photo description.")
        await message.reply_text(answer[:3500])
        await status.delete()
    except Exception as exc:
        log.warning("Gemini photo understanding failed: %s", str(exc)[:200])
        await status.edit_text(f"❌ Photo samajh nahi aayi. Free-tier access/model quota check karo.\n{str(exc)[:200]}")


@app.on_message(filters.photo & filters.private, group=89)
async def navya_photo_understanding(_, message: types.Message):
    if message.from_user and not message.from_user.is_bot:
        await handle_photo_request(message, message.caption or "")


def _natural_image_prompt(text):
    """Build a safe, readable image prompt from a casual Hindi/Hinglish request."""
    lower = text.lower()
    name = "SMART BOY"
    import re
    match = re.search(r'\b(?:naam|name)\s+(?:ka|ki|ke)?\s*([a-z][a-z0-9 _-]{1,24})', text, re.I)
    if match:
        candidate = re.split(r'\b(?:ka|ki|ke|dp|photo|image|wali|wala)\b', match.group(1), flags=re.I)[0].strip(" _-")
        if candidate and len(candidate) <= 24:
            name = candidate.upper()

    if any(word in lower for word in ("gaming", "gamer", "esports", "game")):
        style = "bold 3D gaming profile picture, dramatic neon lighting, premium esports atmosphere"
    elif any(word in lower for word in ("romantic", "love", "pyaar", "❤️", "💕")):
        style = "romantic premium profile picture, soft glowing hearts, elegant pink and purple lighting, beautiful floral accents"
    elif any(word in lower for word in ("3d", "three dimensional")):
        style = "premium glossy 3D typography, cinematic lighting, rich depth and elegant effects"
    else:
        style = "stylish premium profile picture, cinematic lighting, elegant decorative details, polished modern design"

    return (
        f'Create a beautiful square Telegram profile picture (DP) featuring the exact name "{name}" '
        f'as the main readable centerpiece. Style: {style}. Add tasteful heart, butterfly and flower '
        'details where they fit. Keep the spelling exactly as provided, make the lettering large, '
        'centered and high contrast, with a clean composition suitable for a profile avatar. '
        'Do not add any other words, watermark, or logo.'
    )


def is_natural_image_request(text):
    """Recognize explicit casual requests to create an image, not ordinary chat."""
    lower = (text or "").lower()
    image_words = ("image", "photo", "picture", "dp", "profile pic", "profile picture",
                   "tasveer", "तस्वीर", "फोटो", "इमेज", "डीपी")
    create_words = ("bana", "banao", "bana do", "banado", "create", "generate",
                    "design", "draw", "bhejo", "send", "ke sath", "के साथ", "बना दो", "बनाओ")
    return any(word in lower for word in image_words) and any(word in lower for word in create_words)


async def handle_natural_image_request(message, text):
    """Generate an image for a detected natural-language request."""
    if not is_natural_image_request(text):
        return False
    await _send_generated(message, _natural_image_prompt(text))
    return True


@app.on_message(filters.command(["imagine", "image"]) & filters.private)
async def navya_imagine(_, message: types.Message):
    if not message.from_user:
        return
    prompt = " ".join(message.command[1:]).strip()
    if not prompt:
        return await message.reply_text(
            "🎨 Navya Free AI Image Studio\n\n"
            "Use: /imagine a cinematic portrait with dramatic lighting"
        )
    await _send_generated(message, prompt)


@app.on_message(filters.command(["edit"]) & filters.private)
async def navya_edit_image(_, message: types.Message):
    await message.reply_text(
        "Photo editing abhi free model mein enabled nahi hai. "
        "Filhaal /imagine se nayi AI image bana sakte ho. "
        "Koi paid service use nahi hogi."
    )
