#!/usr/bin/env python3
"""Blog builder for kevinwang676.github.io (Python 3 standard library only).

    python3 tools/blog.py              Rebuild everything from blog/posts.json
    python3 tools/blog.py new SLUG     Start a new post: adds it to posts.json and creates a draft page

Source of truth
  blog/posts.json                 one entry per post: slug, date, titles, one-line summaries, source line
  blog/<slug>/index.html          the post itself; only the part between <!-- prose --> and
                                  <!-- /prose --> is yours, everything around it is regenerated

What a rebuild writes
  every post page (head, title, date, older/newer links)
  index.html                      the latest posts, between <!-- posts:home --> markers
  blog/index.html                 all posts, between <!-- posts:all --> markers
  blog/feed.xml                   RSS 2.0
  sitemap.xml
  the shared navigation, left column and footer in every page, between <!-- nav -->, <!-- side -->
                                  and <!-- footer --> markers
"""
import datetime
import email.utils
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://kevinwang676.github.io"
POSTS_JSON = ROOT / "blog" / "posts.json"
HOME_LIMIT = 5
TZ = datetime.timezone(datetime.timedelta(hours=8))  # Shanghai

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTHS_LONG = ["January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December"]
REQUIRED = ["slug", "date", "title_en", "title_zh", "dek_en", "dek_zh"]

# Pages that carry the shared nav/footer, and which nav item is current on each.
SHARED_PAGES = {"index.html": "home", "blog/index.html": "blog", "principles/index.html": "principles",
                "cv/index.html": "cv", "404.html": None}


def esc(s):
    return html.escape(s or "", quote=True)


# ---------------------------------------------------------------- dates
def parse_date(s):
    m = re.fullmatch(r"(\d{4})-(\d{2})(?:-(\d{2}))?", s or "")
    if not m:
        sys.exit(f"Bad date {s!r}: use YYYY-MM or YYYY-MM-DD")
    y, mo, d = int(m.group(1)), int(m.group(2)), m.group(3)
    return y, mo, int(d) if d else None


def en_month(p):
    y, m, _ = parse_date(p["date"])
    return f"{MONTHS[m - 1]} {y}"


def zh_month(p):
    y, m, _ = parse_date(p["date"])
    return f"{y}.{m:02d}"


def en_full(p):
    y, m, d = parse_date(p["date"])
    return f"{MONTHS_LONG[m - 1]} {d}, {y}" if d else f"{MONTHS_LONG[m - 1]} {y}"


def zh_full(p):
    y, m, d = parse_date(p["date"])
    return f"{y} 年 {m} 月 {d} 日" if d else f"{y} 年 {m} 月"


def iso_month(p):
    y, m, d = parse_date(p["date"])
    return f"{y:04d}-{m:02d}-{d:02d}" if d else f"{y:04d}-{m:02d}"


def as_datetime(p):
    y, m, d = parse_date(p["date"])
    return datetime.datetime(y, m, d or 1, 9, 0, tzinfo=TZ)


def iso_date(p):
    y, m, d = parse_date(p["date"])
    return f"{y:04d}-{m:02d}-{(d or 1):02d}"


# ---------------------------------------------------------------- data
def load_posts():
    posts = json.loads(POSTS_JSON.read_text(encoding="utf-8"))
    seen = set()
    for p in posts:
        for k in REQUIRED:
            if not p.get(k):
                sys.exit(f"posts.json: post {p.get('slug', '?')!r} is missing {k!r}")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", p["slug"]):
            sys.exit(f"posts.json: slug {p['slug']!r} must be lowercase words joined by hyphens")
        if p["slug"] in seen:
            sys.exit(f"posts.json: duplicate slug {p['slug']!r}")
        seen.add(p["slug"])
        parse_date(p["date"])
    # newest first; posts with the same date keep their order in posts.json
    return sorted(posts, key=lambda p: tuple(x or 0 for x in parse_date(p["date"])), reverse=True)


def replace_between(text, name, new, path):
    pat = re.compile(r"(<!-- %s -->)(.*?)(<!-- /%s -->)" % (re.escape(name), re.escape(name)), re.S)
    if not pat.search(text):
        sys.exit(f"{path}: markers <!-- {name} --> … <!-- /{name} --> not found")
    return pat.sub(lambda m: m.group(1) + new + m.group(3), text, count=1)


def bi(en, zh):
    return f'<span lang="en">{en}</span><span lang="zh-CN">{zh}</span>'


