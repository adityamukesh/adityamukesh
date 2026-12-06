#!/usr/bin/env python3
"""Refresh public contribution data; requires Python 3.11+ and authenticated gh."""
import argparse
from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from design3d import (AMBER, BLUE, CYAN, HALF, INK, MESHERY, MINT, MUTED, PINK, QUARTER, SKY, SOFT, TEAL,
                      VIOLET, Canvas, iso_cube, keycap, mix, rule, slab, wrap)
from versioning import stamp_file, versioned

ROOT = Path(__file__).resolve().parents[1]
START = '<!-- CONTRIBUTIONS:START -->'
END = '<!-- CONTRIBUTIONS:END -->'
# Verified project affiliations, not claims of personal LFX membership.
FOUNDATIONS = {
    'kubernetes': 'Kubernetes · CNCF',
    'kubernetes-sigs': 'Kubernetes · CNCF',
    'open-telemetry': 'OpenTelemetry · CNCF',
    'valkey-io': 'Valkey · Linux Foundation',
    'meshery': 'Meshery · CNCF',
    'meshery-extensions': 'Meshery · CNCF',
    'kubevirt': 'KubeVirt · CNCF',
    'hiero-ledger': 'Hiero · LF Decentralized Trust',
}


# Card label and accent per owner; anything else is plain open source.
OWNERS = {
    'kubernetes': (BLUE, 'KUBERNETES'),
    'kubernetes-sigs': (BLUE, 'KUBERNETES'),
    'open-telemetry': (AMBER, 'OPENTELEMETRY'),
    'valkey-io': (TEAL, 'VALKEY'),
    'meshery': (MESHERY, 'MESHERY'),
    'meshery-extensions': (MESHERY, 'MESHERY'),
    'kubevirt': (SKY, 'KUBEVIRT'),
    'hiero-ledger': (PINK, 'HIERO'),
}
STATS = [('merged', 'MERGED PRS', 'merged PRs', CYAN),
         ('lf', 'LF / CNCF MERGES', 'Linux Foundation/CNCF merges', VIOLET),
         ('repos', 'REPOSITORIES', 'repositories', AMBER),
         ('open', 'OPEN PRS', 'open PRs', MINT)]


def foundation(item):
    return FOUNDATIONS.get(repository(item).split('/')[0].lower())


def showcase(featured, limit=4):
    """Pick up to `limit` cards: the newest merge from each foundation project
    first, so the cards show breadth, then the next newest merges overall."""
    picked, seen = [], set()
    for item in featured:
        project = foundation(item).split(' · ')[0]
        if project not in seen:
            seen.add(project)
            picked.append(item)
    for item in featured:
        if len(picked) >= limit:
            break
        if item not in picked:
            picked.append(item)
    return picked[:limit]


def foundation_projects(featured):
    names = sorted({foundation(item).split(' · ')[0] for item in featured})
    if len(names) <= 1:
        return ''.join(names)
    return ', '.join(names[:-1]) + ' and ' + names[-1]



def search(username, state):
    query = f'author:{username} is:pr is:public -user:{username} is:{state}'
    items = []
    for page in range(1, 11):
        result = subprocess.run(
            ['gh', 'api', '--method', 'GET', 'search/issues', '-f', f'q={query}',
             '-f', 'per_page=100', '-f', f'page={page}', '-f', 'sort=updated'],
            check=True, capture_output=True, text=True)
        data = json.loads(result.stdout)
        if data['incomplete_results'] or data['total_count'] > 1000:
            raise RuntimeError('Search is incomplete; preserving the published profile')
        items.extend(data['items'])
        if len(items) >= data['total_count']:
            unique = {item['html_url']: item for item in items}
            if len(unique) != data['total_count']:
                raise RuntimeError('Search changed during pagination; retry the refresh')
            return list(unique.values())
    raise RuntimeError('Search exceeded pagination limit')


def repository(item):
    return item['repository_url'].removeprefix('https://api.github.com/repos/')


def stat_tile(value, label, alt, accent):
    """One raised statistic; four sit in a row on desktop and stack on phones."""
    c = Canvas(QUARTER, 136, f'{value} {alt}')
    slab(c, 8, 6, 188, 104, accent, r=14, depth=7)
    c.add(iso_cube(170, 25, 7, mix(accent, '#0b1020', .25), top=accent))
    c.text(24, 66, str(value), 40, accent, weight=750, spacing=-1)
    c.text(24, 93, label, 10.5, SOFT, weight=600, spacing=1.1)
    return c.render()


def dashboard(merged, projects, featured, opened):
    values = {'merged': merged, 'lf': featured, 'repos': projects, 'open': opened}
    return {f'assets/generated/stat-{key}.svg': (values[key], alt, stat_tile(values[key], label, alt, accent))
            for key, label, alt, accent in STATS}


