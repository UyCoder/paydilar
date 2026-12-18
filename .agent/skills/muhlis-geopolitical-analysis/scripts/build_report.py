#!/usr/bin/env python3
"""Deterministic Uyghur RTL HTML report builder (same look every run).

  build_report.py REPORT.json OUT.html [--min-diagrams 3]
  build_report.py --index REPORTS_DIR            # rebuilds REPORTS_DIR/index.html (all days, all agents)

Agents NEVER hand-write HTML: they write REPORT.json (schema: references/report-schema.md)
and this script renders + validates it. Validation failures exit 2 with a list of problems.
"""
import json, sys, html, re, base64
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
TOOL = "بىلىك جىوپولىتىك ئانالىز قۇرالى"
TOOL_EN = "Bilik Geopolitical Analysis Tool"


def logo(name):
    p = ASSETS / name
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode() if p.exists() else ""


ICON, FULL = logo("BiliklogoWithBlackLetters...png"), logo("BiliklogoWithBlackLetters.png")
E = lambda s: html.escape(str(s if s is not None else ""), quote=True)

CSS = r"""
:root{--bg:#f6f4ef;--bg2:#ffffff;--ink:#1b1f2a;--mute:#5d6577;--line:#e2ded3;--accent:#0f5c4d;--accent2:#b4572b;--chip:#e9f1ee;--ok:#1f7a4d;--warn:#b7791f;--bad:#b42318;--shadow:0 10px 40px -18px rgba(20,30,40,.25);--hero1:#0f5c4d;--hero2:#16324f}
:root[data-theme=dark]{--bg:#0d1117;--bg2:#151b24;--ink:#e8ebf0;--mute:#98a2b3;--line:#263041;--accent:#4fd1b0;--accent2:#f0a36b;--chip:#16302b;--ok:#4ade80;--warn:#fbbf24;--bad:#f87171;--shadow:0 10px 40px -18px #000;--hero1:#0b3b33;--hero2:#0e1f36}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#0d1117;--bg2:#151b24;--ink:#e8ebf0;--mute:#98a2b3;--line:#263041;--accent:#4fd1b0;--accent2:#f0a36b;--chip:#16302b;--ok:#4ade80;--warn:#fbbf24;--bad:#f87171;--shadow:0 10px 40px -18px #000;--hero1:#0b3b33;--hero2:#0e1f36}}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font-family:"UKIJ Tuz","Noto Naskh Arabic","Segoe UI",serif;font-size:1.08rem;line-height:2.05;transition:background .3s,color .3s}
a{color:var(--accent);text-decoration:none;border-bottom:1px dotted var(--accent)}a:hover{border-bottom-style:solid}
.bar{position:sticky;top:0;z-index:20;display:flex;gap:1rem;align-items:center;justify-content:space-between;padding:.55rem 1.2rem;background:color-mix(in srgb,var(--bg) 82%,transparent);backdrop-filter:blur(12px);border-bottom:1px solid var(--line);font-family:"Noto Kufi Arabic","Noto Naskh Arabic",sans-serif;font-size:.9rem}
.bar b{letter-spacing:.02em}.bar nav{display:flex;gap:1rem;flex-wrap:wrap}.bar nav a{border:0;color:var(--mute)}.bar nav a:hover{color:var(--accent)}
button.theme{cursor:pointer;border:1px solid var(--line);background:var(--bg2);color:var(--ink);border-radius:999px;padding:.3rem .9rem;font:inherit}
.hero{position:relative;overflow:hidden;color:#fff;padding:5rem 1.2rem 4rem;background:radial-gradient(1200px 500px at 85% -10%,rgba(255,255,255,.14),transparent 60%),linear-gradient(135deg,var(--hero1),var(--hero2))}
.hero:after{content:"";position:absolute;inset:0;background-image:radial-gradient(rgba(255,255,255,.12) 1px,transparent 1px);background-size:22px 22px;mask-image:linear-gradient(to bottom,#000,transparent);pointer-events:none}
.wrap{max-width:60rem;margin:0 auto;position:relative;z-index:1}
.kicker{font-family:"Noto Kufi Arabic",sans-serif;font-size:.85rem;opacity:.85;letter-spacing:.08em}
.hero h1{font-family:"Noto Kufi Arabic","Noto Naskh Arabic",sans-serif;font-size:clamp(1.9rem,5vw,3.3rem);line-height:1.5;margin:.6rem 0 1rem;font-weight:700}
.hero .meta{display:flex;gap:.6rem;flex-wrap:wrap;margin-top:1.4rem}.pill{background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.25);padding:.1rem .9rem;border-radius:999px;font-size:.88rem}
main{padding:2.5rem 1.2rem 5rem}
p{margin:.2rem 0 1rem;text-align:justify;text-justify:inter-word;text-indent:2em;hyphens:auto}
h2{font-family:"Noto Kufi Arabic",sans-serif;font-size:1.55rem;margin:3rem 0 1rem;padding-right:.9rem;border-right:5px solid var(--accent);line-height:1.6}
h3{font-family:"Noto Kufi Arabic",sans-serif;font-size:1.15rem;margin:.2rem 0 .4rem;line-height:1.7}
.lead p{font-size:1.18rem}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(9rem,1fr));gap:.9rem;margin:1.5rem 0}
.stat{background:var(--bg2);border:1px solid var(--line);border-radius:16px;padding:.9rem 1rem;box-shadow:var(--shadow)}.stat b{display:block;font-size:1.9rem;line-height:1.3;color:var(--accent);font-family:"Noto Kufi Arabic",sans-serif}.stat span{color:var(--mute);font-size:.88rem}
.card{background:var(--bg2);border:1px solid var(--line);border-radius:20px;box-shadow:var(--shadow);margin:1.4rem 0;overflow:hidden}
.card figure{margin:0;position:relative;background:var(--chip)}.card figure img{display:block;width:100%;max-height:22rem;object-fit:cover}
.card figcaption{padding:.35rem 1rem;font-size:.78rem;color:var(--mute);border-bottom:1px solid var(--line);text-indent:0}
.card .body{padding:1rem 1.3rem 1.2rem}
.src{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;font-size:.82rem;color:var(--mute);font-family:"Noto Kufi Arabic",sans-serif}
.chip{background:var(--chip);color:var(--accent);padding:0 .7rem;border-radius:999px;line-height:1.8}
.t1{background:var(--chip)}.t3{background:color-mix(in srgb,var(--warn) 20%,transparent);color:var(--warn)}
.badge{padding:0 .7rem;border-radius:999px;line-height:1.8;border:1px solid currentColor}.pass{color:var(--ok)}.fix{color:var(--warn)}.drop{color:var(--bad)}
.orig{direction:ltr;text-align:left;color:var(--mute);font:.85rem/1.5 system-ui,sans-serif;margin:.2rem 0 .6rem}
.byline{font-size:.85rem;color:var(--mute);text-indent:0;border-top:1px dashed var(--line);margin-top:.6rem;padding-top:.5rem}
details{margin-top:.5rem}summary{cursor:pointer;color:var(--mute);font-size:.85rem}
.diagram{background:var(--bg2);border:1px solid var(--line);border-radius:20px;padding:1rem;margin:1.6rem 0;box-shadow:var(--shadow)}
.diagram .cap{font-family:"Noto Kufi Arabic",sans-serif;font-size:.95rem;margin-bottom:.6rem}
.diagram .mm{direction:ltr;overflow-x:auto;text-align:center}.diagram .mm svg{max-width:100%;height:auto}
.note{background:color-mix(in srgb,var(--accent2) 12%,transparent);border-right:4px solid var(--accent2);padding:.6rem 1rem;border-radius:12px;margin:1rem 0}
.note p{margin:0;text-indent:0}
.qc table{width:100%;border-collapse:collapse;font-size:.92rem}.qc td,.qc th{border-bottom:1px solid var(--line);padding:.35rem .6rem;text-align:right}
footer{border-top:1px solid var(--line);padding:2rem 1.2rem;color:var(--mute);font-size:.85rem;text-align:center}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(16rem,1fr));gap:1rem}.grid a{display:block;border:1px solid var(--line);background:var(--bg2);border-radius:16px;padding:.9rem 1.1rem;box-shadow:var(--shadow);color:var(--ink)}.grid a:hover{transform:translateY(-3px);border-color:var(--accent)}
.logo{background:#fff;border-radius:12px;padding:3px;display:block}
.bar .brand{display:flex;align-items:center;gap:.6rem}.bar .brand img{height:34px;width:34px;object-fit:contain}
.hero .full{width:150px;height:auto;margin-bottom:1rem;background:#fff;border-radius:16px;padding:.4rem;box-shadow:0 8px 30px -10px #0008}
footer img{height:70px;background:#fff;border-radius:12px;padding:.3rem;margin-bottom:.8rem}
@media (max-width:600px){body{font-size:1rem}.hero{padding-top:3rem}}
@media print{.bar{display:none}}
"""

