#!/usr/bin/env python3
"""Shared drawing kit for the profile's 3D look.

Every card is a dark slab: a lit top face, an extruded edge in the card's
accent colour and a soft ground shadow, so it reads on GitHub's light and
dark themes alike. GitHub serves these SVGs as images through camo, so they
use system fonts and inline CSS only. Motion is decorative and stops under
prefers-reduced-motion.

Tile widths fit GitHub's 846 px README column with the 4 px gap between
inline images: 830 (full), 413 (two per row), 274 (three) and 204 (four).
On a phone the column is about 290 px, so tiles stack and stay legible.
"""
from html import escape

FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

INK = '#f3f6fb'     # headings and values
SOFT = '#b9c5d8'    # body text
MUTED = '#91a0b7'   # captions; still above 5:1 on the face
RULE = '#2b3a55'

FULL, HALF, THIRD, QUARTER = 830, 413, 274, 204

VIOLET, INDIGO, SKY, CYAN = '#c4b5fd', '#a5b4fc', '#7dd3fc', '#67e8f9'
TEAL, MINT, AMBER, ORANGE = '#5eead4', '#6ee7b7', '#fcd34d', '#fdba74'
PINK, BLUE, GREEN = '#f9a8d4', '#93c5fd', '#86efac'
MESHERY = '#3ddbc4'

# Approximate Helvetica advance widths (1/1000 em); SF and Segoe UI run a
# little wider, so callers keep slack and the render check has the final say.
_WIDTHS = dict(zip(
    'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,:;-+/&#()\'’·↗→',
    [556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556,
     556, 333, 500, 278, 556, 500, 722, 500, 500, 500,
     667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667,
     778, 722, 667, 611, 722, 667, 944, 667, 667, 611] + [556] * 10 +
    [278, 278, 278, 278, 278, 333, 584, 278, 667, 556, 333, 333, 191, 222, 333, 1000, 1000]))


def text_width(text, size, bold=False, mono=False, spacing=0):
    if mono:
        return len(text) * (size * .6 + spacing)
    em = sum(_WIDTHS.get(ch, 600) for ch in text) / 1000
    return em * size * (1.12 if bold else 1.05) + spacing * len(text)


def _pieces(word, fits):
    """Split a token too long for one line after '-', '/', '(' or ':'."""
    if fits(word):
        return [word]
    parts, cur = [], ''
    for ch in word:
        cur += ch
        if ch in '-/(:' and len(cur) > 1:
            parts.append(cur)
            cur = ''
    parts.append(cur)
    out, line = [], ''
    for part in filter(None, parts):
        if line and not fits(line + part):
            out.append(line)
            line = part
        else:
            line += part
    return out + [line]


def wrap(text, size, width, bold=False, max_lines=2):
    """Greedy word wrap by estimated pixel width, with 10% slack for wider
    fallback fonts (DejaVu Sans on Linux); ellipsis on overflow."""
    fits = lambda s: text_width(s, size, bold) * 1.1 <= width
    lines, line = [], ''
    for word in text.split():
        for i, piece in enumerate(_pieces(word, fits)):
            joiner = ' ' if i == 0 and line else ''
            trial = line + joiner + piece
            if line and not fits(trial):
                lines.append(line)
                line = piece
            else:
                line = trial
    lines.append(line)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and not fits(last + '…'):
            last = last.rsplit(' ', 1)[0] if ' ' in last else last[:-1]
        lines[-1] = last.rstrip(' ,;:·') + '…'
    return lines


def mix(a, b, t):
    """Blend two #rrggbb colours; t=0 gives a, t=1 gives b."""
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return '#' + ''.join(f'{round(x + (y - x) * t):02x}' for x, y in zip(pa, pb))


def num(value):
    return f'{value:.2f}'.rstrip('0').rstrip('.')


