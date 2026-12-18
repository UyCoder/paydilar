#!/usr/bin/env python3
"""check_evidence.py — evidence_bank.json دىكى ھەر quote نىڭ مەنبە بەتتە ئەينەن بارلىقىنى تەكشۈرىدۇ.

  python check_evidence.py --bank 02_screening/evidence_bank.json --index 01_library/library_index.json [--write]

--write بولسا ھەر item غا "verified": true/false قوشىدۇ. verified=false بولغانلار يازغۇچىغا بېرىلمەيدۇ.
چىقىش كودى: 0 = ھەممىسى ئەينەن، 1 = ئەينەن ئەمەسلىرى بار.
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify_citations import norm  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", required=True)
    ap.add_argument("--index", required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    with open(a.index, encoding="utf-8") as f:
        src = {s["key"]: s for s in json.load(f)["sources"]}
    tdir = os.path.join(os.path.dirname(os.path.abspath(a.index)), "texts")
    with open(a.bank, encoding="utf-8") as f:
        bank = json.load(f)
    items = bank["items"] if isinstance(bank, dict) else bank
    bad = 0
    for it in items:
        key, page, q = it["source"], it.get("page"), norm(it.get("quote", ""))
        ok = False
        if key in src and q:
            with open(os.path.join(tdir, f"{key}.txt"), encoding="utf-8") as f:
                pages = f.read().split("\f")
            if src[key].get("has_page_numbers") and page:
                cand = [pages[page - 1]] if 1 <= page <= len(pages) else []
                if len(cand) and page < len(pages):
                    cand.append(pages[page - 1] + pages[page])  # بەت ئارىلىقىدا ئۈزۈلگەن
            else:
                cand = pages
            ok = any(q in norm(t) for t in cand)
        it["verified"] = ok
        if not ok:
            bad += 1
            print(f"🔴 {it.get('id')} {key} p.{page}: quote ئەينەن ئەمەس ياكى بەت خاتا")
    if a.write:
        with open(a.bank, "w", encoding="utf-8") as f:
            json.dump(bank, f, ensure_ascii=False, indent=2)
    print(f"{'✅' if not bad else '🔴'} {len(items) - bad}/{len(items)} quote ئەينەن")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