JS = r"""
const root=document.documentElement,key='muhlis-geo-theme';
try{const t=localStorage.getItem(key);if(t)root.dataset.theme=t}catch(e){}
const isDark=()=>root.dataset.theme?root.dataset.theme==='dark':matchMedia('(prefers-color-scheme:dark)').matches;
document.getElementById('theme').onclick=()=>{root.dataset.theme=isDark()?'light':'dark';try{localStorage.setItem(key,root.dataset.theme)}catch(e){};draw()};
import('https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.esm.min.mjs').then(m=>{window._m=m.default;draw()}).catch(()=>{});
let n=0;
async function draw(){
  if(!window._m)return;
  await document.fonts.ready;                       // measure text AFTER Uyghur font loads (prevents clipped labels)
  const d=isDark();
  _m.initialize({startOnLoad:false,securityLevel:'loose',theme:'base',fontFamily:'"UKIJ Tuz","Noto Naskh Arabic",sans-serif',
    flowchart:{htmlLabels:true,padding:14,curve:'basis'},
    themeVariables:d?{background:'#151b24',primaryColor:'#16302b',primaryTextColor:'#e8ebf0',primaryBorderColor:'#4fd1b0',lineColor:'#98a2b3',secondaryColor:'#1d2635',tertiaryColor:'#0d1117'}
                    :{background:'#ffffff',primaryColor:'#e9f1ee',primaryTextColor:'#1b1f2a',primaryBorderColor:'#0f5c4d',lineColor:'#5d6577',secondaryColor:'#fbeee6',tertiaryColor:'#f6f4ef'}});
  for(const el of document.querySelectorAll('.mm')){
    try{const {svg}=await _m.render('g'+(n++),el.dataset.src);el.innerHTML=svg}catch(e){el.innerHTML='<pre>'+e.message+'</pre>'}
  }
}
"""

