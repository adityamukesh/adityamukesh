#!/usr/bin/env python3
"""Use the same public contribution calendar visitors see on GitHub."""
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from design3d import INK, MUTED, SOFT, THIRD, Canvas, iso_cube, mix, slab
from versioning import stamp_file

ROOT = Path(__file__).resolve().parents[1]


class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.counts = {}
        self.target = None
        self.text = ''
        self.heading = False
        self.heading_text = ''

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'td' and 'data-date' in attrs:
            self.cells[attrs['id']] = attrs['data-date']
        if tag == 'tool-tip':
            self.target = attrs.get('for')
            self.text = ''
        if tag == 'h2' and attrs.get('id') == 'js-contribution-activity-description':
            self.heading = True

    def handle_data(self, data):
        if self.target:
            self.text += data
        if self.heading:
            self.heading_text += data

    def handle_endtag(self, tag):
        if tag == 'tool-tip' and self.target:
            match = re.match(r'(No|[\d,]+) contributions? on ', self.text.strip())
            if match and self.target in self.cells:
                self.counts[self.cells[self.target]] = 0 if match[1] == 'No' else int(match[1].replace(',', ''))
            self.target = None
        if tag == 'h2':
            self.heading = False


def parse_calendar(page):
    parser = CalendarParser()
    parser.feed(page)
    match = re.search(r'([\d,]+)\s+contributions?\s+in the last year', parser.heading_text)
    if not match or len(parser.counts) < 365 or len(parser.cells) != len(parser.counts):
        raise ValueError('Incomplete or changed GitHub calendar; preserving previous card')
    days = sorted((date.fromisoformat(d), n) for d, n in parser.counts.items())
    if any(b[0] - a[0] != timedelta(days=1) for a, b in zip(days, days[1:])):
        raise ValueError('Calendar has gaps')
    return int(match[1].replace(',', '')), days


def streaks(days):
    longest = running = 0
    for _, count in days:
        running = running + 1 if count else 0
        longest = max(longest, running)
    tail = days if days[-1][1] else days[:-1]
    current = 0
    for _, count in reversed(tail):
        if not count:
            break
        current += 1
    return current, longest


def tile(title, value, label, accent, notes):
    c = Canvas(THIRD, 184, title)
    slab(c, 10, 6, 254, 150, accent, r=16, depth=8)
    c.add(iso_cube(240, 27, 7, mix(accent, '#0b1020', .25), top=accent))
    big = isinstance(value, int)
    c.text(28, 76 if big else 70, str(value), 44 if big else 27, accent, weight=750, spacing=-.8)
    c.text(28, 102, label, 10.5, INK, weight=600, spacing=1)
    for i, line in enumerate(notes):
        c.text(28, 128 + i * 15, line, 10.5, SOFT if i == 0 else MUTED)
    return c.render()


def render(total, days, stamp):
    """Three raised tiles keyed by path. The yearly total is not drawn: the
    first tile links to GitHub's own live count instead."""
    current, longest = streaks(days)
    return {
        'assets/generated/activity-total.svg': tile(
            'Live contribution total on GitHub', 'View live ↗', 'TOTAL ON GITHUB', '#7cb6ff',
            ['Opens GitHub’s own count of', 'contributions in the last year']),
        'assets/generated/activity-streak.svg': tile(
            f'Current streak: {current} days', current, 'CURRENT STREAK · DAYS', '#4ade80',
            [f'Checked {stamp}', 'Hourly · GitHub may cache counts']),
        'assets/generated/activity-longest.svg': tile(
            f'Longest streak in window: {longest} days', longest, 'LONGEST IN WINDOW · DAYS', '#c084fc',
            [f'{days[0][0]} → {days[-1][0]}', 'GitHub public calendar window']),
    }


def hide_3d_total():
    for path in (ROOT / 'profile-3d-contrib').glob('*.svg'):
        original = path.read_text()
        # Remove only the adjacent numeric total and its label; keep the graph.
        updated = re.sub(r'<text\b[^>]*>[\d,]+</text><text\b[^>]*>contributions</text>', '', original)
        if updated != original:
            path.write_text(updated)


def main():
    page = subprocess.run(['curl', '--fail', '--silent', '--show-error', '--retry', '2', '--max-time', '30',
                           'https://github.com/users/adityamukesh/contributions'], check=True, capture_output=True, text=True).stdout
    total, days = parse_calendar(page)
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    for path, svg in render(total, days, stamp).items():
        (ROOT / path).write_text(svg)
    print(f'Public GitHub calendar: {total} contributions; window ending {days[-1][0]}')
    hide_3d_total()
    stamp_file(ROOT)


if __name__ == '__main__':
    main()
