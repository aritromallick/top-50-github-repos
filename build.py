import datetime
import html
import json
import os
import subprocess
import sys
import time
import urllib.parse

OUTDIR = sys.argv[1] if len(sys.argv) > 1 else "."
ISO = os.environ.get("EDITION_DATE") or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
DAY_TEXT = datetime.date.fromisoformat(ISO).strftime("%A, %B %-d, %Y")
SLEEP = 6.5  # search API allows about 10 requests per minute without a token

CATS = [
    ("ai", "AI & agents", "Repos tagged for AI agents, LLM apps and agent frameworks.",
     ["topic:ai-agents", "topic:llm", "topic:agentic-ai", "topic:agents"]),
    ("agentic", "Agentic OS support", "Runtimes, sandboxes, computer control and MCP tools that let agents act on a machine.",
     ["topic:agentic-os", "topic:computer-use", "topic:mcp", "topic:mcp-server"]),
    ("devtools", "Development tools", "Editors, CLIs and developer utilities.",
     ["topic:developer-tools", "topic:devtools", "topic:cli", "topic:code-editor"]),
    ("content", "Content creation automation", "Tools that generate, edit, voice and publish content automatically.",
     ["topic:content-creation", "topic:video-generation", "topic:text-to-speech", "topic:social-media-automation"]),
    ("money", "Money making engine", "Commerce, CRM and trading repos. Trading software carries real financial risk; this is not financial advice.",
     ["topic:ecommerce", "topic:algorithmic-trading", "topic:saas", "topic:crm"]),
]

