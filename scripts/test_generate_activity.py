import datetime as dt
import unittest
import xml.etree.ElementTree as ET
from generate_activity import parse_calendar, render

class GraphTests(unittest.TestCase):
    def test_parse_and_render(self):
        dates = [dt.date(2026, 1, 1) + dt.timedelta(days=i) for i in range(31)]
        fixture = "".join(f'<td id="d{i}" data-date="{d}"></td><tool-tip for="d{i}">{i} contributions on January</tool-tip>' for i,d in enumerate(dates))
        counts = parse_calendar(fixture, dates)
        self.assertEqual(list(counts.values()), list(range(31)))
        svg = render(counts)
        ET.fromstring(svg)
        self.assertIn("465 contributions", svg)
    def test_missing_data_fails(self):
        with self.assertRaises(ValueError):
            parse_calendar("", [dt.date(2026, 1, 1)])
    def test_zero(self):
        date = dt.date(2026, 1, 1)
        self.assertEqual(parse_calendar('<td id="a" data-date="2026-01-01"></td><tool-tip for="a">No contributions on January 1</tool-tip>', [date])[date], 0)
    def test_legacy_count(self):
        date = dt.date(2026, 1, 1)
        self.assertEqual(parse_calendar('<rect data-date="2026-01-01" data-count="42"/>', [date])[date], 42)

if __name__ == "__main__":
    unittest.main()
