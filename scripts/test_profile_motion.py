"""Verify the active README assets and the motion-free alternative."""
from html.parser import HTMLParser
from pathlib import Path
import unittest

from validate_svg import validate

ROOT = Path(__file__).resolve().parents[1]


class Images(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            self.images.append(dict(attrs))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)


class ProfileMotionTests(unittest.TestCase):
    def test_active_assets_are_local_valid_and_described(self):
        parser = Images()
        parser.feed((ROOT / "README.md").read_text(encoding="utf-8"))
        self.assertEqual(len(parser.images), 8)
        for image in parser.images:
            with self.subTest(src=image.get("src")):
                src = image["src"]
                self.assertTrue(src.startswith("./assets/"))
                self.assertTrue(image.get("alt"))
                path = (ROOT / src).resolve()
                self.assertTrue(path.is_relative_to(ROOT / "assets"))
                validate(path.read_bytes())

    def test_continuous_motion_respects_reduced_motion(self):
        for name in ("profile-hero-v10.svg", "engineering-intro-v10.svg",
                     "engineering-domains-v10.svg", "toolkit/motion-v10.svg",
                     "activity.svg"):
            with self.subTest(asset=name):
                data = (ROOT / "assets" / name).read_text(encoding="utf-8")
                self.assertIn("infinite", data)
                self.assertIn("prefers-reduced-motion:reduce", data)
                self.assertIn("animation:none", data)

    def test_static_alternative_contains_no_embedded_motion(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("./docs/PROFILE_STATIC.md", readme)
        static = (ROOT / "docs/PROFILE_STATIC.md").read_text(encoding="utf-8")
        self.assertNotIn("<img", static.lower())
        self.assertNotIn("![", static)
