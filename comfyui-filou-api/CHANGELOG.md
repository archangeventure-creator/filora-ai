# Changelog — ComfyUI-Filou

## 2.2.0 — 2026-12-29

### Security & Reliability Hardening
- **Breaking / Migration**: Removed `api_key` and `base_url` widgets from all 5 nodes to prevent accidental API key storage inside ComfyUI workflow JSON / PNG metadata and eliminate Bearer-token redirection risks. Set `FILOU_API_KEY` in your environment (or `~/.filou/api_key`).
- **Breaking / Migration**: Replaced arbitrary `output_dir` with relative `output_subfolder` strictly confined inside ComfyUI's output directory (`realpath` + `commonpath`).
- Pinned API origin to `https://filou.dev`, disabled HTTP redirects on all API and media requests, isolated unauthenticated media downloads to `{filou.dev, filora.studio, filora.fr}`, and added bounded streaming downloads + atomic writes.
- Added thread-safe `/v1/models` caching, bounded GET-only retries (zero automatic retry on billable POSTs), ComfyUI cancellation handling (`<= 1s` polling slices), 40 MP pre-load PIL guard without mutating global `Image.MAX_IMAGE_PIXELS`, EXIF/RGBA/grayscale tensor handling, newline-separated `reference_image_urls`, `expected_pricing_version`, `duration >= 2s` (`grok-imagine-video-1.5`), and extended `nano-banana-3` aspect ratios (`4:5`, `5:4`, `1:4`, `4:1`).