# ---------------------------------------------------------------- shared chrome
# The site mark, as in assets/img/favicon.svg: a 'Q' from Inter ExtraBold (SIL Open Font License)
# on an Apple-style squircle, in a 32-unit grid. Tile and letter take the theme colours from CSS.
MARK_TILE = "M32.0 16.0 L31.9 23.6 L31.7 26.0 L31.3 27.7 L30.7 28.9 L29.9 29.9 L28.9 30.7 L27.7 31.3 L26.0 31.7 L23.6 31.9 L16.0 32.0 L8.4 31.9 L6.0 31.7 L4.3 31.3 L3.1 30.7 L2.1 29.9 L1.3 28.9 L0.7 27.7 L0.3 26.0 L0.1 23.6 L0.0 16.0 L0.1 8.4 L0.3 6.0 L0.7 4.3 L1.3 3.1 L2.1 2.1 L3.1 1.3 L4.3 0.7 L6.0 0.3 L8.4 0.1 L16.0 0.0 L23.6 0.1 L26.0 0.3 L27.7 0.7 L28.9 1.3 L29.9 2.1 L30.7 3.1 L31.3 4.3 L31.7 6.0 L31.9 8.4Z"
MARK_Q = "M14.26 18.51H17.89L19.49 20.54L21.47 22.82L24.71 26.73H20.74L18.61 24.08L17.11 22.26ZM16 25.55Q13.44 25.55 11.39 24.39Q9.34 23.23 8.15 21.05Q6.96 18.87 6.96 15.81Q6.96 12.73 8.15 10.54Q9.34 8.36 11.39 7.2Q13.44 6.05 16 6.05Q18.56 6.05 20.6 7.2Q22.65 8.36 23.84 10.54Q25.04 12.73 25.04 15.81Q25.04 18.88 23.84 21.06Q22.65 23.24 20.6 24.4Q18.56 25.55 16 25.55ZM16 21.57Q17.36 21.57 18.35 20.89Q19.35 20.21 19.9 18.92Q20.44 17.63 20.44 15.81Q20.44 13.98 19.9 12.68Q19.35 11.39 18.35 10.71Q17.36 10.03 16 10.03Q14.65 10.03 13.66 10.71Q12.66 11.39 12.11 12.68Q11.56 13.98 11.56 15.81Q11.56 17.63 12.11 18.92Q12.66 20.21 13.66 20.89Q14.65 21.57 16 21.57Z"
MARK = (f'<svg class="nav__mark" viewBox="0 0 32 32" aria-hidden="true" focusable="false">'
        f'<path class="nav__tile" d="{MARK_TILE}"/><path class="nav__q" d="{MARK_Q}"/></svg>')


def nav(active, current="page"):
    # current="page" on the page itself; "true" inside its section (a blog post under Blog)
    cur = lambda k: f' aria-current="{current}"' if active == k else ""
    tab = lambda en, zh: f'<span lang="en" data-t="{en}">{en}</span><span lang="zh-CN" data-t="{zh}">{zh}</span>'
    return f"""
  <header class="nav">
    <div class="wrap nav__inner">
      <a class="nav__name" href="/">{MARK}<span class="nav__text">{bi("Qixuan Wang", "王启轩")}</span></a>
      <nav class="nav__links" aria-label="Primary" data-aria-en="Primary" data-aria-zh="主导航">
        <a href="/"{cur("home")}>{tab("Home", "主页")}</a>
        <a href="/blog/"{cur("blog")}>{tab("Blog", "博客")}</a>
        <a href="/principles/"{cur("principles")}>{tab("Principles", "原则")}</a>
        <a href="/cv/"{cur("cv")}>{tab("CV", "简历")}</a>
      </nav>
      <div class="nav__tools">
        <span class="nav__sep" aria-hidden="true"></span>
        <button class="tool tool--lang" type="button" data-action="lang" data-aria-en="切换到中文" data-aria-zh="Switch to English" aria-label="切换到中文">{bi("中文", "EN")}</button>
        <button class="tool tool--theme" type="button" data-action="theme" data-aria-en="Switch between light and dark" data-aria-zh="切换浅色 / 深色模式" aria-label="Switch between light and dark">
          <svg class="icon-moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20.4 14.6A8.4 8.4 0 0 1 9.4 3.6a8.4 8.4 0 1 0 11 11Z" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>
          <svg class="icon-sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.2" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>
        </button>
      </div>
    </div>
  </header>
  """