HEAD = """<!doctype html><html lang="ug" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Kufi+Arabic:wght@500;700&family=Noto+Naskh+Arabic:wght@400;600&display=swap" rel="stylesheet">
<style>{css}</style></head><body>
<div class="bar"><div class="brand"><img class="logo" src="{icon}" alt="Bilik"><b>{brand}</b></div><nav>{nav}</nav><button class="theme" id="theme" aria-label="theme">☾ / ☀</button></div>
"""


def item_html(it, problems, idx):
    where = f"item[{idx}] {it.get('title', '?')[:40]}"
    for k in ("title", "url", "source_name", "published", "author", "summary_ug"):
        if not it.get(k):
            problems.append(f"{where}: missing {k}")
    img = it.get("image") or {}
    if not img.get("src"):
        problems.append(f"{where}: missing image.src (every item needs a correct image)")
    v = it.get("verification", {})
    st = v.get("status", "")
    if st != "pass":
        problems.append(f"{where}: verification.status is '{st}', only 'pass' items may be published")
    tier = it.get("tier", 2)
    stag = '<span class="chip t3">دۆلەت ئاخبارات ۋاسىتىسى — ئەسلى مەنبە دەپ ئەمەس، «خىتاي رەسمىي ئېيتىشى» دەپ ئوقۇڭ</span>' if tier == 3 else ""
    checks = "".join(f"<li>{E(k)}: {'✓' if val else '✗'}</li>" for k, val in (v.get("checks") or {}).items())
    figure = (f'<figure><img loading="lazy" src="{E(img.get("src"))}" alt="{E(img.get("alt", it.get("title")))}">'
              f'<figcaption>{E(img.get("alt", ""))} {("— " + E(img["credit"])) if img.get("credit") else ""}</figcaption></figure>') if img.get("src") else ""
    orig = f'<div class="orig">{E(it.get("original_title", ""))}</div>' if it.get("original_title") else ""
    paras = "".join(f"<p>{E(p)}</p>" for p in re.split(r"\n\s*\n", it.get("summary_ug", "")) if p.strip())
    bio = f'<div class="byline">{E(it.get("author"))} — {E(it.get("author_bio", ""))}</div>'
    return f"""<article class="card">{figure}<div class="body">
<div class="src"><span class="chip">{E(it.get("source_name"))}</span><span>{E(it.get("published"))}</span>{stag}<span class="badge pass">✓ تەكشۈرۈلدى</span></div>
<h3><a href="{E(it.get("url"))}" target="_blank" rel="noopener">{E(it.get("title"))}</a></h3>{orig}
{paras}
{bio}<details><summary>تەكشۈرۈش تەپسىلاتى</summary><ul>{checks}</ul></details></div></article>"""