class Canvas:
    """Collects defs, CSS and drawing parts for one SVG document."""

    def __init__(self, width, height, title, desc=None):
        self.width, self.height = width, height
        self.title, self.desc = title, desc
        self.defs, self.parts, self.css = [], [], []
        self._ids = 0
        self._blur = False
        self.animated = False

    def id(self, prefix='g'):
        self._ids += 1
        return f'{prefix}{self._ids}'

    def add(self, *parts):
        self.parts.extend(parts)

    def motion(self, css):
        self.css.append(css)
        self.animated = True

    def blur(self):
        if not self._blur:
            self.defs.append(f'<filter id="soft" x="0" y="0" width="{self.width}" height="{self.height}" '
                             'filterUnits="userSpaceOnUse"><feGaussianBlur stdDeviation="6"/></filter>')
            self._blur = True
        return 'url(#soft)'

    def text(self, x, y, value, size, fill=INK, *, weight=None, anchor=None, mono=False,
             spacing=None, cls=None, raw=False):
        attrs = [f'x="{num(x)}"', f'y="{num(y)}"', f'font-size="{num(size)}"', f'fill="{fill}"']
        if weight:
            attrs.append(f'font-weight="{weight}"')
        if anchor:
            attrs.append(f'text-anchor="{anchor}"')
        if spacing:
            attrs.append(f'letter-spacing="{num(spacing)}"')
        classes = ' '.join(filter(None, ['mono' if mono else None, cls]))
        if classes:
            attrs.append(f'class="{classes}"')
        self.add(f'<text {" ".join(attrs)}>{value if raw else escape(value)}</text>')

    def render(self):
        labelled = 'title desc' if self.desc else 'title'
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" '
               f'viewBox="0 0 {self.width} {self.height}" role="img" aria-labelledby="{labelled}">',
               f'<title id="title">{escape(self.title)}</title>']
        if self.desc:
            out.append(f'<desc id="desc">{escape(self.desc)}</desc>')
        css = 'text{font-family:' + FONT + '}.mono{font-family:' + MONO + '}' + ''.join(self.css)
        if self.animated:
            css += '@media (prefers-reduced-motion:reduce){*{animation:none!important}}'
        out.append(f'<style>{css}</style>')
        if self.defs:
            out.append('<defs>' + ''.join(self.defs) + '</defs>')
        return '\n'.join(out + self.parts + ['</svg>']) + '\n'


