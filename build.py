"""Builds the static site into docs/ (served by GitHub Pages).

Content lives in content/pages/*.html and content/articles/*.html.
Each file starts with a meta block:
<!--
title: Page title
description: Meta description
path: /about/            (pages only; articles get /articles/<slug>/)
date: 2026-12-21         (articles only)
-->
Run: python build.py
"""
import html, json, re, shutil
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "docs"
SITE = "https://thedogtastic.com"
NAME = "TheDogtastic"

HEAD_SCRIPTS = """<script data-cfasync="false" src="https://cmp.gatekeeperconsent.com/min.js"></script>
<script data-cfasync="false" src="https://the.gatekeeperconsent.com/cmp.min.js"></script>
<script async src="//www.ezojs.com/ezoic/sa.min.js"></script>
<script>
    window.ezstandalone = window.ezstandalone || {};
    ezstandalone.cmd = ezstandalone.cmd || [];
</script>
<script src="//ezoicanalytics.com/analytics.js"></script>
<meta name="google-adsense-account" content="ca-pub-9096132468414887">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-9096132468414887" crossorigin="anonymous"></script>"""


def ad(location):
    return ('<script>ezstandalone.cmd.push(function () { '
            f'ezstandalone.showAds({{ location: "{location}" }}); }});</script>')


LOGO = ('<svg viewBox="0 0 64 64" width="30" height="30" aria-hidden="true"><g fill="currentColor">'
        '<ellipse cx="32" cy="42" rx="14" ry="12"/><ellipse cx="14" cy="28" rx="6" ry="8"/>'
        '<ellipse cx="50" cy="28" rx="6" ry="8"/><ellipse cx="24" cy="15" rx="6" ry="8"/>'
        '<ellipse cx="40" cy="15" rx="6" ry="8"/></g></svg>')

NAV = [("/calculators/", "Calculators"), ("/articles/", "Dog Care Guides"), ("/breeds/", "Breeds"), ("/videos/", "Videos"), ("/about/", "About"), ("/contact/", "Contact")]


def video_embed(video_id):
    """Ezoic Open Video player (embed code from the Ezoic Videos dashboard)."""
    return ('<div class="video">'
            '<script data-ezscrex="false" data-cfasync="false">(window.openVideoPlayers = window.openVideoPlayers || [])'
            f".push({{target: document.currentScript, videoID: '{video_id}'}});</script>"
            '<script async data-ezscrex="false" data-cfasync="false" src="https://open.video/video.js"></script></div>')


def with_video(body, video_id):
    """Put a video player before the first <h2> of an article."""
    if not video_id:
        return body
    i = body.find("<h2")
    return body[:i] + video_embed(video_id) + "\n" + body[i:] if i >= 0 else video_embed(video_id) + body


def parse(path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"\s*<!--(.*?)-->\s*", raw, re.S)
    meta = {}
    for line in m.group(1).strip().splitlines():
        k, v = line.split(":", 1)
        meta[k.strip()] = v.strip()
    meta["body"] = raw[m.end():]
    meta["slug"] = path.stem
    if "date" in meta:
        from datetime import date
        d = date.fromisoformat(meta["date"])
        meta["date_label"] = f"{d:%B} {d.day}, {d.year}"
    return meta


def layout(title, description, path, body, schema=None, robots="index,follow"):
    url = SITE + path
    calc_paths = ("/calculators/", "/calculator/", "/chocolate-toxicity-calculator/", "/dog-food-calculator/")
    nav = "".join(f'<a href="{h}"{" aria-current=page" if path.startswith(h) or (h == "/calculators/" and path in calc_paths) else ""}>{t}</a>' for h, t in NAV)
    ld = f'<script type="application/ld+json">{json.dumps(schema)}</script>' if schema else ""
    full_title = title if NAME in title else f"{title} | {NAME}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
{HEAD_SCRIPTS}
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(full_title)}</title>
<meta name="description" content="{html.escape(description)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{NAME}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:url" content="{url}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/styles.css?v=2">
{ld}
</head>
<body>
<header class="site-header">
  <div class="wrap header-row">
    <a class="brand" href="/">{LOGO}<span>The<b>Dog</b>tastic</span></a>
    <button class="menu-btn" aria-label="Open menu" aria-expanded="false" onclick="var n=document.getElementById('nav');n.classList.toggle('open');this.setAttribute('aria-expanded',n.classList.contains('open'))">&#9776;</button>
    <nav id="nav">{nav}</nav>
  </div>
