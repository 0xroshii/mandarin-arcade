#!/usr/bin/env python3
"""Build a self-contained single-file offline HTML snapshot of Mandarin Arcade.

Reads index.html, base64-encodes every WebP under assets/vocab/ and assets/scenes/
into the preloaded ASSET_MAP JS object (and replaces any literal asset paths),
inlines the lunch panorama in CSS, and writes dist/mandarin-arcade.html
and the test-compatible dist/mandarin-arcade-offline.html by default
(publishing to the Obsidian Games folder requires an explicit --output).
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE = REPO_ROOT / "index.html"
DEFAULT_ASSETS = REPO_ROOT / "assets"
# Stage in the repo by default; publishing to the vault must be explicit (--output .../Games/mandarin-arcade.html).
DEFAULT_OUTPUT = REPO_ROOT / "dist" / "mandarin-arcade.html"
TEST_OUTPUT = REPO_ROOT / "dist" / "mandarin-arcade-offline.html"

EXPECTED_SCENES = [
    "pet-near-cat",
    "pet-far-cat",
    "pet-near-dog",
    "pet-far-dog",
    "pet-many-cats",
    "pet-many-dogs",
    "pet-really-cat",
    "pet-really-dog",
]

ASSET_MAP_BLOCK_RE = re.compile(
    r"/\* __ASSET_MAP_START__ \*/.*?/\* __ASSET_MAP_END__ \*/",
    re.DOTALL,
)
ASSET_MAP_FALLBACK_RE = re.compile(r"const\s+ASSET_MAP\s*=\s*\{[^}]*\};")
LITERAL_ASSET_RE = re.compile(r"assets/(?:vocab|scenes)/[A-Za-z0-9_-]+\.webp")
W_BLOCK_RE = re.compile(r"const\s+W\s*=\s*\{(.*?)\n\};", re.DOTALL)
W_KEY_RE = re.compile(r"^\s*([a-z0-9_]+)\s*:\s*\{", re.MULTILINE)


def encode_file(path: Path, mime: str) -> str:
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


def extract_expected_vocab_ids(html: str) -> list[str]:
    match = W_BLOCK_RE.search(html)
    if not match:
        return []
    return W_KEY_RE.findall(match.group(1))


def collect_assets(assets_dir: Path) -> tuple[dict[str, str], int, int]:
    asset_map: dict[str, str] = {}
    vocab_count = 0
    scene_count = 0

    for sub, counter_name in (("vocab", "vocab"), ("scenes", "scenes")):
        folder = assets_dir / sub
        if not folder.is_dir():
            continue
        for webp in sorted(folder.glob("*.webp")):
            rel_key = f"assets/{sub}/{webp.name}"
            asset_map[rel_key] = encode_file(webp, "image/webp")
            if counter_name == "vocab":
                vocab_count += 1
            else:
                scene_count += 1

    return asset_map, vocab_count, scene_count


def build_offline(
    source: Path,
    assets_dir: Path,
    output: Path,
    strict: bool = False,
) -> int:
    if not source.is_file():
        print(f"ERROR: source file not found: {source}", file=sys.stderr)
        return 1

    html = source.read_text(encoding="utf-8")
    asset_map, vocab_count, scene_count = collect_assets(assets_dir)

    expected_vocab = extract_expected_vocab_ids(html)
    # Diagrams and meaning cues are intentional for entries without WebP art.
    # Only the art-backed IDs listed in the source should require a file.
    art_ids_match = re.search(r'const VOCAB_ART=new Set\("([a-z0-9_ ]+)"\.split\(\' \'\)\)', html)
    art_ids = art_ids_match.group(1).split() if art_ids_match else expected_vocab
    missing_vocab = [
        vid for vid in art_ids if f"assets/vocab/{vid}.webp" not in asset_map
    ]
    missing_scenes = [
        sid for sid in EXPECTED_SCENES if f"assets/scenes/{sid}.webp" not in asset_map
    ]

    if missing_vocab:
        print(
            f"WARNING: {len(missing_vocab)} missing vocab assets: "
            + ", ".join(missing_vocab[:10])
            + (" ..." if len(missing_vocab) > 10 else ""),
            file=sys.stderr,
        )
    if missing_scenes:
        print(
            f"WARNING: {len(missing_scenes)} missing scene assets: "
            + ", ".join(missing_scenes),
            file=sys.stderr,
        )
    lunch = assets_dir / "lunch-market.webp"
    if not lunch.is_file():
        print(f"ERROR: missing panorama: {lunch}", file=sys.stderr)
        return 2
    if strict and (missing_vocab or missing_scenes):
        print("ERROR: --strict enabled and assets are missing.", file=sys.stderr)
        return 2

    # Replace any literal assets/vocab/*.webp or assets/scenes/*.webp references
    # before injecting ASSET_MAP so keys inside ASSET_MAP remain intact.
    def _replace_literal(match: re.Match[str]) -> str:
        key = match.group(0)
        return asset_map.get(key, key)

    bundled = LITERAL_ASSET_RE.sub(_replace_literal, html)
    bundled = bundled.replace("assets/lunch-market.webp", encode_file(lunch, "image/webp"))
    bundled = re.sub(r'^\s*<link rel="manifest" href="manifest\.webmanifest">\s*\n', '', bundled, count=1, flags=re.MULTILINE)

    # Inline favicon/apple-touch-icon if icon.png sits next to index.html
    icon_path = source.parent / "icon.png"
    if icon_path.is_file():
        icon_uri = encode_file(icon_path, "image/png")
        bundled = bundled.replace('href="icon.png"', f'href="{icon_uri}"')

    # Inject populated ASSET_MAP
    map_json = json.dumps(asset_map, separators=(",", ":"), sort_keys=True)
    replacement = (
        "/* __ASSET_MAP_START__ */\n"
        f"const ASSET_MAP={map_json};\n"
        "/* __ASSET_MAP_END__ */"
    )

    if ASSET_MAP_BLOCK_RE.search(bundled):
        bundled = ASSET_MAP_BLOCK_RE.sub(lambda _: replacement, bundled, count=1)
    elif ASSET_MAP_FALLBACK_RE.search(bundled):
        bundled = ASSET_MAP_FALLBACK_RE.sub(
            lambda _: f"const ASSET_MAP={map_json};", bundled, count=1
        )
    else:
        print("ERROR: Could not locate ASSET_MAP placeholder in source HTML.", file=sys.stderr)
        return 1

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(bundled, encoding="utf-8")

    size_mb = output.stat().st_size / (1024 * 1024)
    print(
        f"Built offline bundle: {output} ({size_mb:.2f} MB) | "
        f"vocab={vocab_count}/{len(expected_vocab)} scenes={scene_count}/{len(EXPECTED_SCENES)} lunch=1"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Bundle Mandarin Arcade for offline play.")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--assets", type=Path, default=DEFAULT_ASSETS)
    parser.add_argument("--output", type=Path, help="Write only this file instead of both default paths")
    parser.add_argument("--strict", action="store_true", help="Fail if any expected WebP is missing")
    args = parser.parse_args()
    result = build_offline(args.source, args.assets, args.output or DEFAULT_OUTPUT, strict=args.strict)
    if result == 0 and args.output is None:
        TEST_OUTPUT.write_bytes(DEFAULT_OUTPUT.read_bytes())
        print(f"Staged identical test build: {TEST_OUTPUT}")
    return result


if __name__ == "__main__":
    raise SystemExit(main())