def card(item):
    repo = repository(item)
    accent, label = OWNERS.get(repo.split('/')[0].lower(), (VIOLET, 'OPEN SOURCE'))
    c = Canvas(HALF, 200, f"{repo} #{item['number']} — {item['title']}")
    slab(c, 10, 6, 393, 166, accent, r=16, depth=8)
    c.add(iso_cube(32, 26, 6.5, mix(accent, '#0b1020', .25), top=accent))
    c.text(48, 35, label, 10.5, accent, weight=700, spacing=1.3)
    keycap(c, 303, 17, 82, 24, accent, '✓ MERGED', size=10, weight=700, spacing=.8, depth=3, r=12,
           fill=mix(accent, '#ffffff', .3))
    c.text(28, 61, repo if len(repo) <= 52 else repo[:51] + '…', 11, MUTED, mono=True)
    for i, line in enumerate(wrap(item['title'], 14.5, 356, bold=True)):
        c.text(28, 89 + i * 21, line, 14.5, INK, weight=600)
    c.text(28, 135, foundation(item) or 'Open source', 11, accent)
    rule(c, 28, 385, 147)
    c.text(28, 164, f"#{item['number']}", 12, SOFT, mono=True, weight=700)
    c.text(385, 164, f"merged {item['pull_request']['merged_at'][:10]}  ↗", 11, MUTED, anchor='end')
    return c.render()


def render(merged, opened, username, today):
    merged = sorted(merged, key=lambda x: (x['pull_request']['merged_at'], x['html_url']), reverse=True)
    opened = sorted(opened, key=lambda x: (x['updated_at'], x['html_url']), reverse=True)
    projects = len({repository(item) for item in merged})
    featured = [item for item in merged if foundation(item)]
    others = [item for item in merged if not foundation(item)]
    stats = dashboard(len(merged), projects, len(featured), len(opened))
    lines = [START, '<p align="center">']
    lines += [f'<img src="{versioned(path, svg)}" width="{QUARTER}" alt="{value} {alt}"/>'
              for path, (value, alt, svg) in stats.items()]
    lines += ['</p>',
              f'<p align="center"><sub>Public contributions to other owners’ repositories · refreshed {today} · updates daily</sub></p>',
              '<h3 align="center">Linux Foundation &amp; CNCF contributions</h3>',
              f'<p align="center"><b>{len(featured)} merged PRs</b> across {escape(foundation_projects(featured))}</p>',
              '<div align="center">']
    assets = {path: svg for path, (_, _, svg) in stats.items()}
    selected = showcase(featured) or merged[:4]
    for i, item in enumerate(selected, 1):
        path = f'assets/generated/merge-{i}.svg'
        assets[path] = card(item)
        lines.append(f'<a href="{escape(item["html_url"], quote=True)}"><img src="{versioned(path, assets[path])}" alt="{escape(repository(item) + " #" + str(item["number"]) + " — " + item["title"], quote=True)}" width="{HALF}"/></a>')
    lines.extend(['</div>', '', '<details>', '<summary><b>Explore all merged contributions ↗</b></summary>', '', '| Project | Merged contribution |', '| :--- | :--- |'])
    for item in merged:
        label = escape(item['title']).replace('|', '&#124;').replace('[', '&#91;').replace(']', '&#93;').replace('\n', ' ')
        project = escape(repository(item))
        if foundation(item):
            project = f'**{project}**'
        lines.append(f'| {project} | [#{item["number"]} · {label}]({item["html_url"]}) |')
    lines.extend(['', '</details>', '', f'[View merged PRs on GitHub](https://github.com/search?q=is%3Apr+is%3Amerged+is%3Apublic+author%3A{username}+-user%3A{username}&type=pullrequests)', '',
                  '<details>', '<summary><b>Work in progress · recent open pull requests</b></summary>', '', '| Project | Contribution |', '| :--- | :--- |'])
    for item in opened[:10]:
        label = escape(item['title']).replace('|', '&#124;').replace('[', '&#91;').replace(']', '&#93;').replace('\n', ' ')
        lines.append(f'| {escape(repository(item))} | [#{item["number"]} · {label}]({item["html_url"]}) |')
    if not opened:
        lines.append('| — | No open pull requests |')
    lines.extend(['', '</details>', END])
    return '\n'.join(lines), assets


def replace_section(readme, section):
    if readme.count(START) != 1 or readme.count(END) != 1:
        raise ValueError('Expected exactly one contribution marker pair')
    before, rest = readme.split(START)
    _, after = rest.split(END)
    return before + section + after


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--username', default='adityamukesh')
    args = parser.parse_args()
    merged = search(args.username, 'merged')
    opened = search(args.username, 'open')
    section, assets = render(merged, opened, args.username, datetime.now(timezone.utc).date().isoformat())
    readme = ROOT / 'README.md'
    updated = replace_section(readme.read_text(), section)
    for path, svg in assets.items():
        target = ROOT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(svg)
    for old in (ROOT / 'assets/generated').glob('merge-*.svg'):
        if old.relative_to(ROOT).as_posix() not in assets:
            old.unlink()
    readme.write_text(updated)
    stamp_file(ROOT)


if __name__ == '__main__':
    main()
