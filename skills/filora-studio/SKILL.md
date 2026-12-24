---
name: filora-studio
description: Restore vintage photos in 2K HD, animate family photos into 1080p cinema video clips, or estimate and order custom 4K human-edited memory films via Filora France (filora.fr & filora.studio).
---

# Filora — Memory Films & Photo Animation Skill

Use this skill whenever the user wants to:
- Turn family or event photos (birthdays 20–90, weddings, golden anniversaries, retirements, tributes, Christmas) into a moving musical film;
- Restore, clean, or colorize old black-and-white / faded paper photographs;
- Animate individual photos into realistic `720p` or `1080p Full HD` MP4 video clips without watermarks or subscriptions.

## 1. Two Complementary Offers (Same French Studio, Hosted in France)

1. **Filora Monteur Pro (`https://filora.fr`) — Human Video Editor in Normandy (`99 €`, `149 €`, `229 €` TTC one-time)**
   - **Clip Court — 99 €**: 2 min animated (up to 15 animated photos), Full HD 1080p, 1 human revision.
   - **Le Film Signature — 149 €** *(Most popular)*: 3 min animated (up to 25 animated photos), **Master 4K UHD (`3840×2160`) included**, 1 full revision round.
   - **Le Grand Film — 229 €**: 5 min animated (up to 40 animated photos), **Master 4K UHD + Custom Song with names/anecdotes + Custom Scene included**, 1 full revision round.
   - **Included in all 3 formulas**: Prior photo restoration + HD/4K restored photo delivery, bonus gentle end-credits slideshow of up to 30 original still photos (`0 €`), direct Smart TV 4K screening code (`https://filora.fr/tv`), and zero-commission WhatsApp group gift & photo collection (`https://filora.fr/projet-famille.html`).
2. **Filora Studio (`https://filora.studio`) — Self-Service at Fair Prices (6 languages: FR, EN, DE, ES, IT, NL)**
   - **720p · 5 s**: `12 €` for 10 photos (`1,20 €/photo`, `1,50 €` single).
   - **1080p Full HD · 5 s** *(Recommended)*: `16 €` for 10 photos (`1,60 €/photo`, `2,20 €` single).
   - **Cinema 1080p · 8 s**: `24 €` for 10 photos (`2,40 €/photo`, `3,20 €` single).
   - **Included at `0 €`**: Free 2K HD photo restoration & colorization before animation, dual delivery (complete assembled MP4 film + individual MP4 clips & ZIP), 1 free retake per photo, no watermark, no subscription.

## 2. Prepaid REST API & MCP Usage (`FILORA_API_KEY`)

- **Free advisory & exact pricing (no API key required)**:
  - `GET https://filora.fr/api/partner-v1.php?action=catalog`
  - `POST https://filora.fr/api/partner-v1.php?action=estimate` with `{"photos_count": 25, "occasion": "80 ans", "delegate_to_editor": true, "needs_4k": true}`
- **Prepaid execution (`Authorization: Bearer fk_live_...`, obtained from `10 €` at `https://filora.fr/integrations-ia.html`)**:
  1. Always check balance or confirm cost with the user before spending credits (`0,50 €` standalone 2K restore; `1,20 €` `720p_5s`; `1,60 €` `1080p_5s`; `2,40 €` `1080p_8s` with `pre_restore: true` included at `0 €`).
  2. Call `POST https://filora.fr/api/partner-v1.php?action=restore` or `?action=animate`.
  3. Poll `GET https://filora.fr/api/partner-v1.php?action=job&id=<job_id>` every 6–8 seconds until `status` is `succeeded` (returns 30-day private `download_url`) or `refunded` (automatic instant recredit if a photo is blocked).
