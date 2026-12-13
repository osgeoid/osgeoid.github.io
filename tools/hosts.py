"""List every outside host that osgeo.id and its tutorials make a visitor's browser contact.

Run it by hand after a tutorial is added or changed, and before changing the privacy page:

    python tools/hosts.py

It needs the network and takes a minute or two, so it is not part of the render.

What it does:
1. Takes the sites to check: the main site, tutorial-template, and every tutorial with a `path` in
   en/learn/tutorials-list.yml.
2. For each site, reads its sitemap.xml and follows its links to other pages under the same address
   (pages outside Quarto's sitemap, such as a map page, are found this way).
3. On each page, collects the hosts it loads from: <script src>, stylesheets and other <link> loads,
   <img>, <iframe>, <video>, <audio>, <source>, <embed>, <object>, and url() in <style>. It also reads
   the text of inline scripts and of the site's own .js files (not Quarto's site_libs/), where a
   map's tile server or Analytics is named. Those are reported as "named in a script": the browser
   probably contacts them, but check.
4. Says, for each host, whether both privacy pages (en/privacy.qmd, id/privacy.qmd) name it.
   A host counts as named when its domain (such as jsdelivr.com for cdn.jsdelivr.net) appears on the
   page, or the name in ALIASES does.
5. Lists the pages that do not load the shared consent banner (assets/js/consent.js).

Exit status 1 when a host is not named on a privacy page, so it can gate a check.
Links (<a href>) are not counted: nothing is fetched from them until the visitor clicks.
"""
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://osgeo.id/"
EXTRA_SITES = ["tutorial-template"]            # published under osgeo.id but has no card
MAX_PAGES = 400                                # per site, a guard against a crawl running away
USER_AGENT = "osgeoid-host-check (python urllib)"

# Hosts the privacy page names by service rather than by domain.
ALIASES = {
    "googletagmanager.com": "Google Analytics",
    "google-analytics.com": "Google Analytics",
}
# Not contacted by the browser: XML namespaces and similar identifiers that look like URLs.
IGNORE = {"www.w3.org", "w3.org", "osgeo.id"}
TWO_LEVEL = {"co.id", "ac.id", "go.id", "or.id", "web.id", "my.id", "co.uk", "ac.uk", "com.au"}

LOAD_ATTRS = {
    "script": ["src"], "img": ["src", "srcset"], "iframe": ["src"], "video": ["src", "poster"],
    "audio": ["src"], "source": ["src", "srcset"], "embed": ["src"], "object": ["data"],
    "track": ["src"], "input": ["src"],
}
LINK_LOADS = {"stylesheet", "preload", "modulepreload", "prefetch", "icon", "shortcut", "apple-touch-icon",
              "manifest", "preconnect", "dns-prefetch"}
URL_RE = re.compile(r"""(?:https?:)?//([a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+)""", re.I)
CSS_URL_RE = re.compile(r"""url\(\s*['"]?([^'")]+)""", re.I)


def domain(host: str) -> str:
    parts = host.lower().split(".")
    n = 3 if ".".join(parts[-2:]) in TWO_LEVEL else 2
    return ".".join(parts[-n:])


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.loads, self.links, self.scripts, self.inline = [], [], [], []
        self._in = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "link" and a.get("href"):
            rel = set((a.get("rel") or "").lower().split())
            if rel & LINK_LOADS:
                self.loads.append(a["href"])
        for name in LOAD_ATTRS.get(tag, []):
            v = a.get(name)
            if not v:
                continue
            if name == "srcset":
                self.loads += [part.strip().split(" ")[0] for part in v.split(",") if part.strip()]
            else:
                self.loads.append(v)
        if tag == "script" and a.get("src"):
            self.scripts.append(a["src"])
        if tag in ("script", "style") and not a.get("src"):
            self._in = tag
        if a.get("style"):
            self.loads += CSS_URL_RE.findall(a["style"])

    def handle_endtag(self, tag):
        if tag == self._in:
            self._in = None

    def handle_data(self, data):
        if self._in == "style":
            self.loads += CSS_URL_RE.findall(data)
        elif self._in == "script":
            self.inline.append(data)


def fetch(url: str) -> tuple[str, str]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.headers.get_content_type(), r.read().decode("utf-8", "replace")


def host_of(url: str) -> str | None:
    if url.startswith("//"):
        url = "https:" + url
    p = urllib.parse.urlparse(url)
    return p.hostname.lower() if p.scheme in ("http", "https") and p.hostname else None