def build(rep, out, min_diag):
    problems = []
    for k in ("agent_id", "agent_name_ug", "date", "headline"):
        if not rep.get(k):
            problems.append(f"missing {k}")
    diagrams = rep.get("diagrams", [])
    if rep.get("kind", "daily") == "daily" and len(diagrams) < min_diag:
        problems.append(f"need >= {min_diag} mermaid diagrams, got {len(diagrams)}")
    for i, d in enumerate(diagrams):
        if not d.get("mermaid", "").strip():
            problems.append(f"diagram[{i}] empty")
        if re.search(r"xychart-beta", d.get("mermaid", "")):
            problems.append(f"diagram[{i}]: xychart-beta clips Uyghur text; use flowchart/timeline/sequence/mindmap")
    parts, nav = [], []
    sections = rep.get("sections", [])
    di = 0
    body = []
    if rep.get("lead"):
        body.append('<section class="lead">' + "".join(f"<p>{E(p)}</p>" for p in rep["lead"]) + "</section>")
    if rep.get("stats"):
        body.append('<div class="stats">' + "".join(f'<div class="stat"><b>{E(s["value"])}</b><span>{E(s["label"])}</span></div>' for s in rep["stats"]) + "</div>")
    ii = 0
    for si, sec in enumerate(sections):
        sid = f"s{si}"
        nav.append(f'<a href="#{sid}">{E(sec["title"])}</a>')
        b = [f'<h2 id="{sid}">{E(sec["title"])}</h2>']
        b += [f"<p>{E(p)}</p>" for p in sec.get("paragraphs", [])]
        if sec.get("note"):
            b.append(f'<div class="note"><p>{E(sec["note"])}</p></div>')
        for ref in sec.get("diagrams", []):  # indexes into diagrams[]
            if 0 <= ref < len(diagrams):
                d = diagrams[ref]
                b.append(f'<div class="diagram"><div class="cap">{E(d.get("title", ""))}</div><div class="mm" data-src="{E(d["mermaid"])}"></div><p style="text-indent:0;color:var(--mute);font-size:.88rem">{E(d.get("caption", ""))}</p></div>')
                di += 1
        for it in sec.get("items", []):
            b.append(item_html(it, problems, ii)); ii += 1
        body.append("<section>" + "".join(b) + "</section>")
    if di < len(diagrams):
        problems.append(f"{len(diagrams) - di} diagram(s) not referenced by any section.diagrams")
    if rep.get("qc"):
        q = rep["qc"]
        rows = "".join(f"<tr><td>{E(k)}</td><td>{E(v)}</td></tr>" for k, v in q.items())
        body.append(f'<section class="qc"><h2 id="qc">سۈپەت تەكشۈرۈش خۇلاسىسى</h2><table>{rows}</table></section>')
        nav.append('<a href="#qc">تەكشۈرۈش</a>')
    if problems:
        print("VALIDATION FAILED:\n - " + "\n - ".join(problems)); sys.exit(2)
    pills = "".join(f'<span class="pill">{E(x)}</span>' for x in rep.get("pills", []))
    html_doc = (HEAD.format(title=E(rep["headline"]) + " — " + TOOL, css=CSS, brand=TOOL, icon=ICON, nav="".join(nav))
                + f'<header class="hero"><div class="wrap"><img class="full" src="{FULL}" alt="Bilik Research Center"><div class="kicker">{E(rep["agent_name_ug"])} · {E(rep["date"])}</div><h1>{E(rep["headline"])}</h1><div class="meta">{pills}</div></div></header>'
                + f'<main><div class="wrap">{"".join(body)}</div></main>'
                + f'<footer><img src="{FULL}" alt="Bilik"><br>{TOOL} · {TOOL_EN} · {E(rep["date"])} · بارلىق ئۇچۇرلار ئەسلى مەنبەسىگە ئۇلانغان، ئاپتوماتىك + مۇستەقىل تەكشۈرۈشتىن ئۆتكەن</footer>'
                + f"<script type='module'>{JS}</script></body></html>")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(html_doc, encoding="utf-8")
    print("wrote", out)


def index(d):
    d = Path(d)
    days = sorted([p for p in d.iterdir() if p.is_dir()], reverse=True)
    nav, body = "", []
    for day in days:
        links = "".join(f'<a href="{day.name}/{f.name}">{E(f.stem)}</a>' for f in sorted(day.glob("*.html")))
        if links:
            body.append(f'<h2>{E(day.name)}</h2><div class="grid">{links}</div>')
    doc = (HEAD.format(title=TOOL, css=CSS, brand=TOOL, icon=ICON, nav=nav)
           + f'<header class="hero"><div class="wrap"><img class="full" src="{FULL}" alt="Bilik Research Center"><div class="kicker">{TOOL_EN}</div><h1>كۈندىلىك دوكلات ئارخىۋى</h1></div></header>'
           + f'<main><div class="wrap">{"".join(body)}</div></main><script>{JS.split("import(")[0]}</script></body></html>')
    (d / "index.html").write_text(doc, encoding="utf-8")
    print("wrote", d / "index.html")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--index":
        index(a[1])
    elif len(a) >= 2:
        md = int(a[a.index("--min-diagrams") + 1]) if "--min-diagrams" in a else 3
        build(json.loads(Path(a[0]).read_text(encoding="utf-8")), a[1], md)
    else:
        sys.exit(__doc__)