def slab(c, x, y, w, h, accent, *, r=16, depth=8, shadow=True, edge=None,
         face=('#1e2a46', '#0d1426'), glow=.16, sheen=False):
    """An extruded card. (x, y, w, h) is the lit top face; the accent-coloured
    edge shows `depth` px below it and the ground shadow falls further down."""
    k = c.id('s')
    if shadow:
        c.add(f'<rect x="{num(x + 12)}" y="{num(y + depth + 9)}" width="{num(w - 24)}" height="{num(h - 10)}" '
              f'rx="{r}" fill="#01040b" fill-opacity=".55" filter="{c.blur()}"/>')
    if edge is None:
        c.defs.append(f'<linearGradient id="{k}e" x1="0" y1="{num(y + h - r)}" x2="0" y2="{num(y + h + depth)}" '
                      f'gradientUnits="userSpaceOnUse"><stop stop-color="{mix(accent, "#0b1020", .25)}"/>'
                      f'<stop offset="1" stop-color="{mix(accent, "#04060c", .7)}"/></linearGradient>')
        edge = f'url(#{k}e)'
    c.add(f'<rect x="{num(x)}" y="{num(y + depth)}" width="{num(w)}" height="{num(h)}" rx="{r}" fill="{edge}"/>',
          f'<path d="M{num(x + r)} {num(y + h + depth - .5)}H{num(x + w - r)}" stroke="#000" stroke-opacity=".35"/>')
    c.defs.append(f'<linearGradient id="{k}f" x2=".35" y2="1"><stop stop-color="{face[0]}"/>'
                  f'<stop offset="1" stop-color="{face[1]}"/></linearGradient>'
                  f'<radialGradient id="{k}g" cx="0" cy="0" r="1" gradientTransform="scale(.9 1.4)">'
                  f'<stop stop-color="{accent}" stop-opacity="{glow}"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/></radialGradient>'
                  f'<linearGradient id="{k}r" x2="0" y2="1"><stop stop-color="#fff" stop-opacity=".34"/>'
                  f'<stop offset=".2" stop-color="#fff" stop-opacity=".1"/><stop offset="1" stop-color="#fff" stop-opacity=".05"/></linearGradient>')
    c.add(f'<rect class="face" x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="{r}" fill="url(#{k}f)"/>',
          f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="{r}" fill="url(#{k}g)"/>')
    if sheen:
        clip = c.id('clip')
        c.defs.append(f'<clipPath id="{clip}"><rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="{r}"/></clipPath>'
                      f'<linearGradient id="{k}sh" x2="1"><stop stop-color="#fff" stop-opacity="0"/>'
                      f'<stop offset=".5" stop-color="#fff" stop-opacity=".07"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
        c.motion('.sheen{animation:sheen 9s ease-in-out infinite}'
                 f'@keyframes sheen{{0%,55%{{transform:translateX(0)}}100%{{transform:translateX({num(w + 260)}px)}}}}')
        c.add(f'<g clip-path="url(#{clip})"><path class="sheen" d="M{num(x - 200)} {num(y)}h120l-70 {num(h)}h-120z" fill="url(#{k}sh)"/></g>')
    c.add(f'<rect x="{num(x + .5)}" y="{num(y + .5)}" width="{num(w - 1)}" height="{num(h - 1)}" rx="{r - .5}" '
          f'fill="none" stroke="url(#{k}r)"/>')


def keycap(c, x, y, w, h, accent, label=None, *, depth=4, r=8, size=12, weight=600, fill=None,
           mono=False, spacing=None, lit=.8):
    """A small raised key: used for chips, badges and step icons."""
    c.add(f'<rect x="{num(x)}" y="{num(y + depth)}" width="{num(w)}" height="{num(h)}" rx="{r}" '
          f'fill="{mix(accent, "#05070d", .58)}"/>')
    k = c.id('k')
    c.defs.append(f'<linearGradient id="{k}" x2="0" y2="1"><stop stop-color="{mix(accent, "#1d273d", lit)}"/>'
                  f'<stop offset="1" stop-color="{mix(accent, "#111a2c", min(.95, lit + .08))}"/></linearGradient>')
    c.add(f'<rect class="cap" x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="{r}" fill="url(#{k})" '
          f'stroke="{accent}" stroke-opacity=".38"/>',
          f'<path d="M{num(x + r)} {num(y + 1)}H{num(x + w - r)}" stroke="#fff" stroke-opacity=".22"/>')
    if label is not None:
        c.text(x + w / 2, y + h / 2 + size * .36, label, size, fill or accent, weight=weight,
               anchor='middle', mono=mono, spacing=spacing)


def chip_width(text, size=12, pad=11, bold=False, mono=False):
    return round(text_width(text, size, bold, mono) + 2 * pad + 4)


def chips(c, x, y, labels, accent, *, size=12, h=26, gap=8, depth=4, max_x=None, row_gap=10):
    """Lay out keycap chips left to right, wrapping at max_x; returns the
    y of the next free line."""
    cx, cy = x, y
    for label in labels:
        w = chip_width(label, size)
        if max_x is not None and cx > x and cx + w > max_x:
            cx, cy = x, cy + h + depth + row_gap
        keycap(c, cx, cy, w, h, accent, label, size=size, weight=500, depth=depth)
        cx += w + gap
    return cy + h + depth


def iso_column(cx, cy, a, height, color, *, top=None, outline=None, opacity=1):
    """An isometric block whose ground diamond is centred on (cx, cy); a is
    the half-width of the diamond (its half-height is a * 0.577)."""
    b = a * .577
    t = cy - height
    top = top or mix(color, '#ffffff', .25)
    left, right = color, mix(color, '#050811', .45)
    stroke = f' stroke="{outline}" stroke-width=".6"' if outline else ''
    op = f' opacity="{opacity}"' if opacity != 1 else ''
    pts = lambda *p: ' '.join(f'{num(px)},{num(py)}' for px, py in p)
    return (f'<g{op}><polygon points="{pts((cx - a, t), (cx, t + b), (cx, cy + b), (cx - a, cy))}" fill="{left}"{stroke}/>'
            f'<polygon points="{pts((cx + a, t), (cx, t + b), (cx, cy + b), (cx + a, cy))}" fill="{right}"{stroke}/>'
            f'<polygon points="{pts((cx, t - b), (cx + a, t), (cx, t + b), (cx - a, t))}" fill="{top}"{stroke}/></g>')


def iso_cube(cx, cy, a, color, **kw):
    """A true isometric cube with its top-face centre at (cx, cy)."""
    edge = a / .866
    return iso_column(cx, cy + edge, a, edge, color, **kw)


def iso_cluster(cx, cy, a, colors):
    """A small four-cube stair used as a 3D ornament. (cx, cy) is the top-face
    centre of the back cube; drawn back to front."""
    edge = a / .866
    b = a * .577
    return (iso_cube(cx, cy, a, colors[0]) + iso_cube(cx - a, cy + b, a, colors[1]) +
            iso_cube(cx + a, cy + b, a, colors[2]) + iso_cube(cx, cy - edge, a, colors[3 % len(colors)]))


def rule(c, x1, x2, y, color=RULE):
    c.add(f'<path d="M{num(x1)} {num(y)}H{num(x2)}" stroke="{color}"/>')
