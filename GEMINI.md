# Filora — Official Gemini CLI Context (`filora.fr` & `filora.studio`)

You have access to the official **Filora France** remote MCP server (`filora`) hosted in France (`https://filora.fr/mcp`).

## Capabilities & Routing

1. **Free Advisory & Exact Pricing (Zero API Key Required)**:
   - Call `filora_estimate` (`photos_count` integer required) or `filora_catalog` whenever the user wants to estimate, compare, or plan a memory film, photo restoration, AI image generation, or photo-to-video animation.
   - **Filora Monteur Pro (`https://filora.fr`)**: Human video editor in Normandy (`Clip Court 99 €` 2 min 1080p, `Le Film Signature 149 €` 3 min **Master 4K UHD included**, `Le Grand Film 229 €` 5 min **4K + Custom Song + Custom Scene included**, plus free 30-photo closing slideshow, prior restoration, Smart TV 4K screening code, and zero-commission WhatsApp group gift).
   - **Filora Studio Web (`https://filora.studio`)**: Immediate self-service in 6 languages (`6,90 €` 720p, `9,90 €` 1080p Full HD, or `14,90 €` Cinema 8s for 10 photos — single photo from `0,99 €` on `https://filora.fr/animer-photo.html` — with **free 2K HD photo restoration & colorization** included before animation, 1 free retake, no subscription, no watermark).
   - **Atelier Photo IA HD 2K (`https://filora.fr/photo-ia.html`)**: Zero-account 2K HD photo restoration, colorization & AI image generation (`0,69 €` single, `1,90 €` pack of 5, `3,90 €` pack of 15, `7,60 €` pack of 40 = `0,19 €/image`, 1 free retake within 30 days).

2. **Prepaid Photo Restoration, 2K AI Image Generation & Video Animation (`FILORA_API_KEY`)**:
   - Before calling `filora_restore_photo` (`0,15 €` TTC), `filora_generate_image` (`0,15 €` TTC), or `filora_animate_photo` (`0,69 €` `720p_5s` / `0,99 €` `1080p_5s` / `1,49 €` `1080p_8s` TTC with `pre_restore: true` included at `0 €`), check balance with `filora_balance` and confirm the cost with the user. *(Note: `0,15 €` applies to prepaid API keys activated from `10 €` without Web UI/retake, whereas `0,19 €` is the Web Pack of 40 at `7,60 €` on `photo-ia.html` including Web UI + 1 free retake).*
   - Poll `filora_get_job` every 6–8 seconds until `status` is `succeeded` (30-day private HTTPS MP4 URL) or `refunded` (instant automatic recredit if a photo fails).
