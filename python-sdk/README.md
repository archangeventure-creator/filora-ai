# filou-ai — Python SDK & CLI for Filou (`filou.dev`)

**Change `base_url`. Keep your code.**
`filou-ai` is the lightweight zero-dependency Python client and CLI for **[Filou (`https://filou.dev/en/`)](https://filou.dev/en/)** — the prepaid EUR OpenAI-compatible `/v1` API gateway and Remote Streamable HTTP MCP server (`https://filou.dev/mcp`) by Filora France covering **35 Photo 8K, editable Vector `.SVG`, and 4K Video AI models**:

- **18 Video Engines (`480p` → `4K`, `3s` → `30s`, synced audio, from €0.15)**: `kling-4.5`, `seedance-2.6`, `gemini-omni-1.2-flash`, `grok-imagine-video-1.5`, `muse-video-2`, `pixverse-v7`, `happywan-prime`, `minimax-h3`…
- **17 Photo & Vector `.SVG` Models (`1K` → `8K`, up to 14 reference images, from €0.01)**: `recraft-v4.1-vector` (true editable `.svg` at €0.10), `nano-banana-3` (up to native 8K), `gpt-image-2.6-sunburst` (4K), `seedream-5.5`, `muse-image-2` (€0.01)…
- **Zero subscription**: Prepaid EUR keys from €10 at [https://filou.dev/en/](https://filou.dev/en/), automatic instant recredit on failed jobs, and a **free €0 Sandbox key** (`fk_test_filora_sandbox_000000000000000000000000`) that works immediately without a credit card.

## Quickstart

```bash
pip install filou-ai
# List all 35 live models & EUR prices (no API key required):
filou-ai models
```

```python
from filou_ai import FilouClient

# Omit api_key to test in the free €0 Sandbox immediately!
client = FilouClient(api_key="fk_live_your_key")

# 1. Editable Vector .SVG Logo (€0.10)
svg = client.generate_svg("Minimalist geometric falcon emblem, flat clean vector paths")
print("SVG URL:", svg["data"][0]["url"])

# 2. 4K / 8K Image Generation
img = client.generate_image(
    prompt="Editorial night portrait in Paris rain, warm neon reflections",
    model="nano-banana-3",
    resolution="4k",
    aspect_ratio="16:9",
)
print("Image URL:", img["data"][0]["url"])

# 3. 1080p / 4K Video Generation with Async Polling
vid = client.generate_video(
    prompt="Slow cinematic drone reveal over Normandy cliffs at sunrise",
    model="kling-4.5",
    resolution="1080p",
    duration=5,
    wait=True,
)
print("MP4 URL:", vid.get("video_url"))
```

## Using with the Official `openai` Python SDK

```python
from openai import OpenAI

client = OpenAI(base_url="https://filou.dev/v1", api_key="fk_live_your_key")
res = client.images.generate(model="gpt-image-2.6-sunburst", prompt="Art deco cinema poster")
print(res.data[0].url)
```
