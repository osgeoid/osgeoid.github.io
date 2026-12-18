# osgeoid.github.io

Website of **OSGeo Indonesia**, the Indonesian local chapter of the
[Open Source Geospatial Foundation](https://www.osgeo.org/).

Live at **[osgeo.id](https://osgeo.id)** · bilingual English / Bahasa Indonesia.

## Community

| Channel | Where |
|---|---|
| Mailing list | [lists.osgeo.org/mailman/listinfo/indonesia](https://lists.osgeo.org/mailman/listinfo/indonesia) |
| Wiki | [wiki.osgeo.org/wiki/Indonesia](https://wiki.osgeo.org/wiki/Indonesia) |
| Telegram | [t.me/osgeoid](https://t.me/osgeoid) |
| Twitter/X | [@osgeoid](https://twitter.com/osgeoid) |

## How the site is built

[Quarto](https://quarto.org/) renders the `.qmd` sources, and GitHub builds and
publishes the site with [`.github/workflows/publish.yml`](.github/workflows/publish.yml):

- on every push to `master`;
- once a day, so the contributors board picks up work in the other `osgeoid`
  repositories, and the Community page picks up new posts in the GIS jobs channel;
- by hand, from Actions > Publish site > Run workflow.

Pull requests are built and checked but not published. The rendered site is not
committed: a local render writes to `_site/`, which git ignores, so you only need to
render to preview. If a build fails, the site stays as it was; the error is in the
Actions tab. GitHub turns the daily run off after 60 days without activity in this
repository, and any push turns it back on.

```
index.qmd            root page: sends visitors to id/ or en/ by browser language
en/                  English: index, community, contributors, events, blog, osgeo, privacy
en/about/            osgeoid (OSGeo Indonesia), brand, contact. The About menu also
                     holds community and contributors, which stay in en/ for their addresses
en/learn/            Learn menu: tutorials (cards from tutorials-list.yml), software, contribute
en/posts/            English blog posts
en/<tutorial>/       one forwarding page per tutorial, written by tools/tutorials.py
id/                  Bahasa Indonesia, mirroring en/ path for path
_quarto.yml          site config, bilingual navbar, footer
assets/css/          theme (custom.scss: brand colours, compass-point banners) and fonts.css
assets/fonts/        Miriam Libre and Sintony web fonts, with their OFL licences
assets/i18n.lua      render-time language pairing (fails the render on a broken pair)
assets/listing/      card template for the tutorial listings
assets/brand/logo/   all OSGeo Indonesia and OSGeo logos (copied from osgeoid/branding)
assets/symbols/      OSGeo project symbols for the Software and OSGeo pages
assets/hero/         home page background (Sentinel-2 composite) and the scripts that
                     made it; its README holds the source and licence
assets/photos/       photos used on pages (the 2019 meetup on About)
tools/tutorials.py   runs before every render: checks the tutorial lists, writes the
                     forwarding pages
tools/hosts.py       run by hand: lists the outside hosts every published page loads
                     from and checks the privacy pages name them
tools/contributors.py  runs before every render: scores contributions and writes the
                     contributors board (settings in contributors.yml, GitHub activity
                     in contributors-github.json)
tools/opendata.py    runs before every render: checks the Open data lists
                     (en/learn/open-data-list.yml, id/learn/open-data-list.yml)
tools/jobs.py        runs before every render: lists recent posts from the GIS jobs
                     Telegram channel on the Community page (snapshot in
                     jobs-telegram.json)
assets/html/         lang-switcher.html (EN/ID toggle, language hint), events-filter.html
                     (hides past events) and consent.html, which loads assets/js/consent.js
assets/js/consent.js consent banner and Google Analytics (only after consent; see
                     en/privacy.qmd). Every tutorial loads it from
                     https://osgeo.id/assets/js/consent.js, so keep its path and test a
                     change on a tutorial page too
.github/workflows/   publish.yml: builds and publishes the site with GitHub Pages
_site/               local render output, not committed
```

### Languages

English pages live under `en/` and Indonesian pages under `id/` at the same
path (`en/about/osgeoid.qmd` and `id/about/osgeoid.qmd`). Pages in a navbar
dropdown sit in a folder named after the menu (`about/`, `learn/`), each file
named after its menu item; the folder address (`/en/learn/`) redirects to the
first item. Addresses that existed before the move (`/about.html`,
`/news.html`, `/posts/...`) redirect to their new place through `aliases:` in
each page's front matter. The navbar's EN/ID toggle goes to the
counterpart of the page being read. `assets/i18n.lua` finds it at render time:

- the mirrored path, if it exists; or
- the file named by `translation:` in the front matter, for pages whose paths
  differ (posts use their own slug per language). Both files must name each
  other, or the render stops with an error;
- with no counterpart, the toggle goes to the other language's section index
  (posts to Blog, `learn/...` to Tutorials) or home page.

Navbar labels need no translation script: each label is written in both
languages in `_quarto.yml` and CSS shows the one matching the page language.

### Tutorials

Each tutorial is its own repository in the `osgeoid` organisation and is served
at `https://osgeo.id/<repo>/`. The Learn page only lists them, from
`en/learn/tutorials-list.yml` and `id/learn/tutorials-list.yml`. See
[`en/learn/contribute.qmd`](en/learn/contribute.qmd). New tutorials can start from
[`osgeoid/tutorial-template`](https://github.com/osgeoid/tutorial-template)
([live example](https://osgeo.id/tutorial-template/)); if its setup steps change, update
the "Start from the template" section in both `contribute.qmd` files.

To list a tutorial, add an entry to `en/learn/tutorials-list.yml` and one to
`id/learn/tutorials-list.yml`, each in its own language (fields: "The card" in
`contribute.qmd`), then render. Nothing else is needed.

Rendering runs [`tools/tutorials.py`](tools/tutorials.py) first (`pre-render` in
`_quarto.yml`). For every card with a `path` it writes a forwarding page at
`en/<repo>/index.qmd` and `id/<repo>/index.qmd`, so readers who guess the site's
language-first pattern (`osgeo.id/en/<repo>/`) are sent to `osgeo.id/<repo>/en/`
instead of a 404. It removes them again when a card goes. Do not edit those pages: edit
the card. Commit the pages it writes along with the card.

If the two lists disagree, a `path` is malformed, or a tutorial's name clashes with a
folder of this site, it prints a `WARNING` and leaves the forwarding pages as they were.
A local render only warns, because a failed pre-render step leaves no output folder at
all (Quarto 1.11.9). The GitHub build runs the same check with `--check` and stops on a
problem, so a broken list never goes live. To check before you push:

```
python tools/tutorials.py --check
```

The Tutorials page shows every entry, with a filter box and a category list (from each
entry's `categories`), grouped by the level a reader can start at: Beginner (with
Beginner to Intermediate), Intermediate (with Intermediate to Advanced) and Advanced. A
group with no tutorial gets no heading, and a search or a category shows the matches as
one list. `level` must be one of those five values (Indonesian: Pemula, Pemula sampai
Menengah, Menengah, Menengah sampai Mahir, Mahir); `tools/tutorials.py` warns, and the
GitHub build stops, on anything else. The home page shows only the tutorials named by `repo` under
`include` in both `index.qmd` files: add a tutorial there to feature it on the home page.

Every tutorial loads the consent banner and Analytics from this site
(`assets/js/consent.js`). The privacy pages describe outside hosts, not tutorials, so a
new tutorial needs no change there unless it loads from a host they do not name yet.
After a tutorial is published or changed, check:

```
python tools/hosts.py
```

It crawls the main site and every published tutorial on osgeo.id (about two minutes),
lists each outside host their pages load from, and exits 1 when a host is missing from
either `privacy.qmd`. It also lists pages that do not load the consent banner. If you
change a privacy page, update the "Last run" note at its top and the review date.

### Contributors board

The Contributors page (`en/contributors.qmd`, `id/contributors.qmd`, in the About
menu) ranks people by points, and the home page shows the top three. Rendering runs
[`tools/contributors.py`](tools/contributors.py) after `tutorials.py`. It counts:

- tutorials, from `maintainer` in the two `tutorials-list.yml` files;
- posts and translations, from `author` (and the optional `translator`) in each post;
- commits and merged pull requests in every public repository of the `osgeoid`
  organisation, from the snapshot `tools/contributors-github.json`.

It writes `_contributors-board.md` and `_contributors-top.md` under `en/` and `id/`,
which the pages include. Do not edit those four files. Like `tutorials.py`, it warns and
never fails the render.

The GitHub build counts commits and pull requests again before every render (on each
push and once a day), so the live board is at most a day behind and nobody needs to
refresh it by hand. If GitHub does not answer, the build publishes anyway with the
counts in the snapshot. A local render never contacts GitHub and counts from the
snapshot, so your preview can be a little behind the live board. To update the
snapshot (it uses `GITHUB_TOKEN` or the GitHub CLI's login when there is one):

```
python tools/contributors.py --refresh
```

`python tools/contributors.py --check` prints the scores without writing anything.

Points, the starting date, name spellings that belong to one person, and names to leave
off the board (a byline that is not a person, or anyone who asks) are in
[`tools/contributors.yml`](tools/contributors.yml). The board shows initials, not GitHub
avatars, so it adds no outside host for the privacy pages.

### Open data list

The Open data page (`en/learn/open-data.qmd`, `id/learn/open-data.qmd`, in the Learn menu)
lists datasets from `learn/open-data-list.yml` in `en/` and `id/`, one entry per dataset in
each, with the same `id`. The rows are grouped by `openness`: `open`, `conditions` or
`restricted`, judged against the [Open Definition](https://opendefinition.org/od/2.1/en/).
Read the licence on the provider's own site, link it in `licence-url`, and write the day
you read it in `checked`. Themes go in `categories` and must be one of the themes listed in
[`tools/opendata.py`](tools/opendata.py), which checks the lists before every render (the
GitHub build stops when they are wrong). `python tools/opendata.py --check` checks them
by hand.

### Related communities

The "Related communities" rows on the Community page come from `related-communities.yml` in
`en/` and `id/` (same `id` in both), drawn by `assets/listing/community-list.ejs`. Each entry
has a name, a short `focus`, a description, `links` (the first is the main page), and
optionally a member count with where and when you read it. A row shows the community's logo
if `logo` names a file in `assets/logos/` (square PNG or SVG, about 128 px), and its
`initials` on a tile until then. Ask the community before adding its logo.

### GIS jobs list

The Community page lists recent posts from the
[GIS/RS Jobs - Indonesia](https://t.me/gis_id_jobs) Telegram channel. Rendering runs
[`tools/jobs.py`](tools/jobs.py) after `contributors.py`. It shows posts from the last
60 days (at most 10): the date, the first line of text, and links to the post and to the
first web page it links to. A post that is only an image shows as "Job poster (image)",
so give each poster a one-line caption (role, employer, deadline) when you post it.
Contact details in a first line are left out.

It writes `en/_jobs.md` and `id/_jobs.md`, which the Community pages include. Do not
edit them. The GitHub build reads the channel again before every render, from its public
page `t.me/s/gis_id_jobs`; if Telegram does not answer, it publishes with the snapshot
`tools/jobs-telegram.json`. A local render reads only the snapshot. To update it:

```
python tools/jobs.py --refresh
```

Nothing loads from Telegram in the visitor's browser, so the list sets no cookies and
adds no outside host for the privacy pages.

### Editing

1. Install [Quarto](https://quarto.org/docs/get-started/) (last built with 1.11.9).
2. Edit the `.qmd` files. **Every English page has an Indonesian counterpart
   under `id/`: change both.**
3. Preview locally:
   ```sh
   quarto preview
   ```
4. Commit and push. GitHub renders and publishes the site in a few minutes:
   ```sh
   git add -A && git commit -m ":ok_hand: IMPROVE: ..." && git push
   ```

Commit the files the render writes outside `_site/` (the forwarding pages, the
contributors board and the job list), as they are part of the sources.

### Custom domain

The custom domain, osgeo.id, is set in the repository's Settings > Pages, and GitHub
ignores the `CNAME` file when a workflow publishes the site. `CNAME` stays in the repo
and under `project.resources` in `_quarto.yml` only so that a switch back to publishing
from a branch keeps the domain.

## Git commit standard (Emoji-Log)

Following [Emoji-Log](https://github.com/ahmadawais/Emoji-Log). Write commit
messages in the imperative, as if giving an order.

- `:tada: INITIAL:`
- `:package: NEW:`
- `:ok_hand: IMPROVE:`
- `:bug: FIX:`
- `:book: DOC:`
- `:rocket: RELEASE:`
- `:white_check_mark: TEST:`

See also [gitmoji](https://gitmoji.carloscuesta.me/).

## Licence

Code (the Lua filter, styles, scripts, card layout, `tools/` and configuration) is under the
[Mozilla Public License 2.0](LICENSE), the same as the tutorials. Text, blog posts and
figures are under [CC BY 4.0](LICENSE-CONTENT.md). Logos, fonts, the OSGeo project symbols
and photos in which people can be recognised keep their own terms; `LICENSE-CONTENT.md` lists them.

## History

The chapter's first website (2019) was a Hugo site derived from
[OSGeo US](https://github.com/OSGeo-US/OSGeo-US.github.io). It is preserved on
the [`archive/hugo-2019`](../../tree/archive/hugo-2019) branch.
