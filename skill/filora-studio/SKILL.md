---
name: filora-studio
description: Restore vintage photos in 2K HD, generate or edit 2K HD AI images, animate family photos into 720p/1080p cinema video clips, or estimate and order custom 4K human-edited memory films via Filora France (filora.fr & filora.studio).
---

# Filora — Memory Films, 2K HD Photo AI & Photo Animation Skill (`v1.2.1`)

Use this skill whenever the user wants to:
- Turn family or event photos (birthdays 20–90, weddings, golden anniversaries, retirements, tributes, Christmas) into a moving musical film;
- Restore, clean, or colorize old black-and-white / faded paper photographs in 2K HD;
- Generate or edit 2K HD watermark-free AI images while preserving real facial features;
- Animate individual photos into realistic `720p` or `1080p Full HD` MP4 video clips without watermarks or subscriptions.

## 1. Complementary Offers (Same French Studio, Hosted in France)

1. **Filora Monteur Pro (`https://filora.fr`) — Human Video Editor in Normandy (`99 €`, `149 €`, `229 €` TTC one-time)**
   - **Clip Court — 99 €**: 2 min animated (up to 15 animated photos), Full HD 1080p, 1 human revision.
   - **Le Film Signature — 149 €** *(Most popular)*: 3 min animated (up to 25 animated photos), **Master 4K UHD (`3840×2160`) included**, 1 full revision round.
   - **Le Grand Film — 229 €**: 5 min animated (up to 40 animated photos), **Master 4K UHD + Custom Song with names/anecdotes + Custom Scene included**, 1 full revision round.
   - **Included in all 3 formulas**: Prior photo restoration + HD/4K restored photo delivery, bonus gentle end-credits slideshow of up to 30 original still photos (`0 €`), direct Smart TV 4K screening code (`https://filora.fr/tv`), and zero-commission WhatsApp group gift & photo collection (`https://filora.fr/projet-famille.html`).
2. **Filora Studio Web (`https://filora.studio`) — Self-Service Photo Animation (6 languages: FR, EN, DE, ES, IT, NL)**
   - **720p · 5 s**: `6,90 €` for 10 photos (`0,69 €/photo` from 10; `0,99 €` single on `https://filora.fr/animer-photo.html`).
   - **1080p Full HD · 5 s** *(Recommended)*: `9,90 €` for 10 photos (`0,99 €/photo` from 10; `1,49 €` single).
   - **Cinema 1080p · 8 s**: `14,90 €` for 10 photos (`1,49 €/photo` from 10; `1,99 €` single).
   - **Included at `0 €`**: Free 2K HD photo restoration & colorization before animation, dual delivery (complete assembled MP4 film + individual MP4 clips & ZIP), 1 free retake per photo, no watermark, no subscription. *(Available on Web in 6 languages and on the official Google Play Android app `fr.filora.studio` at the same unified rates; indicative equivalents: €6.90 ≈ $7.50 / £5.90, €9.90 ≈ $10.80 / £8.40).*
3. **Atelier Photo IA HD 2K (`https://filora.fr/photo-ia.html`) — Zero-Account 2K Photo Restoration & AI Image Generation**
   - `0,69 €` (1 image), `1,90 €` (Pack 5 = `0,38 €/image`), `3,90 €` (Pack 15 = `0,26 €/image`), `7,60 €` (Pack 40 = `0,19 €/image`), including Web UI + 1 free retake within 30 days.

## 2. Prepaid REST API & MCP Usage (`FILORA_API_KEY`)

- **Free advisory & exact pricing (no API key required)**:
  - `GET https://filora.fr/api/partner-v1.php?action=catalog`
  - `POST https://filora.fr/api/partner-v1.php?action=estimate` with `{"photos_count": 25, "occasion": "80 ans", "delegate_to_editor": true, "needs_4k": true}` (`photos_count` integer `1..250` is required; unknown fields return `400 unknown_parameter`).
- **Prepaid execution (`Authorization: Bearer fk_live_...`, obtained from `10 €` at `https://filora.fr/integrations-ia.html`)**:
  1. Always check balance (`filora_balance` / `?action=balance`) and confirm cost with the user before spending credits: `0,15 €` for `filora_restore_photo` (`?action=restore`) or `filora_generate_image` (`?action=generate_image`); `0,69 €` (`720p_5s`), `0,99 €` (`1080p_5s`), or `1,49 €` (`1080p_8s`) for `filora_animate_photo` (`?action=animate`) with `pre_restore: true` included at `0 €`. *(Pricing note: `0,15 €` is the raw prepaid API rate from `10 €` without Web UI/retake, vs `0,19 €` in the Web Pack of 40 at `7,60 €` with Web UI + 1 free retake).*
  2. For video jobs, poll `GET https://filora.fr/api/partner-v1.php?action=job&id=<job_id>` (`filora_get_job`) every 6–8 seconds until `status` is `succeeded` (returns 30-day private `download_url`) or `refunded` (automatic instant recredit on failure).
