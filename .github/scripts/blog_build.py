# بناء «مدونة حسان الضويحي» من ملفات blog/content إلى صفحات ثابتة في blog/
# التشغيل: python .github/scripts/blog_build.py  (يحتاج PyYAML)
import hashlib
import html
import json
import re
from datetime import date, datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2] / "blog"
CONTENT = ROOT / "content"
OUT_POSTS = ROOT / "w"
CATS = ["مقالات", "خواطر", "أفكار"]
MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
          "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
FONTS = ("https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;700"
         "&family=Readex+Pro:wght@500;600;700&display=swap")

QUILL = ('<svg class="logo" aria-hidden="true" viewBox="0 0 48 48"><rect width="48" height="48" rx="{rx}" fill="#4f8f14"/>'
         '<path d="M40 6C29 8 20 16 17.5 31L16.5 33.5L20 33C31 30 38.5 20 40 6Z" fill="#fff"/>'
         '<path d="M17 33L35 12" stroke="#4f8f14" stroke-width="1.6" fill="none"/>'
         '<path d="M18.6 22.5L24 24.6L18.9 21.3ZM22.5 15.5L28 17.4L23.3 14.6ZM27.5 26.5L31.8 23.6L28.6 27Z" fill="#4f8f14"/>'
         '<path d="M10 40L18 31.5" stroke="#fff" stroke-width="2.2" stroke-linecap="round" fill="none"/></svg>')

SEARCH_ICON = ('<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
               'stroke-width="2.4" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>')

THEME_INIT = ("<script>try{var t=localStorage.getItem('s24blog-theme');"
              "if(t==='dark'||(!t&&matchMedia('(prefers-color-scheme: dark)').matches))"
              "document.documentElement.classList.add('n')}catch(e){}</script>")

e = html.escape


def load_site():
    data = yaml.safe_load((ROOT / "site.yml").read_text(encoding="utf-8")) or {}
    return {
        "name": str(data.get("name") or "حسان الضويحي").strip(),
        "title": str(data.get("title") or "رأيٌ وفكر").strip(),
        "about": str(data.get("about") or "").strip(),
        "note": str(data.get("note") if data.get("note") is not None else "آراء شخصية لا تمثل سوريا 24.").strip(),
        "noindex": bool(data.get("noindex", True)),
    }


def parse(path):
    text = path.read_text(encoding="utf-8")
    meta, body = {}, text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if m:
        meta = yaml.safe_load(m.group(1)) or {}
        body = m.group(2)
    if "body" in meta and not body.strip():
        body = str(meta.pop("body"))
    return meta, body


def to_date(v):
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    try:
        return datetime.strptime(str(v)[:10], "%Y-%m-%d").date()
    except ValueError:
        return date.today()


def ar_date(d):
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def minutes_label(n):
    if n <= 1:
        return "دقيقة واحدة"
    if n == 2:
        return "دقيقتان"
    if n <= 10:
        return f"{n} دقائق"
    return f"{n} دقيقة"


