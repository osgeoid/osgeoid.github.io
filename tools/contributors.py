"""Score contributions and write the contributors board. Runs before every render.

_quarto.yml runs it as a pre-render step, after tools/tutorials.py. It can also be run on its own:

    python tools/contributors.py             write the board from what is in the repository
    python tools/contributors.py --refresh   first fetch GitHub activity again (needs the network)
    python tools/contributors.py --check     print the scores, write nothing

Points come from three places (the numbers are in tools/contributors.yml):
- tutorials: every published card in en/learn/tutorials-list.yml and id/learn/tutorials-list.yml
  (one with a `path`), to its `maintainer`. A tutorial in both lists counts once.
- posts: every post under en/posts/ and id/posts/, to each name in `author`. The two language
  versions of one post (paired by `translation:`, or by having the same folder name) count once.
  A post in both languages also earns translation points: to the names in its `translator` field
  when it has one, otherwise to the people bylined on both versions.
- GitHub: commits and merged pull requests in the organisation's repositories, read from
  tools/contributors-github.json. A render never contacts GitHub: that file is a snapshot, and
  only --refresh rewrites it. The GitHub build (.github/workflows/publish.yml) runs --refresh
  before every render, so the live board is current; the committed snapshot is what a local
  render, and a build whose refresh failed, count from.

It writes four files, which the pages include: en/_contributors-board.md and
id/_contributors-board.md (the Contributors page) and en/_contributors-top.md and
id/_contributors-top.md (the home page). Do not edit them. Commit them with your change.

Like tools/tutorials.py it never fails the render on purpose, because a failed pre-render step
leaves no output folder at all (Quarto 1.11.9): on any problem it warns and leaves the four files
as they were. With --check or --refresh it exits 1 instead.

The board loads nothing from GitHub in the visitor's browser (no avatars), so it adds no outside
host for tools/hosts.py and the privacy pages.
"""
import datetime
import html
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

CHECK_ONLY = "--check" in sys.argv[1:]
REFRESH = "--refresh" in sys.argv[1:]

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "tools" / "contributors.yml"
SNAPSHOT = ROOT / "tools" / "contributors-github.json"
LANGS = ("en", "id")
KINDS = ("tutorial", "post", "translation", "pull_request", "commit")
MARKER = "<!-- Written by tools/contributors.py. Do not edit: see the top of that script. -->"
TITLE_RE = re.compile(r"^(?:(?:Dr|Prof|Ir|Drs|Dra|H|Hj)\.\s*)+", re.IGNORECASE)
GITHUB_URL_RE = re.compile(r"^https?://github\.com/([A-Za-z0-9-]+)/?$")

MONTHS = {
    "en": "January February March April May June July August September October November December",
    "id": "Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember",
}

