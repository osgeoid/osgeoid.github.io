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
  repositories, and the GIS jobs page picks up new posts in the GIS jobs channel;
- by hand, from Actions > Publish site > Run workflow.

Pull requests are built and checked but not published. The rendered site is not
committed: a local render writes to `_site/`, which git ignores, so you only need to
render to preview. If a build fails, the site stays as it was; the error is in the
Actions tab. GitHub turns the daily run off after 60 days without activity in this
repository, and any push turns it back on.

```
index.qmd            root page: sends visitors to id/ or en/ by browser language
404.qmd              shown for any address with no page, in both languages
en/                  English. Every page sits directly here, whatever menu it is in:
                     about, brand, contact (About); community, jobs, communities,
                     contributors (Community); tutorials, software, open-data,
                     contribute (Learn); blog, events (News); osgeo; privacy; index.
                     Lists beside them: tutorials-list.yml, open-data-list.yml,
                     related-communities.yml.
en/blog/             the blog: index.qmd lists the posts, one folder per post. The only folder of pages
id/                  Bahasa Indonesia, mirroring en/ path for path
_quarto.yml          site config, bilingual navbar, footer
assets/css/          theme (custom.scss: brand colours, compass-point banners) and fonts.css
assets/fonts/        Miriam Libre and Sintony web fonts, with their OFL licences
assets/i18n.lua      render-time language pairing (fails the render on a broken pair)
assets/post-nav.lua  render-time older / newer post links at the bottom of each blog post
                     (drafts left out; order by date, then folder name)
assets/listing/      listing templates: compact lists for the Tutorials, Open data and Related
                     communities pages, and cards for the tutorials on the home page
assets/brand/logo/   all OSGeo Indonesia and OSGeo logos (copied from osgeoid/branding)
assets/symbols/      OSGeo project symbols for the Software and OSGeo pages
assets/hero/         home page background (Sentinel-2 composite) and the scripts that
                     made it; its README holds the source and licence
assets/photos/       photos used on pages (the 2019 meetup on About)
tools/tutorials.py   runs before every render: checks the tutorial lists
tools/hosts.py       run by hand: lists the outside hosts every published page loads
                     from and checks the privacy pages name them
tools/contributors.py  runs before every render: scores contributions and writes the
                     contributors board (settings in contributors.yml, GitHub activity
                     in contributors-github.json)
tools/opendata.py    runs before every render: checks the Open data lists
                     (en/open-data-list.yml, id/open-data-list.yml)
tools/jobs.py        runs before every render: lists recent posts from the GIS jobs
                     Telegram channel on the GIS jobs page (snapshot in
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
path (`en/about.qmd` and `id/about.qmd`). Every page sits directly in `en/` or
`id/`, named after what it is, never after the menu it appears in, so the menu can
be regrouped in `_quarto.yml` without moving a file. Only the blog has a folder
(`blog/`, whose `index.qmd` is the list at `/en/blog/`). Pages are not redirected when they move or go: any address with no
page gets [`404.qmd`](404.qmd), which shows English or Indonesian by the address
(`/id/...` is Indonesian) and links to the main sections. So choose a page's name
once and keep it. The navbar's EN/ID toggle goes to the
counterpart of the page being read. `assets/i18n.lua` finds it at render time:

- the mirrored path, if it exists; or
- the file named by `translation:` in the front matter, for pages whose paths
  differ (posts use their own slug per language). Both files must name each
  other, or the render stops with an error;
- with no counterpart, the toggle goes to the other language's section index
  (posts to Blog) or home page.

Navbar labels need no translation script: each label is written in both
languages in `_quarto.yml` and CSS shows the one matching the page language.

### Tutorials

Each tutorial is its own repository in the `osgeoid` organisation and is served
at `https://osgeo.id/<repo>/`. The Learn page only lists them, from
`en/tutorials-list.yml` and `id/tutorials-list.yml`. See
[`en/contribute.qmd`](en/contribute.qmd). New tutorials can start from
[`osgeoid/tutorial-template`](https://github.com/osgeoid/tutorial-template)
([live example](https://osgeo.id/tutorial-template/)); if its setup steps change, update
the "Start from the template" section in both `contribute.qmd` files.

To list a tutorial, add an entry to `en/tutorials-list.yml` and one to
`id/tutorials-list.yml`, each in its own language (fields: "The entry" in
`contribute.qmd`), then render. Nothing else is needed.

Rendering runs [`tools/tutorials.py`](tools/tutorials.py) first (`pre-render` in
`_quarto.yml`). It writes nothing: the lists link straight to `osgeo.id/<repo>/en/`
and `/id/`, and a guessed address such as `osgeo.id/en/<repo>/` gets the 404 page.

If the two lists disagree, a `path` or `level` is malformed, or a tutorial's name clashes
with a folder or file at the top of this repository (both are served at the root of
osgeo.id), it prints a `WARNING`.
A local render only warns, because a failed pre-render step leaves no output folder at
all (Quarto 1.11.9). The GitHub build runs the same check with `--check` and stops on a
problem, so a broken list never goes live. To check before you push:

```
python tools/tutorials.py --check
```

The Tutorials page shows every entry as a row that opens on a click
(`assets/listing/tutorial-list.ejs`), with a filter box and a category list (from each
entry's `categories`), grouped by the level a reader can start at: Beginner (with
Beginner to Intermediate), Intermediate (with Intermediate to Advanced) and Advanced. A
group with no tutorial gets no heading, and a search or a category shows the matches as
one list. `level` must be one of those five values (Indonesian: Pemula, Pemula sampai
Menengah, Menengah, Menengah sampai Lanjutan, Lanjutan); `tools/tutorials.py` warns, and the
GitHub build stops, on anything else. The home page shows only the tutorials named by `repo` under
`include` in both `index.qmd` files: add a tutorial there to feature it on the home page, where it
shows as a card (`assets/listing/tutorial-card.ejs`).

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

The Contributors page (`en/contributors.qmd`, `id/contributors.qmd`, in the Community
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

The Open data page (`en/open-data.qmd`, `id/open-data.qmd`, in the Learn menu)
lists datasets from `open-data-list.yml` in `en/` and `id/`, one entry per dataset in
each, with the same `id`. The rows are grouped by `openness`: `open`, `conditions` or
`restricted`, judged against the [Open Definition](https://opendefinition.org/od/2.1/en/).
Read the licence on the provider's own site, link it in `licence-url`, and write the day
you read it in `checked`. Themes go in `categories` and must be one of the themes listed in
[`tools/opendata.py`](tools/opendata.py), which checks the lists before every render (the
GitHub build stops when they are wrong). `python tools/opendata.py --check` checks them
by hand.

### Related communities

The Related communities page (`communities.qmd`) shows rows from `related-communities.yml` in
`en/` and `id/` (same `id` in both), drawn by `assets/listing/community-list.ejs`. Each entry
has a name, a short `focus`, a description, `links` (the first is the main page), and
optionally a member count with where and when you read it. A row shows the community's logo
if `logo` names a file in `assets/logos/` (square PNG or SVG, about 128 px), and its
`initials` on a tile until then. Ask the community before adding its logo.

### GIS jobs list

The GIS jobs page (`jobs.qmd`) lists recent posts from the
[GIS/RS Jobs - Indonesia](https://t.me/gis_id_jobs) Telegram channel. Rendering runs
[`tools/jobs.py`](tools/jobs.py) after `contributors.py`. It shows posts from the last
60 days (at most 10): the date, the first line of text, and links to the post and to the
first web page it links to. A post that is only an image shows as "Job poster (image)",
so give each poster a one-line caption (role, employer, deadline) when you post it.
Contact details in a first line are left out.

It writes `en/_jobs.md` and `id/_jobs.md`, which the GIS jobs pages include. Do not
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

Commit the files the render writes outside `_site/` (the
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

Code (the Lua filter, styles, scripts, listing templates, `tools/` and configuration) is under the
[Mozilla Public License 2.0](LICENSE), the same as the tutorials. Text, blog posts and
figures are under [CC BY 4.0](LICENSE-CONTENT.md). Logos, fonts, the OSGeo project symbols
and photos in which people can be recognised keep their own terms; `LICENSE-CONTENT.md` lists them.

## History

The chapter's first website (2019) was a Hugo site derived from
[OSGeo US](https://github.com/OSGeo-US/OSGeo-US.github.io). It is preserved on
the [`archive/hugo-2019`](../../tree/archive/hugo-2019) branch.
