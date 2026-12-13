# osgeoid.github.io

Website of **OSGeo Indonesia**, the Indonesian local chapter of the
[Open Source Geospatial Foundation](https://www.osgeo.org/).

Live at **[osgeo.id](https://osgeo.id)** · bilingual English / Bahasa Indonesia.

## Community

| Channel | Where |
|---|---|
| Mailing list | [lists.osgeo.org/mailman/listinfo/indonesia](https://lists.osgeo.org/mailman/listinfo/indonesia) |
| Wiki | [wiki.osgeo.org/wiki/OSGeoID](https://wiki.osgeo.org/wiki/OSGeoID) |
| Telegram | [t.me/osgeoid](https://t.me/osgeoid) |
| Twitter/X | [@osgeoid](https://twitter.com/osgeoid) |

## How the site is built

[Quarto](https://quarto.org/) renders the `.qmd` sources to `docs/`, which is
what GitHub Pages serves. The rendered output is committed to the repo: there
is no CI build step, so **you must render before you push**.

```
index.qmd            root page: sends visitors to id/ or en/ by browser language
en/                  English: index, community, events, blog, osgeo, privacy
en/about/            About menu: osgeoid (OSGeo Indonesia), brand, contact
en/learn/            Learn menu: tutorials (cards from tutorials-list.yml), software, contribute
en/posts/            English blog posts
en/<tutorial>/       one forwarding page per tutorial (see Tutorials below)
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
assets/html/         lang-switcher.html (EN/ID toggle, language hint), events-filter.html
                     (hides past events) and consent.html, which loads assets/js/consent.js
assets/js/consent.js consent banner and Google Analytics (only after consent; see
                     en/privacy.qmd). Every tutorial loads it from
                     https://osgeo.id/assets/js/consent.js, so keep its path and test a
                     change on a tutorial page too
docs/                rendered site: GitHub Pages source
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

Listing a published tutorial takes four files here:

1. An entry in `en/learn/tutorials-list.yml` and one in `id/learn/tutorials-list.yml`,
   each in its own language (fields: "The card" in `contribute.qmd`).
2. A forwarding page at `en/<repo>/index.qmd` and one at `id/<repo>/index.qmd`.
   Readers who guess the site's language-first pattern (`osgeo.id/en/<repo>/`) would
   otherwise get a 404; the page sends them to `osgeo.id/<repo>/en/`. Copy an existing
   one, such as `en/gdal-oneliners/index.qmd`, and change the name and title.

The Tutorials page shows every entry, with a filter box and a category list (from each
entry's `categories`). The home page shows only the tutorials named by `repo` under
`include` in both `index.qmd` files: add a tutorial there to feature it on the home page.

Every tutorial loads the consent banner and Analytics from this site
(`assets/js/consent.js`). When a tutorial adds anything that loads from another host
(an embed, a font, a script), update both `privacy.qmd` files.

### Editing

1. Install [Quarto](https://quarto.org/docs/get-started/) (last built with 1.11.9).
2. Edit the `.qmd` files. **Every English page has an Indonesian counterpart
   under `id/`: change both.**
3. Preview locally:
   ```sh
   quarto preview
   ```
4. Render and commit:
   ```sh
   quarto render
   git add -A && git commit -m ":ok_hand: IMPROVE: ..." && git push
   ```

Pages redeploys from `master` `/docs` on push.

### CNAME

`CNAME` at the repo root is the source of truth for the custom domain. It is
declared under `project.resources` in `_quarto.yml` so `quarto render` copies it
into `docs/`: without that, Quarto cleans the output directory, deletes
`docs/CNAME`, and the custom domain gets dropped on the next deploy.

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

## History

The chapter's first website (2019) was a Hugo site derived from
[OSGeo US](https://github.com/OSGeo-US/OSGeo-US.github.io). It is preserved on
the [`archive/hugo-2019`](../../tree/archive/hugo-2019) branch.