TEXT = {
    "en": {
        "points": "points",
        "rank": "Rank {n}",
        "units": {"tutorial": ("tutorial", "tutorials"), "post": ("post", "posts"),
                  "translation": ("translation", "translations"),
                  "pull_request": ("pull request", "pull requests"), "commit": ("commit", "commits")},
        "badges": {"tutorial": "Tutorial author", "post": "Writer", "translation": "Translator",
                   "code": "Code contributor"},
        "empty": "No contributions counted yet. Yours could be the first.",
        "note": "Tutorials and posts are counted from the site as it is today. GitHub activity is "
                "counted in the <a href=\"https://github.com/{org}\">{org}</a> repositories "
                "from {since} to {fetched}.",
        "note_no_github": "Tutorials and posts are counted from the site as it is today.",
        "rules_heading": "How points are earned",
        "rules_head": ("Contribution", "Points", "Counted from"),
        "rules": {
            "tutorial": ("A tutorial on the [Learn page](learn/tutorials.qmd)",
                         "the `maintainer` of its card"),
            "post": ("A [blog](blog.qmd) post", "the post's byline"),
            "translation": ("A post published in both languages",
                            "its `translator`, or the authors bylined on both versions"),
            "pull_request": ("A merged pull request",
                             "any repository in [github.com/{org}](https://github.com/{org})"),
            "commit": ("A commit", "the same repositories, since {since}"),
        },
        "badges_heading": "Badges",
        "badge_rules": {"tutorial": "maintains at least one published tutorial",
                        "post": "has written at least one blog post",
                        "translation": "has made a post available in both languages",
                        "code": "has a commit or a merged pull request in an OSGeo Indonesia repository"},
    },
    "id": {
        "points": "poin",
        "rank": "Peringkat {n}",
        "units": {"tutorial": ("tutorial", "tutorial"), "post": ("tulisan", "tulisan"),
                  "translation": ("terjemahan", "terjemahan"),
                  "pull_request": ("pull request", "pull request"), "commit": ("commit", "commit")},
        "badges": {"tutorial": "Penulis tutorial", "post": "Penulis", "translation": "Penerjemah",
                   "code": "Kontributor kode"},
        "empty": "Belum ada kontribusi yang dihitung. Kontribusi Anda bisa menjadi yang pertama.",
        "note": "Tutorial dan tulisan dihitung dari isi situs saat ini. Aktivitas GitHub dihitung "
                "di repositori <a href=\"https://github.com/{org}\">{org}</a> "
                "sejak {since} hingga {fetched}.",
        "note_no_github": "Tutorial dan tulisan dihitung dari isi situs saat ini.",
        "rules_heading": "Cara memperoleh poin",
        "rules_head": ("Kontribusi", "Poin", "Dihitung dari"),
        "rules": {
            "tutorial": ("Satu tutorial di [halaman Belajar](learn/tutorials.qmd)",
                         "`maintainer` pada kartunya"),
            "post": ("Satu tulisan [blog](blog.qmd)", "nama penulis pada tulisan"),
            "translation": ("Satu tulisan yang terbit dalam dua bahasa",
                            "`translator`-nya, atau penulis yang tercantum di kedua versi"),
            "pull_request": ("Satu pull request yang digabung",
                             "repositori mana pun di [github.com/{org}](https://github.com/{org})"),
            "commit": ("Satu commit", "repositori yang sama, sejak {since}"),
        },
        "badges_heading": "Lencana",
        "badge_rules": {"tutorial": "memelihara sedikitnya satu tutorial yang sudah terbit",
                        "post": "telah menulis sedikitnya satu tulisan blog",
                        "translation": "telah menyediakan satu tulisan dalam dua bahasa",
                        "code": "punya commit atau pull request yang digabung di repositori OSGeo Indonesia"},
    },
}
BADGE_ICONS = {"tutorial": "bi-mortarboard", "post": "bi-pencil-square", "translation": "bi-translate",
               "code": "bi-code-slash"}


def clean(name) -> str:
    """A byline as shown on the board: no title in front, no degrees after a comma."""
    return TITLE_RE.sub("", " ".join(str(name).split()).split(",")[0]).strip()


def fmt_date(d: datetime.date, lang: str) -> str:
    return f"{d.day} {MONTHS[lang].split()[d.month - 1]} {d.year}"


class People:
    """Who is who. A person is found by GitHub account first, then by name."""

    def __init__(self, cfg: dict):
        self.rows, self.by_login, self.by_name = [], {}, {}
        self.left_out = {clean(n).casefold() for n in cfg.get("leave_out") or []}
        for p in cfg.get("people") or []:
            logins = p.get("github") or []
            logins = [logins] if isinstance(logins, str) else logins
            row = self._add(p["name"], logins[0] if logins else None)
            for login in logins:
                self.by_login[login.casefold()] = row
            for alias in p.get("aliases") or []:
                self.by_name[clean(alias).casefold()] = row

    def _add(self, name: str, login) -> dict:
        row = {"name": name, "github": login, "counts": dict.fromkeys(KINDS, 0)}
        self.rows.append(row)
        self.by_name[name.casefold()] = row
        if login:
            self.by_login[login.casefold()] = row
        return row

    def find(self, name=None, login=None):
        """The row for this person, made if new. None for a name in `leave_out`."""
        name = clean(name) if name else None
        if (name and name.casefold() in self.left_out) or (login and login.casefold() in self.left_out):
            return None
        row = self.by_login.get(login.casefold()) if login else None
        if row is None and name:
            row = self.by_name.get(name.casefold())
        if row is None:
            if not (name or login):
                return None
            return self._add(name or login, login)
        if login and not row["github"]:                    # first account seen for a known name
            row["github"] = login
        if login:
            self.by_login.setdefault(login.casefold(), row)
        if name:
            self.by_name.setdefault(name.casefold(), row)
        return row


