#!/usr/bin/env python3
"""Render the hand-made profile visuals in the shared 3D style.

Edit the copy below and run `python3 scripts/render_design.py`. It rewrites
the header, the contribution flow, the section bars (each with a phone version), the "behind the work"
tiles, the connect banner and the divider under assets/. Data-driven cards
(statistics, merges, scores, activity) come from the update_* scripts, and
the project cards from project_cards.py.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from design3d import (AMBER, BLUE, CYAN, FULL, INDIGO, INK, MESHERY, MINT, MUTED, PINK, SKY, SOFT, TEAL,
                      THIRD, VIOLET, Canvas, chip_width, chips, iso_cluster, iso_column, iso_cube,
                      keycap, mix, num, rule, slab)

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = [('Kubernetes', BLUE), ('OpenTelemetry', AMBER), ('Valkey', TEAL), ('Meshery', MESHERY),
            ('KubeVirt', SKY)]
RAINBOW = ['#22d3ee', '#38bdf8', '#818cf8', '#a78bfa', '#c084fc', '#f472b6', '#fb7185']

# Decorative isometric "contribution city" in the header, taller towards the
# back so every block stays visible; not data.
CITY = [[3, 5, 4, 6, 5, 3],
        [4, 3, 5, 4, 3, 4],
        [2, 4, 3, 4, 2, 3],
        [3, 2, 3, 2, 3, 1],
        [1, 2, 1, 2, 1, 2],
        [2, 1, 0, 1, 2, 1]]
LEVELS = ['#0e7490', '#0891b2', '#22d3ee', '#38bdf8', '#818cf8', '#a78bfa', '#c084fc']

SECTIONS = [
    ('section-contributions', '01', 'Open-source contributions', VIOLET),
    ('section-selected-work', '02', 'Selected projects', INDIGO),
    ('section-initiatives', '03', 'What I’m building', SKY),
    ('section-engineering', '04', 'Engineering toolkit', CYAN),
    ('section-competitive', '05', 'Problem solving', AMBER),
    ('section-activity', '06', 'Contribution activity', MINT),
    ('section-elsewhere', '07', 'Let’s connect', PINK),
]

FLOW = [('Understand', 'Read the code, reproduce', CYAN), ('Build', 'Small, focused change', INDIGO),
        ('Verify', 'Tests and edge cases', AMBER), ('Contribute', 'Review, iterate, merge', MINT)]

FOCUS = [('focus-open-source', 'Open-source systems', ['Performance, correctness', 'and regression testing.'], CYAN),
         ('focus-full-stack', 'Full-stack applications', ['APIs, product interfaces', 'and thoughtful user flows.'], VIOLET),
         ('focus-algorithms', 'Algorithms & practice', ['Data structures, graphs', 'and problem solving.'], MINT)]

SKILLS = [('skills-languages', 'Languages', [['C++', 'Python', 'SQL'], ['JavaScript', 'TypeScript']], CYAN),
          ('skills-web', 'Web & backend', [['React', 'Node.js', 'Express'], ['REST APIs', 'HTML', 'CSS'], ['Tailwind CSS']], VIOLET),
          ('skills-data', 'Data & tools', [['MongoDB', 'PostgreSQL'], ['Git', 'GitHub', 'Linux'], ['Postman', 'VS Code']], MINT)]

APPROACH = [('approach-understand', 'Understand the problem', ['Follow the existing architecture.', 'Make the smallest useful change.'], CYAN),
            ('approach-prove', 'Prove the behavior', ['Reproduce issues and test fixes.', 'Check edge cases and regressions.'], VIOLET),
            ('approach-maintain', 'Make it maintainable', ['Keep changes focused.', 'Document decisions and limitations.'], MINT)]

ICONS = {
    'Understand': '<circle r="9" fill="none"/><path d="M0-5V1M0 5V6" stroke-width="2.2"/>',
    'Build': '<path d="M-7-6L-13 0L-7 6M7-6L13 0L7 6M3-10L-3 10" fill="none"/>',
    'Verify': '<path d="M-6-10H6M-3-10V-2L-10 9Q-11 12-7 12H7Q11 12 10 9L3-2V-10M-5 4H5" fill="none"/>',
    'Contribute': '<path d="M-5-8V9M7-8V-4Q7 3-5 3" fill="none"/><g fill="#141d31"><circle cx="-5" cy="-9" r="3"/>'
                  '<circle cx="7" cy="-9" r="3"/><circle cx="-5" cy="10" r="3"/></g>',
}


def rainbow_edge(c):
    c.defs.append('<linearGradient id="rim" x2="1">' + ''.join(
        f'<stop offset="{num(i / (len(RAINBOW) - 1))}" stop-color="{mix(col, "#05070d", .35)}"/>'
        for i, col in enumerate(RAINBOW)) + '</linearGradient>')
    return 'url(#rim)'


def extruded_name(c, x, y, size, lines, *, depth=7, spacing=-2, leading=1.06):
    """3D extruded headline: stacked offset copies under a lit face. Each line
    is (text, accent suffix)."""
    c.defs.append('<linearGradient id="ink" x2="0" y2="1"><stop stop-color="#ffffff"/>'
                  '<stop offset="1" stop-color="#c7d2fe"/></linearGradient>')
    for row, (line, suffix) in enumerate(lines):
        base = y + row * size * leading
        layers = []
        for i in range(depth, 0, -1):
            color = mix('#4f46e5', '#151338', i / depth)
            layers.append(f'<text x="{num(x + i * .8)}" y="{num(base + i)}" font-size="{size}" font-weight="800" '
                          f'letter-spacing="{spacing}" fill="{color}">{line}{suffix}</text>')
        c.add('<g class="layer" aria-hidden="true">' + ''.join(layers) + '</g>')
        c.add(f'<text x="{num(x)}" y="{num(base)}" font-size="{size}" font-weight="800" letter-spacing="{spacing}" '
              f'fill="url(#ink)">{line}<tspan fill="{CYAN}">{suffix}</tspan></text>')


def city(c, ox, oy, a, heights, unit, *, floaters=()):
    """Isometric board of columns. (ox, oy) is the centre of cell (0, 0)."""
    n = len(heights)
    b = a * .577
    pts = lambda *p: ' '.join(f'{num(px)},{num(py)}' for px, py in p)
    top, right = (ox, oy - b), (ox + n * a, oy + (n - 1) * b)
    bottom, left = (ox, oy + (2 * n - 1) * b), (ox - n * a, oy + (n - 1) * b)
    t = 12
    c.add(f'<polygon points="{pts(left, bottom, (bottom[0], bottom[1] + t), (left[0], left[1] + t))}" fill="#1b2340"/>',
          f'<polygon points="{pts(bottom, right, (right[0], right[1] + t), (bottom[0], bottom[1] + t))}" fill="#10162a"/>',
          f'<polygon points="{pts(top, right, bottom, left)}" fill="#18213a" stroke="#34436a" stroke-width=".8"/>')
    cells = sorted(((i + j, i, j) for i in range(n) for j in range(n)))
    for _, i, j in cells:
        h = heights[j][i]
        cx, cy = ox + (i - j) * a, oy + (i + j) * b
        if h == 0:
            c.add(iso_column(cx, cy, a * .86, 2, '#26314f', top='#2c3a5c'))
            continue
        color = LEVELS[min(h, len(LEVELS) - 1)]
        c.add(iso_column(cx, cy, a * .86, h * unit, mix(color, '#0b1020', .3), top=mix(color, '#ffffff', .18)))
    for k, (i, j, lift, color) in enumerate(floaters):
        cx, cy = ox + (i - j) * a, oy + (i + j) * b
        h = heights[j][i] * unit
        c.add(f'<g class="float f{k}">{iso_cube(cx, cy - h - lift, a * .55, mix(color, "#0b1020", .25), top=color)}</g>')
    c.motion('.float{animation:float 5s ease-in-out infinite}.f1{animation-delay:-2.5s}'
             '@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}')


def cursor(c, x, y, w=7, h=13):
    c.motion('.cursor{animation:blink 1.4s steps(2,end) infinite}@keyframes blink{50%{opacity:0}}')
    c.add(f'<rect class="cursor" x="{num(x)}" y="{num(y)}" width="{w}" height="{h}" rx="1" fill="{CYAN}"/>')


TITLE = 'Aditya Mukesh — Building useful software, in the open.'
DESC = ('Open-source contributor focused on performance, reliability and developer tooling. Merged work in '
        'Kubernetes, OpenTelemetry, Valkey, Meshery and KubeVirt. The isometric blocks are decorative.')


def header():
    c = Canvas(FULL, 364, TITLE, DESC)
    slab(c, 10, 8, 810, 318, INDIGO, r=22, depth=12, edge=rainbow_edge(c), face=('#151f38', '#070b16'),
         glow=.18, sheen=True)
    c.defs.append('<radialGradient id="halo"><stop stop-color="#6366f1" stop-opacity=".26"/>'
                  '<stop offset="1" stop-color="#6366f1" stop-opacity="0"/></radialGradient>')
    c.defs.append('<clipPath id="face"><rect x="10" y="8" width="810" height="318" rx="22"/></clipPath>')
    c.add('<ellipse cx="690" cy="170" rx="210" ry="150" fill="url(#halo)" clip-path="url(#face)"/>')
    c.text(38, 48, 'ADITYAMUKESH / OPEN-SOURCE ENGINEERING', 11, CYAN, mono=True, spacing=2.4)
    extruded_name(c, 36, 124, 66, [('Aditya Mukesh', '.')], depth=7, spacing=-2.2)
    c.text(38, 170, 'Building useful software, in the open.', 24, '#e6ebf5', weight=500, spacing=-.4)
    c.text(38, 200, 'Performance. Reliability. Developer tooling.', 14.5, SOFT)
    rule(c, 38, 528, 224)
    c.text(38, 252, '$ git log --merged', 12, CYAN, mono=True)
    cursor(c, 172, 242)
    x = 38
    for label, accent in PROJECTS:
        w = chip_width(label, 13, pad=12)
        keycap(c, x, 266, w, 30, accent, label, size=13, weight=600, depth=5)
        x += w + 10
    city(c, 690, 150, 16, CITY, 11, floaters=[(1, 0, 26, PINK), (4, 3, 34, CYAN)])
    return c.render()


def header_mobile():
    c = Canvas(400, 458, TITLE, DESC)
    slab(c, 10, 8, 380, 418, INDIGO, r=20, depth=10, edge=rainbow_edge(c), face=('#151f38', '#070b16'), glow=.18)
    c.text(30, 42, 'ADITYAMUKESH / OPEN-SOURCE ENGINEERING', 9.5, CYAN, mono=True, spacing=1.4)
    city(c, 334, 88, 12, [row[1:5] for row in CITY[1:5]], 7, floaters=[(2, 1, 16, PINK)])
    extruded_name(c, 28, 118, 56, [('Aditya', ''), ('Mukesh', '.')], depth=6, spacing=-1.8)
    c.text(30, 220, 'Building useful software,', 21, '#e6ebf5', weight=500, spacing=-.3)
    c.text(30, 246, 'in the open.', 21, '#e6ebf5', weight=500, spacing=-.3)
    c.text(30, 276, 'Performance. Reliability. Developer tooling.', 13.5, SOFT)
    rule(c, 30, 370, 296)
    c.text(30, 322, '$ git log --merged', 11.5, CYAN, mono=True)
    cursor(c, 160, 312, 6, 12)
    rows = [PROJECTS[:3], PROJECTS[3:]]
    for r, row in enumerate(rows):
        x = 30
        for label, accent in row:
            w = chip_width(label, 12.5, pad=11)
            keycap(c, x, 336 + r * 42, w, 28, accent, label, size=12.5, weight=600, depth=4)
            x += w + 9
    return c.render()


def flow_icon(c, x, y, label, accent):
    c.add(f'<g transform="translate({num(x)} {num(y)})" stroke="{accent}" stroke-width="1.7" '
          f'stroke-linecap="round" stroke-linejoin="round">{ICONS[label]}</g>')


FLOW_DESC = ('The contribution process: understand an issue, write a focused change, verify it with tests, '
             'and collaborate toward a merge. Animation is decorative, not live status.')


def flow():
    c = Canvas(FULL, 212, 'From issue to impact', FLOW_DESC)
    slab(c, 10, 8, 810, 172, CYAN, r=18, depth=9, edge=rainbow_edge(c), face=('#17213a', '#0b1222'), glow=.12)
    c.text(34, 38, 'FROM ISSUE TO IMPACT', 11, '#9fb0c8', mono=True, spacing=2)
    c.text(796, 38, 'SMALL CHANGES. REAL PROGRESS.', 11, MUTED, mono=True, spacing=1, anchor='end')
    xs = [124, 318, 512, 706]
    c.defs.append('<linearGradient id="track" x2="1">' + ''.join(
        f'<stop offset="{num(i / 3)}" stop-color="{col}"/>' for i, (_, _, col) in enumerate(FLOW)) + '</linearGradient>')
    c.add('<rect x="124" y="88" width="582" height="9" rx="4.5" fill="#070b16"/>',
          '<rect x="124" y="83" width="582" height="9" rx="4.5" fill="#1c2742"/>',
          '<rect x="124" y="83" width="582" height="9" rx="4.5" fill="url(#track)" fill-opacity=".35"/>')
    c.motion('.packet{animation:travel 7s ease-in-out infinite;opacity:0}.late{animation-delay:-3.5s}'
             '@keyframes travel{0%{transform:translateX(0);opacity:0}10%,90%{opacity:.95}'
             '100%{transform:translateX(582px);opacity:0}}')
    c.add('<circle class="packet" cx="124" cy="87.5" r="3.2" fill="#e0f2fe"/>',
          '<circle class="packet late" cx="124" cy="87.5" r="3.2" fill="#ede9fe"/>')
    for i, (x, (label, sub, accent)) in enumerate(zip(xs, FLOW)):
        keycap(c, x - 28, 58, 56, 56, accent, depth=7, r=14, lit=.74)
        flow_icon(c, x, 86, label, accent)
        c.text(x, 144, label, 15, INK, weight=650, anchor='middle')
        c.text(x, 164, sub, 12, SOFT, anchor='middle')
        c.text(x + 34, 64, f'0{i + 1}', 10, accent, mono=True, weight=600)
    return c.render()


def flow_mobile():
    c = Canvas(400, 356, 'From issue to impact', FLOW_DESC)
    slab(c, 10, 8, 380, 316, CYAN, r=18, depth=9, edge=rainbow_edge(c), face=('#17213a', '#0b1222'), glow=.12)
    c.text(30, 40, 'FROM ISSUE TO IMPACT', 10.5, '#9fb0c8', mono=True, spacing=1.8)
    ys = [94, 158, 222, 286]
    c.add('<rect x="53" y="94" width="8" height="192" rx="4" fill="#1c2742"/>')
    c.motion('.drop{animation:drop 7s ease-in-out infinite;opacity:0}'
             '@keyframes drop{0%{transform:translateY(0);opacity:0}10%,90%{opacity:.95}'
             '100%{transform:translateY(192px);opacity:0}}')
    c.add('<circle class="drop" cx="57" cy="94" r="3" fill="#e0f2fe"/>')
    for i, (y, (label, sub, accent)) in enumerate(zip(ys, FLOW)):
        keycap(c, 34, y - 24, 46, 46, accent, depth=6, r=12, lit=.74)
        c.add(f'<g transform="translate(57 {num(y - 1)}) scale(.85)" stroke="{accent}" stroke-width="1.9" '
              f'stroke-linecap="round" stroke-linejoin="round">{ICONS[label]}</g>')
        c.text(100, y - 4, f'0{i + 1}', 10, accent, mono=True, weight=600)
        c.text(124, y - 4, label, 16, INK, weight=650)
        c.text(100, y + 16, sub, 12.5, SOFT)
    return c.render()


def section(number, title, accent):
    c = Canvas(FULL, 92, title)
    slab(c, 10, 8, 810, 58, accent, r=14, depth=7, glow=.2)
    keycap(c, 24, 18, 40, 36, accent, number, size=14, weight=700, mono=True, depth=4, r=9, lit=.72,
           fill=mix(accent, '#ffffff', .4))
    c.text(80, 46, title, 25, INK, weight=700, spacing=-.3)
    for i in range(5):
        c.add(f'<circle cx="{num(680 + i * 14)}" cy="37" r="2" fill="{accent}" fill-opacity="{num(.18 + i * .12)}"/>')
    c.add(iso_cluster(782, 30, 8.5, [mix(accent, '#0b1020', .45), mix(accent, '#0b1020', .2), accent,
                                      mix(accent, '#ffffff', .15)]))
    return c.render()


def section_mobile(number, title, accent):
    c = Canvas(400, 84, title)
    slab(c, 10, 8, 380, 52, accent, r=13, depth=6, glow=.2)
    keycap(c, 22, 18, 36, 30, accent, number, size=13, weight=700, mono=True, depth=3, r=8, lit=.72,
           fill=mix(accent, '#ffffff', .4))
    c.text(72, 42, title, 20, INK, weight=700, spacing=-.3)
    return c.render()


def tile(title, accent, height):
    c = Canvas(THIRD, height, title)
    slab(c, 10, 6, 254, height - 34, accent, r=16, depth=8)
    return c


def focus_tile(title, lines, accent):
    c = tile(title, accent, 176)
    c.add(iso_cube(42, 32, 11, mix(accent, '#0b1020', .25), top=accent))
    c.text(244, 40, 'FOCUS', 10, MUTED, mono=True, spacing=1.6, anchor='end')
    c.text(28, 86, title, 17, INK, weight=650)
    for i, line in enumerate(lines):
        c.text(28, 112 + i * 20, line, 13, SOFT)
    return c.render()


def skills_tile(index, title, rows, accent):
    c = tile(f'{title}: ' + ', '.join(sum(rows, [])), accent, 214)
    keycap(c, 26, 22, 34, 26, accent, f'0{index}', size=11.5, weight=700, mono=True, depth=3, r=7, lit=.72)
    c.text(72, 41, title, 18, INK, weight=650)
    y = 66
    for row in rows:
        y = chips(c, 26, y, row, accent, size=12, h=26, gap=8, depth=4) + 10
    return c.render()


def approach_tile(index, title, lines, accent):
    c = tile(title, accent, 172)
    c.add(f'<rect x="28" y="26" width="22" height="4" rx="2" fill="{accent}"/>')
    c.text(244, 38, f'0{index}', 20, mix(accent, '#1a2540', .55), weight=800, anchor='end', mono=True)
    c.text(28, 66, title, 16.5, accent, weight=650)
    for i, line in enumerate(lines):
        c.text(28, 98 + i * 21, line, 12.5, SOFT)
    return c.render()


def connect():
    c = Canvas(FULL, 178, 'Connect with Aditya Mukesh on LinkedIn')
    slab(c, 10, 8, 810, 138, VIOLET, r=20, depth=10, edge=rainbow_edge(c), face=('#18223c', '#0a101e'), glow=.16,
         sheen=True)
    c.text(40, 64, 'Good software is a team effort.', 28, INK, weight=750, spacing=-.5)
    c.text(40, 96, 'Explore the work. Read the code. Start a conversation.', 15, SOFT)
    c.text(40, 126, 'ADITYA MUKESH', 11, CYAN, mono=True, weight=600, spacing=2)
    keycap(c, 596, 54, 196, 46, VIOLET, 'LET’S CONNECT  ↗', size=13, weight=700, depth=7, r=12, spacing=1.2,
           lit=.66, fill='#ede9fe')
    c.add(iso_cluster(548, 70, 8, [mix(PINK, '#0b1020', .4), mix(VIOLET, '#0b1020', .2), CYAN, PINK]))
    return c.render()


def connect_mobile():
    c = Canvas(400, 248, 'Connect with Aditya Mukesh on LinkedIn')
    slab(c, 10, 8, 380, 208, VIOLET, r=20, depth=10, edge=rainbow_edge(c), face=('#18223c', '#0a101e'), glow=.16)
    c.text(30, 56, 'Good software is', 26, INK, weight=750, spacing=-.5)
    c.text(30, 88, 'a team effort.', 26, INK, weight=750, spacing=-.5)
    c.text(30, 120, 'Explore the work. Read the code.', 14, SOFT)
    c.text(30, 140, 'Start a conversation.', 14, SOFT)
    keycap(c, 30, 158, 186, 38, VIOLET, 'LET’S CONNECT  ↗', size=12.5, weight=700, depth=6, r=11, spacing=1.1,
           lit=.66, fill='#ede9fe')
    c.add(iso_cluster(334, 46, 9, [mix(PINK, '#0b1020', .4), mix(VIOLET, '#0b1020', .2), CYAN, PINK]))
    return c.render()


def divider():
    c = Canvas(FULL, 30, 'Divider')
    c.defs.append('<linearGradient id="fade" x1="40" x2="790" gradientUnits="userSpaceOnUse"><stop stop-color="#818cf8" stop-opacity="0"/>'
                  '<stop offset=".5" stop-color="#818cf8"/><stop offset="1" stop-color="#818cf8" stop-opacity="0"/></linearGradient>')
    c.add('<path d="M40 17H370M460 17H790" stroke="url(#fade)" stroke-width="1.2"/>')
    c.add(iso_cluster(415, 9, 6, ['#4338ca', '#22d3ee', '#a78bfa', '#f472b6']))
    return c.render()


def outputs():
    files = {'header.svg': header(), 'header-mobile.svg': header_mobile(),
             'contribution-flow.svg': flow(), 'contribution-flow-mobile.svg': flow_mobile(),
             'connect.svg': connect(), 'connect-mobile.svg': connect_mobile(), 'divider.svg': divider()}
    for name, number, title, accent in SECTIONS:
        files[f'{name}.svg'] = section(number, title, accent)
        files[f'{name}-mobile.svg'] = section_mobile(number, title, accent)
    for name, title, lines, accent in FOCUS:
        files[f'{name}.svg'] = focus_tile(title, lines, accent)
    for i, (name, title, rows, accent) in enumerate(SKILLS, 1):
        files[f'{name}.svg'] = skills_tile(i, title, rows, accent)
    for i, (name, title, lines, accent) in enumerate(APPROACH, 1):
        files[f'{name}.svg'] = approach_tile(i, title, lines, accent)
    return files


if __name__ == '__main__':
    for name, svg in outputs().items():
        (ROOT / 'assets' / name).write_text(svg)
        print('assets/' + name)
