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
            reply_to_message_id=message.id,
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