def names(value) -> list:
    """An `author`, `translator` or `maintainer` value as a list of (name, GitHub account or None)."""
    if not value:
        return []
    out = []
    for item in value if isinstance(value, list) else [value]:
        name, url = (item.get("name"), item.get("url")) if isinstance(item, dict) else (item, None)
        m = GITHUB_URL_RE.match(str(url or "").strip())
        if name:
            out.append((str(name), m.group(1) if m else None))
    return out


def front_matter(path: Path, yaml) -> dict:
    m = re.match(r"^---\r?\n(.*?)\r?\n---", path.read_text(encoding="utf-8"), re.DOTALL)
    return (yaml.safe_load(m.group(1)) or {}) if m else {}


def count_tutorials(people: People, yaml) -> None:
    seen = {}                                              # repo name -> maintainers
    for lang in LANGS:
        cards = yaml.safe_load((ROOT / lang / "learn" / "tutorials-list.yml").read_text(encoding="utf-8"))
        for card in cards or []:
            if card.get("path"):                           # no path: not published yet
                slug = card["path"].rstrip("/").rsplit("/", 2)[-2]
                seen.setdefault(slug, names(card.get("maintainer")))
    for who in seen.values():
        rows = (people.find(*w) for w in who)
        for row in {id(r): r for r in rows if r}.values():  # a person named twice counts once
            row["counts"]["tutorial"] += 1


def count_posts(people: People, yaml) -> None:
    posts = {}                                             # "en/posts/<folder>/index.qmd" -> front matter
    for lang in LANGS:
        for f in sorted((ROOT / lang / "posts").glob("*/index.qmd")):
            posts[f.relative_to(ROOT).as_posix()] = front_matter(f, yaml)
    done = set()
    for path, meta in posts.items():
        if path in done:
            continue
        lang, _, rest = path.partition("/")
        other = str(meta.get("translation") or "").lstrip("/") or ("id" if lang == "en" else "en") + "/" + rest
        versions = [meta] + ([posts[other]] if other in posts and other != path else [])
        done.update((path, other))

        def rows(key, metas):
            found = {}
            for m in metas:
                for w in names(m.get(key)):
                    r = people.find(*w)
                    if r:
                        found[id(r)] = r
            return found

        for row in rows("author", versions).values():
            row["counts"]["post"] += 1
        if len(versions) == 2:
            translators = rows("translator", versions)
            if not translators:                            # no translator named: the authors of both
                a, b = rows("author", versions[:1]), rows("author", versions[1:])
                translators = {k: r for k, r in a.items() if k in b}
            for row in translators.values():
                row["counts"]["translation"] += 1


def count_github(people: People, snapshot: dict) -> None:
    for entries in (snapshot.get("repos") or {}).values():
        for e in entries:
            row = people.find(e.get("name"), e.get("login"))
            if row:
                row["counts"]["commit"] += e.get("commits", 0)
                row["counts"]["pull_request"] += e.get("pull_requests", 0)