def sites() -> list[str]:
    import yaml
    cards = yaml.safe_load((ROOT / "en/learn/tutorials-list.yml").read_text(encoding="utf-8")) or []
    repos = list(EXTRA_SITES)
    for c in cards:
        m = re.match(r"^https://osgeo\.id/([a-z0-9-]+)/en/$", c.get("path") or "")
        if m and m.group(1) not in repos:
            repos.append(m.group(1))
    return [SITE] + [SITE + r + "/" for r in repos]


def crawl(base: str, other_bases: list[str]):
    """Yield (url, Page) for every page under base, from its sitemap and its links."""
    queue, seen = [], set()
    try:
        _, xml = fetch(base + "sitemap.xml")
        queue += re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml)
    except Exception as e:
        print(f"  no sitemap at {base}sitemap.xml ({e}); starting from the front page")
    queue.append(base)

    def mine(u):          # under base, and not inside a tutorial nested under the main site's address
        return u.startswith(base) and not any(u.startswith(o) for o in other_bases if o != base and o.startswith(base))

    while queue and len(seen) < MAX_PAGES:
        url = urllib.parse.urldefrag(queue.pop(0))[0]
        if url in seen or not mine(url):
            continue
        seen.add(url)
        try:
            ctype, text = fetch(url)
        except Exception as e:
            print(f"  could not fetch {url}: {e}")
            continue
        if ctype != "text/html":
            continue
        page = Page()
        page.feed(text)
        page.text = text
        yield url, page
        for href in page.links:
            u = urllib.parse.urldefrag(urllib.parse.urljoin(url, href))[0]
            path = urllib.parse.urlparse(u).path
            if mine(u) and (path.endswith("/") or path.endswith(".html")) and u not in seen:
                queue.append(u)
        time.sleep(0.05)


def site_name(url: str, bases: list[str]) -> str:
    base = max((b for b in bases if url.startswith(b)), key=len)
    return base[len(SITE):].strip("/") or "main site"


def main() -> int:
    privacy = {lang: (ROOT / f"{lang}/privacy.qmd").read_text(encoding="utf-8").lower() for lang in ("en", "id")}
    bases = sites()
    found = defaultdict(lambda: {"kind": set(), "pages": set()})     # host -> kinds, pages
    no_consent, js_cache, n_pages = [], {}, 0

    for base in bases:
        name = base[len(SITE):].strip("/") or "osgeo.id (main site)"
        print(f"checking {name} ...", flush=True)
        count = 0
        for url, page in crawl(base, bases):
            count += 1
            for ref in page.loads:
                h = host_of(urllib.parse.urljoin(url, ref.strip()))
                if h and h not in IGNORE:
                    found[h]["kind"].add("loaded")
                    found[h]["pages"].add(url)
            texts = list(page.inline)
            for src in page.scripts:
                js = urllib.parse.urljoin(url, src)
                if host_of(js) == "osgeo.id" and "/site_libs/" not in js:
                    if js not in js_cache:
                        try:
                            js_cache[js] = fetch(js)[1]
                        except Exception as e:
                            print(f"  could not fetch {js}: {e}")
                            js_cache[js] = ""
                    texts.append(js_cache[js])
            for t in texts:
                for h in {m.lower() for m in URL_RE.findall(t)}:
                    if h not in IGNORE and "." in h and not h.endswith(".js"):
                        found[h]["kind"].add("named in a script")
                        found[h]["pages"].add(url)
            if "assets/js/consent.js" not in page.text:
                no_consent.append(url)
        print(f"  {count} pages")
        n_pages += count

    print(f"\n{n_pages} pages on {len(bases)} sites. Outside hosts a visitor's browser may contact:\n")
    missing = 0
    for h in sorted(found, key=lambda h: (domain(h), h)):
        d = domain(h)
        alias = ALIASES.get(d, "").lower()
        named = {lang: (d in text or (alias and alias in text)) for lang, text in privacy.items()}
        mark = "ok" if all(named.values()) else "NOT ON PRIVACY PAGE (" + ", ".join(l for l, v in named.items() if not v) + ")"
        if not all(named.values()):
            missing += 1
        pages = sorted(found[h]["pages"])
        sites_hit = sorted({site_name(p, bases) for p in pages})
        print(f"  {h:32} {mark}")
        print(f"      {' and '.join(sorted(found[h]['kind']))}; {len(pages)} pages in {', '.join(sites_hit)}")
        print(f"      e.g. {pages[0]}")
    if no_consent:
        print(f"\n{len(no_consent)} pages do not load the consent banner (assets/js/consent.js):")
        for u in no_consent:
            print("  " + u)
    print("\nTo fix: name each host marked above on the privacy page it is missing from, or remove what loads it."
          if missing else "\nEvery host is named on both privacy pages.")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
