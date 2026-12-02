"""Conservative allowlist for the repository's SVG dialect. No external packages."""
import re
import sys
from pathlib import Path
import xml.etree.ElementTree as ET

NS = "{http://www.w3.org/2000/svg}"
TAGS = set("svg title desc defs g rect circle ellipse path polygon polyline text tspan style linearGradient radialGradient stop pattern clipPath animate animateTransform".split())
ATTRS = set("id class role aria-label aria-labelledby width height viewBox x y x1 x2 y1 y2 cx cy r rx ry d points fill fill-opacity stroke stroke-width stroke-opacity stroke-dasharray stroke-linecap stroke-linejoin transform clip-path font-family font-size font-weight text-anchor letter-spacing offset stop-color stop-opacity patternUnits attributeName type from to values dur repeatCount".split())
CSS_CHARS = re.compile(r"[a-zA-Z0-9#.,:;{}()%\s-]+")
LOCAL_URL = re.compile(r"url\(#[-A-Za-z0-9_]+\)")

def validate(data):
    if len(data) > 128_000:
        raise ValueError("SVG exceeds size limit")
    source = data.decode("utf-8")
    if "<!" in source or "<?" in source or "\x00" in source:
        raise ValueError("XML declarations, entities and processing instructions forbidden")
    root = ET.fromstring(source)
    if root.tag != NS + "svg":
        raise ValueError("Expected SVG root")
    nodes = list(root.iter())
    if len(nodes) > 2000:
        raise ValueError("SVG element limit exceeded")
    for node in nodes:
        if not node.tag.startswith(NS) or node.tag[len(NS):] not in TAGS:
            raise ValueError("Forbidden SVG element")
        for name, value in node.attrib.items():
            if name not in ATTRS:
                raise ValueError("Forbidden SVG attribute")
            if re.search(r"https?:|javascript:|data:|file:|//|\\|@import", value, re.I):
                raise ValueError("Forbidden reference")
            if "url" in value.lower() and not LOCAL_URL.fullmatch(value):
                raise ValueError("Only local paint references allowed")
        if node.tag == NS + "style":
            css = node.text or ""
            if len(node) or not CSS_CHARS.fullmatch(css.replace("@media", "media").replace("@keyframes", "keyframes")) or re.search(r"url|import|expression|behavior|binding", css, re.I):
                raise ValueError("Unsafe CSS")
        if node.tag in (NS + "animate", NS + "animateTransform"):
            if node.get("attributeName") not in ("opacity", "r", "x", "transform"):
                raise ValueError("Unsafe animation target")
            if any(not re.fullmatch(r"[-0-9.; s]+|indefinite|rotate", node.get(key, "")) for key in ("values", "from", "to", "dur", "repeatCount", "type") if key in node.attrib):
                raise ValueError("Unsafe animation value")
    return root

def main():
    for arg in sys.argv[1:]:
        path = Path(arg)
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 128_000:
            raise ValueError("Invalid asset file")
        validate(path.read_bytes())
        print("Validated:", path)

if __name__ == "__main__":
    main()
