"""Verify the active README assets and the motion-free alternative."""
from html.parser import HTMLParser
from pathlib import Path
import unittest

from validate_svg import validate
from generate_toolkit import load_badges, render_badge
from generate_profile_controls import load_controls, render_control, relative_path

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
        self.assertEqual(len(parser.images), 35)
        self.assertEqual(len({image['src'] for image in parser.images}), 35)
        for image in parser.images:
            with self.subTest(src=image.get("src")):
                src = image["src"]
                self.assertTrue(src.startswith("./assets/"))
                self.assertTrue(image.get("alt"))
                path = (ROOT / src).resolve()
                self.assertTrue(path.is_relative_to(ROOT / "assets"))
                validate(path.read_bytes())

    def test_continuous_motion_respects_reduced_motion(self):
        for name in ("profile-hero-v13.svg", "engineering-intro-v13.svg",
                     "activity.svg"):
            with self.subTest(asset=name):
                data = (ROOT / "assets" / name).read_text(encoding="utf-8")
                self.assertIn("infinite", data)
                self.assertIn("prefers-reduced-motion:reduce", data)
                self.assertIn("animation:none", data)

    def test_independent_profile_controls(self):
        parser = Images()
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        parser.feed(readme)
        controls = load_controls()
        images = [i for i in parser.images if i["src"].startswith(("./assets/contact/motion/", "./assets/domains/motion/"))]
        self.assertEqual([i["src"] for i in images], ["./" + relative_path(b).as_posix() for b in controls])
        self.assertEqual([i["alt"] for i in images], [b["label"] if b["section"] == "contact" else b["label"] + " — " + b["subtitle"] for b in controls])
        self.assertEqual([i["width"] for i in images], ["140" if b["section"] == "contact" else "232" for b in controls])
        self.assertEqual([i["height"] for i in images], ["41" if b["section"] == "contact" else "65" for b in controls])
        for b in controls:
            with self.subTest(control=b["slug"]):
                path = ROOT / relative_path(b)
                self.assertFalse(path.is_symlink())
                data = path.read_text(encoding="utf-8")
                self.assertEqual(data, render_control(b))
                self.assertIn("@keyframes " + b["effect"] + "{", data)
                self.assertIn(" infinite}", data)
                self.assertIn("@media(prefers-reduced-motion:reduce){.motion{animation:none", data)
                if b["section"] == "contact":
                    self.assertIn('<a href="' + b["href"] + '"><img src="./' + relative_path(b).as_posix() + '"', readme)

    def test_individual_badges_match_manifest(self):
        parser = Images()
        parser.feed((ROOT / "README.md").read_text(encoding="utf-8"))
        badges = load_badges()
        prefix = "./assets/toolkit/v14/"
        active = [image for image in parser.images if image["src"].startswith(prefix)]
        self.assertEqual([image["src"] for image in active],
                         [prefix + b["slug"] + ".svg" for b in badges])
        self.assertEqual([image["alt"] for image in active], [b["label"] for b in badges])
        self.assertEqual([image["width"] for image in active], ["120"] * 23)
        self.assertEqual([image["height"] for image in active], ["35"] * 23)
        self.assertEqual(len({b["effect"] for b in badges}), 23)
        directory = ROOT / "assets/toolkit/v14"
        self.assertEqual({p.name for p in directory.glob("*.svg")},
                         {b["slug"] + ".svg" for b in badges})
        for b in badges:
            with self.subTest(badge=b["slug"]):
                path = directory / (b["slug"] + ".svg")
                self.assertFalse(path.is_symlink())
                data = path.read_text(encoding="utf-8")
                self.assertEqual(data, render_badge(b))
                root = validate(data.encode("utf-8"))
                self.assertEqual((root.get("width"), root.get("height"), root.get("viewBox")), ("144", "42", "0 0 144 42"))
                self.assertIn("@keyframes " + b["effect"] + "{", data)
                self.assertIn(" infinite}", data)
                self.assertIn("@media(prefers-reduced-motion:reduce){.logo,.detail{animation:none}", data)
                self.assertIn(b["geometry"], data)

    def test_static_alternative_contains_no_embedded_motion(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("./docs/PROFILE_STATIC.md", readme)
        static = (ROOT / "docs/PROFILE_STATIC.md").read_text(encoding="utf-8")
        self.assertNotIn("<img", static.lower())
        self.assertNotIn("![", static)

    def test_searchable_profile_identity_and_engineering_guide(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        static = (ROOT / "docs/PROFILE_STATIC.md").read_text(encoding="utf-8")
        # Check real visible text, not SVG descriptions or HTML attributes.
        for content in (readme, static):
            lines = [line for line in content.splitlines()
                     if line.strip() and not line.lstrip().startswith("<")]
            visible = "\n".join(lines)
            self.assertEqual(visible.count("# ROEURNZ — Software Developer"), 1)
            for term in ("mobile applications", "backend APIs", "React Native",
                         "Flutter", "Java", "Spring Boot", "language model engineering"):
                self.assertIn(term, visible)
        self.assertIn("](./docs/ENGINEERING_PROFILE.md)", readme)
        self.assertIn("](./ENGINEERING_PROFILE.md)", static)
        guide = ROOT / "docs/ENGINEERING_PROFILE.md"
        self.assertTrue(guide.is_file())
        self.assertIn("Read-only GitHub Actions generation job",
                      guide.read_text(encoding="utf-8"))

    def test_public_engineering_acceptance_resource_is_linked(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        static = (ROOT / "docs/PROFILE_STATIC.md").read_text(encoding="utf-8")
        article = (ROOT / "docs/ENGINEERING_ACCEPTANCE.md").read_text(encoding="utf-8")
        self.assertIn("](./docs/ENGINEERING_ACCEPTANCE.md)", readme)
        self.assertIn("](./ENGINEERING_ACCEPTANCE.md)", static)
        for term in ("Implemented:", "Verified:", "Accepted for use:", "Blocked", "31 consecutive"):
            self.assertIn(term.lower(), article.lower())
