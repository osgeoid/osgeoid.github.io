"""Check the Open data lists. Runs before every render.

_quarto.yml runs it as a pre-render step. It can also be run on its own:

    python tools/opendata.py           check, and warn about problems
    python tools/opendata.py --check   check, and exit 1 when something is wrong

The Open data pages (en/learn/open-data.qmd, id/learn/open-data.qmd) list datasets from
en/learn/open-data-list.yml and id/learn/open-data-list.yml, one entry per dataset in each, with the
same `id` in both. It checks that:
- every entry has the fields the list needs, and `id` is unique in its list;
- `openness` is one of OPENNESS (assets/listing/dataset-list.ejs groups the rows by it);
- every theme in `categories` is one of THEMES for that language;
- `path` and `licence-url` are web addresses, and `checked` is a date;
- each dataset is in both lists, with the same openness, links, date and themes.

`openness` is our reading of the licence against the Open Definition (https://opendefinition.org/):
- open: anyone may use, change and share it, for any purpose, at most with attribution and
  share-alike (CC0, PDDL, CC BY, CC BY-SA, ODC-By, ODbL, public domain, or a provider's own
  terms that ask for nothing more, like the Copernicus licence);
- conditions: free to get, but with terms the Open Definition does not allow (non-commercial only,
  no redistribution, other limits), a sign-up that comes with such terms, or no licence at all
  (then nobody can be sure what they may do with it);
- restricted: paid, or only for some users.
Always read the licence on the provider's own site, link it in `licence-url`, and write the day
you read it in `checked`.

Like tools/tutorials.py it never fails the render on purpose (a failed pre-render step leaves no
output folder at all, Quarto 1.11.9). The GitHub build runs --check first, which stops the build.
"""
import datetime
import re
import sys
from pathlib import Path

CHECK_ONLY = "--check" in sys.argv[1:]

ROOT = Path(__file__).resolve().parents[1]
LANGS = ("en", "id")
OPENNESS = ("open", "conditions", "restricted")
# `licence-url` is left out only when the provider states no licence at all (`licence` then says so).
REQUIRED = ("id", "title", "provider", "description", "categories", "coverage", "licence",
            "openness", "path", "checked", "lang")
URL_RE = re.compile(r"^https?://\S+$")
# The themes, in the same order in both languages: a theme's English and Indonesian names sit at
# the same position. Add a theme to both lists, at the same place.
THEMES = {
    "en": ["Boundaries", "Base maps", "Elevation", "Oceans and coasts", "Water", "Climate and weather",
           "Hazards", "Land cover", "Population", "Infrastructure", "Satellite imagery"],
    "id": ["Batas wilayah", "Peta dasar", "Elevasi", "Laut dan pesisir", "Air", "Iklim dan cuaca",
           "Bencana", "Tutupan lahan", "Penduduk", "Infrastruktur", "Citra satelit"],
}


def main() -> int:
    import yaml                                            # PyYAML; imported here so a missing one warns

    problems, seen = [], {}
    for lang in LANGS:
        src = f"{lang}/learn/open-data-list.yml"
        entries = yaml.safe_load((ROOT / src).read_text(encoding="utf-8")) or []
        seen[lang] = {}
        for e in entries:
            name = e.get("id") or e.get("title") or "(no id)"
            missing = [k for k in REQUIRED if e.get(k) in (None, "", [])]
            if missing:
                problems.append(f"{src}: {name!r} lacks {', '.join(missing)}")
            if e.get("lang") and e["lang"] != lang:
                problems.append(f"{src}: {name!r} has lang {e['lang']!r}, should be {lang!r}")
            if e.get("id") in seen[lang]:
                problems.append(f"{src}: id {name!r} is used twice")
            if e.get("openness") not in OPENNESS:
                problems.append(f"{src}: openness {e.get('openness')!r} of {name!r} should be one of: "
                                f"{', '.join(OPENNESS)}")
            for theme in e.get("categories") or []:
                if theme not in THEMES[lang]:
                    problems.append(f"{src}: theme {theme!r} of {name!r} should be one of: "
                                    f"{', '.join(THEMES[lang])}")
            for k in ("path", "licence-url"):
                if e.get(k) and not URL_RE.match(str(e[k])):
                    problems.append(f"{src}: {k} of {name!r} is not a web address")
            for u in e.get("used-in") or []:
                if not (isinstance(u, dict) and u.get("title") and URL_RE.match(str(u.get("path", "")))):
                    problems.append(f"{src}: used-in of {name!r} needs a title and a path for each tutorial")
            if e.get("checked") and not isinstance(e["checked"], datetime.date):
                problems.append(f"{src}: checked of {name!r} should be a date, like 2026-12-17")
            if e.get("id"):
                seen[lang][e["id"]] = e

    for a, b in (("en", "id"), ("id", "en")):
        for i in sorted(seen[a].keys() - seen[b].keys()):
            problems.append(f"{i!r} is in {a}/learn/open-data-list.yml but not in {b}/learn/open-data-list.yml")
    for i in sorted(seen["en"].keys() & seen["id"].keys()):
        en, id_ = seen["en"][i], seen["id"][i]
        for k in ("openness", "licence-url", "path", "checked"):   # `licence` may be translated
            if en.get(k) != id_.get(k):
                problems.append(f"{i!r}: {k} differs between the English and Indonesian lists")
        pos = lambda e, lang: sorted(THEMES[lang].index(t) for t in e.get("categories") or [] if t in THEMES[lang])
        if pos(en, "en") != pos(id_, "id"):
            problems.append(f"{i!r}: the themes differ between the English and Indonesian lists")

    if problems:
        print("opendata.py: WARNING: the Open data lists need fixing:")
        for p in problems:
            print("  - " + p)
        return 1 if CHECK_ONLY else 0
    print(f"opendata.py: {len(seen['en'])} datasets, lists ok")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:                                 # a YAML typo, no PyYAML, ...: warn, never fail
        print(f"opendata.py: WARNING: could not check the Open data lists: {type(e).__name__}: {e}")
        sys.exit(1 if CHECK_ONLY else 0)
