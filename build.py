import datetime
import re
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
LETTERS = "ABCDE"

CATS = [
    ("ai", "AI & agents", "Models, agent frameworks and LLM tools for building or using AI assistants.",
     {"topics": {"ai", "llm", "llms", "ai-agents", "agentic-ai", "agents", "generative-ai", "rag", "claude-code", "openai", "chatgpt"},
      "words": ["agent", "llm", "language model", "claude", "gpt", "ai assistant", "chatbot"]}),
    ("agentic", "Agentic OS support", "Runtimes, sandboxes, browser and computer control, and MCP tools that let agents act on a machine.",
     {"topics": {"agentic-os", "agent-os", "computer-use", "mcp", "mcp-server", "browser-automation", "sandbox", "desktop-automation", "agent-runtime"},
      "words": ["mcp", "sandbox", "computer use", "desktop", "browser", "operating system", "runtime"]}),
    ("devtools", "Development tools", "Editors, terminal tools and utilities that make software developers faster.",
     {"topics": {"developer-tools", "devtools", "cli", "terminal", "code-editor", "ide", "git", "linter", "debugger", "api-client", "vscode-extension", "neovim", "tui"},
      "words": ["cli", "terminal", "editor", "debugger", "linter", "developer tool", "command line"]}),
    ("content", "Content creation automation", "Tools that generate, edit, voice and publish video, audio and social posts automatically.",
     {"topics": {"content-creation", "video-generation", "text-to-speech", "tts", "social-media-automation", "video-editing", "youtube", "tiktok", "voice-cloning", "subtitles", "ffmpeg", "dubbing", "video-downloader"},
      "words": ["video", "voice", "tts", "speech", "subtitle", "youtube", "tiktok", "podcast", "audio", "dubbing", "shorts"]}),
    ("money", "Money making engine", "Commerce, CRM, invoicing and trading software for running a business. Trading tools carry real financial risk; this is not financial advice.",
     {"topics": {"ecommerce", "e-commerce", "algorithmic-trading", "trading", "quant", "quantitative-finance", "saas", "crm", "erp", "invoicing", "billing", "payments", "stripe", "marketplace", "backtesting"},
      "words": ["trading", "quantitative", "ecommerce", "e-commerce", "storefront", "crm", "erp", "invoice", "billing", "payments", "saas", "marketplace", "backtest"]}),
]

QUERIES = {
    "ai": ["topic:ai-agents", "topic:llm", "topic:agentic-ai", "topic:generative-ai"],
    "agentic": ["topic:agentic-os", "topic:computer-use", "topic:mcp", "topic:browser-automation"],
    "devtools": ["topic:developer-tools", "topic:devtools", "topic:cli", "topic:terminal"],
    "content": ["topic:content-creation", "topic:video-generation", "topic:text-to-speech", "topic:youtube"],
    "money": ["topic:ecommerce", "topic:algorithmic-trading", "topic:saas", "topic:erp"],
}

DENY = {
    "shadcn-ui/ui", "tw93/pake", "ruvnet/ruview", "koala73/worldmonitor", "sansan0/trendradar",
    "siyuan-note/siyuan", "78/xiaozhi-esp32", "t8y2/dbx", "qier222/yesplaymusic", "alibaba/nacos",
    "every-app/open-seo", "yikart/aitoearn", "pascalorg/editor", "havenicec/google-qr-sms-helper",
    "nopechallc/nopecha-extension", "saadkamal/opensky", "donutbrowser/donutbrowser", "nano-muse/nanomuse",
    "openbitfun/openbitfun", "duartesantos8/opengym", "pdfmathtranslate/pdfmathtranslate",
    "raphire/win11debloat", "ayghri/i-have-adhd", "files-community/files", "chubin/wttr.in",
    "mvanhorn/last30days-skill", "team-spotube/spotube", "diygod/rsshub", "sampotts/plyr", "glanceapp/glance",
    "iv-org/invidious", "latent-spaces/brag", "freetubeapp/freetube", "maxrave-dev/simpmusic",
    "ajayyy/sponsorblock", "anarios/return-youtube-dislike", "libre-tube/libretube", "morpheapp/morphe-manager",
    "teampiped/piped", "cookpete/react-player", "kriasoft/react-starter-kit",
    "kaustubh-natuskar/morethanfaangm", "stefan-jansen/machine-learning-for-trading",
    "netdata/netdata", "kong/kong", "snailclimb/javaguide", "sherlock-project/sherlock", "soxoj/maigret",
    "heyputer/everything", "asgeirtj/system_prompts_leaks", "x1xhlol/system-prompts-and-models-of-ai-tools",
    "massgravel/microsoft-activation-scripts",
}

