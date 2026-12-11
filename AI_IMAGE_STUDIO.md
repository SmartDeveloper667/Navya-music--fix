# Navya AI Image Studio

The image studio is an isolated Telegram plugin. It is auto-loaded by the existing plugin discovery system and does not modify music playback.

## Railway variables

Keep the existing `OPENROUTER_API_KEY` variable. Add:

- `OPENROUTER_IMAGE_MODEL=google/gemini-3.1-flash-image`
- `OPENROUTER_IMAGE_RESOLUTION=2K`

The selected model must be available to your OpenRouter account and support the Images API. Set resolution to `4K` only if the selected model/provider offers it and you accept the higher cost. Image generation is a paid provider request; the bot does not promise free generations.

## Telegram commands

- `/imagine <prompt>` — create a new image.
- `/image <prompt>` — alias for imagine.
- Reply to a photo with `/edit <instruction>` — create an edited version using the photo as a reference.

Examples:

- `/imagine cinematic portrait, studio lighting, detailed background`
- Reply to a photo: `/edit replace the background with a sunset beach`

## Notes

- The bot sends generated output as a Telegram photo; Telegram may resize/compress photo previews.
- Image editing requires a model that accepts reference images.
- If the provider returns an error, check the OpenRouter key, model access, account credits, and selected resolution.
- The plugin logs only a shortened provider error and never prints the API key.
