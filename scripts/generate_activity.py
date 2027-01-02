"""Render the 31 GitHub calendar dates preceding the current Cambodia date of GitHub's public contribution calendar.
No credentials, packages, or external rendering service are required.
Fail closed: never replace a valid graph with missing or incomplete data.
"""
import datetime as dt
import html
import re
import math
import logging
from itertools import groupby
import time
import tempfile
from validate_svg import validate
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
    missing = [d.isoformat() for d in dates if d.isoformat() not in parser.cells]
    if missing:
        raise ValueError("Missing contribution days: " + ", ".join(missing))
    result = {}
    for date in dates:
        key = date.isoformat()
        cell_id, raw = parser.cells[key]
        if raw is not None:
            if not re.fullmatch(r"[0-9]+", raw):
                raise ValueError("Invalid count: " + key)
            count = int(raw)
        else:
            label = parser.labels.get(cell_id, "").strip()
            match = re.match(r"^(No|[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+) contributions?\b", label, re.I)
            if not match:
                raise ValueError("Unrecognized contribution label: " + key)
            count = 0 if match[1].lower() == "no" else int(match[1].replace(",", ""))
        if count < 0 or count > 1000000:
            raise ValueError("Invalid count: " + key)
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

def fetch_year(dates):
    span = f"{dates[0]} through {dates[-1]}"
    logging.info("Requesting GitHub contributions %s", span)
    for attempt in range(3):
        try:
            return fetch_once(dates)
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            logging.warning("Calendar %s, attempt %d/3 failed: %s", span, attempt + 1, exc)
            if attempt == 2 or isinstance(exc, ValueError):
                raise
            if isinstance(exc, urllib.error.HTTPError) and exc.code not in (429, 500, 502, 503, 504):
                raise
        time.sleep(2 ** (attempt + 1))


def fetch(dates):
    """GitHub can return only the end year for a cross-year query."""
    counts = {}
    for _, days in groupby(sorted(dates), key=lambda day: day.year):
        counts.update(fetch_year(list(days)))
    if counts.keys() != set(dates) or len(counts) != len(dates):
        raise ValueError("Merged calendar does not match requested dates")
    return counts


def activity_dates(now):
    """Select dates using Cambodia local midnight; preserve source day buckets."""
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Timezone-aware timestamp required")
    end = now.astimezone(LOCAL_ZONE).date() - dt.timedelta(days=1)
    return [end - dt.timedelta(days=i) for i in range(DAYS-1, -1, -1)]


def activity_metrics(values):
    return sum(values), sum(n > 0 for n in values), max(values, default=0)


