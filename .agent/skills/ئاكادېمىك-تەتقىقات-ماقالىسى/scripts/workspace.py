#!/usr/bin/env python3
"""workspace.py — ئاكادېمىك ماقالە خىزمەت مۇھىتى + باسقۇچ دەرۋازىسى (phase gate).

ئىشلىتىش:
  python workspace.py init --root <مۇندەرىجە> --topic "<تېما>" --library <كىتاب-ئامبىرى> \
         [--style apa|numeric] [--lang ug|en|tr|zh] [--words 6000]
  python workspace.py status --root <خىزمەت-مۇھىتى>
  python workspace.py gate   --root <خىزمەت-مۇھىتى> --phase P3
  python workspace.py done   --root <خىزمەت-مۇھىتى> --phase P3 [--note "..."]

دەرۋازە: ھەر باسقۇچنىڭ مۇقەددەر ھۆججىتى بولۇشى ۋە (دەلىللەش باسقۇچلىرىدا) verdict == PASS بولۇشى شەرت.
"""
import argparse, glob, json, os, sys, datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

DIRS = ["01_library", "02_screening", "03_stats", "03_stats/figures", "04_outline",
        "05_sections", "05_sections/natural", "06_assembly", "07_verification", "08_final"]

# باسقۇچ: (ID, نام, ئاگېنت، مۇقەددەر ھۆججەتلەر، PASS تەلەپ قىلىنامدۇ)
PHASES = [
    ("P0", "intake", "orchestrator", ["00_intake.json"], []),
    ("P1", "harvest", "01-source-harvester", ["01_library/library_index.json"], []),
    ("P2", "screen", "02-source-screener", ["02_screening/screening.json", "02_screening/evidence_bank.json"], []),
    ("P3", "stats", "03-statistician", ["03_stats/stats_results.json"], []),
    ("P4", "stat-audit", "04-stat-auditor", ["03_stats/stats_audit.json"], ["03_stats/stats_audit.json"]),
    ("P5", "charts", "05-visualizer", ["03_stats/figures/figures.json"], []),
    ("P6", "outline", "06-architect", ["04_outline/outline.json"], []),
    ("P7", "write", "07-section-writer", "SECTIONS:05_sections", []),
    ("P8", "naturalize", "08-naturalizer", "SECTIONS:05_sections/natural", []),
    ("P9", "assemble", "09-assembler", ["06_assembly/draft.md"], []),
    ("P10", "abstract", "10-abstract-writer", ["06_assembly/abstract.md"], []),
    ("P11", "fabrication-audit", "11-zero-fabrication-auditor", ["07_verification/fabrication_report.json"], ["07_verification/fabrication_report.json"]),
    ("P12", "citation-verify", "12-citation-verifier", ["07_verification/citation_report.json"], ["07_verification/citation_report.json"]),
    ("P13", "format-review", "13-format-reviewer", ["07_verification/format_report.json"], ["07_verification/format_report.json"]),
    ("P14", "release", "orchestrator", ["08_final/paper.md"], []),
]


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def load_state(root):
    with open(os.path.join(root, "state.json"), encoding="utf-8") as f:
        return json.load(f)