</header>
<main>
{body}
</main>
<footer class="site-footer">
  <div class="wrap footer-row">
    <div><a class="brand" href="/">{LOGO}<span>The<b>Dog</b>tastic</span></a>
    <p>Practical, research-based help for dog owners.</p></div>
    <div class="footer-links">
      <a href="/calculator/">Dog Age Calculator</a><a href="/chocolate-toxicity-calculator/">Chocolate Toxicity Calculator</a><a href="/dog-food-calculator/">Dog Food Calculator</a><a href="/articles/">Dog Care Guides</a><a href="/breeds/">Dog Breeds</a><a href="/videos/">Dog Videos</a>
      <a href="/about/">About</a><a href="/contact/">Contact</a>
      <a href="/privacy-policy/">Privacy Policy</a><a href="/terms/">Terms of Use</a><a href="/disclaimer/">Disclaimer</a>
    </div>
  </div>
  <div class="wrap legal">&copy; 2023&ndash;2026 {NAME}. Information on this site is general and is not veterinary advice.</div>
</footer>
</body>
</html>
"""


def write(path, content):
    dest = OUT / path.strip("/") / "index.html" if path.endswith("/") else OUT / path.lstrip("/")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content, encoding="utf-8")


def insert_mid_ad(body):
    """Put a mid-content ad before the middle <h2> of an article."""
    heads = [m.start() for m in re.finditer(r"<h2", body)]
    if len(heads) < 3:
        return body
    i = heads[len(heads) // 2]
    return body[:i] + ad("mid_content") + "\n" + body[i:]


def article_card(a):
    return (f'<a class="card" href="/articles/{a["slug"]}/"><span class="tag">{html.escape(a.get("category", "Guide"))}</span>'
            f'<h3>{html.escape(a["title"])}</h3><p>{html.escape(a["description"])}</p></a>')


AGE_CHART = [
    [15, 15, 15, 12], [24, 24, 24, 22], [28, 28, 28, 31], [32, 32, 32, 38], [36, 36, 36, 45],
    [40, 42, 45, 49], [44, 47, 50, 56], [48, 51, 55, 64], [52, 56, 61, 71], [56, 60, 66, 79],
    [60, 65, 72, 86], [64, 69, 77, 93], [68, 74, 82, 100], [72, 78, 88, 107], [76, 83, 93, 114], [80, 87, 99, 121]]
SIZE_NAMES = ["small", "medium", "large", "giant"]


def video_schema(name, description, poster, date, video_id):
    """VideoObject with the fields Google asks for: a player URL and a full upload time with time zone."""
    return {"@type": "VideoObject", "name": name, "description": description, "thumbnailUrl": [poster],
            "uploadDate": f"{date}T12:00:00+00:00", "embedUrl": f"https://open.video/@thedogtastic/video/{video_id}",
            "publisher": {"@type": "Organization", "name": NAME, "url": SITE}}


def breed_card(b):
    return (f'<a class="card video-card" href="/breeds/{b["slug"]}/"><img src="{b["poster"]}" alt="{html.escape(b["name"])}" loading="lazy" width="320" height="180">'
            f'<span class="tag">{html.escape(b["group"])}</span><h3>{html.escape(b["name"])}</h3><p>{html.escape(b["description"])}</p></a>')


def video_href(v):
    return f'/breeds/{v["breed"]}/' if v.get("breed") else f'/videos/{v["slug"]}/'


def video_card(v):
    return (f'<a class="card video-card" href="{video_href(v)}"><img src="{v["poster"]}" alt="" loading="lazy" width="320" height="180">'
            f'<span class="tag">{html.escape(v.get("category", "Video"))}</span><h3>{html.escape(v["title"])}</h3><p>{html.escape(v["description"])}</p></a>')


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "static", OUT, dirs_exist_ok=True)

    articles = sorted((parse(p) for p in (ROOT / "content/articles").glob("*.html")),
                      key=lambda a: (a.get("order", "99").zfill(3), a["title"]))
    urls = []

    for a in articles:
        path = f"/articles/{a['slug']}/"
        related = [r for r in articles if r["slug"] != a["slug"]][:3]
        body = f"""<article class="wrap article">
