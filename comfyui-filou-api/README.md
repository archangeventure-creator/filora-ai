# ComfyUI-Filou — 35 Cloud Photo 8K, Vector `.SVG`, 2K Restoration & 4K Video Nodes

Run **35 frontier cloud Photo (1K–8K), editable Vector `.SVG`, 2K Archival Photo Restoration & 4K Video AI models** inside ComfyUI with **one prepaid EUR API key** from **[filou.dev](https://filou.dev/en/)** — zero monthly subscription, automatic instant recredit on failed video jobs, and a **€0 instant Sandbox**.

---

## 1. Installation (1 minute)

### Option A — ComfyUI Manager / Registry (Recommended)
```bash
comfy node registry-install comfyui-filou
```

### Option B — Manual Git Clone
```bash
cd ComfyUI/custom_nodes
git clone https://github.com/archangeventure-creator/filora-ai/tree/main/comfyui-filou-api.git
pip install -r ComfyUI-Filou/requirements.txt
```

Restart ComfyUI — all 5 nodes appear under the **`Filou.dev`** category.

---

## 2. Instant €0 Sandbox Trial (2 minutes, Zero Card)

Every node works immediately out of the box using Filou's **public, non-secret €0 Sandbox key** (`fk_test_filora_sandbox_000000000000000000000000`) when `use_sandbox_if_no_key = true`:

1. Drop **`Filou.dev — EUR Balance & Budget Guard`** or **`Filou.dev — Image 1K-8K & Vector SVG`** onto your canvas.
2. Click **Queue Prompt**.
3. **Expected output**:
   - `cost_eur`: `0.0`
   - `job_json`: contains `"filou_mode_banner": "SANDBOX · €0.00 · demo media (production would be €0.04)"`
   - Real demo image / `.svg` / `.mp4` downloaded safely into ComfyUI's `output/filou_svg` or `output/filou_videos` folder.

---

## 3. Switch to Production (Zero Subscription, Prepaid EUR)

1. Get your prepaid EUR key (`fk_live_...`) at **[https://filou.dev/en/](https://filou.dev/en/)**.
2. Set `FILOU_API_KEY` in your shell / launch script (or save the key on line 1 of `~/.filou/api_key` — keys are **never** stored inside ComfyUI workflow JSON or PNG metadata):
   ```bash
   export FILOU_API_KEY="fk_live_YOUR_KEY"
   ```
   *(Windows PowerShell: `$env:FILOU_API_KEY = "fk_live_YOUR_KEY"`)*
3. Run **`Filou.dev — EUR Balance & Budget Guard`** to confirm your real EUR credit.
4. Queue any image, vector, restoration, or video workflow — `job_json` switches to `"PRODUCTION · €X.XX"`.

**Prepaid EUR Bonus Packs (`v242`, zero subscription — [filou.dev/partenaires/](https://filou.dev/partenaires/)):**
- **Solo creators & devs**: `WELCOME_DESKTOP` — **€10 → €13 credit** (+30% bonus)
- **Studios & teams**: `PILOTE50` — **€50 → €60 credit** (+20% bonus)
- Higher-volume packs (`TEAM200`, `ENTERPRISE500`) & 15–20% partner commissions: [https://filou.dev/partenaires/](https://filou.dev/partenaires/)

*(All prices are net EUR — VAT not applicable, art. 293 B du CGI. Stripe invoice emailed on every top-up.)*

---

## 4. Included Nodes (5) & Live `v238.1` EUR Pricing

| Use Case | Recommended Model | Resolution / Unit | Live EUR (`v238.1`) |
|---|---|---|---|
| High-volume concept / thumbnails | `muse-image-2` | 1K / 2K per image | **€0.01** |
| Flagship photorealism up to 8K | `nano-banana-3` | 2K / 4K / 8K per image | **€0.04 / €0.08 / €0.15** |
| Typography & 4K product studio | `gpt-image-2.6-sunburst` | 2K / 4K per image | **€0.04 / €0.07** |
| True editable Vector `.SVG` | `recraft-v4.1-vector` | `.svg` per file | **€0.10** |
| Archival photo restore & colorize | `FilouPhotoRestoreNode` | 2K HD per photo | **€0.15** |
| Ultra-fast 720p video drafts | `muse-video-2` | 720p · 5s (€0.03/s) | **€0.15** |
| Everyday 1080p video + audio | `gemini-omni-1.2-flash` | 1080p · 5s (€0.05/s) | **€0.25** |
| Dynamic cinema & 2–15s shots | `grok-imagine-video-1.5` | 720p / 1080p · 5s | **€0.45 / €0.80** |
| Portrait facial fidelity video | `kling-4.5` | 1080p · 5s (€0.19/s) | **€0.95** |
| World-class flagship 1080p / 4K | `seedance-2.6` | 1080p / 4K · 5s | **€2.05 / €3.30** |

Use **`Filou.dev — Live 35-Model Catalog`** (`GET https://filou.dev/v1/models`, no key needed) for real-time pricing & `pricing_version` across all 35 models.

### Node Reference
- **`FilouImageGenerateNode`**: 17 raster & SVG models, newline-separated `reference_image_urls` or ComfyUI `IMAGE` tensor input, `max_cost_cents`, `expected_pricing_version`, `Idempotency-Key`.
- **`FilouPhotoRestoreNode`**: 2K HD face-preserving archival restoration & optional natural colorization.
- **`FilouVideoGenerateNode`**: 18 video engines (2–30s), interruptible async polling (`<= 1s` Cancel response), `auto_refunded_eur` output, bounded atomic `.mp4` download.
- **`FilouBalanceNode`**: Prepaid EUR balance + `abort_if_below_min` batch circuit-breaker.
- **`FilouModelsCatalogNode`**: Live `/v1/models` catalog loader with category & price ceiling filters.

---

## 5. Troubleshooting

| Error / Code | Cause & Fix |
|---|---|
| `HTTP 401 / 403` (`FilouAuthError`) | Invalid/revoked key (no render started; never falls back silently to Sandbox). Check `FILOU_API_KEY`. |
| `HTTP 402` (`FilouInsufficientBalanceError`) | Prepaid EUR balance too low. Top up from €10 at [https://filou.dev/en/](https://filou.dev/en/). |
| `HTTP 403` (`edge_waf_blocked`) | Edge WAF rejected a stripped/custom proxy User-Agent. Keep default `ComfyUI-Filou/2.2.0`. |
| `HTTP 409` (`FilouPriceMismatchError`) | `max_cost_cents` or `expected_pricing_version` blocked the call — **€0.00 debited**. Refresh catalog or raise cap. |
| `HTTP 429` | Rate limit — GET polling retries automatically with backoff; wait before launching new paid POSTs. |
| `poll_timeout` | Local polling timed out while the job may still finish server-side. Do **not** blindly re-queue; check `GET /v1/videos/{id}` using the returned `job_id`. |

---

## 6. Running Automated Tests Locally

No GPU or PyTorch installation is required:

```bash
python -m unittest discover -s tests -v
```

---

## 7. Security, Data Processing (GDPR) & License

- **Legal Operator**: Vincent CONIL — Filora (EI), `SIREN 804 182 855`, 99 avenue Achille Peretti, 92200 Neuilly-sur-Seine, France (`contact@filora.fr`). VAT not applicable (`art. 293 B du CGI`).
- **Infrastructure & Subprocessors**: API gateway and billing are hosted in France on **OVHcloud France** (payments via Stripe Europe). Model inference is routed dynamically to upstream third-party AI model providers depending on the selected model ID — review the authoritative subprocessor list, transfers, 30-day transient media retention, and zero-training commitments at **[https://filou.dev/trust/data-processing.html](https://filou.dev/trust/data-processing.html)**.
- **Personal Photos & Minors**: You act as Data Controller when submitting identifiable portraits (`FilouPhotoRestoreNode`, Image-to-Video); ensure you have a valid legal basis / consent (including parental consent for minors).
- **Zero Telemetry**: This pack sends no analytics and logs no API keys or prompts.
- **License**: Code is released under the **MIT License** ([`LICENSE`](./LICENSE)) — © 2026 Vincent CONIL (Filora). MIT covers this open-source code only, not Filou.dev API services or trademarks.
