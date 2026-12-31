# kevinwang676.github.io

Personal site of Qixuan Wang (王启轩). It is bilingual (English / 中文), with light and dark themes. It is a plain static site: no framework and no external requests, so it loads fast from mainland China too.

The design is deliberately quiet and dense. Every page shares one frame: who this is on the left (photo, one line, bio, links), always in view, and the content on the right in small type and short rows. There are no animations and no decoration.

## Structure

```
index.html                 Home: Focus (To B / To C) · Blog · Talks & press · Background
blog/index.html            All posts
blog/<slug>/index.html     One page per post
blog/posts.json            Post list: the single source of truth for titles, dates and summaries
principles/index.html      Principles: a numbered list
blog/feed.xml              RSS (generated)
cv/index.html              Web CV + PDF downloads
404.html                   Not-found page; also redirects old URLs (/thoughts/, /publications/, /talks/ …)
assets/css/site.css        All styles; colour tokens at the top, dark theme via html[data-theme="dark"]
assets/js/site.js          Language and theme toggles
assets/img/                Photo (jpg + webp, uncropped 3:4), the Q mark (favicon.svg + PNGs), og.png (1200×630 social preview)
favicon.ico                Q mark at 16/32/48 px, for browsers and readers that ask for /favicon.ico
files/                     CV PDFs, plus paper.pdf and poster.jpg (old URLs that the CVs link to)
images/ssrn.png            Kept from the old site for the same reason
tools/blog.py              Blog builder (Python 3, standard library only)
sitemap.xml, robots.txt    For search engines (the sitemap is generated)
.nojekyll                  Tells GitHub Pages to serve the files as-is
```

## Writing a blog post

```bash
python3 tools/blog.py new my-post-slug
```

This adds an entry to `blog/posts.json` and creates `blog/my-post-slug/index.html`. Then:

1. In `blog/posts.json`, set the post's `date` (`YYYY-MM` or `YYYY-MM-DD`), `title_en` / `title_zh`, and one-sentence `dek_en` / `dek_zh`. `source_en` / `source_zh` are optional, e.g. "Adapted from my talk at …".
2. In the post's `index.html`, write the text between `<!-- prose -->` and `<!-- /prose -->`. Write every paragraph twice:

   ```html
   <p lang="en">English paragraph.</p>
   <p lang="zh-CN">中文段落。</p>
   <h2 lang="en">Heading</h2>
   <h2 lang="zh-CN">小标题</h2>
   <p class="pull" lang="en">A pull quote.</p>
   <p class="pull" lang="zh-CN">引文。</p>
   ```

3. Run `python3 tools/blog.py`.

The build rewrites everything around the text: the post page itself, older/newer links, the lists on the home page (the latest five) and on `/blog/`, the RSS feed, the sitemap, and the shared nav, left column and footer on every page. Edit those three in `tools/blog.py` (`nav`, `side`, `FOOTER`), not by hand. Running the build twice changes nothing.

## Adding a principle

In `principles/index.html`, copy one `<li>` inside `<ol class="principles">` and change the text, in English and Chinese. In English the Chinese original stays next to the title (`class="keep"`). The numbers update by themselves.

## Deploy (GitHub Pages)

This folder is the git clone of `KevinWang676/KevinWang676.github.io` (branch `master`). GitHub Pages serves the root of `master` as-is (`.nojekyll` turns Jekyll off), at https://kevinwang676.github.io/.

To publish a change:

```bash
python3 tools/blog.py          # only if you touched the blog, nav, left column or footer
git add -A
git commit -m "Describe the change"
git push
```

The live site updates a minute or two later. `.env` (the GitHub token) is in `.gitignore`: never commit it.

To preview locally (the pages use root-relative paths like `/assets/...`, so `file://` won't work):

```bash
python3 -m http.server 8000
# open http://localhost:8000
```

## Editing other content

- Every piece of text is written twice, side by side: `<span lang="en">Hello</span><span lang="zh-CN">你好</span>`. CSS shows only the active language.
- Add `class="keep"` to text that should show in both languages (e.g. 王启轩 next to the English name).
- Page titles and descriptions live in `data-title-en / data-title-zh / data-desc-en / data-desc-zh` on `<html>`.
- `?lang=zh` or `?lang=en` links straight to a language. Otherwise the site remembers the visitor's choice, or falls back to their browser language.
- **Numbers** (GitHub stars, users, followers) are written by hand in `index.html` and `cv/index.html`. In Chinese the figures use 万, so update both spans.
- **CVs:** replace `files/Qixuan_Wang_CV_EN.pdf` or `files/Qixuan_Wang_CV_ZH.pdf` with a file of the same name, then update the date labels in `cv/index.html`.
- **Social preview:** `assets/img/og.png` is a static 1200×630 image.
- **The mark:** a “Q” from Inter ExtraBold (SIL Open Font License) on an Apple-style squircle. `assets/img/favicon.svg` is the master; it turns into a light tile in dark browser themes. The same shape is inlined in the nav (in `tools/blog.py`), where it takes the site’s own light/dark colours.
- **Navigation:** Home · Blog · Principles · CV on every page; the current page is in bold. On phones (below 600px) the nav takes two rows: name and toggles on top, the four pages below.
- **Type sizes:** eight steps, `--f1` to `--f8` at the top of `site.css`. Use one of those; don't add sizes in between.
- **Links:** underlined wherever links and plain text mix, so it is always clear what can be clicked.
- **Left column:** stays in view while the page scrolls. Below 760px only the home page shows it, as a compact profile at the top; other pages go straight to their content.
- **Email links:** a click copies the address and confirms it in a small bubble right at the link (`assets/js/site.js`). Right-click, modifier-clicks and no-JS still get a normal `mailto:` link.
- **Chinese line breaks:** short lines (taglines, item notes, list rows) wrap at punctuation and spaces, never mid-word (see the `word-break: keep-all` rule near the top of `site.css`). So in those lines, join a number to its unit with `&nbsp;` (`2026&nbsp;年`, `1,000&nbsp;人`, `SEI&nbsp;膜`), and write list separators as `&nbsp;· ` so a `·` never starts a line.
