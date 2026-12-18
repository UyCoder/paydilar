#!/usr/bin/env python3
"""Per-agent source tables + dedupe state for Bilik Geopolitical Analysis Tool (stdlib only).

Data root (first match): --root, $MUHLIS_GEO_ROOT, ~/muhlis-geopolitics
Each agent has a folder  <root>/agents/<agent>/  with  agent.md  and  sources.md (a markdown table the user may also edit by hand).

  gstate.py init                                   # create dirs + one folder/table per agent (never overwrites)
  gstate.py agents                                 # list agents with #enabled sources
  gstate.py table list    --agent A
  gstate.py table add     --agent A --id ID [--name N --url U --feed F --lang en --tier 2 --notes T]   # id known in catalog -> fields auto-filled
  gstate.py table remove  --agent A --id ID
  gstate.py table enable|disable --agent A --id ID
  gstate.py table set     --id ID [--agent A] [--url U --feed F --notes T]   # write back verified URL (all agents if --agent omitted)
  gstate.py plan                                   # unique enabled sources over all agents, with the agents that use them (JSON lines)
  gstate.py seen filter|mark ...                   # COLLECTION dedupe (global, per URL)
  gstate.py consumed filter|mark --agent A ...     # ANALYSIS dedupe (per agent: has this agent already summarised the item?)
  gstate.py path raw|summaries|reports|audits [--date YYYY-MM-DD]
"""
import argparse, hashlib, json, os, re, sys, datetime as dt
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

SKILL_DIR = Path(__file__).resolve().parent.parent
TRACKING = re.compile(r"^(utm_|fbclid|gclid|mc_|ref$|ref_|cmpid|source$|spm$)", re.I)
COLS = ["id", "name", "url", "feed", "lang", "tier", "enabled", "notes"]


def root(a=None):
    return Path(getattr(a, "root", None) or os.environ.get("MUHLIS_GEO_ROOT") or Path.home() / "muhlis-geopolitics")


def canon(url):
    s = urlsplit(url.strip())
    host = s.netloc.lower()
    host = host[4:] if host.startswith("www.") else host
    q = [(k, v) for k, v in parse_qsl(s.query) if not TRACKING.match(k)]
    return urlunsplit(("https", host, re.sub(r"/+$", "", s.path) or "/", urlencode(sorted(q)), ""))


h = lambda s: hashlib.sha1(s.encode("utf-8")).hexdigest()[:16]
norm_title = lambda t: re.sub(r"[\W_]+", " ", t.lower()).strip()


