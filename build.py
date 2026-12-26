import datetime
import html
import json
import os
import subprocess
import sys
import time
import urllib.parse

OUTDIR = sys.argv[1] if len(sys.argv) > 1 else "."
STAMP = os.environ.get("STAMP") or datetime.datetime.now(datetime.timezone.utc).strftime("%B %-d, %Y")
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

TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Top 50 open-source repos by category</title>
<meta name="claude:search" content="Top 50 open-source GitHub repositories in each of five categories: AI and agents, agentic OS support, development tools, content creation automation, and money making engine. Each list is ranked by stars and shows the description, language, license, forks and a bar comparing each repo with the category leader. Also called a GitHub stars leaderboard by category.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400;6..72,500&amp;family=IBM+Plex+Sans:wght@400;500;600&amp;display=swap">
<style>
:root { box-sizing: border-box; padding-top: env(safe-area-inset-top, 0px); padding-bottom: env(safe-area-inset-bottom, 0px); --paper: #fcfcfb; --ink: #1c1f24; --ink-2: #3d434c; --muted: #646b75; --rule: #e0e3e8; --star: #b07d00; --serif: "Newsreader", Georgia, "Times New Roman", serif; --sans: "IBM Plex Sans", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --paper: #121417; --ink: #e9ebef; --ink-2: #bfc5ce; --muted: #98a0ab; --rule: #2b3038; --star: #f2b630; } }
:root[data-theme="dark"] { --paper: #121417; --ink: #e9ebef; --ink-2: #bfc5ce; --muted: #98a0ab; --rule: #2b3038; --star: #f2b630; }
[hidden] { display: none !important; }
html { scroll-padding-top: env(safe-area-inset-top, 0px); }
body { margin: 0; background: var(--paper); color: var(--ink); font: 16px/1.5 var(--sans); }
main { max-width: 40rem; margin: 0 auto; padding: 2.25rem 1.1rem 3rem; }
h1 { font: 500 clamp(1.6rem, 4.5vw, 2.1rem)/1.15 var(--serif); letter-spacing: -.01em; margin: 0 0 .6rem; text-wrap: balance; }
.lede, .about { margin: 0; color: var(--muted); font-size: .95rem; }
.filters { display: flex; flex-wrap: wrap; gap: .25rem 1.1rem; margin: 1.25rem 0 1rem; }
.filters button { all: unset; cursor: pointer; color: var(--muted); font-size: .92rem; padding: .3rem 0; border-bottom: 2px solid transparent; }
.filters button[aria-pressed="true"] { color: var(--ink); border-bottom-color: var(--star); }
.filters button:focus-visible, a:focus-visible { outline: 2px solid var(--star); outline-offset: 3px; border-radius: 2px; }
.about { margin-bottom: .5rem; }
ol { list-style: none; margin: .75rem 0 0; padding: 0; }
li { display: grid; grid-template-columns: 2.25rem minmax(0, 1fr) auto; column-gap: .9rem; padding: 1rem 0 .8rem; border-top: 1px solid var(--rule); }
.rank { font: 400 1.15rem/1.3 var(--serif); color: var(--muted); text-align: right; font-variant-numeric: lining-nums tabular-nums; }
.info { overflow-wrap: anywhere; min-width: 0; }
.name { color: var(--ink); font-weight: 600; text-decoration: underline; text-decoration-color: var(--muted); text-decoration-thickness: 1px; text-underline-offset: .18em; }
.name:hover { text-decoration-color: var(--ink); }
.desc { margin: .2rem 0 0; color: var(--ink-2); font-size: .95rem; }
.meta { margin: .3rem 0 0; color: var(--muted); font-size: .85rem; }
.figs { text-align: right; }
.stars { margin: 0; font-weight: 600; white-space: nowrap; font-variant-numeric: tabular-nums; }
.gain { margin: .15rem 0 0; color: var(--ink-2); font-size: .8rem; font-variant-numeric: tabular-nums; }
.bar { grid-column: 2 / -1; height: 3px; margin-top: .75rem; background: var(--rule); border-radius: 2px; overflow: hidden; }
.fill { display: block; height: 100%; background: var(--star); }
</style>
</head>
<body>
<main>
<h1>Top 50 open-source repos by category</h1>
<p class="lede">Ranked by stars and limited to open-source licenses. Counts as of @@DATE@@. Bars compare each count with the category leader.</p>
<div class="filters" role="group" aria-label="Category">@@CHIPS@@</div>
@@ABOUT@@
<ol>
@@ROWS@@
</ol>
</main>
<script>
const chips = document.querySelectorAll(".filters button");
const parts = document.querySelectorAll("[data-cat]");
chips.forEach((chip) => chip.addEventListener("click", () => {
  const key = chip.dataset.filter;
  parts.forEach((el) => { el.hidden = el.dataset.cat !== key; });
  chips.forEach((c) => c.setAttribute("aria-pressed", String(c === chip)));
}));
</script>
</body>
</html>
"""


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


def esc(value):
    return html.escape(value or "", quote=True)


def short(value, limit=170):
    value = (value or "").strip()
    return value if len(value) <= limit else value[: limit - 1].rstrip() + "…"


os.makedirs(OUTDIR, exist_ok=True)
history = os.path.join(OUTDIR, "data.json")
prev = {}
if os.path.exists(history):
    with open(history, encoding="utf-8") as f:
        prev = json.load(f).get("stars", {})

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
    print(label, len(pool), "candidates,", len(ranked), "kept:", [r["full_name"] for r in ranked[:3]], flush=True)

with open(history, "w", encoding="utf-8") as f:
    json.dump({"updated": STAMP, "stars": all_stars}, f)

chips, abouts, rows = [], [], []
for i, (key, label, about, ranked) in enumerate(cats):
    hide = "" if i == 0 else " hidden"
    pressed = "true" if i == 0 else "false"
    chips.append(f'<button type="button" data-filter="{key}" aria-pressed="{pressed}">{esc(label)}</button>')
    abouts.append(f'<p class="about" data-cat="{key}"{hide}>{esc(about)}</p>')
    lead = ranked[0]["stargazers_count"] if ranked else 1
    for rank, r in enumerate(ranked, 1):
        stars = r["stargazers_count"]
        meta = ", ".join(p for p in (r.get("language"), r["license"]["spdx_id"], f'{r["forks_count"]:,} forks') if p)
        before = prev.get(r["full_name"])
        gain = f'<p class="gain">+{stars - before:,} since last run</p>' if before is not None and stars > before else ""
        rows.append(
            f'<li data-cat="{key}"{hide}>'
            f'<span class="rank">{rank}</span>'
            '<div class="info">'
            f'<a class="name" href="{esc(r["html_url"])}" target="_blank" rel="noopener">{esc(r["full_name"])}</a>'
            f'<p class="desc">{esc(short(r.get("description")))}</p>'
            f'<p class="meta">{esc(meta)}</p></div>'
            f'<div class="figs"><p class="stars">{stars:,}</p>{gain}</div>'
            f'<span class="bar" aria-hidden="true"><span class="fill" style="width: {100 * stars / lead:.2f}%"></span></span>'
            '</li>'
        )

page = (TEMPLATE.replace("@@DATE@@", STAMP)
        .replace("@@CHIPS@@", "".join(chips))
        .replace("@@ABOUT@@", "".join(abouts))
        .replace("@@ROWS@@", "\n".join(rows)))
with open(os.path.join(OUTDIR, "index.html"), "w", encoding="utf-8") as f:
    f.write(page)
print("wrote index.html", len(page), "bytes")
