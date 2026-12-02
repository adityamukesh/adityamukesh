#!/usr/bin/env python3
"""Render the "Selected projects" cards as SVGs in the profile's card style.

Edit PROJECTS and run `python3 scripts/project_cards.py`; it writes one
assets/card-<slug>.svg per project and prints the README snippet.
"""
from html import escape
from pathlib import Path
import textwrap

ROOT = Path(__file__).resolve().parents[1]

PROJECTS = [
    {
        'slug': 'taskflow', 'title': 'TaskFlow', 'label': 'FULL-STACK · LIVE', 'accent': '#67e8f9',
        'summary': 'A Kanban board: drag tasks across To do, In progress and Done, with priorities, due dates and search.',
        'stack': ['Next.js 15', 'TypeScript', 'PostgreSQL'],
        'repo': 'https://github.com/adityamukesh/project-1', 'live': 'https://project-1-nu-coral.vercel.app',
    },
    {
        'slug': 'spendwise', 'title': 'SpendWise', 'label': 'FULL-STACK · LIVE', 'accent': '#5eead4',
        'summary': 'Expense tracker with category budgets, monthly balance and hand-built SVG charts.',
        'stack': ['Next.js 15', 'TypeScript', 'PostgreSQL'],
        'repo': 'https://github.com/adityamukesh/project-2', 'live': 'https://project-2-jade-one.vercel.app',
    },
    {
        'slug': 'snip', 'title': 'Snip', 'label': 'FULL-STACK · LIVE', 'accent': '#c4b5fd',
        'summary': 'URL shortener with custom aliases and per-link analytics: daily clicks and top referrers.',
        'stack': ['Next.js 15', 'TypeScript', 'PostgreSQL'],
        'repo': 'https://github.com/adityamukesh/project-3', 'live': 'https://project-3-kappa-umber.vercel.app',
    },
    {
        'slug': 'turbine-rag', 'title': 'Turbine Manual Assistant', 'label': 'GENERATIVE AI · RAG', 'accent': '#fcd34d',
        'summary': "Answers questions over GE's 60-page gas turbine manual with section and page citations.",
        'stack': ['Python', 'LangChain', 'ChromaDB', 'Streamlit'],
        'repo': 'https://github.com/adityamukesh/genai-aditya', 'live': None,
    },
    {
        'slug': 'portfolio', 'title': '3D Portfolio', 'label': 'CREATIVE FRONTEND · LIVE', 'accent': '#f9a8d4',
        'summary': 'A 3D constellation where every star is one of my merged open-source pull requests.',
        'stack': ['Three.js', 'JavaScript', 'GitHub API'],
        'repo': None, 'live': 'https://aditya-mukesh.vercel.app',
    },
    {
        'slug': 'leave-management', 'title': 'Leave Management', 'label': 'MERN · LIVE', 'accent': '#93c5fd',
        'summary': 'Employees apply for leave; managers and admins approve or reject it, with JWT auth.',
        'stack': ['React', 'Express', 'MongoDB'],
        'repo': 'https://github.com/adityamukesh/assignment-6', 'live': 'https://assignment-6-navy-one.vercel.app',
    },
]


def chip_width(text):
    # Matches the existing cards: about 6px per character at 11px, plus padding.
    return round(len(text) * 6.0 + 22, 1)


def card(project, index):
    accent = project['accent']
    lines = textwrap.wrap(project['summary'], width=54, max_lines=2, placeholder='…')
    summary = ''.join(
        f'<text x="22" y="{107 + i * 20}" font-size="13" fill="#a0b1c8">{escape(line)}</text>'
        for i, line in enumerate(lines))
    chips, x = [], 22.0
    for tech in project['stack']:
        w = chip_width(tech)
        chips.append(
            f'<rect x="{x}" y="160" width="{w}" height="25" rx="8" fill="{accent}" fill-opacity=".07" '
            f'stroke="{accent}" stroke-opacity=".17"/>'
            f'<text x="{x + 11}" y="177" font-size="11" fill="{accent}">{escape(tech)}</text>')
        x += w + 8
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="218" viewBox="0 0 400 218" role="img">'
        f'<title>{escape(project["title"])}</title>'
        '<defs><linearGradient id="surface" x2="1" y2="1"><stop stop-color="#152238"/>'
        '<stop offset="1" stop-color="#0b1220"/></linearGradient></defs>'
        "<style>text{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif}</style>"
        '<rect x=".5" y=".5" width="399" height="209" rx="16" fill="url(#surface)" stroke="#2b3b51"/>'
        f'<path d="M20 1H380" stroke="{accent}" stroke-opacity=".6"/>'
        f'<text x="22" y="29" font-size="10" fill="{accent}" font-weight="600">{escape(project["label"])}</text>'
        f'<text x="360" y="33" font-size="21" fill="#344961" font-weight="600">{index:02d}</text>'
        f'<text x="22" y="76" font-size="24" fill="#eff6ff" font-weight="700">{escape(project["title"])}</text>'
        f'{summary}{"".join(chips)}</svg>\n')


def readme_snippet():
    cards, links = [], []
    for project in PROJECTS:
        target = project['repo'] or project['live']
        cards.append(
            f'<a href="{target}"><img src="assets/card-{project["slug"]}.svg" '
            f'alt="{escape(project["title"], quote=True)}" width="400"/></a>')
        parts = []
        if project['live']:
            parts.append(f'<a href="{project["live"]}">live</a>')
        if project['repo']:
            parts.append(f'<a href="{project["repo"]}">code</a>')
        links.append(f'<b>{escape(project["title"])}</b> {" · ".join(parts)}')
    return ('<div align="center">\n' + '\n'.join(cards) + '\n</div>\n\n'
            '<p align="center"><sub>' + ' &nbsp;|&nbsp; '.join(links) + '</sub></p>\n')


if __name__ == '__main__':
    for i, project in enumerate(PROJECTS, 1):
        (ROOT / 'assets' / f'card-{project["slug"]}.svg').write_text(card(project, i))
    print(readme_snippet())