MOVE = {
    "yt-dlp/yt-dlp": "content",
    "heygen-com/hyperframes": "content",
    "openmontageinc/openmontage": "content",
    "fujiwarachoki/moneyprinterv2": "content",
    "qwenlm/qwen-code": "ai",
    "continuedev/continue": "ai",
    "cypress-io/cypress": "devtools",
    "drawdb-io/drawdb": "devtools",
    "react-cosmos/react-cosmos": "devtools",
}

EXCLUDE = re.compile(r"crypto|arbitrage|airdrop|sniper|memecoin|bitcoin|solana|awesome|\bcourses?\b|tutorials?|roadmap|interview|handbook|cheat ?sheet|checklist|from scratch|\bbeginners?\b|\blessons?\b|\blearn\b|\bguides?\b|resources?|collection|curriculum|\bebooks?\b|prompt engineering|leaks?|crack|keygen|activat|jailbreak|osint|dossier|bypass|\bbooks?\b")


def score(item, spec):
    text = f'{item["full_name"]} {item.get("description") or ""}'.lower()
    topics = set(item.get("topics") or [])
    return 2 * len(topics & spec["topics"]) + sum(1 for w in spec["words"] if re.search(r"\b" + re.escape(w) + r"s?\b", text))


def relevant(item):
    text = f'{item["full_name"]} {item.get("description") or ""}'.lower()
    return item["stargazers_count"] >= 500 and item["full_name"].lower() not in DENY and not EXCLUDE.search(text)