def plain(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def add_heading_ids(body):
    toc = []

    def repl(m):
        attrs, inner = m.group(1), m.group(2)
        n = len(toc) + 1
        hid = f"sec-{n}"
        toc.append((hid, plain(inner)))
        attrs = re.sub(r'\s+id="[^"]*"', "", attrs)
        return f'<h2{attrs} id="{hid}">{inner}</h2>'

    body = re.sub(r"<h2([^>]*)>(.*?)</h2>", repl, body, flags=re.S | re.I)
    return body, toc


def load_posts():
    posts = []
    for p in sorted(CONTENT.glob("*.html")):
        meta, body = parse(p)
        if meta.get("draft"):
            continue
        title = str(meta.get("title") or "").strip()
        if not title:
            continue
        cat = str(meta.get("category") or "").strip()
        if cat not in CATS:
            cat = CATS[0]
        d = to_date(meta.get("date") or date.today())
        body, toc = add_heading_ids(body)
        words = len(plain(body).split())
        summary = str(meta.get("summary") or "").strip()
        if not summary:
            txt = plain(body)
            summary = txt[:160] + ("…" if len(txt) > 160 else "")
        posts.append({
            "slug": p.stem, "title": title, "cat": cat, "date": d,
            "summary": summary, "body": body, "toc": toc, "words": words,
            "mins": max(1, round(words / 180)),
        })
    posts.sort(key=lambda x: (x["date"], x["slug"]), reverse=True)
    return posts


def asset_version():
    h = hashlib.sha1()
    for f in sorted((ROOT / "assets").glob("*")):
        h.update(f.read_bytes())
    return h.hexdigest()[:8]


def head(site, title, desc, base, ver):
    robots = '<meta name="robots" content="noindex">' if site["noindex"] else ""
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{robots}
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<link rel="icon" href="{base}assets/icon.svg" type="image/svg+xml">
<link rel="icon" href="{base}assets/icon-192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="{base}assets/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS.replace('&', '&amp;')}">
<link rel="stylesheet" href="{base}assets/blog.css?v={ver}">
{THEME_INIT}
</head>
<body>
"""


def header(site, base, active):
    home = base or "./"
    nav = [("الرئيسية", home, active == "home")]
    nav += [(c, f"{base}?c={c}", active == c) for c in CATS]
    links = "".join(
        f'<a href="{href}"{" class=\"on\" aria-current=\"page\"" if on else ""}>{e(label)}</a>'
        for label, href, on in nav)
    return f"""<header class="top"><div class="top-in">
<a class="brand" href="{home}">{QUILL.format(rx=7)}<span class="bar" aria-hidden="true"></span><span>{e(site['name'])}</span></a>
<button type="button" class="mode" aria-label="تبديل الوضع الليلي والنهاري"><span class="pill"><span class="knob"></span></span></button>
</div></header>
<nav class="sections" aria-label="أقسام المدونة"><div class="wrap">{links}</div></nav>
"""


def footer(site):
    note = f'<p class="note">{e(site["note"])}</p>' if site["note"] else ""
    return f"""<footer class="foot"><p>© {date.today().year} {e(site['name'])}، جميع الحقوق محفوظة.</p>{note}</footer>
"""


def search_form(base, big):
    cls = "search big" if big else "search"
    return f"""<form class="{cls}" role="search" action="{base or './'}" method="get">
<input type="search" name="q" aria-label="ابحث في الكتابات" placeholder="ابحث في كتاباتي...">
<button type="submit" aria-label="بحث">{SEARCH_ICON}</button>
</form>"""


def card(p, base):
    text = f"{p['title']} {p['summary']} {p['cat']}"
    return f"""<a class="card" href="{base}w/{e(p['slug'])}/" data-cat="{e(p['cat'])}" data-text="{e(text)}">
<span class="tag">{e(p['cat'])}</span>
<span class="ct">{e(p['title'])}</span>
<span class="cx">{e(p['summary'])}</span>
<span class="cm"><span>{ar_date(p['date'])}</span><span>{minutes_label(p['mins'])} قراءة</span></span>
</a>"""


def build_home(site, posts, ver):
    base = ""
    chips = "".join(
        f'<button type="button" class="chip" data-cat="{c}" aria-pressed="{"true" if c == "الكل" else "false"}">{c}</button>'
        for c in ["الكل"] + CATS)
    cards = "\n".join(card(p, base) for p in posts)
    about = f'<p class="about">{e(site["about"])}</p>' if site["about"] else ""
    words = site["title"].split()
    if len(words) > 1:
        title_html = e(" ".join(words[:-1])) + f' <span class="g">{e(words[-1])}</span>'
    else:
        title_html = f'<span class="g">{e(site["title"])}</span>'
    out = head(site, f"{site['title']} | {site['name']}", site["about"] or f"{site['title']}: كتابات {site['name']}", base, ver)
    out += header(site, base, "home")
    out += f"""<section class="band home">
