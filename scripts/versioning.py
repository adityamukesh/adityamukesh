#!/usr/bin/env python3
"""Make README images load fresh after every refresh.

GitHub serves README images from raw.githubusercontent.com. Its CDN keeps a
file for up to five minutes after a push (browsers too) and ignores query
strings, so a card rewritten at the same path could show old numbers next to
new README text. Each README link to a generated image therefore points at a
copy in assets/versioned/ whose name carries the image's content hash: a new
image gets a new URL that no cache has seen, and an unchanged image keeps its
URL.

Generators keep writing their usual files (assets/generated/*.svg and
profile-3d-contrib/*.svg). stamp_file() writes the hashed copies, points
README.md at them and removes copies nothing links to any more.
Run `python3 scripts/versioning.py` to restamp README.md by hand.
"""
import hashlib
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ('assets/generated', 'profile-3d-contrib')
VERSIONED = 'assets/versioned'
# src/srcset links to a source image or to an earlier hashed copy of one.
LINK = re.compile(r'(?<![\w-])((?:src|srcset)=")(?:%s)/([\w-]+)(?:\.[0-9a-f]{10})?\.svg(?:\?[^"]*)?(")'
                  % '|'.join(re.escape(folder) for folder in SOURCES + (VERSIONED,)))


def version(content):
    """Short content hash: 10 hex digits of SHA-256."""
    data = content.encode() if isinstance(content, str) else content
    return hashlib.sha256(data).hexdigest()[:10]


def versioned(path, content):
    """README path of the hashed copy of the source image at `path`."""
    return f'{VERSIONED}/{Path(path).stem}.{version(content)}.svg'


def stamp(readme, read):
    """Point README links to generated images at their hashed copies.
    `read(name)` returns the current bytes of source image `name` (file stem),
    or None to leave the link alone. Returns the new README and the copies
    it links to, {path: bytes}."""
    copies = {}

    def replace(match):
        content = read(match[2])
        if content is None:
            return match[0]
        path = versioned(match[2], content)
        copies[path] = content
        return match[1] + path + match[3]
    return LINK.sub(replace, readme), copies


def source(root, name):
    found = [root / folder / f'{name}.svg' for folder in SOURCES if (root / folder / f'{name}.svg').is_file()]
    if len(found) > 1:
        raise ValueError(f'{name}.svg exists in more than one of {", ".join(SOURCES)}')
    return found[0].read_bytes() if found else None


def stamp_file(root=ROOT):
    """Restamp root/README.md and sync root/assets/versioned. Returns True if anything changed."""
    readme = root / 'README.md'
    text = readme.read_text()
    updated, copies = stamp(text, lambda name: source(root, name))
    changed = updated != text
    for path, content in copies.items():
        target = root / path
        if not target.is_file() or target.read_bytes() != content:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            changed = True
    for old in (root / VERSIONED).glob('*.svg'):
        if f'{VERSIONED}/{old.name}' not in updated:
            old.unlink()
            changed = True
    if updated != text:
        readme.write_text(updated)
    return changed


if __name__ == '__main__':
    print('README.md restamped' if stamp_file() else 'README.md already current')
