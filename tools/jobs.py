"""List recent posts from the GIS jobs Telegram channel. Runs before every render.

_quarto.yml runs it as a pre-render step, after tools/contributors.py. It can also be run on its own:

    python tools/jobs.py             write the job list from the snapshot in the repository
    python tools/jobs.py --refresh   first read the channel again (needs the network)
    python tools/jobs.py --check     print the posts that would be listed, write nothing

The channel is public, and Telegram shows its latest posts at https://t.me/s/<channel>. --refresh
reads that page and the channel's own page (for the subscriber count) and writes
tools/jobs-telegram.json. It keeps only what the site shows: the post number, its date, its first
line of text, the first link in it, and whether it has an image or a file. Posts older than
KEEP_DAYS are dropped from the snapshot.

A render never contacts Telegram: it reads the snapshot. The GitHub build
(.github/workflows/publish.yml) runs --refresh before every render, so the live list is at most a
day behind; the committed snapshot is what a local render, and a build whose refresh failed, use.

It writes en/_jobs.md and id/_jobs.md, which the GIS jobs pages (jobs.qmd) include. Do not edit them.
A first line written "Position, Company" shows as the position, with the company below it.
Commit them, and the snapshot, with your change.

Nothing loads from Telegram in the visitor's browser (no embeds, no images), so the list sets no
cookies, needs no consent, and adds no outside host for tools/hosts.py and the privacy pages.

Like tools/contributors.py it never fails the render on purpose: on any problem it warns and
leaves the files as they were. With --check or --refresh it exits 1 instead.
"""
import datetime
import html
import json
import re
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):                     # posts carry emoji; Windows consoles may not
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CHECK_ONLY = "--check" in sys.argv[1:]
REFRESH = "--refresh" in sys.argv[1:]

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "tools" / "jobs-telegram.json"
LANGS = ("en", "id")
MARKER = "<!-- Written by tools/jobs.py. Do not edit: see the top of that script. -->"

CHANNEL = "gis_id_jobs"
SHOW_DAYS = 60          # list posts from the last 60 days
SHOW_MAX = 10           # and at most this many
KEEP_DAYS = 120         # drop older posts from the snapshot
JAKARTA = datetime.timezone(datetime.timedelta(hours=7))
LINE_MAX = 140          # characters of the first line to show

# Contact details are left for Telegram, never copied onto the site.
CONTACT_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|(?:\+62|\b0)8[\d\s-]{7,}\d|wa\.me/\S+")
URL_RE = re.compile(r"^https?://\S+$")

MONTHS = {
    "en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec",
    "id": "Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des",
}
LONG_MONTHS = {
    "en": "January February March April May June July August September October November December",
    "id": "Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember",
}
TEXT = {
    "en": {
        "at": "Job posting at {domain}",
        "image": "Job poster (image)",
        "file": "Job posting (file)",
        "post": "Job posting",
        "open": "Open in Telegram",
        "page": "Job page",
        "empty": "No jobs were posted in the last {days} days. Follow the channel to see new ones first.",
        "note": "The {n} most recent posts from the last {days} days, read from the channel on {fetched}. "
                "OSGeo Indonesia does not check these vacancies: always apply through the employer.",
        "subscribers": "{n} subscribers",
    },
    "id": {
        "at": "Lowongan di {domain}",
        "image": "Poster lowongan (gambar)",
        "file": "Lowongan (berkas)",
        "post": "Lowongan",
        "open": "Buka di Telegram",
        "page": "Halaman lowongan",
        "empty": "Tidak ada lowongan dalam {days} hari terakhir. Ikuti kanalnya agar lebih dulu tahu lowongan baru.",
        "note": "{n} unggahan terbaru dari {days} hari terakhir, dibaca dari kanal pada {fetched}. "
                "OSGeo Indonesia tidak memeriksa lowongan ini: selalu lamar melalui pemberi kerja.",
        "subscribers": "{n} pelanggan",
    },
}


