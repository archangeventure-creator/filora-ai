# SPDX-License-Identifier: MIT
"""Generate n8n Creator Hub credential-only variants from the 5 Sandbox-ready templates.

- Root templates (`01..05.json`): 1-click GitHub / local Sandbox edition (uses Filou's public
  non-secret €0 Sandbox Authorization header so users can click Test Workflow immediately).
- Generated `creator-hub/01..05.json`: n8n Creator Hub submission edition with ZERO embedded
  API keys (removes the literal Authorization header and sets `authentication: genericCredentialType`
  + `genericAuthType: httpHeaderAuth` on every Filou HTTP Request node).
"""

from __future__ import annotations

import copy
import json
import os
from typing import Any, Dict, List

PACK_DIR = os.path.dirname(os.path.abspath(__file__))
CREATOR_HUB_DIR = os.path.join(PACK_DIR, "creator-hub")

TEMPLATE_FILES: List[str] = [
    "01-shopify-ugc-5-ads-eur.json",
    "02-youtube-shorts-faceless-factory.json",
    "03-brand-svg-and-social-kit.json",
    "04-photographer-archival-restore-animate.json",
    "05-real-estate-photo-to-video-tour.json",
]


def to_creator_hub_variant(wf: Dict[str, Any]) -> Dict[str, Any]:
    out = copy.deepcopy(wf)
    out.setdefault("meta", {})["templateCredsSetupCompleted"] = False
    out["meta"]["filouEdition"] = "creator-hub-header-auth"

    for node in out.get("nodes", []):
        ntype = node.get("type", "")
        params = node.get("parameters") or {}

        if ntype == "n8n-nodes-base.httpRequest":
            params["authentication"] = "genericCredentialType"
            params["genericAuthType"] = "httpHeaderAuth"
            hp = (params.get("headerParameters") or {}).get("parameters") or []
            params["headerParameters"] = {
                "parameters": [h for h in hp if str(h.get("name", "")).lower() != "authorization"]
            }
            node["parameters"] = params
        elif ntype == "n8n-nodes-base.stickyNote":
            content = str(params.get("content", ""))
            # Remove literal sandbox token reference in Creator Hub build and document Header Auth setup cleanly
            content = content.replace(
                "fk_test_filora_sandbox_000000000000000000000000",
                "<YOUR_FILOU_SANDBOX_OR_LIVE_KEY>",
            )
            if "Creator Hub Edition" not in content:
                content = (
                    "> **Creator Hub Edition (Zero Embedded Keys):** Create one **Header Auth** credential "
                    "(`Name: Authorization`, `Value: Bearer <your key>`) and attach it to the Filou HTTP nodes.\n\n"
                    + content
                )
            params["content"] = content
            node["parameters"] = params

    return out


def build_all() -> List[str]:
    os.makedirs(CREATOR_HUB_DIR, exist_ok=True)
    generated: List[str] = []
    for filename in TEMPLATE_FILES:
        src_path = os.path.join(PACK_DIR, filename)
        with open(src_path, "r", encoding="utf-8") as fh:
            wf = json.load(fh)
        ch_wf = to_creator_hub_variant(wf)
        dst_path = os.path.join(CREATOR_HUB_DIR, filename)
        with open(dst_path, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(ch_wf, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        generated.append(dst_path)
    return generated


if __name__ == "__main__":
    paths = build_all()
    print(f"Generated {len(paths)} Creator Hub templates in {CREATOR_HUB_DIR}:")
    for p in paths:
        print("  -", os.path.basename(p))