<nav class="crumbs"><a href="/">Home</a> / <a href="/articles/">Dog Care Guides</a></nav>
<h1>{html.escape(a['title'])}</h1>
<p class="byline">By the {NAME} team &middot; Updated {a['date_label']}</p>
{ad('under_page_title')}
<div class="prose">
{insert_mid_ad(with_video(a['body'], a.get('video')))}
</div>
<aside class="note">This guide is general information, not veterinary advice. If your dog seems unwell, call your veterinarian.</aside>
{ad('bottom_of_page')}
<section class="related"><h2>More guides</h2><div class="grid">{''.join(article_card(r) for r in related)}</div></section>
</article>"""
        schema = {"@context": "https://schema.org", "@type": "Article", "headline": a["title"],
                  "description": a["description"], "datePublished": a["date"], "dateModified": a["date"],
                  "author": {"@type": "Organization", "name": NAME, "url": SITE},
                  "publisher": {"@type": "Organization", "name": NAME, "url": SITE},
                  "mainEntityOfPage": SITE + path}
        write(path, layout(a["title"], a["description"], path, body, schema))
        urls.append(path)

    videos = sorted((parse(p) for p in (ROOT / "content/videos").glob("*.html")),
                    key=lambda v: (v.get("order", "99").zfill(3), v["title"]))
    breeds = sorted((parse(p) for p in (ROOT / "content/breeds").glob("*.html")), key=lambda b: b["name"])
    for b in breeds:
        path = f"/breeds/{b['slug']}/"
        size = int(b["size"])
        ages = [1, 2, 3, 5, 7, 10, 12, 14]
        age_rows = "".join(f"<tr><td>{a}</td><td>{AGE_CHART[a-1][size]}</td></tr>" for a in ages)
        kg = float(b["typical_lb"]) * 0.453592
        kcal = round(70 * kg ** 0.75 * 1.6 / 10) * 10
        facts = "".join(f"<tr><th>{k}</th><td>{html.escape(b[f])}</td></tr>" for k, f in
                        [("Breed group", "group"), ("Origin", "origin"), ("Height", "height"), ("Weight", "weight"),
                         ("Life expectancy", "lifespan"), ("Coat", "coat"), ("Energy", "energy")])
        related = [r for r in breeds if r["slug"] != b["slug"]][:3]
        body = f"""<article class="wrap article">
