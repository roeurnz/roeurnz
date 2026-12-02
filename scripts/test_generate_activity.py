import datetime as dt
import unittest
import xml.etree.ElementTree as ET
from generate_activity import parse_calendar, render, activity_dates, activity_metrics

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

    def test_conflicting_cells(self):
        date = dt.date(2026, 1, 1)
        with self.assertRaises(ValueError):
            parse_calendar('<td data-date="2026-01-01" data-count="1"></td><td data-date="2026-01-01" data-count="2"></td>', [date])

    def test_invalid_label(self):
        date = dt.date(2026, 1, 1)
        with self.assertRaises(ValueError):
            parse_calendar('<td id="a" data-date="2026-01-01"></td>', [date])

    def test_zero_graph(self):
        dates = [dt.date(2026, 1, 1) + dt.timedelta(days=i) for i in range(31)]
        counts = dict.fromkeys(dates, 0)
        svg = render(counts)
        ET.fromstring(svg)
        self.assertIn("0 contributions", svg)
        self.assertEqual(svg, render(dict(reversed(list(counts.items())))))

    def test_invalid_graph(self):
        with self.assertRaises(ValueError):
            render({dt.date(2026, 1, 1): 1})
        dates = [dt.date(2026, 1, 1) + dt.timedelta(days=i) for i in range(31)]
        counts = dict.fromkeys(dates, 0)
        counts[dates[0]] = -1
        with self.assertRaises(ValueError):
            render(counts)

    def test_cambodia_midnight_boundary(self):
        before = dt.datetime(2026, 12, 1, 16, 59, tzinfo=dt.timezone.utc)
        after = before + dt.timedelta(minutes=1)
        self.assertEqual(activity_dates(before)[-1], dt.date(2026, 11, 30))
        self.assertEqual(activity_dates(after)[-1], dt.date(2026, 12, 1))
        self.assertEqual(len(activity_dates(after)), 31)

    def test_year_boundary(self):
        now = dt.datetime(2026, 12, 31, 17, tzinfo=dt.timezone.utc)
        dates = activity_dates(now)
        self.assertEqual(dates[0], dt.date(2026, 12, 1))
        self.assertEqual(dates[-1], dt.date(2026, 12, 31))

    def test_naive_timestamp_rejected(self):
        with self.assertRaises(ValueError):
            activity_dates(dt.datetime(2026, 12, 1))

    def test_activity_metrics(self):
        self.assertEqual(activity_metrics([0, 2, 4, 0]), (6, 2, 4))
        self.assertEqual(activity_metrics([0] * 31), (0, 0, 0))

    def test_motion_accessibility(self):
        dates = [dt.date(2026, 1, 1) + dt.timedelta(days=i) for i in range(31)]
        svg = render(dict.fromkeys(dates, 0))
        self.assertIn("prefers-reduced-motion:reduce", svg)
        self.assertEqual(svg.count("infinite"), 2)
        self.assertIn(".pulse{animation:pulse 7s ease-in-out infinite}", svg)
        self.assertIn("@media(prefers-reduced-motion:reduce){.pulse{animation:none}}", svg)
        self.assertNotIn(".series{animation", svg)
        self.assertNotIn(".metric0{animation", svg)
        self.assertIn('class="series"', svg)
        self.assertIn("animation:travel 12s linear infinite", svg)
        self.assertIn("@media(prefers-reduced-motion:reduce){.flow{animation:none;opacity:0}}", svg)

    def test_trace_preserves_exact_data_geometry(self):
        from validate_svg import validate
        dates = [dt.date(2026, 1, 1) + dt.timedelta(days=i) for i in range(31)]
        for values in ([0] * 31, [i % 2 * 227 for i in range(31)]):
            with self.subTest(values=values):
                svg = render(dict(zip(dates, values)))
                root = validate(svg.encode("utf-8"))
                ns = {"s": "http://www.w3.org/2000/svg"}
                lines = {node.attrib["class"]: node for node in root.findall(".//s:polyline", ns)}
                self.assertEqual(lines["series"].attrib["points"], lines["flow halo"].attrib["points"])
                self.assertEqual(lines["series"].attrib["points"], lines["flow core"].attrib["points"])
                points = root.findall(".//s:circle[@class='point']/s:title", ns)
                self.assertEqual([p.text for p in points], [f"{date.isoformat()}: {value}" for date, value in zip(dates, values)])
                self.assertIn(f"{sum(values):,} contributions", svg)

    def test_daily_presence_strip_matches_source_counts(self):
        from validate_svg import validate
        dates = [dt.date(2026, 1, 1) + dt.timedelta(days=i) for i in range(31)]
        for values in ([0] * 31, [i % 3 for i in range(31)], [1000000] * 31):
            with self.subTest(values=values):
                root = validate(render(dict(zip(dates, values))).encode("utf-8"))
                ns = {"s": "http://www.w3.org/2000/svg"}
                strip = [e for e in root.findall(".//s:rect", ns) if e.get("class") in ("day-on", "day-off")]
                self.assertEqual(len(strip), 31)
                self.assertEqual(sum(e.get("class") == "day-on" for e in strip), sum(n > 0 for n in values))
                self.assertEqual([e.find("s:title", ns).text for e in strip], [f"Daily presence: {day.isoformat()}: {n}" for day, n in zip(dates, values)])
                self.assertEqual(root.get("viewBox"), "0 0 1000 440")

if __name__ == "__main__":
    unittest.main()
