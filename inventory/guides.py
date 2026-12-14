"""Job guides: Markdown files in the repo's guides/ folder, shown in the app.

The files are the source of truth, so they read well in an IDE and on
GitHub too. Each one starts with a small front-matter block:

    ---
    title: Chemical flush of the fresh-water cooling circuit
    model: 4JH3E
    summary: One line for the guide list.
    tags: [cooling, flush]
    ---

`model` matches a CatalogSource.model_code. That catalog is used to link
part numbers and "Fig. N" references to the parts catalogue, and to pick
which equipment the guide belongs to. A "## Parts" table, with "Part no."
and optional "Qty" columns, becomes a job's part requirements when you
start a job from the guide.
"""
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

import markdown
from django.conf import settings
from django.urls import reverse

from .models import CatalogPart, CatalogSection, CatalogSource

SLUG_RE = re.compile(r'^[a-z0-9][a-z0-9-]*$')
FRONT_MATTER_RE = re.compile(r'\A---\n(.*?)\n---\n', re.S)
PART_NUMBER_RE = re.compile(r'(?<![\w/#-])(\d{5,6}-\d{5,6})(?![\w-])')
FIG_RE = re.compile(r'\bFig\.\s?(\d+)\b')
TASK_RE = re.compile(r'<li>(\s*<p>)?\[([ xX])\]\s*')


@dataclass
class GuidePart:
    name: str
    part_number: str
    quantity: Decimal = Decimal('1')


@dataclass
class Guide:
    slug: str
    title: str
    body: str
    model: str = ''
    summary: str = ''
    tags: list = field(default_factory=list)

    @property
    def catalog(self):
        if not self.model:
            return None
        return CatalogSource.objects.filter(model_code__iexact=self.model).first()

    @property
    def parts(self):
        return parse_parts_table(self.body)

    def get_absolute_url(self):
        return reverse('inventory:guide_detail', args=[self.slug])


def guides_dir():
    return Path(settings.GUIDES_DIR)


def parse_front_matter(text):
    """Split '---' front matter from the body. Supports `key: value` and
    `key: [a, b]` lines only, which is all a guide needs (no YAML library)."""
    match = FRONT_MATTER_RE.match(text)
    if not match:
        return {}, text
    meta = {}
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(':')
        if not sep:
            continue
        value = value.strip()
        if value.startswith('[') and value.endswith(']'):
            value = [v.strip() for v in value[1:-1].split(',') if v.strip()]
        meta[key.strip()] = value
    return meta, text[match.end():]


def parse_parts_table(body):
    """Rows of the first table under a '## Parts' heading."""
    lines = body.splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if re.match(r'^##\s+Parts\s*$', line))
    except StopIteration:
        return []
    table = []
    for line in lines[start + 1:]:
        if line.startswith('|'):
            table.append([cell.strip() for cell in line.strip().strip('|').split('|')])
        elif table or line.startswith('#'):
            break
    if len(table) < 3:
        return []
    header = [h.lower() for h in table[0]]
    part_col = next((i for i, h in enumerate(header) if h.startswith('part no')), None)
    if part_col is None:
        return []
    qty_col = next((i for i, h in enumerate(header) if h.startswith('qty')), None)
    parts = []
    for row in table[2:]:
        if len(row) <= part_col:
            continue
        quantity = Decimal('1')
        if qty_col is not None and qty_col < len(row):
            try:
                quantity = Decimal(row[qty_col])
            except InvalidOperation:
                pass
        parts.append(GuidePart(name=row[0], part_number=row[part_col], quantity=quantity))
    return parts


def load_guide(path):
    meta, body = parse_front_matter(path.read_text(encoding='utf-8'))
    return Guide(
        slug=path.stem,
        title=meta.get('title') or path.stem.replace('-', ' ').capitalize(),
        body=body,
        model=meta.get('model', ''),
        summary=meta.get('summary', ''),
        tags=meta.get('tags') or [],
    )


def all_guides():
    folder = guides_dir()
    if not folder.is_dir():
        return []
    paths = [p for p in folder.glob('*.md') if SLUG_RE.match(p.stem)]
    return sorted((load_guide(p) for p in paths), key=lambda g: g.title.lower())


def get_guide(slug):
    if not SLUG_RE.match(slug):
        return None
    path = guides_dir() / f'{slug}.md'
    return load_guide(path) if path.is_file() else None


def catalog_part_for(catalog, part_number):
    if catalog is None:
        return None
    return (
        CatalogPart.objects.filter(section__catalog=catalog, part_number=part_number)
        .order_by('id').first()
    )


def _link_catalog_references(body, catalog):
    """Turn part numbers and 'Fig. N' into Markdown links into the catalogue.
    Only references the catalog actually has are linked."""
    if catalog is None:
        return body
    numbers = set(PART_NUMBER_RE.findall(body))
    part_urls = {}
    for part in (
        CatalogPart.objects.filter(section__catalog=catalog, part_number__in=numbers).order_by('-id')
    ):  # reverse order so the first row in the manual wins
        part_urls[part.part_number] = (
            reverse('inventory:catalog_section_detail', args=[part.section_id]) + f'#part-{part.pk}'
        )
    fig_urls = {
        fig: reverse('inventory:catalog_section_detail', args=[pk])
        for fig, pk in CatalogSection.objects.filter(catalog=catalog).values_list('fig_number', 'pk')
        if fig
    }

    def link_part(m):
        url = part_urls.get(m.group(1))
        return f'[{m.group(1)}]({url})' if url else m.group(0)

    def link_fig(m):
        url = fig_urls.get(m.group(1))
        return f'[{m.group(0)}]({url})' if url else m.group(0)

    body = PART_NUMBER_RE.sub(link_part, body)
    return FIG_RE.sub(link_fig, body)


README_LINK_RE = re.compile(r'\]\(README\.md(#[\w-]*)?\)')


def disclaimer_html():
    """The '## Disclaimer' section of guides/README.md, for the guide list."""
    path = guides_dir() / 'README.md'
    if not path.is_file():
        return ''
    text = path.read_text(encoding='utf-8')
    match = re.search(r'^## Disclaimer\s*$.*?(?=^## |\Z)', text, re.M | re.S)
    return markdown.markdown(match.group(0), extensions=['toc']) if match else ''


def render_guide(guide):
    """The guide's HTML, with catalogue links, Bootstrap tables and tickboxes."""
    body = _link_catalog_references(guide.body, guide.catalog)
    # README.md links work on GitHub; in the app the guide list shows the disclaimer.
    list_url = reverse('inventory:guide_list')
    body = README_LINK_RE.sub(lambda m: f']({list_url}{m.group(1) or ""})', body)
    html = markdown.markdown(body, extensions=['tables', 'sane_lists'])
    html = html.replace('<table>', '<table class="table table-sm table-bordered">')
    return TASK_RE.sub(
        lambda m: '<li class="guide-task">' + (m.group(1) or '')
                  + '<input type="checkbox" class="form-check-input me-2"'
                  + (' checked' if m.group(2) != ' ' else '') + '> ',
        html,
    )
