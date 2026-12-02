"""Render the 31 GitHub calendar dates preceding the current Cambodia date of GitHub's public contribution calendar.
No credentials, packages, or external rendering service are required.
Fail closed: never replace a valid graph with missing or incomplete data.
"""
import datetime as dt
import html
import re
import math
import time
import tempfile
import xml.etree.ElementTree as ET
import urllib.error
import urllib.request
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo

USER = "roeurnz"
DAYS = 31
LOCAL_ZONE = ZoneInfo("Asia/Phnom_Penh")
OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "activity.svg"

class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.labels = {}
        self.active = None
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        date = a.get("data-date")
        if tag in ("td", "rect") and date and re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            cell = (a.get("id"), a.get("data-count"))
            if date in self.cells and self.cells[date] != cell:
                raise ValueError("Conflicting calendar cells: " + date)
            self.cells[date] = cell
        if tag == "tool-tip" and a.get("for"):
            self.active = a["for"]
            self.labels[self.active] = ""
    def handle_data(self, data):
        if self.active:
            self.labels[self.active] += data
    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.active = None

def parse_calendar(document, dates):
    parser = Calendar()
    parser.feed(document)
    parser.close()
    result = {}
    for date in dates:
        key = date.isoformat()
        if key not in parser.cells:
            raise ValueError("Missing contribution day: " + key)
        cell_id, raw = parser.cells[key]
        if raw is not None and re.fullmatch(r"\d+", raw):
            count = int(raw)
        else:
            label = parser.labels.get(cell_id, "").strip()
            match = re.match(r"^(No|[\d,]+) contributions?\b", label, re.I)
            if not match:
                raise ValueError("Unrecognized contribution label: " + key)
            count = 0 if match[1].lower() == "no" else int(match[1].replace(",", ""))
        if count < 0 or count > 1000000:
            raise ValueError("Invalid count")
        result[date] = count
    return result

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Unexpected calendar redirect")


def fetch_once(dates):
    query = urllib.parse.urlencode({"from": dates[0].isoformat(), "to": dates[-1].isoformat()})
    url = "https://github.com/users/" + USER + "/contributions?" + query
    req = urllib.request.Request(url, headers={"User-Agent": "roeurnz-profile-activity/1.0", "Accept": "text/html", "Accept-Language": "en-US"})
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=30) as response:
        if urllib.parse.urlsplit(response.geturl()).hostname != "github.com":
            raise ValueError("Unexpected response host")
        if response.headers.get_content_type() != "text/html":
            raise ValueError("Unexpected calendar content type")
        data = response.read(4_000_001)
        if len(data) > 4_000_000:
            raise ValueError("Unexpected response size")
    return parse_calendar(data.decode("utf-8"), dates)

def fetch(dates):
    for attempt in range(3):
        try:
            return fetch_once(dates)
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise
        time.sleep(2 ** (attempt + 1))


def activity_dates(now):
    """Select dates using Cambodia local midnight; preserve source day buckets."""
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Timezone-aware timestamp required")
    end = now.astimezone(LOCAL_ZONE).date() - dt.timedelta(days=1)
    return [end - dt.timedelta(days=i) for i in range(DAYS-1, -1, -1)]


def render(counts):
    dates = sorted(counts)
    if len(dates) != DAYS or any(b - a != dt.timedelta(days=1) for a, b in zip(dates, dates[1:])):
        raise ValueError("Expected 31 consecutive days")
    values = [counts[d] for d in dates]
    if any(type(n) is not int or not 0 <= n <= 1000000 for n in values):
        raise ValueError("Invalid contribution count")
    maximum = max(4, math.ceil(max(values) / 4) * 4)
    x = lambda i: 70 + 890 * i / (len(values) - 1)
    y = lambda n: 214 - 142 * n / maximum
    coords = " ".join(f"{x(i):.2f},{y(n):.2f}" for i, n in enumerate(values))
    summary = f"{sum(values):,} contributions · {dates[0].isoformat()} to {dates[-1].isoformat()}"
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="270" viewBox="0 0 1000 270" role="img" aria-labelledby="title desc">',
        '<title id="title">GitHub activity — 31 calendar dates selected in Cambodia time</title>',
        '<desc id="desc">' + html.escape(summary) + '</desc>',
        '<defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#38bdf8" stop-opacity=".35"/><stop offset="1" stop-color="#38bdf8" stop-opacity=".02"/></linearGradient></defs>',
        '<rect width="1000" height="270" rx="16" fill="#0d1421"/>',
        '<g font-family="monospace" fill="#cbd5e1"><text x="30" y="32" font-size="19" font-weight="bold" fill="#f8fafc">ACTIVITY / 31 DAYS</text>',
        '<text x="30" y="54" font-size="12">' + html.escape(summary) + '</text>',
    ]
    for i in range(5):
        val = maximum * i // 4
        yy = y(val)
        parts.append(f'<path d="M70 {yy:.2f}H960" stroke="#334155" stroke-dasharray="3 5"/><text x="58" y="{yy+4:.2f}" text-anchor="end" font-size="11">{val}</text>')
    parts.append(f'<polygon points="70,214 {coords} 960,214" fill="url(#area)"/>')
    parts.append(f'<polyline points="{coords}" fill="none" stroke="#38bdf8" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>')
    for i, n in enumerate(values):
        parts.append(f'<circle cx="{x(i):.2f}" cy="{y(n):.2f}" r="3" fill="#2dd4bf"><title>{dates[i].isoformat()}: {n}</title></circle>')
    for i in (0, 7, 14, 21, 30):
        parts.append(f'<text x="{x(i):.2f}" y="240" text-anchor="middle" font-size="11">{dates[i].strftime("%b %d")}</text>')
    parts.append('<text x="970" y="259" text-anchor="end" font-size="10" fill="#94a3b8">GITHUB CALENDAR · ICT (UTC+7) WINDOW</text></g>')
    parts.append(f'<circle cx="{x(30):.2f}" cy="{y(values[-1]):.2f}" r="5" fill="none" stroke="#67e8f9"><animate attributeName="r" values="5;9;5" dur="3s" repeatCount="indefinite"/><animate attributeName="opacity" values=".8;0;.8" dur="3s" repeatCount="indefinite"/></circle></svg>')
    return "\n".join(parts) + "\n"

def main():
    dates = activity_dates(dt.datetime.now(dt.timezone.utc))
    svg = render(fetch(dates))
    ET.fromstring(svg)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=OUTPUT.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(svg)
        temporary.chmod(0o644)
        temporary.replace(OUTPUT)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

if __name__ == "__main__":
    main()