def side(home=False):
    # Who this is: the left column of every page. On phones only the home page shows it.
    # The name is the page's h1 on the home page, plain text elsewhere.
    tag = 'h1 class="name" id="name"' if home else 'p class="name"'
    return f"""
      <picture>
        <source type="image/webp" srcset="/assets/img/photo-320.webp 320w, /assets/img/photo-640.webp 640w" sizes="152px">
        <img class="avatar" src="/assets/img/photo-640.jpg" srcset="/assets/img/photo-320.jpg 320w, /assets/img/photo-640.jpg 640w" sizes="152px" width="152" height="203"
          alt="Portrait of Qixuan Wang" data-alt-en="Portrait of Qixuan Wang" data-alt-zh="王启轩的照片">
      </picture>
      <{tag}><span lang="en">Qixuan Wang<span class="keep" lang="zh-CN">王启轩</span></span><span lang="zh-CN">王启轩<span class="keep" lang="en">Qixuan Wang</span></span></{tag.split()[0]}>
      <p class="lead">
        <span lang="en">I build AI that creates value: it helps factories cut costs and work more efficiently, and gives users better AI services.</span>
        <span lang="zh-CN"><span class="nw">做有价值的 AI：</span><span class="nw">帮工厂降本增效，</span><span class="nw">为用户创造更好的 AI 服务。</span></span>
      </p>
      <p class="bio">
        <span lang="en">Ph.D. student at Shanghai Innovation Institute and Shanghai Jiao Tong University. Founder of DoingDream (<span class="nw">书梦AI</span>). Previously at Northwestern (M.S., AI), Duke Kunshan and Duke (B.S., applied math), and Xiaomi.</span>
        <span lang="zh-CN">上海创智学院&nbsp;×&nbsp;上海交通大学联合培养博士生，书梦&nbsp;AI&nbsp;创始人。本科在昆山杜克大学和杜克大学学应用数学，硕士在美国西北大学读人工智能，<span class="nw">曾在小米实习。</span></span>
      </p>
      <p class="links">
        <a href="mailto:qixuanwang@sjtu.edu.cn">qixuanwang@sjtu.edu.cn</a>
        <a href="https://github.com/KevinWang676">GitHub</a>
        <a href="https://space.bilibili.com/501495851">{bi("Bilibili", "B 站")}</a>
        <a href="https://www.linkedin.com/in/qixuan-wang-91504632b/">LinkedIn</a>
        <a href="https://huggingface.co/kevinwang676">Hugging Face</a>
      </p>
    """


FOOTER = f"""
  <footer class="footer">
    <div class="wrap footer__inner">
      <p><span class="copy">©</span> <span data-year>2026</span> Qixuan Wang <span class="keep" lang="zh-CN">王启轩</span> · {bi("Shanghai", "上海")}</p>
      <p class="footer__links">
        <a href="mailto:qixuanwang@sjtu.edu.cn">qixuanwang@sjtu.edu.cn</a>
        <a href="https://github.com/KevinWang676">GitHub</a>
        <a href="/blog/feed.xml">RSS</a>
      </p>
    </div>
  </footer>
  """

HEAD_COMMON = """  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">"""

HEAD_TAIL = """  <link rel="icon" href="/assets/img/favicon.svg" type="image/svg+xml">
  <link rel="icon" href="/assets/img/favicon-32.png" sizes="32x32" type="image/png">
  <link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">
  <link rel="alternate" type="application/rss+xml" title="Qixuan Wang — Blog" href="/blog/feed.xml">
  <script>
    (function () {
      var d = document.documentElement, s = null;
      try { s = window.localStorage; } catch (e) {}
      function get(k) { try { return s && s.getItem(k); } catch (e) { return null; } }
      var q = (location.search.match(/[?&]lang=(zh|en)/) || [])[1];
      var l = q || get("qw-lang") || ((navigator.language || "").toLowerCase().indexOf("zh") === 0 ? "zh" : "en");
      if (l !== "zh") l = "en";
      d.setAttribute("data-lang", l);
      d.lang = l === "zh" ? "zh-CN" : "en";
      var t = get("qw-theme");
      if (t !== "dark" && t !== "light") t = window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
      d.setAttribute("data-theme", t);
      d.className += " js";
      var title = d.getAttribute("data-title-" + l);
      if (title) document.title = title;
    })();
  </script>
  <link rel="stylesheet" href="/assets/css/site.css">"""


# ---------------------------------------------------------------- lists
def post_rows(posts):
    rows = []
    for p in posts:
        rows.append(f"""
          <li>
            <time class="when" datetime="{iso_month(p)}">{bi(en_month(p), zh_month(p))}</time>
            <div><a class="t" href="/blog/{p['slug']}/">{bi(esc(p['title_en']), esc(p['title_zh']))}</a>
              <span class="m">{bi(esc(p['dek_en']), esc(p['dek_zh']))}</span></div>
          </li>""")
    return "".join(rows) + "\n        "


