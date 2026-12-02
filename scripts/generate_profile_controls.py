"""Generate independently animated contact and domain assets offline."""
import argparse
import html
import json
import re
from pathlib import Path
from validate_svg import validate

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "assets/profile-controls.json"


def load_controls():
    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if len(entries) != 9 or sum(b["section"] == "contact" for b in entries) != 3:
        raise ValueError("Expected three contacts and six domains")
    for key in ("slug", "label", "effect"):
        if len({b[key] for b in entries}) != len(entries):
            raise ValueError("Duplicate control " + key)
    for b in entries:
        if b["section"] not in ("contact", "domains"):
            raise ValueError("Unexpected section")
        if not re.fullmatch(r"[a-z0-9-]+", b["slug"]) or not re.fullmatch(r"[a-z-]+", b["effect"]):
            raise ValueError("Unsafe control identifier")
        if not re.fullmatch(r"\d+(?:\.\d+)?s", b["duration"]) or not re.fullmatch(r"-\d+(?:\.\d+)?s", b["delay"]):
            raise ValueError("Invalid timing")
    return entries


def relative_path(b):
    return Path("assets") / b["section"] / "motion" / (b["slug"] + ".svg")


def render_control(b):
    contact = b["section"] == "contact"
    width, height = (152, 44) if contact else (172, 46)
    font = 14 if b["slug"] == "cloud-devops" else 16
    primary, hidden = b.get("primary", False), b.get("hidden", False)
    css = ".bg{fill:#111e30;stroke:#344a60}.label{fill:#e2e8f0}.icon{stroke:#67e8f9}"
    if primary:
        css += ".bg{fill:#075985;stroke:#38bdf8}.label{fill:#fff}.icon{stroke:#e0f2fe}"
    css += (
        ".motion{transform-origin:" + b["origin"] + ";" + ("opacity:0;" if hidden else "") +
        "animation:" + b["effect"] + " " + b["duration"] + " " + b["delay"] +
        " ease-in-out infinite}@keyframes " + b["effect"] + "{" + b["frames"] + "}"
        "@media(prefers-color-scheme:light){.bg{fill:" + ("#075985" if primary else "#f1f5f9") +
        ";stroke:" + ("#0369a1" if primary else "#cbd5e1") + "}.label{fill:" +
        ("#fff" if primary else "#0f172a") + "}.icon{stroke:" +
        ("#e0f2fe" if primary else "#0369a1") + "}}"
        "@media(prefers-reduced-motion:reduce){.motion{animation:none" +
        (";opacity:0" if hidden else "") + "}}"
    )
    label = html.escape(b["label"])
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">'
        f'<title id="title">{label}</title><style>{css}</style>'
        f'<rect class="bg" x=".5" y=".5" width="{width-1}" height="{height-1}" rx="10"/>'
        f'<g class="icon" transform="translate(11 {6 if contact else 7})" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        + b["icon"] + f'</g><text class="label" x="49" y="{28 if contact else 29}" font-family="system-ui,sans-serif" font-size="{font}" font-weight="600">{label}</text></svg>\n'
    )
    validate(svg.encode("utf-8"))
    return svg


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    entries = load_controls()
    if args.check:
        for section in ("contact", "domains"):
            directory = ROOT / "assets" / section / "motion"
            expected = {b["slug"] + ".svg" for b in entries if b["section"] == section}
            if {p.name for p in directory.glob("*.svg")} != expected:
                raise ValueError("Unexpected or missing " + section + " assets")
    for b in entries:
        path = ROOT / relative_path(b)
        svg = render_control(b)
        if args.check:
            if path.is_symlink() or path.read_text(encoding="utf-8") != svg:
                raise ValueError("Outdated control: " + str(relative_path(b)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(svg, encoding="utf-8")
    print(f"{'Verified' if args.check else 'Generated'} {len(entries)} independent profile controls")


if __name__ == "__main__":
    main()
