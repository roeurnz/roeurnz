import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

import generate_activity as graph


def response(days):
    page = MagicMock()
    page.__enter__.return_value = page
    page.geturl.return_value = "https://github.com/users/roeurnz/contributions"
    page.headers.get_content_type.return_value = "text/html"
    page.read.return_value = "".join(
        f'<td data-date="{day}" data-count="{day.day}"></td>'
        for day in reversed(days)
    ).encode()
    return page


def http_error(code):
    return HTTPError("https://github.com", code, "request failed", {}, None)


class FetchTests(unittest.TestCase):
    def setUp(self):
        self.days = graph.activity_dates(dt.datetime(2027, 1, 2, tzinfo=graph.LOCAL_ZONE))
        self.request = self.enterContext(patch.object(graph.urllib.request, "build_opener")).return_value.open
        self.sleep = self.enterContext(patch.object(graph.time, "sleep"))

    def test_single_year_windows(self):
        for today, first, last in [
            ("2027-01-01", "2026-12-01", "2026-12-31"),
            ("2024-03-01", "2024-01-30", "2024-02-29"),
            ("2026-05-02", "2026-04-01", "2026-05-01"),
        ]:
            with self.subTest(today=today):
                now = dt.datetime.fromisoformat(today).replace(tzinfo=graph.LOCAL_ZONE)
                days = graph.activity_dates(now)
                self.assertEqual((str(days[0]), str(days[-1])), (first, last))
                self.request.reset_mock()
                self.request.return_value = response(days)
                self.assertEqual(list(graph.fetch(days)), days)
                self.request.assert_called_once()

    def test_january_second_midnight_and_merge(self):
        midnight = dt.datetime(2027, 1, 1, 17, tzinfo=dt.timezone.utc)
        self.assertEqual(graph.activity_dates(midnight), self.days)
        before = graph.activity_dates(midnight - dt.timedelta(seconds=1))
        self.assertEqual(before[-1], dt.date(2026, 12, 31))
        self.request.side_effect = [response(before), response(self.days[-1:])]
        counts = graph.fetch(self.days)
        self.assertEqual(list(counts.items()), [(d, d.day) for d in self.days])
        self.assertEqual([c.args[0].full_url.split("?")[1] for c in self.request.call_args_list],
                         ["from=2026-12-02&to=2026-12-31", "from=2027-01-01&to=2027-01-01"])
        graph.validate(graph.render(counts).encode())

    def test_retry_only_failed_year(self):
        self.request.side_effect = [response(self.days[:-1]), http_error(429),
                                    TimeoutError(), response(self.days[-1:])]
        with self.assertLogs(level="WARNING"):
            self.assertEqual(list(graph.fetch(self.days)), self.days)
        self.assertEqual([c.args[0] for c in self.sleep.call_args_list], [2, 4])

    def test_failed_requests(self):
        for error, attempts in [(http_error(403), 1), (http_error(503), 3), (URLError("offline"), 3)]:
            self.request.reset_mock()
            self.request.side_effect = error
            with self.assertLogs(level="WARNING"), self.assertRaises(URLError):
                graph.fetch(self.days)
            self.assertEqual(self.request.call_count, attempts)

    def test_invalid_counts(self):
        day = self.days[0]
        for raw in ("-1", "1000001", "x", ""):
            with self.assertRaises(ValueError):
                graph.parse_calendar(f'<td data-date="{day}" data-count="{raw}"></td>', [day])
        with self.assertRaises(ValueError):
            graph.parse_calendar(f'<td id="x" data-date="{day}"></td>'
                                 '<tool-tip for="x">1,2 contributions</tool-tip>', [day])

    def test_preserve_svg_on_failure(self):
        original = graph.OUTPUT.read_bytes()
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "activity.svg"
            output.write_bytes(original)
            with patch.object(graph, "OUTPUT", output), patch.object(graph, "activity_dates", return_value=self.days):
                self.request.side_effect = [response(self.days[:-1]), response([])]
                with self.assertLogs(level="WARNING"), self.assertRaisesRegex(ValueError, "2027-01-01"):
                    graph.main()
                self.assertEqual(output.read_bytes(), original)
                self.request.side_effect = [response(self.days[:-1]), response(self.days[-1:])]
                with patch.object(graph, "render", return_value="<bad/>"), self.assertRaises(ValueError):
                    graph.main()
                self.assertEqual(output.read_bytes(), original)
                self.assertEqual(list(output.parent.iterdir()), [output])