<nav class="crumbs"><a href="/">Home</a> / <a href="/breeds/">Dog Breeds</a></nav>
<h1>{html.escape(b['title'])}</h1>
<p class="byline">By the {NAME} team &middot; Updated {b['date_label']}</p>
{video_embed(b['video_id'])}
{ad('under_page_title')}
<div class="table-scroll"><table class="facts"><tbody>{facts}</tbody></table></div>
<div class="prose">
{insert_mid_ad(b['body'])}
<h2>How old is a {html.escape(b['name'])} in human years?</h2>
<p>The {html.escape(b['name'])} ages like a <strong>{SIZE_NAMES[size]}</strong> dog. Here's the human-year equivalent at each age. For an exact figure, including months, use our <a href="/calculator/">dog age calculator</a>.</p>
<div class="table-scroll"><table><thead><tr><th>{html.escape(b['name'])} age</th><th>Human years (approx.)</th></tr></thead><tbody>{age_rows}</tbody></table></div>
<h2>How much should a {html.escape(b['name'])} eat?</h2>
<p>A spayed or neutered adult {html.escape(b['name'])} weighing about {b['typical_lb']} lb needs roughly <strong>{kcal:,} calories a day</strong>. That's about {kcal/350:.1f} cups of a typical 350 kcal/cup dry food. Active dogs need more, and couch potatoes less. Get a figure for your own dog with our <a href="/dog-food-calculator/">dog food calculator</a>.</p>
<p class="sources">Sources: American Kennel Club breed standards; breed health information from the American College of Veterinary Surgeons, the Orthopedic Foundation for Animals and the Merck Veterinary Manual. Age chart based on AVMA guidance.</p>
</div>
<aside class="note">This guide is general information, not veterinary advice. Talk to your vet about your own dog.</aside>
{ad('bottom_of_page')}
<section class="related"><h2>More dog breeds</h2><div class="grid">{''.join(breed_card(r) for r in related)}</div></section>
</article>"""
        vid = next((v for v in videos if v["video_id"] == b["video_id"]), None)
        graph = [{"@type": "Article", "headline": b["title"],
                  "description": b["description"], "datePublished": b["date"], "dateModified": b["date"],
                  "image": b["poster"], "author": {"@type": "Organization", "name": NAME, "url": SITE},
                  "publisher": {"@type": "Organization", "name": NAME, "url": SITE}, "mainEntityOfPage": SITE + path}]
        if vid:
            graph.append(video_schema(vid["title"], vid["description"], vid["poster"], vid["date"], vid["video_id"]))
        schema = {"@context": "https://schema.org", "@graph": graph}
        write(path, layout(b["title"], b["description"], path, body, schema))
        urls.append(path)

    for v in videos:
        path = f"/videos/{v['slug']}/"
        if v.get("breed"):
            # This video now lives on its breed page: forward visitors and search engines there.
            dest = f"/breeds/{v['breed']}/"
            write(path, f'<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><title>Moved</title>'
                        f'<link rel="canonical" href="{SITE}{dest}"><meta name="robots" content="noindex,follow">'
                        f'<meta http-equiv="refresh" content="0; url={dest}"></head>'
                        f'<body><p>This video has moved to <a href="{dest}">{SITE}{dest}</a>.</p></body></html>')
            continue
        related = [r for r in videos if r["slug"] != v["slug"]][:3]
        body = f"""<article class="wrap article">
<nav class="crumbs"><a href="/">Home</a> / <a href="/videos/">Dog Videos</a></nav>
<h1>{html.escape(v['title'])}</h1>
<p class="byline">By the {NAME} team &middot; Video</p>
{video_embed(v['video_id'])}
{ad('under_page_title')}
<div class="prose">
{v['body']}
</div>
{ad('bottom_of_page')}
<section class="related"><h2>More dog videos</h2><div class="grid">{''.join(video_card(r) for r in related)}</div></section>
</article>"""
        schema = {"@context": "https://schema.org", **video_schema(v["title"], v["description"], v["poster"], v["date"], v["video_id"])}
        write(path, layout(v["title"], v["description"], path, body, schema))
        urls.append(path)

    for p in (ROOT / "content/pages").glob("*.html"):
        pg = parse(p)
        body = pg["body"].replace("{{ARTICLE_CARDS}}", "".join(article_card(a) for a in articles))
        body = body.replace("{{LATEST_CARDS}}", "".join(article_card(a) for a in articles[:6]))
        body = body.replace("{{VIDEO_CARDS}}", "".join(video_card(v) for v in videos))
        body = body.replace("{{BREED_CARDS}}", "".join(breed_card(b) for b in breeds))
        body = body.replace("{{LATEST_BREEDS}}", "".join(breed_card(b) for b in breeds[:3]))
        body = body.replace("{{LATEST_VIDEOS}}", "".join(video_card(v) for v in videos[:3]))
        for loc in ("under_page_title", "mid_content", "bottom_of_page"):
            body = body.replace("{{AD:%s}}" % loc, ad(loc))
        robots = pg.get("robots", "index,follow")
        write(pg["path"], layout(pg["title"], pg["description"], pg["path"], body, robots=robots))
        if robots.startswith("index"):
            urls.append(pg["path"])

    sitemap = "".join(f"<url><loc>{SITE}{u}</loc></url>" for u in sorted(urls))
    (OUT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sitemap}</urlset>',
        encoding="utf-8")
    print(f"Built {len(urls)} pages into {OUT}")


if __name__ == "__main__":
    build()