def trace_style(coords):
    """Animate only a decorative overlay along the exact plotted polyline."""
    points = [tuple(map(float, pair.split(","))) for pair in coords.split()]
    length = math.ceil(sum(math.hypot(b[0] - a[0], b[1] - a[1])
                           for a, b in zip(points, points[1:])))
    gap = length + 100
    return (
        '<style>.flow{opacity:0;stroke-dasharray:50 ' + str(gap) +
        ';animation:travel 12s linear infinite}'
        '@keyframes travel{0%{stroke-dashoffset:50;opacity:0}'
        '5%,95%{opacity:1}100%{stroke-dashoffset:-' + str(length) +
        ';opacity:0}}'
        '@media(prefers-color-scheme:light){.flow.core{stroke:#0369a1}.flow.halo{stroke:#0891b2}}'
        '@media(prefers-reduced-motion:reduce){.flow{animation:none;opacity:0}}</style>'
    )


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
    total, active, peak = activity_metrics(values)
    summary = f"{total:,} contributions · {dates[0].isoformat()} to {dates[-1].isoformat()}"
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="440" viewBox="0 0 1000 440" role="img" aria-labelledby="title desc">',
        '<title id="title">GitHub activity — 31 calendar dates selected in Cambodia time</title>',
        '<desc id="desc">' + html.escape(summary) + '</desc>',
        '<defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#38bdf8" stop-opacity=".35"/><stop offset="1" stop-color="#38bdf8" stop-opacity=".02"/></linearGradient></defs>',
        trace_style(coords),
        '<style>.bg{fill:#0b1420;stroke:#304357}.metric{fill:#101b29;stroke:#304357}.fg{fill:#f8fafc}.muted{fill:#cbd5e1}.value{fill:#67e8f9}.grid{stroke:#334155}.point{fill:#2dd4bf}.source{fill:#94a3b8}.day-off{fill:#1e293b;stroke:#334155}.day-on{fill:#0e7490;stroke:#38bdf8}.pulse{animation:pulse 7s ease-in-out infinite}@keyframes pulse{0%,100%{opacity:.85}50%{opacity:.35}}@media(prefers-color-scheme:light){.bg{fill:#f8fafc;stroke:#cbd5e1}.metric{fill:#fff;stroke:#cbd5e1}.fg{fill:#0f172a}.muted{fill:#475569}.value{fill:#0369a1}.grid{stroke:#94a3b8}.point{fill:#0f766e}.source{fill:#475569}.day-off{fill:#e2e8f0;stroke:#cbd5e1}.day-on{fill:#0891b2;stroke:#0e7490}polyline.series{stroke:#0369a1}}@media(prefers-reduced-motion:reduce){.pulse{animation:none}}</style><rect class="bg" x=".5" y=".5" width="999" height="439" rx="16"/>',
        '<g font-family="system-ui,sans-serif"><text class="fg" x="30" y="32" font-size="23" font-weight="700">Contribution activity</text><text class="source" x="970" y="30" text-anchor="end" font-size="12" font-weight="600">31 DAYS · ICT (UTC+7)</text><text class="muted" x="30" y="51" font-size="14">' + html.escape(f"{dates[0].isoformat()} — {dates[-1].isoformat()}") + '</text></g>',
        '<g transform="translate(0 128)" font-family="system-ui,sans-serif" class="muted"><text x="30" y="36" font-size="17" font-weight="600" class="fg">Daily contributions</text>',
    ]
    for i, (label, value) in enumerate((("CONTRIBUTIONS", f"{total:,}"), ("ACTIVE DAYS", f"{active}/31"), ("PEAK DAY", f"{peak:,}"))):
        mx = 30 + i * 318
        parts.append(f'<g class="metric{i}" font-family="system-ui,sans-serif" transform="translate({mx} -68)"><rect class="metric" width="304" height="62" rx="9"/><text class="muted" x="14" y="20" font-size="13">{label}</text><text class="value" x="14" y="46" font-size="25" font-weight="bold">{value}</text></g>')
    for i in range(5):
        val = maximum * i // 4
        yy = y(val)
        parts.append(f'<path class="grid" d="M70 {yy:.2f}H960" stroke="#334155" stroke-dasharray="3 5"/><text x="58" y="{yy+4:.2f}" text-anchor="end" font-size="13">{val}</text>')
    parts.append(f'<polygon class="series" points="70,214 {coords} 960,214" fill="url(#area)"/>')
    parts.append(f'<polyline class="series" points="{coords}" fill="none" stroke="#38bdf8" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>')
    parts.append(f'<polyline class="flow halo" points="{coords}" fill="none" stroke="#38bdf8" stroke-opacity=".2" stroke-width="8" stroke-linejoin="round" stroke-linecap="round"/>')
    parts.append(f'<polyline class="flow core" points="{coords}" fill="none" stroke="#e0f2fe" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>')
    for i, n in enumerate(values):
        parts.append(f'<circle cx="{x(i):.2f}" cy="{y(n):.2f}" r="3" class="point" fill="#2dd4bf"><title>{dates[i].isoformat()}: {n}</title></circle>')
    for i in (0, 7, 14, 21, 30):
        parts.append(f'<text x="{x(i):.2f}" y="240" text-anchor="middle" font-size="13">{dates[i].strftime("%b %d")}</text>')
    parts.append('<text x="70" y="260" font-size="12" font-weight="600" class="source">DAILY PRESENCE</text><text x="960" y="260" text-anchor="end" font-size="12" class="source">Filled = contribution day</text>')
    for i, (date, n) in enumerate(zip(dates, values)):
        state = "day-on" if n > 0 else "day-off"
        parts.append(f'<rect class="{state}" x="{70 + i * 890 / 31:.2f}" y="268" width="24" height="9" rx="3" stroke-width=".7"><title>Daily presence: {date.isoformat()}: {n}</title></rect>')
    parts.append('<text x="970" y="298" text-anchor="end" font-size="12" class="source">GITHUB PUBLIC CALENDAR · ICT DATE WINDOW</text></g>')
    parts.append(f'<circle class="pulse" transform="translate(0 128)" cx="{x(30):.2f}" cy="{y(values[-1]):.2f}" r="6" fill="none" stroke="#0891b2"/></svg>')
    return "\n".join(parts) + "\n"

def main():
    dates = activity_dates(dt.datetime.now(dt.timezone.utc))
    svg = render(fetch(dates))
    validate(svg.encode("utf-8"))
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
    logging.basicConfig(level=logging.INFO)
    main()
