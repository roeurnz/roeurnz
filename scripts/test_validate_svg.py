import unittest
from validate_svg import validate

class SVGSecurityTests(unittest.TestCase):
    def test_safe(self):
        validate(b'<svg xmlns="http://www.w3.org/2000/svg"><rect fill="url(#a)"/></svg>')

    def test_active_content(self):
        for payload in ('<script/>', '<foreignObject/>', '<image href="https://example.org/x"/>', '<rect onload="x"/>', '<use href="#x"/>', '<style>@import "x";</style>', '<style>.a{fill:url(https://example.org)}</style>', '<animate attributeName="href" values="x;y"/>'):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                validate(('<svg xmlns="http://www.w3.org/2000/svg">'+payload+'</svg>').encode())

    def test_xml_declarations(self):
        for payload in (b'<!DOCTYPE svg [<!ENTITY a "x">]><svg/>', b'<?xml-stylesheet href="x"?><svg/>'):
            with self.assertRaises(ValueError):
                validate(payload)

    def test_size(self):
        with self.assertRaises(ValueError):
            validate(b'x'*128001)
