# Contributing to osgeo.id

Anyone in the Indonesian open source geospatial community can write for this
site. You keep the byline, and your name is recorded permanently in the
repository's history.

*Bahasa Indonesia: lihat [bagian bawah](#panduan-singkat-bahasa-indonesia).*

## What we publish

News, event reports, tips and tricks, map showcases, project updates, conference notes:
anything useful to people doing open source geospatial work in Indonesia.

English and Bahasa Indonesia are both welcome. Write in whichever comes more
naturally; you do not need to provide both. If you write in one and someone
later translates it, both of you are credited.

## The short version

1. Fork <https://github.com/osgeoid/osgeoid.github.io>
2. Create a folder: `en/posts/YYYY-MM-DD-short-title/` (or `id/posts/…` for a
   post in Bahasa Indonesia)
3. Add `index.qmd` inside it, using the template below
4. Put any images in that same folder and reference them by filename
5. Open a pull request

You do **not** need to install Quarto or build the site. GitHub builds every pull
request to check it and publishes the site once it is merged. If the build breaks,
we will tell you what to fix.

## Post template

Copy this into `en/posts/YYYY-MM-DD-short-title/index.qmd`:

```yaml
---
title: "Your title"
description: |
  One or two sentences. This shows on the Blog listing and in link previews.
author:
  - name: Your Name
    url: https://github.com/yourusername      # optional
    affiliation: Your university or org       # optional
date: 2026-09-04
categories: [tips-and-tricks, qgis]
---

Write here in Markdown.

## A heading

Normal paragraphs. **Bold**, *italic*, [links](https://osgeo.id).

![Caption for the image](my-screenshot.png)
```

### Front matter fields

| Field | Required | Notes |
|---|---|---|
| `title` | yes | Sentence case. No trailing period. |
| `description` | yes | 1–2 sentences; shown on the listing and in social previews. |
| `author` | yes | See multiple authors below. |
| `date` | yes | `YYYY-MM-DD`. The date you wrote it. |
| `categories` | recommended | Lowercase. Reuse existing ones where they fit. |
| `translator` | if someone else translated | Who translated the post, written like `author`. Add it to **both** posts. Translators earn the translation points on the [Contributors page](https://osgeo.id/en/contributors.html). |
| `translation` | if translated | Path of the same post in the other language, e.g. `id/posts/2026-09-04-kontribusi-situs/index.qmd` (or the `en/posts/...` path, from an Indonesian post). Add it to **both** posts; the EN/ID toggle then switches between them. |

### Multiple authors

List them; everyone is credited, in order:

```yaml
author:
  - name: First Author
    url: https://github.com/first
  - name: Second Author
    affiliation: Universitas Diponegoro
```

### Existing categories

Reuse these where they fit rather than inventing near-duplicates:

Post types: `news` · `announcement` · `event-report` · `tips-and-tricks` · `map-showcase`
(Indonesian posts: `berita` · `pengumuman` · `laporan-acara` · `tips-dan-trik` · `karya-peta`).

Topics: `community` · `qgis` ·
`postgis` · `openstreetmap` · `remote-sensing` · `foss4g` · `geo-for-all`

## Tutorials

Longer, self-paced tutorials are published as their own repositories under
the `osgeoid` organisation and listed on the Learn page. See
[Add a tutorial](https://osgeo.id/en/learn/contribute.html). To start quickly, use
the [tutorial template](https://github.com/osgeoid/tutorial-template): a bilingual
Quarto site with checks and publishing set up
([live example](https://osgeo.id/tutorial-template/)).

## Not comfortable with git?

That is fine, and it is not a barrier to being published here.

Write the post however you normally write (a document, an email, a message)
and send it to the
[mailing list](https://lists.osgeo.org/mailman/listinfo/indonesia) or the
[Telegram group](https://t.me/osgeoid). Someone will help you turn it into a
pull request. **The byline stays yours**; the person who helps is a helper, not
a co-author.

## How attribution works here

Three layers, all public:

1. **On the page.** The `author` field renders under the post title and on the
   Blog listing.
2. **In git.** Your commit carries your name and GitHub account. `git log` and
   the repository's contributor graph show it permanently. This is why we ask
   you to open the pull request yourself when you can: it is what puts your
   account on the record.
3. **On every page.** *Edit this page*, *View source*, and *Report an issue*
   links point at the exact source file on GitHub, so any reader can see the
   full authorship and change history of what they are reading.

The [Contributors page](https://osgeo.id/en/contributors.html) adds all of this up as
points: tutorials, posts, translations, commits and merged pull requests. It is rebuilt
with the site. If you would rather not be listed there, tell a maintainer.

Corrections and improvements to someone else's post are welcome: open a pull
request. The original author keeps the byline; you appear in the history as
the person who made that change.

## Editing an existing page

Every page on the site has an **Edit this page** link in its sidebar. It opens
that file directly in GitHub's editor and will offer to create the pull request
for you. For typos and small corrections this is the entire workflow: no fork,
no clone.

## Reviewing and publishing

A maintainer reviews for accuracy, checks that the site builds, and merges.
We are not fussy about prose style. Things that will get comments:

- factual errors, especially about software behaviour or event details
- missing attribution for images, data, or text you did not create
- anything that conflicts with the
  [OSGeo Code of Conduct](https://www.osgeo.org/code_of_conduct/)

Merged posts appear on <https://osgeo.id/en/blog.html> (or <https://osgeo.id/id/blog.html>) a few minutes after it is merged.

## Building locally (optional)

Only needed if you want to preview your own work:

```sh
# install Quarto from https://quarto.org/docs/get-started/  (last built with 1.11.9)
quarto preview          # live preview at localhost
quarto render           # writes _site/, which is not committed
```

GitHub renders and publishes the site itself, so do not commit `_site/`.

## Licence

By contributing you agree that your text and figures are published under
[CC BY 4.0](LICENSE-CONTENT.md) and your code under the
[Mozilla Public License 2.0](LICENSE), with your name kept as the author. You
also confirm that you have the right to publish any images or data you include,
and that the people recognisable in your photos agreed to appear on the site.

---

## Panduan singkat (Bahasa Indonesia)

Siapa pun boleh menulis untuk situs ini, dan nama Anda tetap tercantum sebagai
penulis.

1. Fork <https://github.com/osgeoid/osgeoid.github.io>
2. Buat folder `id/posts/YYYY-MM-DD-judul-singkat/`
3. Tambahkan `index.qmd` memakai templat di atas
4. Letakkan gambar di folder yang sama
5. Buka pull request

Anda **tidak perlu** memasang Quarto. GitHub membangun setiap pull request untuk
memeriksanya dan menerbitkan situs setelah digabung.

Dengan berkontribusi, Anda setuju teks dan gambar Anda diterbitkan dengan lisensi
[CC BY 4.0](LICENSE-CONTENT.md) dan kode Anda dengan
[Mozilla Public License 2.0](LICENSE), dengan nama Anda tetap tercantum sebagai
penulis. Pastikan Anda berhak menerbitkan gambar dan data yang Anda sertakan, dan
orang yang dapat dikenali di foto Anda setuju tampil di situs.

**Belum terbiasa dengan git?** Tidak masalah. Tulis saja seperti biasa, lalu
kirim ke [milis](https://lists.osgeo.org/mailman/listinfo/indonesia) atau
[grup Telegram](https://t.me/osgeoid). Akan ada yang membantu memasukkannya, dan
nama Anda tetap sebagai penulis.

**Ingin menulis tutorial?** Mulailah dari
[templat tutorial](https://github.com/osgeoid/tutorial-template) dan ikuti
[Menambahkan tutorial](https://osgeo.id/id/learn/contribute.html).

Setiap halaman punya tautan **Edit this page** untuk perbaikan kecil: cukup
klik, sunting di GitHub, dan pull request dibuatkan otomatis.
