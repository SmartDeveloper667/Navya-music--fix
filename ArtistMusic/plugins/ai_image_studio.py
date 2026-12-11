# NAVYA AI IMAGE STUDIO
# Isolated image generation/editing plugin. Music playback modules are untouched.

import base64
import logging
import os
from io import BytesIO

import aiohttp
from pyrogram import filters, types

from ArtistMusic import app

log = logging.getLogger("ArtistMusic.ai_image")
API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
if API_KEY.lower().startswith("bearer "):
    API_KEY = API_KEY[7:].strip()
MODEL = os.getenv("OPENROUTER_IMAGE_MODEL", "google/gemini-3.1-flash-image").strip()
RESOLUTION = os.getenv("OPENROUTER_IMAGE_RESOLUTION", "2K").strip().upper()
API_URL = "https://openrouter.ai/api/v1/images"
TIMEOUT = aiohttp.ClientTimeout(total=180, connect=15)


async def _generate(prompt, source_photo=None):
    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not configured")
    if not prompt.strip():
        raise RuntimeError("Please describe the image you want.")

    payload = {
        "model": MODEL,
        "prompt": prompt[:3500],
        "response_format": "url",
        "resolution": RESOLUTION if RESOLUTION in ("1K", "2K", "4K") else "2K",
    }
    if source_photo:
        encoded = base64.b64encode(source_photo).decode("ascii")
        payload["input_references"] = [f"data:image/jpeg;base64,{encoded}"]

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/SmartDeveloper667/Navya-music--fix",
        "X-Title": "Navya AI Image Studio",
    }
    async with aiohttp.ClientSession(timeout=TIMEOUT) as session:
        async with session.post(API_URL, headers=headers, json=payload) as response:
            data = await response.json(content_type=None)
            if response.status != 200:
                error = data.get("error") if isinstance(data, dict) else None
                detail = error.get("message") if isinstance(error, dict) else str(error or "Image provider error")
                raise RuntimeError(f"Image provider HTTP {response.status}: {detail[:220]}")

        if not isinstance(data, dict):
            raise RuntimeError("Image provider returned an invalid response")
        items = data.get("data") or []
        if not items or not isinstance(items[0], dict):
            raise RuntimeError("Image provider returned no image")
        item = items[0]
        if item.get("b64_json"):
            return base64.b64decode(item["b64_json"])
        image_url = item.get("url")
        if not image_url:
            raise RuntimeError("Image provider returned neither image URL nor image data")
        async with session.get(image_url) as image_response:
            if image_response.status != 200:
                raise RuntimeError(f"Image download failed (HTTP {image_response.status})")
            image_bytes = await image_response.read()
            if len(image_bytes) > 19 * 1024 * 1024:
                raise RuntimeError("Generated image is too large for Telegram")
            return image_bytes


async def _send_generated(message, prompt, source_photo=None):
    status = await message.reply_text("🎨 Navya AI image bana rahi hai... thoda wait karo.")
    try:
        image_bytes = await _generate(prompt, source_photo)
        await message.reply_photo(
            photo=BytesIO(image_bytes),
            caption=f"✨ Navya AI Image Studio\n{prompt[:700]}",
            reply_to_message_id=message.id,
        )
        await status.delete()
    except Exception as exc:
        log.warning("Image generation failed: %s", str(exc)[:220])
        await status.edit_text(
            "❌ Image nahi ban payi. API key, model access aur image credits check karo.\n"
            f"Details: {str(exc)[:250]}"
        )


@app.on_message(filters.command(["imagine", "image"]) & filters.private)
async def navya_imagine(_, message: types.Message):
    if not message.from_user:
        return
    prompt = " ".join(message.command[1:]).strip()
    if not prompt:
        return await message.reply_text(
            "🎨 Navya AI Image Studio\n\n"
            "Use: /imagine a cinematic 4K portrait with dramatic lighting"
        )
    await _send_generated(message, prompt)


@app.on_message(filters.command(["edit"]) & filters.private)
async def navya_edit_image(_, message: types.Message):
    if not message.from_user:
        return
    prompt = " ".join(message.command[1:]).strip()
    replied = message.reply_to_message
    if not prompt:
        return await message.reply_text(
            "Photo par reply karke likho: /edit background ko sunset beach bana do"
        )
    if not replied or not replied.photo:
        return await message.reply_text("Pehle kisi photo par reply karke /edit likho.")
    photo_path = None
    try:
        photo_path = await replied.download()
        with open(photo_path, "rb") as photo_file:
            photo_bytes = photo_file.read()
        await _send_generated(message, prompt, photo_bytes)
    except Exception as exc:
        log.warning("Image edit input failed: %s", str(exc)[:180])
        await message.reply_text("❌ Photo download nahi ho paya. Dobara try karo.")
    finally:
        if photo_path and os.path.isfile(photo_path):
            try:
                os.remove(photo_path)
            except OSError:
                pass
