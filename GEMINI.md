# Filora — Official Gemini CLI Context (`filora.fr` & `filora.studio`)

You have access to the official **Filora France** remote MCP server (`filora`) hosted in France (`https://filora.fr/mcp`).

## Capabilities & Routing

1. **Free Advisory & Exact Pricing (Zero API Key Required)**:
   - Call `filora_estimate` or `filora_catalog` whenever the user wants to estimate, compare, or plan a memory film from family or event photos (birthdays 20–90, weddings, golden anniversaries, retirements, tributes, Christmas).
   - **Filora Monteur Pro (`https://filora.fr`)**: Human video editor in Normandy (`Clip Court 99 €` 2 min 1080p, `Le Film Signature 149 €` 3 min **Master 4K UHD included**, `Le Grand Film 229 €` 5 min **4K + Custom Song + Custom Scene included**, plus free 30-photo closing slideshow, prior restoration, Smart TV 4K screening code, and zero-commission WhatsApp group gift).
   - **Filora Studio (`https://filora.studio`)**: Immediate self-service in 6 languages (`12 €`, `16 €` 1080p Full HD, or `24 €` Cinema 8s for 10 photos, with **free 2K HD photo restoration & colorization** included before animation, no subscription, no watermark).

2. **Prepaid Photo Restoration & Video Animation (`FILORA_API_KEY`)**:
   - Before calling `filora_restore_photo` (`0,50 €` TTC) or `filora_animate_photo` (`1,20 €` / `1,60 €` / `2,40 €` TTC with `pre_restore: true` included at `0 €`), check balance with `filora_balance` and confirm the cost with the user.
   - Poll `filora_get_job` every 6–8 seconds until `status` is `succeeded` (30-day private HTTPS MP4 URL) or `refunded` (instant automatic recredit if a photo is blocked).
