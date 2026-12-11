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
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
MODEL = os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-2.6-flare").strip()
API_URL = "https://api.openai.com/v1/images/generations"
TIMEOUT = aiohttp.ClientTimeout(total=180, connect=15)


async def _generate(prompt):
    if not OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY missing hai. Railway Variables mein add karo.")
    if not prompt.strip():
        raise RuntimeError("Please describe the image you want.")
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL,
        "prompt": prompt[:4000],
        "size": "1024x1024",
        "quality": "medium",
        "n": 1,
    }
    async with aiohttp.ClientSession(timeout=TIMEOUT) as session:
        async with session.post(API_URL, headers=headers, json=payload) as response:
            data = await response.json(content_type=None)
            if response.status != 200:
                err = data.get("error", {}) if isinstance(data, dict) else {}
                detail = err.get("message", "OpenAI image generation failed") if isinstance(err, dict) else str(err)
                raise RuntimeError(f"OpenAI image API HTTP {response.status}: {str(detail)[:200]}")
    images = data.get("data") if isinstance(data, dict) else None
    encoded = images[0].get("b64_json") if images and isinstance(images[0], dict) else None
    if not encoded:
        raise RuntimeError("OpenAI image API returned no image data")
    return base64.b64decode(encoded, validate=True)


async def _send_generated(message, prompt):
    status = await message.reply_text("🎨 Navya OpenAI se image bana rahi hai...")
    try:
        image_bytes = await _generate(prompt)
        await message.reply_photo(
            photo=BytesIO(image_bytes),
            caption=f"✨ Navya AI Image Studio • OpenAI\n{prompt[:650]}",
        )
        await status.delete()
    except Exception as exc:
        log.warning("OpenAI image generation failed: %s", str(exc)[:220])
        await status.edit_text(
            "❌ OpenAI image generation complete nahi hui. API billing, key aur image model access check karo.\n"
            f"Details: {str(exc)[:220]}"
        )


async def handle_photo_request(message, prompt):
    """Use OpenAI vision and its image tool to answer about or edit an uploaded photo."""
    if not OPENAI_API_KEY:
        await message.reply_text("❌ OPENAI_API_KEY Railway Variables mein missing hai.")
        return
    status = await message.reply_text("🖼️ Navya photo dekh rahi hai...")
    try:
        media = await app.download_media(message, in_memory=True)
        if media is None:
            raise RuntimeError("Telegram photo download nahi ho paya.")
        raw = media.getvalue() if hasattr(media, "getvalue") else bytes(media)
        encoded = base64.b64encode(raw).decode("ascii")
        question = prompt or "Describe this photo in Hindi."
        payload = {
            "model": os.getenv("OPENAI_CHAT_MODEL", "gpt-6.2-astra").strip(),
            "instructions": (
                "You are Navya, a friendly Hindi/Hinglish assistant. Understand the uploaded photo. "
                "If the user asks to edit it, call the image_generation tool with action edit, "
                "preserving identity, face, pose and all unrequested details. If the user asks a "
                "question, answer in text and do not create an image. Reproduce requested added text exactly."
            ),
            "input": [{
                "role": "user",
                "content": [
                    {"type": "input_text", "text": question[:2000]},
                    {"type": "input_image", "image_url": f"data:image/jpeg;base64,{encoded}", "detail": "high"}
                ]
            }],
            "tools": [{"type": "image_generation", "model": MODEL, "action": "auto"}],
            "store": False,
        }
        headers = {"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"}
        async with aiohttp.ClientSession(timeout=TIMEOUT) as session:
            async with session.post("https://api.openai.com/v1/responses", headers=headers, json=payload) as response:
                data = await response.json(content_type=None)
                if response.status != 200:
                    err = data.get("error", {}) if isinstance(data, dict) else {}
                    detail = err.get("message", "OpenAI photo request failed") if isinstance(err, dict) else str(err)
                    raise RuntimeError(f"OpenAI photo API HTTP {response.status}: {str(detail)[:200]}")
        generated = [
            item.get("result") for item in data.get("output", [])
            if isinstance(item, dict) and item.get("type") == "image_generation_call" and item.get("result")
        ]
        answers = [
            part.get("text", "")
            for item in data.get("output", []) if isinstance(item, dict) and item.get("type") == "message"
            for part in item.get("content", []) if isinstance(part, dict) and part.get("type") == "output_text"
        ]
        if generated:
            await message.reply_photo(photo=BytesIO(base64.b64decode(generated[0])), caption="✨ Navya AI Photo Edit • OpenAI")
        elif answers:
            await message.reply_text("\n".join(answers)[:4000])
        else:
            raise RuntimeError("OpenAI returned no text or edited image.")
        await status.delete()
    except Exception as exc:
        log.warning("OpenAI photo processing failed: %s", str(exc)[:220])
        await status.edit_text(f"❌ Photo process nahi ho payi. API access/billing check karo.\n{str(exc)[:220]}")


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
