#!/usr/bin/env python3
"""render_citations.py — [@S001|p.12] بەلگىلىرىنى ئاكادېمىك ئۇسلۇبقا (APA 7 / numeric) ئايلاندۇرۇپ، پەقەت ئىشلىتىلگەن
مەنبەلەردىن پايدىلانما تىزىمى ياسايدۇ.

مېتا-ئۇچۇر تولۇق بولمىسا (authors/year/title يوق ياكى meta_verified=false) — ئاگاھلاندۇرۇپ، --strict بولسا توختايدۇ.

  python render_citations.py --draft 06_assembly/draft.md --index 01_library/library_index.json \
        --style apa --lang ug --out 08_final/paper.md [--strict]
"""
import argparse, json, re, sys, os

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify_citations import CITE_RE, parse_cite_group  # noqa: E402

LABELS = {
    "ug": {"p": "ب.", "pp": "ب.", "refs": "پايدىلانما مەنبەلەر", "and": "ۋە", "etal": "قاتارلىقلار", "na": "ي.ي."},
    "en": {"p": "p.", "pp": "pp.", "refs": "References", "and": "&", "etal": "et al.", "na": "n.d."},
    "tr": {"p": "s.", "pp": "ss.", "refs": "Kaynakça", "and": "ve", "etal": "vd.", "na": "t.y."},
    "zh": {"p": "第", "pp": "第", "refs": "参考文献", "and": "&", "etal": "等", "na": "无日期"},
}


def surname(a):
    return a.split(",")[0].strip() if "," in a else a.strip().split(" ")[-1]


def intext_apa(meta, pages, L):
    au = meta.get("authors") or []
    if not au:
        t = meta.get("title", "?")
        who = f"«{t[:30]}»"
    elif len(au) == 1:
        who = surname(au[0])
    elif len(au) == 2:
        who = f"{surname(au[0])} {L['and']} {surname(au[1])}"
    else:
        who = f"{surname(au[0])} {L['etal']}"
    yr = meta.get("year") or L["na"]
    pg = ""
    if pages:
        pg = f", {L['pp'] if len(pages) > 1 else L['p']} {pages[0]}" + (f"–{pages[-1]}" if len(pages) > 1 else "")
    return f"{who}, {yr}{pg}"


def ref_apa(meta):
    au = meta.get("authors") or []
    if len(au) <= 1:
        a = au[0] if au else meta.get("title", "")
    elif len(au) <= 20:
        a = ", ".join(au[:-1]) + ", & " + au[-1]
    else:
        a = ", ".join(au[:19]) + ", . . . " + au[-1]
    yr = meta.get("year") or "n.d."
    parts = [f"{a} ({yr})."] if au else [f"{a} ({yr})."]
    if au:
        parts.append(f"{meta.get('title', '')}.")
    if meta.get("container"):
        parts.append(f"{meta['container']}.")
    if meta.get("publisher"):
        parts.append(f"{meta['publisher']}.")
    if meta.get("doi"):
        d = meta["doi"]
        parts.append(d if d.startswith("http") else f"https://doi.org/{d}")
    return " ".join(parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft", required=True)
    ap.add_argument("--index", required=True)
    ap.add_argument("--style", default="apa", choices=["apa", "numeric"])
    ap.add_argument("--lang", default="ug", choices=list(LABELS))
    ap.add_argument("--out", required=True)
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    L = LABELS[a.lang]

    with open(a.index, encoding="utf-8") as f:
        src = {s["key"]: s for s in json.load(f)["sources"]}
    with open(a.draft, encoding="utf-8") as f:
        text = f.read()

    order, bad = [], []

    def need_meta(key):
        m = src[key]["meta"]
        if not (m.get("authors") and m.get("year") and m.get("title") and m.get("meta_verified")) and key not in bad:
            bad.append(key)

    def sub(m):
        parts = []
        for key, pages in parse_cite_group(m.group(1)):
            if key not in src:
                parts.append("؟؟")
                continue
            need_meta(key)
            if key not in order:
                order.append(key)
            if a.style == "apa":
                parts.append(intext_apa(src[key]["meta"], pages, L))
            else:
                n = order.index(key) + 1
                pg = f", {L['p']} {pages[0]}" if pages else ""
                parts.append(f"{n}{pg}")
        return ("(" + "; ".join(parts) + ")") if a.style == "apa" else ("[" + "; ".join(parts) + "]")

    body = CITE_RE.sub(sub, text)

    if a.style == "apa":
        refs = sorted((ref_apa(src[k]["meta"]) for k in order), key=lambda s: s.lower())
        lst = "\n\n".join(refs)
    else:
        lst = "\n\n".join(f"[{i}] {ref_apa(src[k]['meta'])}" for i, k in enumerate(order, 1))
    body = body.rstrip() + f"\n\n## {L['refs']}\n\n{lst}\n"

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(body)
    print(f"✅ {len(order)} مەنبە پايدىلانما تىزىمىغا كىردى → {a.out}")
    if bad:
        print("⚠️ مېتا-ئۇچۇرى تولۇق/دەلىللەنمىگەن مەنبەلەر (authors/year/title/meta_verified):", ", ".join(bad))
        if a.strict:
            sys.exit(2)


if __name__ == "__main__":
    main()
