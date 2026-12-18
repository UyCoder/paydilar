#!/usr/bin/env python3
"""preserve_check.py — تەبىئىيلەشتۈرۈش (08) ئاگېنتى مەزمۇننى ئۆزگەرتىۋەتمىدىمۇ؟ ئېنىقلىغۇچى تەكشۈرۈش.

ئەسلى (05_sections/sXX.md) ۋە تەبىئىيلەشكەن (05_sections/natural/sXX.md) نى سېلىشتۇرىدۇ:
  · [@...] بەلگىلىرى (مەنبە+بەت) — ئوخشاش كۆپ-توپلام بولۇشى كېرەك
  · [#ST..] بەلگىلىرى، {{FIG:..}} بەلگىلىرى
  · «...» نەقىللەر — ئەينەن ئوخشاش
  · سانلار (≥10 ياكى ئونلۇق) — ئوخشاش كۆپ-توپلام
  · ماۋزۇلار (# قۇرلىرى) — ئوخشاش

  python preserve_check.py --orig 05_sections --nat 05_sections/natural [--out report.json]
"""
import argparse, glob, json, os, re, sys
from collections import Counter

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

AR = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def feats(t):
    t = t.translate(AR)
    return {
        "cites": Counter(re.sub(r"\s+", "", m) for m in re.findall(r"\[@[^\]]+\]", t)),
        "stats": Counter(re.findall(r"\[#ST\d+\]", t)),
        "figs": Counter(re.findall(r"\{\{FIG:[^}]+\}\}", t)),
        "quotes": Counter(re.sub(r"\s+", " ", m).strip() for m in re.findall(r"«([^»]+)»", t)),
        "numbers": Counter(re.findall(r"(?<![\w@|.])\d+(?:\.\d+)?(?![\w])", re.sub(r"\[[@#][^\]]*\]|\{\{[^}]*\}\}", "", t))),
        "headings": Counter(l.strip() for l in t.splitlines() if l.startswith("#")),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orig", required=True)
    ap.add_argument("--nat", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    probs = []
    for fp in sorted(glob.glob(os.path.join(a.orig, "s*.md"))):
        name = os.path.basename(fp)
        np_ = os.path.join(a.nat, name)
        if not os.path.exists(np_):
            probs.append({"file": name, "kind": "missing", "detail": "natural نۇسخىسى يوق"})
            continue
        f1, f2 = feats(open(fp, encoding="utf-8").read()), feats(open(np_, encoding="utf-8").read())
        for k in f1:
            if f1[k] != f2[k]:
                lost, added = f1[k] - f2[k], f2[k] - f1[k]
                probs.append({"file": name, "kind": k, "lost": list(lost.elements())[:8], "added": list(added.elements())[:8]})
    rep = {"verdict": "PASS" if not probs else "FAIL", "problems": probs}
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=2)
    print("✅ PASS — مەزمۇن ساقلاندى" if not probs else f"🔴 FAIL — {len(probs)} پەرق")
    for p in probs:
        print("  ", json.dumps(p, ensure_ascii=False))
    sys.exit(1 if probs else 0)


if __name__ == "__main__":
    main()
