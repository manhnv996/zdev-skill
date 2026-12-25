#!/usr/bin/env python3
"""
llm-suggest.py — Gửi input (text + images) đến LLM provider, trả về art suggestion.

Usage:
    python llm-suggest.py --input specs/{feature}/art/suggest-input.json
                          --output specs/{feature}/art/art-suggest.md
                          --config <skill-dir>/scripts/llm-config.yaml

Input JSON format:
{
    "feature": "shop",
    "images": ["previews/shop/preview_main.png", "previews/shop/preview_item.png"],
    "signals": ["item_selected(item_id)", "panel_closed()"],
    "interactions": ["tap item to select", "swipe to scroll", "tap X to close"],
    "description": "User mô tả mong muốn + tự đề xuất của agent"
}
"""

import argparse
import base64
import json
import os
import sys
from pathlib import Path

import yaml


# ── Helpers ──────────────────────────────────────────────────────────────────

def load_config(config_path: str) -> dict:
    with open(config_path) as f:
        cfg = yaml.safe_load(f)
    active = cfg["active"]
    provider_cfg = cfg["providers"][active]
    provider_cfg["provider"] = active
    return provider_cfg


def encode_image(image_path: str) -> tuple[str, str]:
    """Return (base64_data, media_type)."""
    path = Path(image_path)
    ext = path.suffix.lower()
    media_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
    media_type = media_map.get(ext, "image/png")
    with open(path, "rb") as f:
        data = base64.standard_b64encode(f.read()).decode("utf-8")
    return data, media_type


def build_prompt(inp: dict) -> str:
    signals = "\n".join(f"  - {s}" for s in inp.get("signals", []))
    interactions = "\n".join(f"  - {i}" for i in inp.get("interactions", []))
    return f"""You are an expert Godot UI/Art designer. Analyze the preview images and suggest how to implement the art for the "{inp['feature']}" feature.

## Signals to wire in UI
{signals}

## User interactions
{interactions}

## Description & expectations
{inp.get('description', '')}

## Your task
Based on the preview images, provide a detailed art suggestion in Markdown with:
1. **Node structure** — which nodes to create/modify, texture assignments
2. **Visual states** — how each state (IDLE, LOADING, EMPTY, ERROR) looks
3. **Animation suggestions** — tweens, transitions, feedback
4. **Asset checklist** — list of image assets needed with naming convention
5. **Wiring plan** — how signals connect to visual changes
6. **Potential issues** — things to watch out for during implementation

Be specific and actionable. Reference node names from the preview images.
"""


# ── Providers ─────────────────────────────────────────────────────────────────

def call_openai(cfg: dict, prompt: str, images: list[str]) -> str:
    try:
        from openai import OpenAI
    except ImportError:
        sys.exit("openai package not installed. Run: pip install openai")

    api_key = os.environ.get(cfg["api_key_env"])
    if not api_key:
        sys.exit(f"Env var {cfg['api_key_env']} not set")

    client = OpenAI(api_key=api_key)
    detail = cfg.get("image_detail", "high")

    content = []
    for img_path in images:
        if not Path(img_path).exists():
            print(f"[WARN] Image not found, skipping: {img_path}", file=sys.stderr)
            continue
        b64, media_type = encode_image(img_path)
        content.append({
            "type": "image_url",
            "image_url": {
                "url": f"data:{media_type};base64,{b64}",
                "detail": detail,
            }
        })

    content.append({"type": "text", "text": prompt})

    response = client.chat.completions.create(
        model=cfg["model"],
        max_tokens=cfg["max_tokens"],
        temperature=cfg["temperature"],
        messages=[{"role": "user", "content": content}],
    )
    return response.choices[0].message.content


def call_anthropic(cfg: dict, prompt: str, images: list[str]) -> str:
    try:
        import anthropic
    except ImportError:
        sys.exit("anthropic package not installed. Run: pip install anthropic")

    api_key = os.environ.get(cfg["api_key_env"])
    if not api_key:
        sys.exit(f"Env var {cfg['api_key_env']} not set")

    client = anthropic.Anthropic(api_key=api_key)

    content = []
    for img_path in images:
        if not Path(img_path).exists():
            print(f"[WARN] Image not found, skipping: {img_path}", file=sys.stderr)
            continue
        b64, media_type = encode_image(img_path)
        content.append({
            "type": "image",
            "source": {"type": "base64", "media_type": media_type, "data": b64},
        })

    content.append({"type": "text", "text": prompt})

    response = client.messages.create(
        model=cfg["model"],
        max_tokens=cfg["max_tokens"],
        temperature=cfg["temperature"],
        messages=[{"role": "user", "content": content}],
    )
    return response.content[0].text


PROVIDERS = {
    "openai": call_openai,
    "anthropic": call_anthropic,
}


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="LLM art suggestion tool")
    parser.add_argument("--input", required=True, help="Path to suggest-input.json")
    parser.add_argument("--output", required=True, help="Path to write art-suggest.md")
    parser.add_argument("--config", required=True, help="Path to llm-config.yaml")
    args = parser.parse_args()

    cfg = load_config(args.config)
    provider = cfg["provider"]

    if provider not in PROVIDERS:
        sys.exit(f"Unknown provider: {provider}. Supported: {list(PROVIDERS.keys())}")

    with open(args.input) as f:
        inp = json.load(f)

    print(f"[INFO] Using provider: {provider} / model: {cfg['model']}")
    print(f"[INFO] Images: {inp.get('images', [])}")

    prompt = build_prompt(inp)
    result = PROVIDERS[provider](cfg, prompt, inp.get("images", []))

    # Write output
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    header = f"# {inp['feature']} — Art Suggestion\n\n_Generated by llm-suggest.py using {provider}/{cfg['model']}_\n\n---\n\n"
    with open(args.output, "w") as f:
        f.write(header + result)

    print(f"[OK] Written to {args.output}")


if __name__ == "__main__":
    main()
