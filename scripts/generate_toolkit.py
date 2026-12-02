"""Generate independently animated profile badges from reviewed local geometry.

No networking or third-party dependencies. Run with --check in CI to ensure
the committed SVGs exactly match their reviewed source manifest.
"""
import argparse
import html
import json
import re
from pathlib import Path

from validate_svg import validate

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "assets/toolkit/badges.json"
OUTPUT = ROOT / "assets/toolkit/badges"
COMMON_CSS = ".pill{fill:#101b29;stroke:#304357}.label{fill:#e2e8f0}.logo,.detail{transform-origin:22px 19px}.detail{opacity:0;stroke-opacity:1;fill-opacity:1}.detail path,.detail circle{stroke-opacity:1;fill-opacity:1}"


def load_badges():
    badges = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if len(badges) != 23:
        raise ValueError("Expected 23 badges")
    for field in ("slug", "label", "effect"):
        if len({b[field] for b in badges}) != len(badges):
            raise ValueError("Duplicate badge " + field)
    for b in badges:
        if not re.fullmatch(r"[a-z0-9-]+", b["slug"]) or not re.fullmatch(r"[a-z-]+", b["effect"]):
            raise ValueError("Unsafe badge identifier")
        if b["target"] not in ("logo", "detail") or b["timing"] not in ("linear", "ease-in-out"):
            raise ValueError("Unexpected motion type")
        if b["lightPaint"] not in ("fill", "stroke") or not re.fullmatch(r"#[0-9a-f]{6}", b["light"]):
            raise ValueError("Unexpected paint")
        if type(b["width"]) is not int or not 60 <= b["width"] <= 160:
            raise ValueError("Unexpected badge width")
    return badges


def render_badge(b):
    motion = (
        "." + b["target"] + "{animation:" + b["effect"] + " " + b["duration"] +
        " " + b["delay"] + " " + b["timing"] + " infinite}@keyframes " +
        b["effect"] + "{" + b["frames"] + "}"
    )
    detail_paint = "stroke" if 'fill="none"' in b["detail"] else "fill"
    css = (
        COMMON_CSS + motion +
        "@media(prefers-color-scheme:light){.pill{fill:#f8fafc;stroke:#cbd5e1}.label{fill:#0f172a}.logo path{" +
        b["lightPaint"] + ":" + b["light"] + "}.detail path,.detail circle{" +
        detail_paint + ":" + b["light"] + "}}"
        "@media(prefers-reduced-motion:reduce){.logo,.detail{animation:none}.detail{opacity:0}}"
    )
    label = html.escape(b["label"])
    font = 13 if b["label"] == "GitHub Actions" else 14
    width = b["width"]
    detail = '<g class="detail">' + b["detail"] + "</g>" if b["detail"] else ""
    result = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="36" viewBox="0 0 {width} 36" role="img" aria-labelledby="title">'
        '<title id="title">' + label + '</title><style>' + css + '</style>'
        f'<rect class="pill" x=".5" y=".5" width="{width-1}" height="35" rx="8"/>'
        '<g transform="translate(-2 -1)"><g class="logo">' + b["geometry"] + '</g>' + detail + '</g>'
        '<text class="label" x="36" y="23" font-family="system-ui,sans-serif" font-size="' +
        str(font) + '" font-weight="600">' + label + '</text></svg>\n'
    )
    validate(result.encode("utf-8"))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check committed output without writing")
    args = parser.parse_args()
    badges = load_badges()
    expected = {b["slug"] + ".svg" for b in badges}
    if args.check and {p.name for p in OUTPUT.glob("*.svg")} != expected:
        raise ValueError("Unexpected or missing badge files")
    if not args.check:
        OUTPUT.mkdir(parents=True, exist_ok=True)
    for b in badges:
        path = OUTPUT / (b["slug"] + ".svg")
        result = render_badge(b)
        if args.check:
            if path.is_symlink() or path.read_text(encoding="utf-8") != result:
                raise ValueError("Outdated badge: " + path.name)
        else:
            path.write_text(result, encoding="utf-8")
    print(f"{'Verified' if args.check else 'Generated'} {len(badges)} individual badges")


if __name__ == "__main__":
    main()
