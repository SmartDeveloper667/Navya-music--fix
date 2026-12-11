# Navya AI Image Studio — Free-tier only

The image studio uses Cloudflare Workers AI FLUX.1 schnell. It does not call OpenRouter, Gemini image models, or any paid fallback.

## Railway variables

Add these two variables to the Navya Bot Railway service:

- `CLOUDFLARE_ACCOUNT_ID` — your Cloudflare account ID.
- `CLOUDFLARE_API_TOKEN` — an API token with Workers AI Read permission.

The image model is fixed to `@cf/black-forest-labs/flux-1-schnell`; no paid model can be selected through an environment variable.

Cloudflare publishes a Workers AI free allowance, subject to account eligibility, daily quota, and current pricing/terms. Check your Cloudflare dashboard before using it. If the free allowance is unavailable or exhausted, generation fails closed; the bot does not switch to a paid provider.

## Telegram commands

- `/imagine <prompt>` — generate a new image.
- `/image <prompt>` — alias for imagine.

Photo editing is intentionally not enabled in this free-tier plugin because the selected FLUX.1 schnell text-to-image endpoint is not documented here as a supported image-editing endpoint. No paid service is used as a workaround.

## Quality and limits

This is a fast image-generation model, not a guaranteed 2K/4K studio model. The output resolution is controlled by the provider/model. The bot does not claim 4K output or unlimited free generations.

## References

- Cloudflare model documentation: https://developers.cloudflare.com/workers-ai/models/flux-1-schnell/
- Cloudflare REST API: https://developers.cloudflare.com/workers-ai/api-reference/
- Cloudflare Workers AI pricing: https://developers.cloudflare.com/workers-ai/platform/pricing/
