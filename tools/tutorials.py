"""Check the tutorial lists and write the forwarding pages. Runs before every render.

_quarto.yml runs it as a pre-render step, so `quarto render` and `quarto preview` always start with it.
It can also be run on its own: python tools/tutorials.py

Every published tutorial is its own site at osgeo.id/<repo>/en/ and osgeo.id/<repo>/id/. This site
puts the language first (osgeo.id/en/...), so readers also try osgeo.id/en/<repo>/. For each tutorial
this script writes en/<repo>/index.qmd and id/<repo>/index.qmd, pages that only send the reader on to
the tutorial. They are made from the two card lists, en/learn/tutorials-list.yml and
id/learn/tutorials-list.yml: edit those, never the forwarding pages.

It warns, and changes no forwarding page, when:
- a published card's `path` is not https://osgeo.id/<repo>/en/ (or /id/ in the Indonesian list);
- a tutorial is published in one list but not in the other;
- a card's `level` is not one of LEVELS (the Tutorials pages group the cards by it);
- a tutorial's name is already used by this site (a folder or page under en/, id/ or the root).
It never fails the render on purpose: when a pre-render step fails, Quarto 1.11.9 leaves no output
folder at all (tested 2026-12-13, when the output was the committed docs/). The GitHub build runs
--check first instead, which stops the build, so a broken list never goes live.
Read the render output for "WARNING" after changing the lists. `python tools/tutorials.py --check`
checks without writing anything and exits 1 when something is wrong.

Pages it creates are rendered in the same `quarto render` (checked with Quarto 1.11.9, 2026-12-13).

A card without `path` is not published yet and gets no forwarding page. When a card is removed, its
forwarding pages are removed too (only pages this script wrote, recognised by MARKER).
"""
import re
import shutil
import sys
from pathlib import Path

CHECK_ONLY = "--check" in sys.argv[1:]

ROOT = Path(__file__).resolve().parents[1]
LANGS = ("en", "id")
MARKER = "# Written by tools/tutorials.py from learn/tutorials-list.yml. Do not edit: edit the card."
PATH_RE = re.compile(r"^https://osgeo\.id/([a-z0-9][a-z0-9-]*)/(en|id)/$")
# The only values `level` may take, easiest first. assets/listing/tutorial-card.ejs groups the cards
# by them with the same lists: keep the two the same.
LEVELS = {
    "en": ["Beginner", "Beginner to Intermediate", "Intermediate", "Intermediate to Advanced", "Advanced"],
    "id": ["Pemula", "Pemula sampai Menengah", "Menengah", "Menengah sampai Mahir", "Mahir"],
}

# Names this site uses at the root of osgeo.id, besides the folders and files in the repository.
ROOT_NAMES = {"site_libs", "search.json", "sitemap.xml", "listings.json", "robots.txt", "404.html"}

TEXT = {
    "en": {
        "comment": "# Forwards osgeo.id/en/{slug}/ to the tutorial's own site, built from osgeoid/{slug}.",
        "description": "This tutorial has its own site at osgeo.id/{slug}/en/.",
        "lead": "This tutorial has its own site.",
        "body": "Taking you to the tutorial. If nothing happens, open [osgeo.id/{slug}/en/]({url}).",
    },
    "id": {
        "comment": "# Meneruskan osgeo.id/id/{slug}/ ke situs tutorial itu sendiri, dibangun dari osgeoid/{slug}.",
        "description": "Tutorial ini punya situs sendiri di osgeo.id/{slug}/id/.",
        "lead": "Tutorial ini punya situs sendiri.",
        "body": "Sedang membuka tutorial. Jika tidak terjadi apa-apa, buka [osgeo.id/{slug}/id/]({url}).",
    },
}


def page(lang: str, slug: str, title: str, url: str) -> str:
    t = {k: v.format(slug=slug, url=url) for k, v in TEXT[lang].items()}
    q = lambda s: '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return (
        "---\n"
        f"{MARKER}\n"
        f"{t['comment']}\n"
        f"title: {q(title)}\n"
        f"pagetitle: {q(title)}\n"
        f"description: {q(t['description'])}\n"
        "search: false\n"
        "include-in-header:\n"
        "  - text: |\n"
        f'      <meta http-equiv="refresh" content="0; url={url}">\n'
        f'      <link rel="canonical" href="{url}">\n'
        '      <meta name="robots" content="noindex">\n'
        "---\n\n"
        "::: {.page-header}\n"
        f"# {title}\n"
        f"{t['lead']}\n"
        ":::\n\n"
        "::: {.section-block}\n"
        "::: {.content-container}\n\n"
        f"{t['body']}\n\n"
        ":::\n"
        ":::\n"
    )