CSS = """
:root{box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px);--paper:#fcfcfb;--ink:#1c1f24;--ink-2:#3d434c;--muted:#646b75;--rule:#e0e3e8;--star:#b07d00;--serif:"Newsreader",Georgia,"Times New Roman",serif;--sans:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--paper:#121417;--ink:#e9ebef;--ink-2:#bfc5ce;--muted:#98a0ab;--rule:#2b3038;--star:#f2b630}}
:root[data-theme="dark"]{--paper:#121417;--ink:#e9ebef;--ink-2:#bfc5ce;--muted:#98a0ab;--rule:#2b3038;--star:#f2b630}
html{scroll-padding-top:env(safe-area-inset-top,0px)}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 var(--sans)}
main{max-width:42rem;margin:0 auto;padding:1.25rem 1.1rem 3rem}
a:focus-visible{outline:2px solid var(--star);outline-offset:3px;border-radius:2px}
.mast{text-align:center;border-top:4px double var(--ink);border-bottom:1px solid var(--ink);padding:.5rem 0 .6rem;margin-bottom:1.25rem}
.mast nav{display:flex;justify-content:center;gap:1.25rem;font-size:.85rem}
.mast nav a{color:var(--muted)}
.mast h1{font:600 clamp(2.2rem,8vw,3.4rem)/1.05 var(--serif);letter-spacing:-.01em;margin:.3rem 0}
.dateline{display:flex;justify-content:space-between;flex-wrap:wrap;gap:.2rem 1rem;margin:0;padding-top:.4rem;border-top:1px solid var(--rule);font-size:.8rem;color:var(--muted)}
.front{display:grid;gap:1.5rem;padding-bottom:1.25rem;border-bottom:1px solid var(--rule)}
.kicker{margin:0;font-size:.85rem;color:var(--muted)}
.front h2{font:500 clamp(1.6rem,5vw,2.2rem)/1.15 var(--serif);margin:.2rem 0 .6rem;text-wrap:balance}
.standfirst{margin:0 0 .5rem;color:var(--ink-2)}
.byline{margin:0;font-size:.9rem}
aside h3{font:600 1.1rem/1.3 var(--serif);margin:0 0 .4rem}
.cat{margin-top:1.75rem;padding-top:.9rem;border-top:1px solid var(--rule)}
.cat h2{font:500 1.6rem/1.2 var(--serif);margin:0 0 .2rem}
.about{margin:0 0 .4rem;color:var(--muted);font-size:.92rem}
ol{list-style:none;margin:0;padding:0}
li{display:grid;grid-template-columns:2rem minmax(0,1fr) auto;column-gap:.7rem;padding:.65rem 0;border-top:1px solid var(--rule);break-inside:avoid}
.rank{font:400 1.05rem/1.3 var(--serif);color:var(--muted);text-align:right}
.info{min-width:0;overflow-wrap:anywhere}
.name{font-weight:600;color:var(--ink);text-decoration:underline;text-decoration-color:var(--muted);text-decoration-thickness:1px;text-underline-offset:.18em}
.desc{margin:.15rem 0 0;color:var(--ink-2);font-size:.92rem}
.meta{margin:.2rem 0 0;color:var(--muted);font-size:.8rem}
.figs{text-align:right}
.stars{margin:0;font-weight:600;white-space:nowrap;font-variant-numeric:tabular-nums}
.gain{margin:.1rem 0 0;color:var(--ink-2);font-size:.8rem;font-variant-numeric:tabular-nums}
.archive li{display:block}
footer{margin-top:2rem;padding-top:.75rem;border-top:1px solid var(--ink);color:var(--muted);font-size:.8rem}
@media (min-width:52rem){main{max-width:62rem}.front{grid-template-columns:1.5fr 1fr;gap:2.25rem}.list{columns:2;column-gap:2.5rem}}
"""

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>@@TITLE@@</title>
<meta name="claude:search" content="The Daily Stargazer is a daily newspaper-style edition ranking the top 50 open-source GitHub repositories in five categories: AI and agents, agentic OS support, development tools, content creation automation, and money making engine. It shows a lead story, biggest risers since the last edition, category leaders, full ranked lists and an archive of past editions.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400;6..72,500;6..72,600&amp;family=IBM+Plex+Sans:wght@400;500;600&amp;display=swap">
<style>@@CSS@@</style>
</head>
<body>
<main>
@@BODY@@
</main>
</body>
</html>
"""

EDITION_BODY = """<header class="mast">
<nav><a href="@@ROOT@@index.html">Today</a><a href="@@ROOT@@archive.html">Archive</a></nav>
<h1>The Daily Stargazer</h1>
<p class="dateline"><span>@@DAY@@</span><span>Edition No. @@NUM@@</span></p>
</header>
<section class="front">
<article>
<p class="kicker">Lead story</p>
<h2>@@HEADLINE@@</h2>
@@LEAD_BODY@@
</article>
<aside>
<h3>@@ASIDE_TITLE@@</h3>
<ol>@@ASIDE@@</ol>
</aside>
</section>
@@SECTIONS@@
<footer>Data from GitHub public repository search, open-source licenses only. Counts as of @@DAY@@. The money making category includes trading software, which carries real financial risk. This is not financial advice.</footer>"""

ARCHIVE_BODY = """<header class="mast">
<nav><a href="index.html">Today</a><a href="archive.html">Archive</a></nav>
<h1>The Daily Stargazer</h1>
<p class="dateline"><span>Archive</span><span>Newest first</span></p>
</header>
<ol class="archive">@@ITEMS@@</ol>"""


def esc(value):
    return html.escape(value or "", quote=True)


def short(value, limit=170):
    value = (value or "").strip()
    return value if len(value) <= limit else value[: limit - 1].rstrip() + "…"


def page(title, body):
    return PAGE.replace("@@TITLE@@", esc(title)).replace("@@CSS@@", CSS).replace("@@BODY@@", body)


def get(url):
    cmd = ["curl", "-sSL", "-f", "-m", "30", "-H", "Accept: application/vnd.github+json",
           "-H", "User-Agent: top-repos-page"]
    if os.environ.get("GITHUB_TOKEN"):
        cmd += ["-H", "Authorization: Bearer " + os.environ["GITHUB_TOKEN"]]
    for _ in range(3):
        run = subprocess.run(cmd + [url], capture_output=True, text=True)
        if run.returncode == 0:
            return json.loads(run.stdout)
        time.sleep(15)
    return {}


def search(query):
    params = urllib.parse.urlencode({"q": query, "sort": "stars", "order": "desc", "per_page": 100})
    items = get("https://api.github.com/search/repositories?" + params).get("items", [])
    time.sleep(SLEEP)
    return items


def full_detail(r):
    meta = ", ".join(p for p in (r.get("language"), (r.get("license") or {}).get("spdx_id"),
                                 f'{r["forks_count"]:,} forks') if p)
    return f'<p class="desc">{esc(short(r.get("description"), 150))}</p><p class="meta">{esc(meta)}</p>'


def row(rank, r, gain=None, detail=""):
    tag = f'<p class="gain">+{gain:,}</p>' if gain else ""
    return (f'<li><span class="rank">{rank}</span><div class="info">'
            f'<a class="name" href="{esc(r["html_url"])}" target="_blank" rel="noopener">{esc(r["full_name"])}</a>'
            f'{detail}</div><div class="figs"><p class="stars">{r["stargazers_count"]:,}</p>{tag}</div></li>')


os.makedirs(os.path.join(OUTDIR, "editions"), exist_ok=True)
history = os.path.join(OUTDIR, "data.json")
prev, archive = {}, {}
if os.path.exists(history):
    with open(history, encoding="utf-8") as f:
        saved = json.load(f)
    prev, archive = saved.get("stars", {}), saved.get("archive", {})

cats, all_stars = [], {}
for key, label, about, queries in CATS:
    pool = {}
    for q in queries:
        for item in search(q):
            spdx = (item.get("license") or {}).get("spdx_id")
            if item.get("fork") or item.get("archived") or not spdx or spdx == "NOASSERTION":
                continue
            pool.setdefault(item["full_name"], item)
    ranked = sorted(pool.values(), key=lambda r: r["stargazers_count"], reverse=True)[:50]
    all_stars.update({r["full_name"]: r["stargazers_count"] for r in ranked})
    cats.append((key, label, about, ranked))
    print(label, len(pool), "candidates,", len(ranked), "kept", flush=True)

gains = {}
for _, _, _, ranked in cats:
    for r in ranked:
        before = prev.get(r["full_name"])
        if before is not None and r["stargazers_count"] > before:
            gains[r["full_name"]] = (r["stargazers_count"] - before, r)
risers = sorted(gains.values(), key=lambda g: g[0], reverse=True)[:5]
leaders = [(label, ranked[0]) for _, label, _, ranked in cats if ranked]

if risers:
    gain, lead = risers[0]
    headline = f'{lead["full_name"]} gains {gain:,} stars, the biggest move since the last edition'
else:
    lead = max((r for _, r in leaders), key=lambda r: r["stargazers_count"])
    headline = f'{lead["full_name"]} leads the charts at {lead["stargazers_count"]:,} stars'

archive[ISO] = headline
dates = sorted(archive)
number = dates.index(ISO) + 1
with open(history, "w", encoding="utf-8") as f:
    json.dump({"date": ISO, "stars": all_stars, "archive": archive}, f)


def render(root):
    sections = []
    for _, label, about, ranked in cats:
        rows = []
        for rank, r in enumerate(ranked, 1):
            g = gains.get(r["full_name"])
            rows.append(row(rank, r, g[0] if g else None, full_detail(r)))
        sections.append(f'<section class="cat"><h2>{esc(label)}</h2><p class="about">{esc(about)}</p>'
                        f'<ol class="list">{"".join(rows)}</ol></section>')
    if risers:
        aside_title = "Biggest risers since the last edition"
        aside = "".join(row(i, r, g, "") for i, (g, r) in enumerate(risers, 1))
    else:
        aside_title = "Category leaders"
        aside = "".join(row(i, r, None, f'<p class="meta">{esc(label)}</p>')
                        for i, (label, r) in enumerate(leaders, 1))
    standfirst = esc(short(lead.get("description"), 240)) or "No description provided."
    lead_body = (f'<p class="standfirst">{standfirst}</p>'
                 f'<p class="byline"><a class="name" href="{esc(lead["html_url"])}" target="_blank" rel="noopener">'
                 f'{esc(lead["full_name"])}</a></p>')
    body = (EDITION_BODY.replace("@@ROOT@@", root).replace("@@DAY@@", DAY_TEXT)
            .replace("@@NUM@@", str(number)).replace("@@HEADLINE@@", esc(headline))
            .replace("@@LEAD_BODY@@", lead_body).replace("@@ASIDE_TITLE@@", aside_title)
            .replace("@@ASIDE@@", aside).replace("@@SECTIONS@@", "".join(sections)))
    return page(f"The Daily Stargazer, {DAY_TEXT}", body)


items = []
for iso in reversed(dates):
    day = datetime.date.fromisoformat(iso).strftime("%A, %B %-d, %Y")
    items.append(f'<li><div class="info"><a class="name" href="editions/{iso}.html">{day}</a>'
                 f'<p class="meta">Edition No. {dates.index(iso) + 1}</p>'
                 f'<p class="desc">{esc(archive[iso])}</p></div></li>')

outputs = {
    os.path.join(OUTDIR, "index.html"): render(""),
    os.path.join(OUTDIR, "editions", f"{ISO}.html"): render("../"),
    os.path.join(OUTDIR, "archive.html"): page("The Daily Stargazer archive",
                                               ARCHIVE_BODY.replace("@@ITEMS@@", "".join(items))),
}
for path, text in outputs.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
print("Edition No.", number, "|", DAY_TEXT, "|", headline, "|", len(dates), "edition(s) in archive")
