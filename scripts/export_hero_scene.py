"""Export the landing hero's scene data from the KUAN engine (CALC-01 software-test benchmark).

Writes apps/web/src/features/landing/hero-scene.json. With --check, exits 1 if the committed file is out of date.

Usage:  uv run python scripts/export_hero_scene.py [--check]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from kuan_engine.synthetic.hero_scene import hero_scene_data

ROOT = Path(__file__).resolve().parent.parent
ASSET = ROOT / "apps" / "web" / "src" / "features" / "landing" / "hero-scene.json"


def render() -> str:
    return json.dumps(hero_scene_data(), separators=(",", ":"), sort_keys=True) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Export the landing hero scene data")
    ap.add_argument("--check", action="store_true", help="verify the committed asset instead of writing it")
    args = ap.parse_args()
    text = render()
    if args.check:
        current = ASSET.read_text() if ASSET.exists() else ""
        if current != text:
            print(f"{ASSET.relative_to(ROOT)} is out of date: run scripts/export_hero_scene.py")
            return 1
        print(f"{ASSET.relative_to(ROOT)} is current")
        return 0
    ASSET.write_text(text)
    print(f"wrote {ASSET.relative_to(ROOT)} ({len(text) / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
