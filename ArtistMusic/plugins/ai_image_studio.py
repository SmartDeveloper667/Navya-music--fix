# NAVYA AI IMAGE STUDIO - FREE TIER ONLY
# Cloudflare Workers AI FLUX.1 schnell. No paid-provider fallback.

import asyncio
import base64
import logging
import os
import re
from io import BytesIO

import aiohttp
from PIL import Image, ImageDraw, ImageFont, ImageOps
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



def _find_overlay_font():
    """Find a readable system font; use Pillow's built-in font as a final fallback."""
    roots = ("/usr/share/fonts", "/usr/local/share/fonts")
    preferred = ("NotoSansDevanagari-Bold.ttf", "DejaVuSans-Bold.ttf",
                 "NotoSans-Bold.ttf", "LiberationSans-Bold.ttf")
    found = []
    for root in roots:
        if not os.path.isdir(root):
            continue
        for current, _, files in os.walk(root):
            for filename in files:
                if filename in preferred:
                    found.append(os.path.join(current, filename))
    for filename in preferred:
        for path in found:
            if os.path.basename(path) == filename:
                return path
    return None


def _render_name_overlay(raw, name):
    """Render a clean, high-contrast name banner locally with Pillow (no AI/API call)."""
    name = " ".join((name or "").split()).strip()
    if not name or len(name) > 40:
        raise ValueError("Naam 1 se 40 characters ke beech hona chahiye.")
    with Image.open(BytesIO(raw)) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    image.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
    width, height = image.size
    draw = ImageDraw.Draw(image, "RGBA")
    font_path = _find_overlay_font()
    max_width = int(width * 0.88)
    font_size = max(22, int(min(width, height) * 0.085))
    while font_size >= 16:
        try:
            font = ImageFont.truetype(font_path, font_size) if font_path else ImageFont.load_default()
        except OSError:
            font = ImageFont.load_default()
        box = draw.textbbox((0, 0), name, font=font, stroke_width=max(1, font_size // 18))
        if box[2] - box[0] <= max_width:
            break
        font_size -= 2

    text_width = box[2] - box[0]
    text_height = box[3] - box[1]
    pad_x = max(18, int(width * 0.045))
    pad_y = max(12, int(height * 0.025))
    banner_h = text_height + pad_y * 2
    left = max(8, (width - min(width - 16, text_width + pad_x * 2)) // 2)
    right = min(width - 8, left + text_width + pad_x * 2)
    top = max(8, height - banner_h - int(height * 0.07))
    bottom = min(height - 8, top + banner_h)

    # Subtle dark glass banner and warm gold outline.
    draw.rounded_rectangle(
        (left, top, right, bottom),
        radius=max(12, int(font_size * 0.35)),
        fill=(8, 12, 24, 190),
        outline=(255, 205, 92, 235),
        width=max(2, int(width * 0.003)),
    )
    x = (width - text_width) // 2 - box[0]
    y = top + pad_y - box[1]
    draw.text(
        (x + 2, y + 3), name, font=font, fill=(0, 0, 0, 210),
        stroke_width=max(1, font_size // 18), stroke_fill=(0, 0, 0, 220),
    )
    draw.text(
        (x, y), name, font=font, fill=(255, 224, 145, 255),
        stroke_width=max(1, font_size // 24), stroke_fill=(35, 24, 18, 255),
    )
    output = BytesIO()
    image.save(output, format="JPEG", quality=94, optimize=True)
    output.seek(0)
    output.name = "navya_name_edit.jpg"
    return output


async def _edit_photo_with_name(message, photo_message, name):
    """Add a name to a replied-to photo without calling any paid or external API."""
    status = await message.reply_text("✨ Navya photo par naam likh rahi hai...")
    try:
        media = await app.download_media(photo_message, in_memory=True)
        if media is None:
            raise RuntimeError("Photo download nahi ho payi.")
        raw = media.getvalue() if hasattr(media, "getvalue") else bytes(media)
        edited = await asyncio.to_thread(_render_name_overlay, raw, name)
        await message.reply_photo(
            photo=edited,
            caption=f"✨ Edited by Navya\n✍️ {name}\n\nFree local editing — no paid API.",
        )
        await status.delete()
    except Exception as exc:
        log.warning("Local photo name overlay failed: %s", str(exc)[:180])
        await status.edit_text(f"❌ Photo edit nahi ho payi: {str(exc)[:180]}")


def _caption_name_request(caption):
    """Extract explicit name-overlay requests from a photo caption."""
    text = (caption or "").strip()
    patterns = (
        r"^(?:name|naam)\s*[:=-]\s*(.+)$",
        r"^(?:is\s+photo\s+par|photo\s+par|ispe)\s+(?:naam|name)\s+(?:likh(?:o| do)|add\s+kar(?:o| do))\s*[:=-]?\s*(.+)$",
        r"^(?:naam|name)\s+(?:likh(?:o| do)|add\s+kar(?:o| do))\s*[:=-]?\s*(.+)$",
    )
    for pattern in patterns:
        match = re.match(pattern, text, re.I)
        if match:
            name = match.group(1).strip().strip("\"'")
            return name[:40] if name else None
    return None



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
    if not message.from_user or message.from_user.is_bot:
        return
    name = _caption_name_request(message.caption or "")
    if name:
        await _edit_photo_with_name(message, message, name)
        return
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


@app.on_message(filters.command(["edit", "name"]) & filters.private)
async def navya_edit_image(_, message: types.Message):
    if not message.reply_to_message or not message.reply_to_message.photo:
        return await message.reply_text(
            "📸 Pehle photo par reply karo, phir likho:\n"
            "/edit SMART BOY\n\n"
            "Navya photo par stylish naam likhkar edited photo bhej degi."
        )
    name = " ".join(message.command[1:]).strip()
    if not name:
        return await message.reply_text("Naam likho: /edit SMART BOY")
    await _edit_photo_with_name(message, message.reply_to_message, name)