CSS = """
:root{box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px);--paper:#fcfcfb;--ink:#1c1f24;--ink-2:#3d434c;--muted:#646b75;--rule:#e0e3e8;--star:#b07d00;--serif:"Newsreader",Georgia,"Times New Roman",serif;--sans:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--paper:#121417;--ink:#e9ebef;--ink-2:#bfc5ce;--muted:#98a0ab;--rule:#2b3038;--star:#f2b630}}
:root[data-theme="dark"]{--paper:#121417;--ink:#e9ebef;--ink-2:#bfc5ce;--muted:#98a0ab;--rule:#2b3038;--star:#f2b630}
[hidden]{display:none!important}
html{scroll-padding-top:env(safe-area-inset-top,0px)}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 var(--sans)}
main{max-width:42rem;margin:0 auto;padding:1.1rem 1.1rem 5.5rem}
a:focus-visible,button:focus-visible{outline:2px solid var(--star);outline-offset:3px;border-radius:2px}
.mast{text-align:center;border-top:4px double var(--ink);border-bottom:1px solid var(--ink);padding:.5rem 0 .6rem;margin-bottom:1.25rem}
.mast nav,.runhead nav{display:flex;justify-content:center;gap:1.25rem;font-size:.85rem}
.mast nav a,.runhead a{color:var(--muted)}
.mast h1{font:600 clamp(2.2rem,8vw,3.4rem)/1.05 var(--serif);letter-spacing:-.01em;margin:.3rem 0}
.dateline,.runhead{display:flex;justify-content:space-between;flex-wrap:wrap;gap:.2rem 1rem;font-size:.8rem;color:var(--muted)}
.dateline{margin:0;padding-top:.4rem;border-top:1px solid var(--rule)}
.runhead{border-bottom:1px solid var(--ink);padding-bottom:.4rem;margin-bottom:1rem}
.front{display:grid;gap:1.5rem;padding-bottom:1.25rem;border-bottom:1px solid var(--rule)}
.kicker{margin:0;font-size:.85rem;color:var(--muted)}
.front h2{font:500 clamp(1.6rem,5vw,2.2rem)/1.15 var(--serif);margin:.2rem 0 .6rem;text-wrap:balance}
.standfirst{margin:0 0 .5rem;color:var(--ink-2)}
.byline{margin:0;font-size:.9rem}
aside h3,.inside h3,.rankhead{font:600 1.1rem/1.3 var(--serif);margin:0 0 .4rem}
.inside{margin-top:1.25rem}
.inside li{display:flex;justify-content:space-between;gap:1rem;padding:.45rem 0;border-top:1px solid var(--rule)}
.sechead{border-top:4px double var(--ink);border-bottom:1px solid var(--ink);padding:.5rem 0;margin-bottom:.5rem}
.sechead h2{font:500 clamp(1.7rem,6vw,2.4rem)/1.1 var(--serif);margin:.1rem 0}
.secnum,.about{margin:0;color:var(--muted);font-size:.9rem}
.bite{padding:.75rem 0;border-bottom:1px solid var(--rule)}
.bite h3{font:600 1.25rem/1.25 var(--serif);margin:0}
.deck{margin:.2rem 0 0;color:var(--muted);font-size:.85rem}
.rankhead{margin-top:1.25rem;padding-bottom:.25rem;border-bottom:1px solid var(--ink)}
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
.pager{position:fixed;left:0;right:0;bottom:0;display:flex;justify-content:space-between;align-items:center;gap:.5rem;padding:.55rem 1rem calc(.55rem + env(safe-area-inset-bottom,0px));background:var(--paper);border-top:1px solid var(--ink);font-size:.9rem}
.pager button{font:inherit;min-height:2.5rem;padding:.4rem 1rem;border:1px solid var(--ink);background:none;color:var(--ink);border-radius:2px;cursor:pointer}
.pager button:disabled{opacity:.35;cursor:default}
footer{margin-top:2rem;padding-top:.75rem;border-top:1px solid var(--ink);color:var(--muted);font-size:.8rem}
@keyframes turnFwd{from{opacity:.25;transform:perspective(1400px) rotateY(16deg);transform-origin:left center}to{opacity:1;transform:none}}
@keyframes turnBack{from{opacity:.25;transform:perspective(1400px) rotateY(-16deg);transform-origin:right center}to{opacity:1;transform:none}}
.turn-fwd{animation:turnFwd .5s ease-out}
.turn-back{animation:turnBack .5s ease-out}
@media (prefers-reduced-motion:reduce){.turn-fwd,.turn-back{animation:none}}
@media (min-width:52rem){main{max-width:62rem}.front{grid-template-columns:1.5fr 1fr;gap:2.25rem}.list{columns:2;column-gap:2.5rem}.bites{display:grid;grid-template-columns:repeat(3,1fr);gap:1.5rem}}
"""

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>@@TITLE@@</title>
<meta name="claude:search" content="The Daily Stargazer is a daily newspaper-style edition ranking the top 50 open-source GitHub repositories in five categories: AI and agents, agentic OS support, development tools, content creation automation, and money making engine. Readers turn pages through a front page, five section pages with bites and full rankings, and an archive of past editions.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400;6..72,500;6..72,600&amp;family=IBM+Plex+Sans:wght@400;500;600&amp;display=swap">
<style>@@CSS@@</style>
</head>
<body>
<main>
@@BODY@@
</main>
@@SCRIPT@@
</body>
</html>
"""

FLIP_SCRIPT = """<script>
const pages = Array.from(document.querySelectorAll(".page"));
const counter = document.getElementById("counter");
const prevBtn = document.getElementById("prev");
const nextBtn = document.getElementById("next");
let current = 0;
function show(n, dir) {
  current = Math.max(0, Math.min(pages.length - 1, n));
  pages.forEach((p, i) => { p.hidden = i !== current; p.classList.remove("turn-fwd", "turn-back"); });
  pages[current].classList.add(dir === "back" ? "turn-back" : "turn-fwd");
  counter.textContent = "Page " + (current + 1) + " of " + pages.length;
  prevBtn.disabled = current === 0;
  nextBtn.disabled = current === pages.length - 1;
  history.replaceState(null, "", "#p" + (current + 1));
  window.scrollTo(0, 0);
}
prevBtn.addEventListener("click", () => show(current - 1, "back"));
nextBtn.addEventListener("click", () => show(current + 1, "fwd"));
document.addEventListener("keydown", (e) => {
  if (e.key === "ArrowRight") show(current + 1, "fwd");
  if (e.key === "ArrowLeft") show(current - 1, "back");
});
let start = null;
document.addEventListener("touchstart", (e) => { start = e.touches[0]; }, { passive: true });
document.addEventListener("touchend", (e) => {
  if (!start) return;
  const end = e.changedTouches[0];
  const dx = end.clientX - start.clientX, dy = end.clientY - start.clientY;
  start = null;
  if (Math.abs(dx) > 60 && Math.abs(dx) > 1.5 * Math.abs(dy)) show(current + (dx < 0 ? 1 : -1), dx < 0 ? "fwd" : "back");
}, { passive: true });
window.addEventListener("hashchange", () => show((parseInt(location.hash.slice(2), 10) || 1) - 1, "fwd"));
show((parseInt(location.hash.slice(2), 10) || 1) - 1, "fwd");
</script>"""

FRONT = """<section class="page" id="p1">
<header class="mast">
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
<section class="inside">
<h3>Inside this edition</h3>
<ol>@@INSIDE@@</ol>
</section>
<footer>Data from GitHub public repository search, open-source licenses only. Counts as of @@DAY@@. The money making category includes trading software, which carries real financial risk. This is not financial advice.</footer>
</section>"""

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


def page(title, body, script=""):
    return (PAGE.replace("@@TITLE@@", esc(title)).replace("@@CSS@@", CSS)
            .replace("@@BODY@@", body).replace("@@SCRIPT@@", script))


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

pool = {}
for key in QUERIES:
    for q in QUERIES[key]:
        for item in search(q):
            spdx = (item.get("license") or {}).get("spdx_id")
            if item.get("fork") or item.get("archived") or not spdx or spdx == "NOASSERTION":
                continue
            pool.setdefault(item["full_name"], item)

buckets = {key: [] for key, _, _, _ in CATS}
for item in pool.values():
    if not relevant(item):
        continue
    if item["full_name"].lower() in MOVE:
        buckets[MOVE[item["full_name"].lower()]].append(item)
        continue
    best = max((score(item, spec), -i, key) for i, (key, _, _, spec) in enumerate(CATS))
    if best[0] >= 2:
        buckets[best[2]].append(item)

cats, all_stars = [], {}
for key, label, about, _ in CATS:
    ranked = sorted(buckets[key], key=lambda r: r["stargazers_count"], reverse=True)[:50]
    all_stars.update({r["full_name"]: r["stargazers_count"] for r in ranked})
    cats.append((key, label, about, ranked))
    print(label, len(buckets[key]), "matched,", len(ranked), "kept", [r["full_name"] for r in ranked[:3]], flush=True)

gains = {}
for _, _, _, ranked in cats:
    for r in ranked:
        before = prev.get(r["full_name"])
        if before is not None and r["stargazers_count"] > before:
            gains[r["full_name"]] = (r["stargazers_count"] - before, r)


def gain_of(name):
    g = gains.get(name)
    return g[0] if g else None


risers = sorted(gains.values(), key=lambda g: g[0], reverse=True)[:5]
leaders = [(label, ranked[0]) for _, label, _, ranked in cats if ranked]

if risers:
    top_gain, lead = risers[0]
    headline = f'{lead["full_name"]} gains {top_gain:,} stars, the biggest move since the last edition'
else:
    lead = max((r for _, r in leaders), key=lambda r: r["stargazers_count"])
    headline = f'{lead["full_name"]} leads the charts at {lead["stargazers_count"]:,} stars'

# Breakouts: new open-source repos ranked by stars gained per day
today = datetime.date.fromisoformat(ISO)
fresh = {}
for days in (14, 3):
    start = (today - datetime.timedelta(days=days)).isoformat()
    for item in search(f"created:>{start} stars:>50"):
        spdx = (item.get("license") or {}).get("spdx_id")
        if item.get("fork") or item.get("archived") or not spdx or spdx == "NOASSERTION":
            continue
        fresh.setdefault(item["full_name"], item)

now = datetime.datetime.now(datetime.timezone.utc)
scored_fresh = []
for item in fresh.values():
    text = f'{item["full_name"]} {item.get("description") or ""}'.lower()
    if item["full_name"].lower() in DENY or EXCLUDE.search(text):
        continue
    best = max((score(item, spec), label) for _, label, _, spec in CATS)
    if best[0] < 2:
        continue
    created = datetime.datetime.fromisoformat(item["created_at"].replace("Z", "+00:00"))
    age = max(2.0, (now - created).total_seconds() / 86400)
    scored_fresh.append((item["stargazers_count"] / age, age, best[1], item))
scored_fresh.sort(key=lambda b: b[0], reverse=True)
breakouts = scored_fresh[:25]
all_stars.update({b[3]["full_name"]: b[3]["stargazers_count"] for b in breakouts})

breakout_bites, breakout_rows = [], []
for rank, (rate, age, label, r) in enumerate(breakouts, 1):
    meta = ", ".join(p for p in (label, (r.get("license") or {}).get("spdx_id"), r.get("language")) if p)
    detail = (f'<p class="desc">{esc(short(r.get("description"), 150))}</p>'
              f'<p class="meta">{esc(meta)}, about {rate:,.0f} stars a day, launched {age:.0f} day(s) ago</p>')
    breakout_rows.append(row(rank, r, None, detail))
    if rank <= 3:
        breakout_bites.append(
            f'<article class="bite"><h3><a class="name" href="{esc(r["html_url"])}" target="_blank" rel="noopener">'
            f'{esc(r["full_name"])}</a></h3><p class="deck">#{rank} breakout, about {rate:,.0f} stars a day</p>'
            f'<p class="desc">{esc(short(r.get("description"), 180))}</p></article>')

archive[ISO] = headline
dates = sorted(archive)
number = dates.index(ISO) + 1
with open(history, "w", encoding="utf-8") as f:
    json.dump({"date": ISO, "stars": all_stars, "archive": archive}, f)

standfirst = esc(short(lead.get("description"), 240)) or "No description provided."
lead_body = (f'<p class="standfirst">{standfirst}</p>'
             f'<p class="byline"><a class="name" href="{esc(lead["html_url"])}" target="_blank" rel="noopener">'
             f'{esc(lead["full_name"])}</a></p>')
if risers:
    aside_title = "Biggest risers since the last edition"
    aside = "".join(row(i, r, g, "") for i, (g, r) in enumerate(risers, 1))
else:
    aside_title = "Category leaders"
    aside = "".join(row(i, r, None, f'<p class="meta">{esc(label)}</p>') for i, (label, r) in enumerate(leaders, 1))
inside = "".join(f'<li><a href="#p{n + 2}">Section {LETTERS[n]}, {esc(label)}</a><span>page {n + 2}</span></li>'
                 for n, (_, label, _, _) in enumerate(cats))

inside += f'<li><a href="#p{len(cats) + 2}">Breakouts, fastest new repos</a><span>page {len(cats) + 2}</span></li>'


def render(root):
    runhead = (f'<header class="runhead"><span>The Daily Stargazer</span>'
               f'<span>Edition No. {number}, {DAY_TEXT}</span>'
               f'<nav><a href="{root}archive.html">Archive</a></nav></header>')
    front = (FRONT.replace("@@ROOT@@", root).replace("@@DAY@@", DAY_TEXT).replace("@@NUM@@", str(number))
             .replace("@@HEADLINE@@", esc(headline)).replace("@@LEAD_BODY@@", lead_body)
             .replace("@@ASIDE_TITLE@@", aside_title).replace("@@ASIDE@@", aside)
             .replace("@@INSIDE@@", inside))
    sections = []
    for n, (_, label, about, ranked) in enumerate(cats):
        bites = []
        for rank, r in enumerate(ranked[:3], 1):
            gain = gain_of(r["full_name"])
            deck = f"#{rank} with {r['stargazers_count']:,} stars" + (f", up {gain:,} since the last edition" if gain else "")
            bites.append(f'<article class="bite"><h3><a class="name" href="{esc(r["html_url"])}" target="_blank" rel="noopener">'
                         f'{esc(r["full_name"])}</a></h3><p class="deck">{esc(deck)}</p>'
                         f'<p class="desc">{esc(short(r.get("description"), 180))}</p></article>')
        rows = [row(rank, r, gain_of(r["full_name"]), full_detail(r)) for rank, r in enumerate(ranked, 1)]
        sections.append(
            f'<section class="page" id="p{n + 2}">{runhead}'
            f'<header class="sechead"><p class="secnum">Section {LETTERS[n]}</p><h2>{esc(label)}</h2>'
            f'<p class="about">{esc(about)}</p></header>'
            f'<div class="bites">{"".join(bites)}</div>'
            f'<h3 class="rankhead">Full ranking</h3>'
            f'<ol class="list">{"".join(rows)}</ol></section>')
    sections.append(
        f'<section class="page" id="p{len(cats) + 2}">{runhead}'
        f'<header class="sechead"><p class="secnum">Special report</p><h2>Breakouts</h2>'
        f'<p class="about">New open-source repos from the last 14 days, ranked by stars gained per day.</p></header>'
        f'<div class="bites">{"".join(breakout_bites)}</div>'
        f'<h3 class="rankhead">Full ranking</h3>'
        f'<ol class="list">{"".join(breakout_rows)}</ol></section>')
    pager = (f'<nav class="pager" aria-label="Turn pages"><button id="prev" type="button">Previous</button>'
             f'<span id="counter">Page 1 of {len(cats) + 2}</span><button id="next" type="button">Next</button></nav>')
    return page(f"The Daily Stargazer, {DAY_TEXT}", front + "".join(sections) + pager, FLIP_SCRIPT)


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
print("Edition No.", number, "|", DAY_TEXT, "|", headline)