def load(p, default):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def save(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_suffix(p.suffix + ".tmp")
    t.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    t.replace(p)


# ---------- tables ----------
def cell(v):
    return str(v if v is not None else "").replace("|", "/").replace("\n", " ").strip()


def read_table(p):
    rows = []
    if not p.exists():
        return rows
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        parts = [c.strip() for c in line.strip().strip("|").split("|")]
        if parts and parts[0] in ("id", "---") or set(parts[0]) <= set("-: "):
            continue
        parts += [""] * (len(COLS) - len(parts))
        r = dict(zip(COLS, parts))
        r["enabled"] = r["enabled"].lower() not in ("no", "off", "false", "0", "✗")
        r["tier"] = int(r["tier"]) if str(r["tier"]).isdigit() else 2
        rows.append(r)
    return rows


def write_table(p, rows, title):
    head = f"# {title}\n\n> ئۇچۇر مەنبەلىرى جەدۋىلى. قول بىلەن ئۆزگەرتسىڭىزمۇ بولىدۇ ياكى `gstate.py table add/remove/enable/disable` ئىشلىتىڭ. enabled = yes/no.\n\n"
    lines = ["| " + " | ".join(COLS) + " |", "|" + "---|" * len(COLS)]
    for r in rows:
        v = dict(r, enabled="yes" if r.get("enabled", True) else "no")
        lines.append("| " + " | ".join(cell(v.get(c, "")) for c in COLS) + " |")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(head + "\n".join(lines) + "\n", encoding="utf-8")


def agent_dir(a, ag):
    d = root(a) / "agents" / ag
    if not d.exists():
        sys.exit(f"unknown agent '{ag}' (run `gstate.py agents`)")
    return d


def catalog():
    return {s["id"]: s for s in json.loads((SKILL_DIR / "assets" / "sources.seed.json").read_text(encoding="utf-8"))["sources"]}


def to_row(s):
    return {"id": s["id"], "name": s.get("name", ""), "url": s.get("url", ""), "feed": (s.get("feeds") or [""])[0],
            "lang": s.get("lang", "en"), "tier": s.get("tier", 2), "enabled": s.get("enabled", True), "notes": s.get("notes", "")}


def cmd_init(a):
    r = root(a)
    for d in ("raw", "summaries", "reports", "state", "audits", "agents"):
        (r / d).mkdir(parents=True, exist_ok=True)
    cat = catalog()
    seed = json.loads((SKILL_DIR / "assets" / "agents.seed.json").read_text(encoding="utf-8"))["agents"]
    made = 0
    for ag in seed:
        d = r / "agents" / ag["id"]
        d.mkdir(parents=True, exist_ok=True)
        if not (d / "agent.md").exists():
            (d / "agent.md").write_text(
                f"# {ag['name_ug']} ({ag['name_en']})\n\n- id: `{ag['id']}`\n- remit: {ag['remit']}\n- stance: {ag['stance']}\n"
                f"- sources: `sources.md` ( ئۆزىنىڭ جەدۋىلى )\n- output: `reports/DATE/{ag['id']}.html`\n- prompt: `references/agents.md` دىكى ئورتاق Analyst prompt + يۇقارقى remit/stance\n", encoding="utf-8")
        for dst, src in (ag.get("extra_files") or {}).items():
            if not (d / dst).exists():
                (d / dst).write_text((SKILL_DIR / "assets" / src).read_text(encoding="utf-8"), encoding="utf-8")
        if not (d / "sources.md").exists():
            ids = []
            for t in ag["sources"]:
                ids += [i for i, s in cat.items() if s.get("category") == t[1:]] if t.startswith("@") else [t]
            write_table(d / "sources.md", [to_row(cat[i]) for i in dict.fromkeys(ids) if i in cat], f"{ag['name_ug']} — مەنبە جەدۋىلى")
            made += 1
    print(f"initialised {r}: {len(seed)} agents ({made} new tables)")


def agents_list(a):
    return sorted(p.name for p in (root(a) / "agents").iterdir() if p.is_dir())


def cmd_agents(a):
    for ag in agents_list(a):
        rows = read_table(root(a) / "agents" / ag / "sources.md")
        print(f"{ag:<22}{sum(r['enabled'] for r in rows):>3} on / {len(rows):>3} total")


def cmd_table(a):
    cat = catalog()
    if a.op == "set":
        n = 0
        for ag in ([a.agent] if a.agent else agents_list(a)):
            p = root(a) / "agents" / ag / "sources.md"
            rows = read_table(p)
            for r in rows:
                if r["id"] == a.id:
                    for k in ("url", "feed", "notes"):
                        if getattr(a, k):
                            r[k] = getattr(a, k)
                    n += 1
            write_table(p, rows, f"{ag} — مەنبە جەدۋىلى")
        print(f"updated {n} row(s)")
        return
    p = agent_dir(a, a.agent) / "sources.md"
    rows = read_table(p)
    if a.op == "list":
        for r in rows:
            print(f"{r['id']:<20}{'on ' if r['enabled'] else 'off'} T{r['tier']} {r['lang']:<3} {r['url']}")
        return
    if a.op == "add":
        if any(r["id"] == a.id for r in rows):
            sys.exit(f"{a.id} already in table")
        base = to_row(cat[a.id]) if a.id in cat else {"id": a.id, "enabled": True}
        for k in ("name", "url", "feed", "lang", "tier", "notes"):
            if getattr(a, k) is not None:
                base[k] = getattr(a, k)
        if not base.get("url"):
            sys.exit("--url required for a source not in the catalog")
        base.setdefault("name", a.id); base.setdefault("lang", "en"); base.setdefault("tier", 2)
        rows.append(base)
    elif a.op == "remove":
        rows = [r for r in rows if r["id"] != a.id]
    else:
        for r in rows:
            if r["id"] == a.id:
                r["enabled"] = a.op == "enable"
    write_table(p, rows, f"{a.agent} — مەنبە جەدۋىلى")
    print("ok")


def cmd_plan(a):
    uniq = {}
    for ag in agents_list(a):
        for r in read_table(root(a) / "agents" / ag / "sources.md"):
            if r["enabled"]:
                u = uniq.setdefault(r["id"], dict(r, agents=[]))
                u["agents"].append(ag)
                for k in ("url", "feed", "notes"):  # prefer a filled-in value
                    u[k] = u[k] or r[k]
    for u in uniq.values():
        u.pop("enabled")
        print(json.dumps(u, ensure_ascii=False))


# ---------- dedupe ----------
def cmd_seen(a):
    f = root(a) / "state" / "seen.json"
    st = load(f, {"urls": {}, "titles": {}})
    if a.op == "filter":
        for line in sys.stdin:
            u = line.strip()
            if u and h(canon(u)) not in st["urls"]:
                print(u)
    elif a.op == "mark":
        k = h(canon(a.url))
        st["urls"].setdefault(k, {"source": a.source, "url": canon(a.url), "title": a.title, "published": a.published,
                                  "first_seen": dt.datetime.now().isoformat(timespec="seconds")})
        st["titles"].setdefault(h(norm_title(a.title)), k)
        save(f, st); print("marked")
    else:
        per = {}
        for v in st["urls"].values():
            per[v["source"]] = per.get(v["source"], 0) + 1
        for k, n in sorted(per.items()):
            print(f"{k:<20}{n}")
        print(f"total {len(st['urls'])}")


def cmd_consumed(a):
    f = root(a) / "state" / "consumed.json"
    st = load(f, {})
    seen = set(st.get(a.agent, []))
    if a.op == "filter":  # item ids on stdin
        for line in sys.stdin:
            if line.strip() and line.strip() not in seen:
                print(line.strip())
    else:
        seen.add(a.id); st[a.agent] = sorted(seen); save(f, st); print("marked")


def cmd_path(a):
    p = root(a) / a.kind / (a.date or dt.date.today().isoformat())
    p.mkdir(parents=True, exist_ok=True)
    print(p)


def main():
    sys.stdout.reconfigure(encoding='utf-8'); sys.stdin.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(); ap.add_argument("--root")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init").set_defaults(fn=cmd_init)
    sub.add_parser("agents").set_defaults(fn=cmd_agents)
    sub.add_parser("plan").set_defaults(fn=cmd_plan)
    t = sub.add_parser("table"); t.set_defaults(fn=cmd_table)
    t.add_argument("op", choices=["list", "add", "remove", "enable", "disable", "set"])
    t.add_argument("--agent"); t.add_argument("--id")
    for k in ("name", "url", "feed", "lang", "notes"):
        t.add_argument("--" + k)
    t.add_argument("--tier", type=int)
    s = sub.add_parser("seen"); s.set_defaults(fn=cmd_seen)
    s.add_argument("op", choices=["filter", "mark", "stats"])
    s.add_argument("--source"); s.add_argument("--url"); s.add_argument("--title", default=""); s.add_argument("--published")
    c = sub.add_parser("consumed"); c.set_defaults(fn=cmd_consumed)
    c.add_argument("op", choices=["filter", "mark"]); c.add_argument("--agent", required=True); c.add_argument("--id")
    p = sub.add_parser("path"); p.set_defaults(fn=cmd_path)
    p.add_argument("kind", choices=["raw", "summaries", "reports", "audits"]); p.add_argument("--date")
    a = ap.parse_args()
    if a.cmd == "table" and a.op != "set" and not (a.agent and a.id or a.op == "list" and a.agent):
        sys.exit("--agent and --id required")
    a.fn(a)


if __name__ == "__main__":
    main()