def fetch_github(org: str, since: datetime.date) -> dict:
    """Commits and merged pull requests per person and repository, from the GitHub API."""
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:                                          # the GitHub CLI's login, when there is one
        try:
            token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True,
                                   timeout=10).stdout.strip() or None
        except (OSError, subprocess.SubprocessError):
            token = None
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "contributors.py"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    def pages(url):
        while url:
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
                    yield from json.load(r)
                    nxt = re.search(r'<([^>]+)>;\s*rel="next"', r.headers.get("Link") or "")
            except urllib.error.HTTPError as e:
                if e.code == 409:                          # a repository with no commits yet
                    return
                raise
            url = nxt.group(1) if nxt else None

    is_bot = lambda user, name="": ((user or {}).get("type") == "Bot"
                                    or str((user or {}).get("login", "")).endswith("[bot]")
                                    or str(name).endswith("[bot]"))
    api = "https://api.github.com"
    start = f"{since.isoformat()}T00:00:00Z"
    repos, login_names = {}, {}
    for repo in pages(f"{api}/orgs/{org}/repos?type=public&per_page=100"):
        if repo.get("fork"):
            continue
        tally = {}                                         # (login, name) -> [commits, pull requests]
        for c in pages(f"{api}/repos/{org}/{repo['name']}/commits?since={start}&per_page=100"):
            name = c["commit"]["author"]["name"]
            if len(c.get("parents") or []) > 1 or is_bot(c.get("author"), name):
                continue
            login = (c.get("author") or {}).get("login")
            if login:
                login_names.setdefault(login, name)
            tally.setdefault((login, None if login else name), [0, 0])[0] += 1
        for pr in pages(f"{api}/repos/{org}/{repo['name']}/pulls?state=closed&per_page=100"):
            if (pr.get("merged_at") or "") >= start and not is_bot(pr.get("user")):
                tally.setdefault((pr["user"]["login"], None), [0, 0])[1] += 1
        if tally:
            repos[repo["name"]] = tally
    # An account seen only on pull requests (its commits use an email the account does not list)
    # has no name yet: take the name on its GitHub profile, so the board can match it to the same
    # person's byline and commits.
    for login in sorted({login for t in repos.values() for login, _ in t if login} - login_names.keys()):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"{api}/users/{login}", headers=headers),
                                        timeout=30) as r:
                profile_name = (json.load(r).get("name") or "").strip()
        except urllib.error.HTTPError:
            profile_name = ""
        if profile_name:
            login_names[login] = profile_name
    return {
        "fetched": datetime.date.today().isoformat(),
        "since": since.isoformat(),
        "repos": {
            repo: [{"login": login, "name": name or login_names.get(login), "commits": n[0], "pull_requests": n[1]}
                   for (login, name), n in sorted(tally.items(), key=lambda kv: str(kv[0]))]
            for repo, tally in sorted(repos.items())
        },
    }


def ranked(people: People, points: dict) -> list:
    """Rows with points, best first. Equal points share a rank; the next rank skips (1, 1, 3)."""
    rows = []
    for row in people.rows:
        row["points"] = sum(points.get(k, 0) * n for k, n in row["counts"].items())
        if row["points"] > 0:
            rows.append(row)
    rows.sort(key=lambda r: (-r["points"], r["name"].casefold()))
    for i, row in enumerate(rows):
        row["rank"] = rows[i - 1]["rank"] if i and rows[i - 1]["points"] == row["points"] else i + 1
    return rows


def board_html(rows: list, lang: str, detail: bool) -> str:
    t = TEXT[lang]
    if not rows:
        return f'<p class="lb-note">{t["empty"]}</p>'
    out = ['<ol class="leaderboard' + ("" if detail else " compact") + '">']
    for row in rows:
        c, name = row["counts"], html.escape(row["name"])
        words = row["name"].split()
        initials = html.escape((words[0][:1] + (words[-1][:1] if len(words) > 1 else "")).upper())
        who = (f'<a class="lb-name" href="https://github.com/{html.escape(row["github"])}">{name}</a>'
               if row["github"] else f'<span class="lb-name">{name}</span>')
        earned = [k for k in ("tutorial", "post", "translation") if c[k]]
        if c["commit"] or c["pull_request"]:
            earned.append("code")
        badges = "".join(f'<li class="lb-badge"><i class="bi {BADGE_ICONS[k]}" aria-hidden="true"></i> '
                         f'{t["badges"][k]}</li>' for k in earned)
        out += [
            f'  <li class="lb-row lb-rank-{row["rank"]}">',
            f'    <span class="lb-rank"><span class="visually-hidden">{t["rank"].format(n=row["rank"])}</span>'
            f'<span aria-hidden="true">{row["rank"]}</span></span>',
            f'    <span class="lb-avatar" aria-hidden="true">{initials}</span>',
            '    <div class="lb-who">',
            f'      {who}',
            f'      <ul class="lb-badges">{badges}</ul>',
        ]
        if detail:
            parts = [f'{c[k]} {t["units"][k][0 if c[k] == 1 else 1]}' for k in KINDS if c[k]]
            out.append(f'      <p class="lb-detail">{" · ".join(parts)}</p>')
        out += [
            '    </div>',
            f'    <span class="lb-points"><strong>{row["points"]}</strong> {t["points"]}</span>',
            '  </li>',
        ]
    out.append("</ol>")
    return "\n".join(out)