def save_state(root, st):
    with open(os.path.join(root, "state.json"), "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=2)


def outline_section_ids(root):
    p = os.path.join(root, "04_outline", "outline.json")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    return [s["id"] for s in data.get("sections", [])]


def check_gate(root, pid):
    """(ok, [مەسىلىلەر]) قايتۇرىدۇ."""
    ph = next((p for p in PHASES if p[0] == pid), None)
    if not ph:
        return False, [f"نامەلۇم باسقۇچ: {pid}"]
    problems = []
    req = ph[3]
    if isinstance(req, str) and req.startswith("SECTIONS:"):
        sub = req.split(":", 1)[1]
        ids = outline_section_ids(root)
        if ids is None:
            problems.append("04_outline/outline.json يوق — بۆلەك ھۆججەتلىرىنى تەكشۈرگىلى بولمايدۇ")
        else:
            for sid in ids:
                fp = os.path.join(root, sub, f"{sid}.md")
                if not os.path.exists(fp) or os.path.getsize(fp) < 50:
                    problems.append(f"يوق ياكى بوش: {sub}/{sid}.md")
    else:
        for rel in req:
            fp = os.path.join(root, rel)
            if not os.path.exists(fp) or os.path.getsize(fp) < 2:
                problems.append(f"يوق ياكى بوش: {rel}")
    for rel in ph[4]:
        fp = os.path.join(root, rel)
        if os.path.exists(fp):
            try:
                with open(fp, encoding="utf-8") as f:
                    verdict = json.load(f).get("verdict")
            except Exception as e:
                problems.append(f"{rel} نى ئوقۇغىلى بولمىدى: {e}")
                continue
            if verdict != "PASS":
                problems.append(f"{rel}: verdict={verdict!r} (PASS بولۇشى كېرەك)")
    return (not problems), problems


def cmd_init(a):
    root = os.path.abspath(a.root)
    os.makedirs(root, exist_ok=True)
    for d in DIRS:
        os.makedirs(os.path.join(root, d), exist_ok=True)
    intake = {
        "topic": a.topic, "library": os.path.abspath(a.library), "style": a.style,
        "lang": a.lang, "target_words": a.words, "created": now(),
        "research_questions": [], "discipline": a.discipline or "", "notes": "",
    }
    p = os.path.join(root, "00_intake.json")
    if not os.path.exists(p):
        with open(p, "w", encoding="utf-8") as f:
            json.dump(intake, f, ensure_ascii=False, indent=2)
    st = {"created": now(), "phases": {ph[0]: {"name": ph[1], "agent": ph[2], "status": "pending", "updated": None, "note": ""} for ph in PHASES}}
    if not os.path.exists(os.path.join(root, "state.json")):
        save_state(root, st)
    print(f"✅ خىزمەت مۇھىتى تەييار: {root}")


def cmd_status(a):
    st = load_state(a.root)
    for pid, v in st["phases"].items():
        icon = {"done": "✅", "pending": "⬜", "in_progress": "🟡", "failed": "🔴"}.get(v["status"], "?")
        print(f"{icon} {pid:<4} {v['name']:<18} {v['agent']:<28} {v['status']:<12} {v.get('note','')}")


def cmd_gate(a):
    ok, problems = check_gate(a.root, a.phase)
    if ok:
        print(f"✅ {a.phase} دەرۋازىسى ئوچۇق")
        return 0
    print(f"🔴 {a.phase} دەرۋازىسى تاقاقلىق:")
    for p in problems:
        print("  -", p)
    return 1


def cmd_done(a):
    ok, problems = check_gate(a.root, a.phase)
    if not ok:
        print(f"🔴 {a.phase} نى ✅ قىلغىلى بولمايدۇ:")
        for p in problems:
            print("  -", p)
        return 1
    st = load_state(a.root)
    st["phases"][a.phase].update({"status": "done", "updated": now(), "note": a.note or ""})
    save_state(a.root, st)
    print(f"✅ {a.phase} تاماملاندى")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("--root", required=True); p.add_argument("--topic", required=True)
    p.add_argument("--library", required=True); p.add_argument("--style", default="apa", choices=["apa", "numeric"])
    p.add_argument("--lang", default="ug"); p.add_argument("--words", type=int, default=6000); p.add_argument("--discipline")
    for n in ("status", "gate", "done"):
        q = sub.add_parser(n); q.add_argument("--root", required=True)
        if n != "status":
            q.add_argument("--phase", required=True)
        if n == "done":
            q.add_argument("--note")
    a = ap.parse_args()
    rc = {"init": cmd_init, "status": cmd_status, "gate": cmd_gate, "done": cmd_done}[a.cmd](a)
    sys.exit(rc or 0)


if __name__ == "__main__":
    main()