def is_ours(folder: Path) -> bool:
    """A forwarding page this script manages: one it wrote, or one written by hand before it existed."""
    f = folder / "index.qmd"
    if not f.is_file():
        return False
    text = f.read_text(encoding="utf-8")
    return MARKER in text or f'http-equiv="refresh" content="0; url=https://osgeo.id/{folder.name}/' in text


def main() -> int:
    import yaml                                            # PyYAML; imported here so a missing one warns

    problems, published = [], {}
    for lang in LANGS:
        src = f"{lang}/learn/tutorials-list.yml"
        cards = yaml.safe_load((ROOT / src).read_text(encoding="utf-8")) or []
        published[lang] = {}
        for card in cards:
            level = str(card.get("level") or "").strip()
            if level not in LEVELS[lang]:
                problems.append(f"{src}: level {level or '(none)'!r} of {card.get('title')!r} should be one "
                                f"of: {', '.join(LEVELS[lang])}")
            path = card.get("path")
            if not path:
                continue                                   # in preparation: no forwarding page yet
            m = PATH_RE.match(path)
            if not m or m.group(2) != lang:
                problems.append(f"{src}: path {path!r} of {card.get('title')!r} should be "
                                f"https://osgeo.id/<repo>/{lang}/")
                continue
            published[lang][m.group(1)] = (card.get("title") or m.group(1), path)

    for a, b in (("en", "id"), ("id", "en")):
        for slug in sorted(published[a].keys() - published[b].keys()):
            problems.append(f"{slug} has a published card in {a}/learn/tutorials-list.yml "
                            f"but not in {b}/learn/tutorials-list.yml")

    taken = {p.name for p in ROOT.iterdir()} | ROOT_NAMES
    for lang in LANGS:
        taken |= {p.name for p in (ROOT / lang).iterdir() if not (p.is_dir() and is_ours(p))}
    taken = {re.sub(r"\.(qmd|md|html)$", "", t) for t in taken}
    for slug in sorted(published["en"].keys() | published["id"].keys()):
        if slug in taken:
            problems.append(f"the tutorial name {slug!r} is already used by this site; "
                            f"rename the tutorial's repository")

    if problems:
        print("tutorials.py: WARNING: the tutorial lists need fixing; no forwarding page was changed:")
        for p in problems:
            print("  - " + p)
        return 1 if CHECK_ONLY else 0
    if CHECK_ONLY:
        print(f"tutorials.py: {len(published['en'])} published tutorials, lists ok")
        return 0

    created, changed, removed = [], [], []
    for lang in LANGS:
        for slug, (title, url) in published[lang].items():
            f = ROOT / lang / slug / "index.qmd"
            text = page(lang, slug, title, url)
            if not f.exists():
                created.append(f)
            elif f.read_text(encoding="utf-8") != text:
                changed.append(f)
            else:
                continue
            f.parent.mkdir(exist_ok=True)
            f.write_text(text, encoding="utf-8", newline="\n")
        for folder in (ROOT / lang).iterdir():
            if folder.is_dir() and is_ours(folder) and folder.name not in published[lang]:
                shutil.rmtree(folder)
                removed.append(folder)

    rel = lambda p: p.relative_to(ROOT).as_posix()
    for f in changed:
        print(f"tutorials.py: updated {rel(f)}")
    for f in removed:
        print(f"tutorials.py: removed {rel(f)}/ (its card is gone)")
    for f in created:
        print(f"tutorials.py: created {rel(f)}")
    print(f"tutorials.py: {len(published['en'])} published tutorials, forwarding pages up to date")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:                                 # a YAML typo, no PyYAML, ...: warn, never fail
        print(f"tutorials.py: WARNING: could not check the tutorial lists, no forwarding page was "
              f"changed: {type(e).__name__}: {e}")
        sys.exit(1 if CHECK_ONLY else 0)
