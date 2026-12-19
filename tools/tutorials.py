"""Check the tutorial lists. Runs before every render.

_quarto.yml runs it as a pre-render step, so `quarto render` and `quarto preview` always start with it.
It can also be run on its own: python tools/tutorials.py

Every published tutorial is its own site at osgeo.id/<repo>/en/ and osgeo.id/<repo>/id/, built from
its own repository. The cards on the Tutorials pages link there directly. This site writes no
forwarding pages for them: a wrong address such as osgeo.id/en/<repo>/ gets the site's 404 page.
The cards come from en/tutorials-list.yml and id/tutorials-list.yml.

It warns when:
- a published card's `path` is not https://osgeo.id/<repo>/en/ (or /id/ in the Indonesian list);
- a tutorial is published in one list but not in the other;
- a card's `level` is not one of LEVELS (the Tutorials pages group the cards by it);
- a tutorial's name is already used at the root of osgeo.id by this site (a folder or file of the
  repository, or a name in ROOT_NAMES), where the two sites would collide.
It never fails the render on purpose: when a pre-render step fails, Quarto 1.11.9 leaves no output
folder at all (tested 2026-12-13). The GitHub build runs --check first instead, which stops the
build, so a broken list never goes live. `python tools/tutorials.py --check` exits 1 when something
is wrong.

A card without `path` is not published yet.
"""
import re
import sys
from pathlib import Path

CHECK_ONLY = "--check" in sys.argv[1:]

ROOT = Path(__file__).resolve().parents[1]
LANGS = ("en", "id")
PATH_RE = re.compile(r"^https://osgeo\.id/([a-z0-9][a-z0-9-]*)/(en|id)/$")
# The only values `level` may take, easiest first. assets/listing/tutorial-card.ejs groups the cards
# by them with the same lists: keep the two the same.
LEVELS = {
    "en": ["Beginner", "Beginner to Intermediate", "Intermediate", "Intermediate to Advanced", "Advanced"],
    "id": ["Pemula", "Pemula sampai Menengah", "Menengah", "Menengah sampai Lanjutan", "Lanjutan"],
}

# Names this site uses at the root of osgeo.id, besides the folders and files in the repository.
ROOT_NAMES = {"site_libs", "search.json", "sitemap.xml", "listings.json", "robots.txt", "404.html"}


def main() -> int:
    import yaml                                            # PyYAML; imported here so a missing one warns

    problems, published = [], {}
    for lang in LANGS:
        src = f"{lang}/tutorials-list.yml"
        cards = yaml.safe_load((ROOT / src).read_text(encoding="utf-8")) or []
        published[lang] = {}
        for card in cards:
            level = str(card.get("level") or "").strip()
            if level not in LEVELS[lang]:
                problems.append(f"{src}: level {level or '(none)'!r} of {card.get('title')!r} should be one "
                                f"of: {', '.join(LEVELS[lang])}")
            path = card.get("path")
            if not path:
                continue                                   # in preparation: not published yet
            m = PATH_RE.match(path)
            if not m or m.group(2) != lang:
                problems.append(f"{src}: path {path!r} of {card.get('title')!r} should be "
                                f"https://osgeo.id/<repo>/{lang}/")
                continue
            published[lang][m.group(1)] = (card.get("title") or m.group(1), path)

    for a, b in (("en", "id"), ("id", "en")):
        for slug in sorted(published[a].keys() - published[b].keys()):
            problems.append(f"{slug} has a published card in {a}/tutorials-list.yml "
                            f"but not in {b}/tutorials-list.yml")

    taken = {p.name for p in ROOT.iterdir()} | ROOT_NAMES
    taken = {re.sub(r"\.(qmd|md|html)$", "", t) for t in taken}
    for slug in sorted(published["en"].keys() | published["id"].keys()):
        if slug in taken:
            problems.append(f"the tutorial name {slug!r} is already used by this site; "
                            f"rename the tutorial's repository")

    if problems:
        print("tutorials.py: WARNING: the tutorial lists need fixing:")
        for p in problems:
            print("  - " + p)
        return 1 if CHECK_ONLY else 0
    print(f"tutorials.py: {len(published['en'])} published tutorials, lists ok")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:                                 # a YAML typo, no PyYAML, ...: warn, never fail
        print(f"tutorials.py: WARNING: could not check the tutorial lists: {type(e).__name__}: {e}")
        sys.exit(1 if CHECK_ONLY else 0)
