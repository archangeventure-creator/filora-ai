"""Command-line interface for filou-ai (`filou-ai models`, `filou-ai image`, `filou-ai svg`, `filou-ai video`)."""
from __future__ import annotations

import argparse
import json
import sys
from . import FilouClient, __version__


def main() -> int:
    parser = argparse.ArgumentParser(prog="filou-ai", description="Filou (https://filou.dev) — 35 Photo 8K, Vector SVG & 4K Video AI Models CLI")
    parser.add_argument("--version", action="version", version=f"filou-ai {__version__}")
    parser.add_argument("--api-key", default=None, help="Prepaid fk_live_... key (defaults to FILOU_API_KEY or free €0 sandbox)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("models", help="List all 35 live Photo, Vector SVG & Video models with EUR pricing")
    sub.add_parser("balance", help="Check remaining EUR balance on your fk_live_... key")

    p_img = sub.add_parser("image", help="Generate a 1K/2K/4K/8K image")
    p_img.add_argument("prompt")
    p_img.add_argument("--model", default="nano-banana-3")
    p_img.add_argument("--resolution", default="2k")
    p_img.add_argument("--aspect-ratio", default="1:1")

    p_svg = sub.add_parser("svg", help="Generate an editable Vector .SVG file via recraft-v4.1-vector")
    p_svg.add_argument("prompt")
    p_svg.add_argument("--aspect-ratio", default="1:1")

    p_vid = sub.add_parser("video", help="Generate a 480p-4K video clip")
    p_vid.add_argument("prompt")
    p_vid.add_argument("--model", default="kling-4.5")
    p_vid.add_argument("--resolution", default="1080p")
    p_vid.add_argument("--duration", type=int, default=5)
    p_vid.add_argument("--aspect-ratio", default="16:9")
    p_vid.add_argument("--wait", action="store_true", help="Poll until MP4 is ready")

    args = parser.parse_args()
    client = FilouClient(api_key=args.api_key)

    if args.cmd == "models":
        models = client.list_models()
        for m in models:
            print(f"{m.get('id', ''):26s} | {m.get('type', ''):6s} | {m.get('pricing_summary', m.get('price_eur', ''))}")
        print(f"\nTotal models: {len(models)} — Get a prepaid EUR key (from €10, no subscription) at https://filou.dev/en/")
        return 0
    if args.cmd == "balance":
        print(json.dumps(client.balance(), indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "image":
        print(json.dumps(client.generate_image(args.prompt, model=args.model, resolution=args.resolution, aspect_ratio=args.aspect_ratio), indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "svg":
        print(json.dumps(client.generate_svg(args.prompt, aspect_ratio=args.aspect_ratio), indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "video":
        print(json.dumps(client.generate_video(args.prompt, model=args.model, resolution=args.resolution, duration=args.duration, aspect_ratio=args.aspect_ratio, wait=args.wait), indent=2, ensure_ascii=False))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