<h1>{title_html}</h1>
{about}
{search_form(base, True)}
<div class="chips" role="group" aria-label="التصنيف">{chips}</div>
</section>
<main class="wrap list">
<div class="list-head"><h2>أحدث الكتابات</h2><span class="count" aria-live="polite"></span></div>
<div class="cards">
{cards}
</div>
<p class="empty" hidden>لا توجد كتابات تطابق ما تبحث عنه.</p>
<nav class="pager" aria-label="صفحات الكتابات" hidden></nav>
</main>
"""
    out += footer(site)
    out += f'<script src="{base}assets/blog.js?v={ver}"></script>\n</body>\n</html>\n'
    (ROOT / "index.html").write_text(out, encoding="utf-8")


def build_post(site, p, prev, nxt, ver):
    base = "../../"
    toc_links = "".join(f'<a href="#{hid}">{e(t)}</a>' for hid, t in p["toc"])
    has_toc = len(p["toc"]) >= 2
    toc_side = f"""<nav class="toc-side" aria-label="محتويات الكتابة"><div class="toc-title">محتويات الكتابة</div>{toc_links}</nav>""" if has_toc else '<div class="toc-side empty-col"></div>'
    toc_box = f"""<details class="toc-box"><summary><span><strong>محتويات الكتابة</strong> · {len(p['toc'])} أقسام</span></summary><div>{toc_links}</div></details>""" if has_toc else ""
    pn = ""
    if prev or nxt:
        a = (f'<a class="pn" href="{base}w/{e(prev["slug"])}/"><span>السابقة</span><strong>{e(prev["title"])}</strong></a>'
             if prev else "<span></span>")
        b = (f'<a class="pn next" href="{base}w/{e(nxt["slug"])}/"><span>التالية</span><strong>{e(nxt["title"])}</strong></a>'
             if nxt else "<span></span>")
        pn = f'<div class="pns">{a}{b}</div>'
    about = e(site["about"]) if site["about"] else ""
    out = head(site, f"{p['title']} | {site['title']} | {site['name']}", p["summary"], base, ver)
    out += header(site, base, p["cat"])
    out += f"""<section class="band slim">{search_form(base, False)}</section>
<main class="wrap post">
{toc_side}
<article class="art">
<div class="crumb"><a href="{base or './'}">{e(site['title'])}</a><span>›</span><a href="{base}?c={e(p['cat'])}">{e(p['cat'])}</a><span>›</span><span>{e(p['title'])}</span></div>
<h1>{e(p['title'])}</h1>
<div class="byline">{QUILL.format(rx=24)}<span class="by"><span>بقلم <strong>{e(site['name'])}</strong></span><span class="mute">{ar_date(p['date'])} · {minutes_label(p['mins'])} قراءة</span></span><span class="tag">{e(p['cat'])}</span></div>
{toc_box}
<div class="body">
{p['body']}
</div>
{pn}
</article>
<aside class="side">
<div class="info"><div class="info-h">هذه الكتابة</div><dl>
<dt>التصنيف</dt><dd>{e(p['cat'])}</dd>
<dt>نُشرت</dt><dd>{ar_date(p['date'])}</dd>
<dt>القراءة</dt><dd>{minutes_label(p['mins'])}</dd>
<dt>الكلمات</dt><dd>{p['words']}</dd>
</dl></div>
<div class="author">{QUILL.format(rx=24)}<div class="an">{e(site['name'])}</div><p>{about}</p><a class="all" href="{base}">كل كتاباتي</a></div>
</aside>
</main>
"""
    out += footer(site)
    out += f'<script src="{base}assets/blog.js?v={ver}"></script>\n</body>\n</html>\n'
    d = OUT_POSTS / p["slug"]
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(out, encoding="utf-8")


def main():
    site = load_site()
    posts = load_posts()
    ver = asset_version()
    if OUT_POSTS.exists():
        for f in OUT_POSTS.glob("*/index.html"):
            f.unlink()
        for d in OUT_POSTS.iterdir():
            if d.is_dir() and not any(d.iterdir()):
                d.rmdir()
    build_home(site, posts, ver)
    for i, p in enumerate(posts):
        nxt = posts[i - 1] if i > 0 else None      # الأحدث
        prev = posts[i + 1] if i + 1 < len(posts) else None  # الأقدم
        build_post(site, p, prev, nxt, ver)
    print(json.dumps({"posts": len(posts)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