class ChannelPage(HTMLParser):
    """Collect posts from the public preview page t.me/s/<channel>."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.posts = []
        self.post = None          # the post being read
        self.text_depth = 0       # >0 while inside its text block
        self.depth = 0            # div depth inside the post

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class", "")
        if tag == "div" and "js-widget_message" in cls.split() and a.get("data-post"):
            self.post = {"id": int(a["data-post"].rsplit("/", 1)[1]), "date": None, "text": [],
                         "link": None, "image": False, "file": False, "service": "service_message" in cls}
            self.posts.append(self.post)
            self.depth = 1
            return
        if not self.post:
            return
        if tag == "div":
            self.depth += 1
            if self.text_depth:
                self.text_depth += 1
            elif "tgme_widget_message_text" in cls.split():
                self.text_depth = 1
        if tag == "br" and self.text_depth:
            self.post["text"].append("\n")
        if tag == "a":
            href = a.get("href") or ""
            if self.text_depth and not self.post["link"] and href.startswith(("http://", "https://")):
                self.post["link"] = href
            if "tgme_widget_message_photo_wrap" in cls:
                self.post["image"] = True
        if tag == "div" and ("tgme_widget_message_document" in cls or "tgme_widget_message_video" in cls):
            self.post["file"] = True
        if tag == "time" and a.get("datetime") and not self.post["date"]:
            self.post["date"] = a["datetime"]

    def handle_endtag(self, tag):
        if not self.post or tag != "div":
            return
        if self.text_depth:
            self.text_depth -= 1
        self.depth -= 1
        if self.depth == 0:
            self.post = None

    def handle_data(self, data):
        if self.post and self.text_depth:
            self.post["text"].append(data)


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "osgeo.id site build"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def first_line(text: str) -> str:
    for line in text.splitlines():
        line = " ".join(line.split())
        if line:
            line = CONTACT_RE.sub("…", line)
            return line if len(line) <= LINE_MAX else line[:LINE_MAX - 1].rstrip() + "…"
    return ""


def fetch_channel(old: dict) -> dict:
    page = ChannelPage()
    page.feed(fetch(f"https://t.me/s/{CHANNEL}"))
    if not page.posts:
        raise ValueError(f"no posts found on t.me/s/{CHANNEL}: has Telegram changed the page?")

    info = fetch(f"https://t.me/{CHANNEL}")
    m = re.search(r'tgme_page_extra">\s*([\d\s ,.]+)\s+(?:subscribers|members)', info)
    subscribers = int(re.sub(r"\D", "", m.group(1))) if m else old.get("subscribers")
    m = re.search(r'<meta property="og:title" content="([^"]*)"', info)
    title = html.unescape(m.group(1)) if m else old.get("title", CHANNEL)

    posts = {p["id"]: p for p in old.get("posts", [])}
    for p in page.posts:
        if p["service"] or not p["date"]:
            continue
        posts[p["id"]] = {"id": p["id"], "date": p["date"], "line": first_line("".join(p["text"])),
                          "link": p["link"], "image": p["image"], "file": p["file"]}

    now = datetime.datetime.now(datetime.timezone.utc)
    keep = [p for p in posts.values()
            if now - datetime.datetime.fromisoformat(p["date"]) <= datetime.timedelta(days=KEEP_DAYS)]
    return {"channel": CHANNEL, "title": title, "subscribers": subscribers,
            "fetched": now.astimezone(JAKARTA).date().isoformat(),
            "posts": sorted(keep, key=lambda p: p["id"], reverse=True)}


def recent(snapshot: dict, today: datetime.date) -> list:
    out = []
    for p in snapshot.get("posts", []):
        day = datetime.datetime.fromisoformat(p["date"]).astimezone(JAKARTA).date()
        if (today - day).days <= SHOW_DAYS:
            out.append((day, p))
    return out[:SHOW_MAX]


def domain(url: str) -> str:
    host = urllib.parse.urlsplit(url).hostname or ""
    return host[4:] if host.startswith("www.") else host


def label(p: dict, lang: str) -> str:
    t, line = TEXT[lang], p.get("line") or ""
    if line and not URL_RE.match(line):
        return line
    if p.get("link"):
        return t["at"].format(domain=domain(p["link"]))
    return t["image"] if p.get("image") else t["file"] if p.get("file") else t["post"]


def split_company(title: str) -> tuple:
    """'Position, Company' -> ('Position', 'Company'), the way the channel writes first lines.

    Splits at the last comma, so a position with a comma in it stays whole; a trailing 'Tbk'
    (as in 'PT SMART, Tbk') stays with the company. A title with no comma has no company.
    """
    parts = [s.strip() for s in title.split(",")]
    if len(parts) > 2 and re.fullmatch(r"Tbk\.?", parts[-1], re.I):
        parts = parts[:-2] + [f"{parts[-2]}, {parts[-1]}"]
    if len(parts) < 2 or not parts[-1] or not ", ".join(parts[:-1]):
        return title, ""
    return ", ".join(parts[:-1]), parts[-1]


def fmt_number(n: int, lang: str) -> str:
    return f"{n:,}".replace(",", "." if lang == "id" else ",")


def fmt_date(d: datetime.date, lang: str) -> str:
    return f"{d.day} {LONG_MONTHS[lang].split()[d.month - 1]} {d.year}"


def jobs_html(snapshot: dict, lang: str, today: datetime.date) -> str:
    t = TEXT[lang]
    rows = recent(snapshot, today)
    channel = html.escape(snapshot.get("channel", CHANNEL))
    out = []
    if not rows:
        out.append(f'<p class="no-events">{t["empty"].format(days=SHOW_DAYS)}</p>')
    else:
        out.append('<ul class="job-list">')
        for day, p in rows:
            month = MONTHS[lang].split()[day.month - 1]
            links = [f'<a href="https://t.me/{channel}/{int(p["id"])}">{t["open"]}</a>']
            if p.get("link"):
                links.append(f'<a href="{html.escape(p["link"])}" rel="nofollow noopener">'
                             f'{t["page"]} ({html.escape(domain(p["link"]))})</a>')
            title, company = label(p, lang), ""
            if p.get("line") and not URL_RE.match(p["line"]):
                title, company = split_company(title)
            out += [
                '  <li class="job-item">',
                f'    <time class="job-date" datetime="{day.isoformat()}">'
                f'<span class="day">{day.day}</span> <span class="month">{month}</span></time>',
                '    <div class="job-info">',
                f'      <p class="job-title">{html.escape(title)}</p>',
                *([f'      <p class="job-company">{html.escape(company)}</p>'] if company else []),
                f'      <p class="job-links">{" · ".join(links)}</p>',
                '    </div>',
                '  </li>',
            ]
        out.append("</ul>")
        fetched = datetime.date.fromisoformat(snapshot["fetched"])
        out.append(f'<p class="job-note">{t["note"].format(n=len(rows), days=SHOW_DAYS, fetched=fmt_date(fetched, lang))}</p>')
    return "\n".join(out)


def page(snapshot: dict, lang: str, today: datetime.date) -> str:
    t = TEXT[lang]
    channel = html.escape(snapshot.get("channel", CHANNEL))
    title = html.escape(snapshot.get("title") or CHANNEL)
    count = ""
    if snapshot.get("subscribers"):
        count = (f' <span class="job-count">{t["subscribers"].format(n=fmt_number(snapshot["subscribers"], lang))}'
                 f'</span>')
    head = (f'<p class="job-channel"><a class="btn-brand-outline" href="https://t.me/{channel}">'
            f'<i class="bi bi-telegram" aria-hidden="true"></i> {title}</a>{count}</p>')
    return "\n".join([MARKER, "", "```{=html}", head, jobs_html(snapshot, lang, today), "```", ""])


def main() -> int:
    old = json.loads(SNAPSHOT.read_text(encoding="utf-8")) if SNAPSHOT.is_file() else {}
    if REFRESH:
        snapshot = fetch_channel(old)
        if not CHECK_ONLY:
            SNAPSHOT.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n",
                                encoding="utf-8", newline="\n")
            print(f"jobs.py: wrote {SNAPSHOT.relative_to(ROOT).as_posix()} "
                  f"({len(snapshot['posts'])} posts from the last {KEEP_DAYS} days)")
    elif old:
        snapshot = old
    else:
        print("jobs.py: WARNING: no snapshot of the jobs channel; run: python tools/jobs.py --refresh")
        snapshot = {}

    today = datetime.datetime.now(JAKARTA).date()
    if CHECK_ONLY:
        for day, p in recent(snapshot, today):
            print(f"{day}  {p['id']:>5}  {label(p, 'en')}")
        return 0

    changed = []
    for lang in LANGS:
        f = ROOT / lang / "_jobs.md"
        text = page(snapshot, lang, today)
        if not f.exists() or f.read_text(encoding="utf-8") != text:
            f.write_text(text, encoding="utf-8", newline="\n")
            changed.append(f)
    for f in changed:
        print(f"jobs.py: wrote {f.relative_to(ROOT).as_posix()}")
    print(f"jobs.py: {len(recent(snapshot, today))} jobs listed")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:                                 # no network, Telegram changed its page, ...
        print(f"jobs.py: WARNING: the job list was not changed: {type(e).__name__}: {e}")
        sys.exit(1 if CHECK_ONLY or REFRESH else 0)