def board_page(rows: list, lang: str, cfg: dict, snapshot: dict) -> str:
    t, org, points = TEXT[lang], cfg["org"], cfg["points"]
    since = fmt_date(cfg["since"], lang)
    if snapshot.get("fetched"):
        note = t["note"].format(org=org, since=since,
                                fetched=fmt_date(datetime.date.fromisoformat(snapshot["fetched"]), lang))
    else:
        note = t["note_no_github"]
    lines = [MARKER, "", "```{=html}", board_html(rows, lang, detail=True), f'<p class="lb-note">{note}</p>',
             "```", "", f"## {t['rules_heading']}", "",
             "| " + " | ".join(t["rules_head"]) + " |", "|---|---:|---|"]
    for k in KINDS:
        what, where = (s.format(org=org, since=since) for s in t["rules"][k])
        lines.append(f"| {what} | {points.get(k, 0)} | {where} |")
    lines += ["", f"## {t['badges_heading']}", ""]
    for k, icon in BADGE_ICONS.items():
        lines.append(f'- [[]{{.bi .{icon} aria-hidden="true"}} {t["badges"][k]}]{{.lb-badge}} {t["badge_rules"][k]}')
    return "\n".join(lines) + "\n"


def main() -> int:
    import yaml                                            # PyYAML; imported here so a missing one warns

    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    if not isinstance(cfg.get("since"), datetime.date):
        raise ValueError("tools/contributors.yml: `since` must be a date, like 2026-09-01")

    if REFRESH:
        snapshot = fetch_github(cfg["org"], cfg["since"])
        if not CHECK_ONLY:
            SNAPSHOT.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n",
                                encoding="utf-8", newline="\n")
            print(f"contributors.py: wrote {SNAPSHOT.relative_to(ROOT).as_posix()} "
                  f"({len(snapshot['repos'])} repositories with activity since {snapshot['since']})")
    elif SNAPSHOT.is_file():
        snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
        if snapshot.get("since") != cfg["since"].isoformat():
            print("contributors.py: WARNING: `since` changed since the GitHub snapshot was taken; "
                  "run: python tools/contributors.py --refresh")
    else:
        snapshot = {}
        print("contributors.py: WARNING: no GitHub snapshot, so commits and pull requests are not "
              "counted; run: python tools/contributors.py --refresh")

    people = People(cfg)
    count_tutorials(people, yaml)
    count_posts(people, yaml)
    count_github(people, snapshot)
    rows = ranked(people, cfg["points"])

    if CHECK_ONLY:
        for r in rows:
            got = ", ".join(f"{k} {n}" for k, n in r["counts"].items() if n)
            print(f"{r['rank']:>3}  {r['points']:>4}  {r['name']}  ({got})")
        return 0

    changed = []
    for lang in LANGS:
        top = MARKER + "\n\n```{=html}\n" + board_html(rows[:cfg.get("top", 3)], lang, detail=False) + "\n```\n"
        for name, text in (("_contributors-board.md", board_page(rows, lang, cfg, snapshot)),
                           ("_contributors-top.md", top)):
            f = ROOT / lang / name
            if not f.exists() or f.read_text(encoding="utf-8") != text:
                f.write_text(text, encoding="utf-8", newline="\n")
                changed.append(f)
    for f in changed:
        print(f"contributors.py: wrote {f.relative_to(ROOT).as_posix()}")
    print(f"contributors.py: {len(rows)} contributors, board up to date")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:                                 # a YAML typo, no PyYAML, no network, ...
        print(f"contributors.py: WARNING: the contributors board was not changed: {type(e).__name__}: {e}")
        sys.exit(1 if CHECK_ONLY or REFRESH else 0)