# ---------------------------------------------------------------- post pages
SAMPLE_PROSE = """
          <p lang="en">Write the English text here. Every paragraph comes in two versions, side by side.</p>
          <p lang="zh-CN">在这里写中文正文。每一段都有中英文两个版本，并排放置。</p>

          <h2 lang="en">A section heading</h2>
          <h2 lang="zh-CN">小标题</h2>
          <p lang="en">Use <strong>strong</strong> for emphasis, and <code>class="pull"</code> on a paragraph for a pull quote.</p>
          <p lang="zh-CN">用 <strong>strong</strong> 表示强调；给段落加上 <code>class="pull"</code> 就是引文样式。</p>
          <p class="pull" lang="en">A sentence worth remembering.</p>
          <p class="pull" lang="zh-CN">一句值得记住的话。</p>
        """


def pager(posts, i):
    parts = []
    if i + 1 < len(posts):
        o = posts[i + 1]
        parts.append(f"""
          <a class="older" href="/blog/{o['slug']}/"><small>{bi("← Older", "← 上一篇")}</small><span class="t">{bi(esc(o['title_en']), esc(o['title_zh']))}</span></a>""")
    if i > 0:
        n = posts[i - 1]
        parts.append(f"""
          <a class="newer" href="/blog/{n['slug']}/"><small>{bi("Newer →", "下一篇 →")}</small><span class="t">{bi(esc(n['title_en']), esc(n['title_zh']))}</span></a>""")
    return "".join(parts) + "\n        "


def post_page(p, prose, pager_html):
    url = f"{SITE}/blog/{p['slug']}/"
    ld = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": p["title_en"],
        "alternativeHeadline": p["title_zh"],
        "description": p["dek_en"],
        "datePublished": iso_date(p),
        "inLanguage": ["en", "zh-CN"],
        "url": url,
        "mainEntityOfPage": url,
        "image": f"{SITE}/assets/img/og.png",
        "author": {"@type": "Person", "name": "Qixuan Wang", "alternateName": "王启轩", "url": SITE + "/"},
    }
    source = ""
    if p.get("source_en") or p.get("source_zh"):
        source = f"""
          <p class="post__source">{bi(esc(p.get('source_en', '')), esc(p.get('source_zh', '')))}</p>"""
    return f"""<!DOCTYPE html>
<html lang="en" data-lang="en" data-theme="light"
  data-title-en="{esc(p['title_en'])} — Qixuan Wang"
  data-title-zh="{esc(p['title_zh'])} — 王启轩"
  data-desc-en="{esc(p['dek_en'])}"
  data-desc-zh="{esc(p['dek_zh'])}">
<head>
{HEAD_COMMON}
  <title>{esc(p['title_en'])} — Qixuan Wang</title>
  <meta name="description" content="{esc(p['dek_en'])}">
  <meta name="author" content="Qixuan Wang">
  <meta name="theme-color" content="#ffffff">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="Qixuan Wang">
  <meta property="og:locale" content="en_US">
  <meta property="og:locale:alternate" content="zh_CN">
  <meta property="og:title" content="{esc(p['title_en'])} · {esc(p['title_zh'])}">
  <meta property="og:description" content="{esc(p['dek_en'])}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{SITE}/assets/img/og.png">
  <meta property="article:published_time" content="{iso_date(p)}">
  <meta name="twitter:card" content="summary_large_image">
{HEAD_TAIL}
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
  <a class="skip" href="#main">{bi("Skip to content", "跳到正文")}</a>
  <!-- nav -->{nav("blog", "true")}<!-- /nav -->

  <div class="wrap frame">
    <aside class="side"><!-- side -->{side()}<!-- /side --></aside>
    <main id="main">
      <article class="post">
        <header>
          <p class="post__meta"><a href="/blog/">{bi("← All posts", "← 全部文章")}</a><time datetime="{esc(p['date'])}">{bi(en_full(p), zh_full(p))}</time></p>
          <h1 class="post__title">{bi(esc(p['title_en']), esc(p['title_zh']))}</h1>
          <p class="post__dek">{bi(esc(p['dek_en']), esc(p['dek_zh']))}</p>{source}
        </header>

        <div class="prose">
          <!-- prose -->{prose}<!-- /prose -->
        </div>

        <nav class="pager" aria-label="More posts" data-aria-en="More posts" data-aria-zh="更多文章">{pager_html}</nav>
      </article>
    </main>
  </div>
  <!-- footer -->{FOOTER}<!-- /footer -->
  <script src="/assets/js/site.js" defer></script>
</body>
</html>
"""


def read_prose(path):
    text = path.read_text(encoding="utf-8")
    m = re.search(r"<!-- prose -->(.*?)<!-- /prose -->", text, re.S)
    if not m:
        sys.exit(f"{path}: <!-- prose --> … <!-- /prose --> markers not found")
    return m.group(1)


# ---------------------------------------------------------------- feed + sitemap
def feed(posts):
    items = []
    for p in posts:
        url = f"{SITE}/blog/{p['slug']}/"
        items.append(f"""    <item>
      <title>{esc(p['title_en'])} · {esc(p['title_zh'])}</title>
      <link>{url}</link>
      <guid isPermaLink="true">{url}</guid>
      <pubDate>{email.utils.format_datetime(as_datetime(p))}</pubDate>
      <description>{esc(p['dek_en'])} {esc(p['dek_zh'])}</description>
    </item>""")
    built = email.utils.format_datetime(as_datetime(posts[0])) if posts else ""
    return f"""<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>Qixuan Wang — Blog</title>
    <link>{SITE}/blog/</link>
    <atom:link href="{SITE}/blog/feed.xml" rel="self" type="application/rss+xml"/>
    <description>Notes on AI, manufacturing and building companies. 关于 AI、制造业与创业的笔记。</description>
    <language>en</language>
    <lastBuildDate>{built}</lastBuildDate>
{chr(10).join(items)}
  </channel>
</rss>
"""


def sitemap(posts):
    today = datetime.date.today().isoformat()
    urls = [("/", today), ("/blog/", iso_date(posts[0]) if posts else today), ("/principles/", today), ("/cv/", today)]
    urls += [(f"/blog/{p['slug']}/", iso_date(p)) for p in posts]
    body = "\n".join(f"  <url><loc>{SITE}{u}</loc><lastmod>{d}</lastmod></url>" for u, d in urls)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{body}
</urlset>
"""


# ---------------------------------------------------------------- commands
def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    old = path.read_text(encoding="utf-8") if path.exists() else None
    if old != text:
        path.write_text(text, encoding="utf-8")
        print("  wrote", path.relative_to(ROOT))


def build():
    posts = load_posts()
    print(f"{len(posts)} posts")
    for i, p in enumerate(posts):
        path = ROOT / "blog" / p["slug"] / "index.html"
        if not path.exists():
            sys.exit(f"{path.relative_to(ROOT)} does not exist (run: python3 tools/blog.py new {p['slug']})")
        write(path, post_page(p, read_prose(path), pager(posts, i)))

    # Generated lists, plus the shared nav and footer, in the hand-written pages
    lists = {
        "index.html": [("posts:home", post_rows(posts[:HOME_LIMIT]))],
        "blog/index.html": [("posts:all", post_rows(posts))],
    }
    for rel, active in SHARED_PAGES.items():
        path = ROOT / rel
        text = path.read_text(encoding="utf-8")
        for name, content in lists.get(rel, []):
            text = replace_between(text, name, content, path)
        text = replace_between(text, "nav", nav(active), path)
        text = replace_between(text, "footer", FOOTER, path)
        if "<!-- side -->" in text:
            text = replace_between(text, "side", side(home=active == "home"), path)
        write(path, text)

    write(ROOT / "blog" / "feed.xml", feed(posts))
    write(ROOT / "sitemap.xml", sitemap(posts))
    print("done")


def new(slug):
    posts = json.loads(POSTS_JSON.read_text(encoding="utf-8"))
    if any(p["slug"] == slug for p in posts):
        sys.exit(f"{slug!r} already exists in posts.json")
    entry = {
        "slug": slug,
        "date": datetime.date.today().isoformat(),
        "title_en": "Title",
        "title_zh": "标题",
        "dek_en": "One sentence that says what this post is about.",
        "dek_zh": "用一句话说清这篇文章讲什么。",
        "source_en": "",
        "source_zh": "",
    }
    posts.insert(0, entry)
    POSTS_JSON.write_text(json.dumps(posts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    path = ROOT / "blog" / slug / "index.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"<!-- prose -->{SAMPLE_PROSE}<!-- /prose -->\n", encoding="utf-8")
    build()
    print(f"\nNew post: blog/{slug}/index.html\n"
          f"1. Edit its title, date and summary in blog/posts.json\n"
          f"2. Write the text between <!-- prose --> and <!-- /prose --> in the page\n"
          f"3. Run: python3 tools/blog.py")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        build()
    elif args[0] == "new" and len(args) == 2:
        new(args[1])
    else:
        sys.exit(__doc__)
