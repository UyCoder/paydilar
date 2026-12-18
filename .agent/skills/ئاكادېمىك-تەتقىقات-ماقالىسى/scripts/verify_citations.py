#!/usr/bin/env python3
"""verify_citations.py — «توقۇلما يوق» ئىسپاتلىغۇچ (ئېنىقلىغۇچى، AI ئەمەس).

مەلۇمات بەلگىلىرى:
  [@S001|p.12]            مەنبە + بەت       [@S001|p.12; @S002|p.3-4]  كۆپ مەنبە
  «نەقىل تېكىست»[@S001|p.12]   نەقىل — مەنبە بەتتە ئەينەن بولۇشى كېرەك
  [#ST003]                ستاتىستىكا نەتىجىسى (stats_results.json دىكى id)

تەكشۈرىدۇ:
  FAIL: ئامباردا يوق key · بەت دائىرىسىدىن ھالقىغان · نەقىل تېكىست مەنبەدە يوق ·
        evidence_bank دا يوق (key,page) · stats id يوق · placeholder قالغان (--final)
  WARN: نەقىلگە يېقىن لېكىن ئەينەن ئەمەس · جۈملىدىكى سان مەنبەدە/stats تا يوق ·
        مەنبەسىز ئۇزۇن ئابزاس · ماۋزۇ دەرىجە سەكرىشى · بوش بۆلەك · ئىشلىتىلمىگەن مەنبە

ئىشلىتىش:
  python verify_citations.py --draft draft.md --index 01_library/library_index.json \
     [--evidence 02_screening/evidence_bank.json] [--stats 03_stats/stats_results.json] \
     [--final] --out 07_verification/citation_report.json
چىقىش كودى: 0 = PASS، 1 = FAIL
"""
import argparse, difflib, json, os, re, sys, unicodedata

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

CITE_RE = re.compile(r"\[(@[^\]]+)\]")
QUOTE_RE = re.compile(r"«([^»]{8,})»\s*\[(@[^\]]+)\]")
STAT_RE = re.compile(r"\[#(ST\d+)\]")
PLACEHOLDER_RE = re.compile(r"\[\[(?:MISSING|ماتېرىيال|TODO)[^\]]*\]\]")
AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def norm(s):
    s = unicodedata.normalize("NFKC", s).translate(AR_DIGITS).lower()
    out = []
    for ch in s:
        cat = unicodedata.category(ch)
        if cat[0] in ("L", "N"):
            out.append(ch)
    return "".join(out)


def parse_pages(spec):
    """'12' -> [12]; '12-14' -> [12,13,14]; '3,5' -> [3,5]"""
    pages = []
    if not spec:
        return pages
    for part in re.split(r"[,\s]+", spec.strip()):
        m = re.match(r"^(\d+)\s*[-–]\s*(\d+)$", part)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            pages.extend(range(a, min(b, a + 30) + 1))
        elif part.isdigit():
            pages.append(int(part))
    return pages


def parse_cite_group(inner):
    """'@S001|p.12; @S002|p.3-4' -> [(key,[pages])]"""
    res = []
    for part in inner.split(";"):
        part = part.strip()
        m = re.match(r"^@([A-Za-z0-9_]+)\s*(?:\|\s*(?:p\.?|ب\.?)?\s*([0-9\-–,\s]+))?$", part)
        if not m:
            res.append((None, part))
            continue
        res.append((m.group(1), parse_pages(m.group(2))))
    return res


def numbers_in(text):
    t = text.translate(AR_DIGITS)
    out = []
    for m in re.finditer(r"(?<![\w.])(\d{1,3}(?:[,\s]\d{3})+|\d+)(?:\.(\d+))?(?![\w])", t):
        raw = m.group(0)
        digits = re.sub(r"[,\s]", "", m.group(1)) + ("." + m.group(2) if m.group(2) else "")
        try:
            val = float(digits)
        except ValueError:
            continue
        dec = len(m.group(2)) if m.group(2) else 0
        # يىل (1800–2100) ۋە بەت/كىچىك سانلارنى ئۆتكۈزۈۋېتىمىز
        if dec == 0 and (1800 <= val <= 2100 or val < 10):
            continue
        out.append((val, dec, raw))
    return out


def collect_floats(obj, acc):
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        acc.append(float(obj))
    elif isinstance(obj, dict):
        for v in obj.values():
            collect_floats(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            collect_floats(v, acc)


def best_ratio(q, page):
    if not q or not page:
        return 0.0
    L = len(q)
    if L > len(page):
        return difflib.SequenceMatcher(None, q, page).ratio()
    best, step = 0.0, max(1, L // 4)
    for i in range(0, len(page) - L + 1, step):
        r = difflib.SequenceMatcher(None, q, page[i:i + L]).ratio()
        if r > best:
            best = r
            if best > 0.97:
                break
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft", required=True)
    ap.add_argument("--index", required=True)
    ap.add_argument("--evidence")
    ap.add_argument("--stats")
    ap.add_argument("--final", action="store_true", help="placeholder قالسا FAIL")
    ap.add_argument("--out")
    a = ap.parse_args()

    with open(a.index, encoding="utf-8") as f:
        idx = json.load(f)
    src = {s["key"]: s for s in idx["sources"]}
    tdir = os.path.join(os.path.dirname(os.path.abspath(a.index)), "texts")
    cache = {}

    def pages_of(key):
        if key not in cache:
            with open(os.path.join(tdir, f"{key}.txt"), encoding="utf-8") as f:
                cache[key] = f.read().split("\f")
        return cache[key]

    ev_pairs = None
    if a.evidence and os.path.exists(a.evidence):
        with open(a.evidence, encoding="utf-8") as f:
            eb = json.load(f)
        items = eb["items"] if isinstance(eb, dict) else eb
        ev_pairs = {}
        for it in items:
            ev_pairs.setdefault(it["source"], set()).add(it.get("page"))

    stat_ids, stat_floats = set(), []
    if a.stats and os.path.exists(a.stats):
        with open(a.stats, encoding="utf-8") as f:
            sj = json.load(f)
        entries = sj["results"] if isinstance(sj, dict) else sj
        stat_ids = {e["id"] for e in entries}
        collect_floats(entries, stat_floats)

    with open(a.draft, encoding="utf-8") as f:
        raw = f.read()
    lines = raw.splitlines()
    findings, used_keys, n_cites, n_quotes = [], set(), 0, 0

    def add(level, code, ln, msg):
        findings.append({"level": level, "code": code, "line": ln, "msg": msg})

    # --- ئابزاس بويىچە ئىشلەش ---
    in_code = False
    para_start, buf = 0, []
    paragraphs = []
    for i, line in enumerate(lines, 1):
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if line.strip() == "":
            if buf:
                paragraphs.append((para_start, " ".join(buf)))
                buf = []
        else:
            if not buf:
                para_start = i
            buf.append(line.strip())
    if buf:
        paragraphs.append((para_start, " ".join(buf)))

    for ln, para in paragraphs:
        is_struct = para.startswith(("#", "|", ">", "!", "- ", "* ", "<", "---"))
        # بەلگە تەكشۈرۈش
        for m in CITE_RE.finditer(para):
            for key, pages in parse_cite_group(m.group(1)):
                n_cites += 1
                if key is None:
                    add("FAIL", "BAD_CITE_SYNTAX", ln, f"بەلگە فورماتى خاتا: [{m.group(1)}]")
                    continue
                if key not in src:
                    add("FAIL", "UNKNOWN_KEY", ln, f"[@{key}] ئامباردا يوق — توقۇلغان بولۇشى مۇمكىن")
                    continue
                used_keys.add(key)
                s = src[key]
                if s.get("has_page_numbers") and not pages:
                    add("WARN", "NO_PAGE", ln, f"[@{key}] بەت كۆرسىتىلمىگەن")
                for p in pages:
                    if s.get("has_page_numbers") and not (1 <= p <= s["pages"]):
                        add("FAIL", "PAGE_OUT_OF_RANGE", ln, f"[@{key}|p.{p}] — مەنبەدە پەقەت {s['pages']} بەت بار")
                if ev_pairs is not None and key in ev_pairs and pages:
                    if not any(p in ev_pairs[key] for p in pages):
                        add("FAIL", "OUTSIDE_EVIDENCE", ln, f"[@{key}|p.{pages}] evidence_bank دا يوق (يازغۇچىغا بېرىلمىگەن بەت)")
                elif ev_pairs is not None and key not in ev_pairs:
                    add("FAIL", "OUTSIDE_EVIDENCE", ln, f"[@{key}] evidence_bank دا ئەسلا يوق")
        for sid in STAT_RE.findall(para):
            if sid not in stat_ids:
                add("FAIL", "UNKNOWN_STAT", ln, f"[#{sid}] stats_results.json دا يوق")
        # نەقىللەر
        for m in QUOTE_RE.finditer(para):
            n_quotes += 1
            q, grp = norm(m.group(1)), parse_cite_group(m.group(2))
            found = False
            best = 0.0
            for key, pages in grp:
                if key not in src:
                    continue
                pg = pages_of(key)
                cand = [pg[p - 1] for p in pages if 1 <= p <= len(pg)] if (pages and src[key].get("has_page_numbers")) else pg
                # قوشنا بەتلەرنى قوشۇپ كۆرىمىز (نەقىل بەت ئارىلىقىدا ئۈزۈلۈپ كېتىشى مۇمكىن)
                texts = [norm(t) for t in cand]
                if len(texts) > 1:
                    texts.append("".join(texts))
                if any(q in t for t in texts):
                    found = True
                    break
                for t in texts:
                    best = max(best, best_ratio(q, t))
            if not found:
                if best >= 0.9:
                    add("WARN", "QUOTE_NEAR", ln, f"نەقىل ئەينەن ئەمەس (ئوخشاشلىق {best:.0%}): «{m.group(1)[:60]}…»")
                else:
                    add("FAIL", "QUOTE_NOT_FOUND", ln, f"نەقىل مەنبەدە تېپىلمىدى (ئەڭ ياخشى {best:.0%}): «{m.group(1)[:60]}…»")
        # سانلار
        if CITE_RE.search(para) or STAT_RE.search(para):
            cited_keys = [k for mm in CITE_RE.finditer(para) for k, _ in parse_cite_group(mm.group(1)) if k in src]
            src_nums_text = ""
            for k in cited_keys:
                src_nums_text += " ".join(pages_of(k))
            src_floats = [v for v, d, _ in numbers_in(src_nums_text)]
            clean = CITE_RE.sub("", STAT_RE.sub("", para))
            for val, dec, rawn in numbers_in(clean):
                tol = 0.5 * 10 ** (-dec) + 1e-9
                ok = any(abs(val - f) <= tol for f in src_floats) or any(abs(val - f) <= tol for f in stat_floats)
                if not ok:
                    add("WARN", "NUMBER_UNVERIFIED", ln, f"سان «{rawn}» نە مەنبەدە نە stats تا تېپىلمىدى")
        # مەنبەسىز ئۇزۇن ئابزاس
        if not is_struct and len(para) > 250 and not CITE_RE.search(para) and not STAT_RE.search(para):
            add("WARN", "UNCITED_PARAGRAPH", ln, "ئۇزۇن ئابزاس — بەلگە يوق (ئۆزىڭنىڭ تەھلىلى بولسا ئاگاھلاندۇرۇش سۈپىتىدە قالدۇرۇڭ)")
        for m in PLACEHOLDER_RE.finditer(para):
            add("FAIL" if a.final else "WARN", "PLACEHOLDER", ln, f"تولدۇرۇلمىغان ئورۇن: {m.group(0)[:60]}")

    # --- قۇرۇلما ---
    prev_level, seen_heads = 0, {}
    heads = [(i, len(m.group(1)), m.group(2).strip()) for i, l in enumerate(lines, 1)
             for m in [re.match(r"^(#{1,6})\s+(.*)$", l)] if m]
    for k, (ln, lvl, title) in enumerate(heads):
        if prev_level and lvl > prev_level + 1:
            add("WARN", "HEADING_JUMP", ln, f"ماۋزۇ دەرىجىسى سەكرىدى: H{prev_level} → H{lvl} ({title[:40]})")
        prev_level = lvl
        if title in seen_heads:
            add("WARN", "DUP_HEADING", ln, f"ماۋزۇ تەكرار: {title[:40]}")
        seen_heads[title] = ln
        nxt = heads[k + 1][0] if k + 1 < len(heads) else len(lines) + 1
        body = [l for l in lines[ln:nxt - 1] if l.strip() and not l.startswith("#")]
        if not body and (k + 1 >= len(heads) or heads[k + 1][1] <= lvl):
            add("WARN", "EMPTY_SECTION", ln, f"بوش بۆلەك: {title[:40]}")

    unused = sorted(set(src) - used_keys)
    if unused:
        add("WARN", "UNUSED_SOURCES", 0, f"ماقالىدە ئىشلىتىلمىگەن مەنبە: {', '.join(unused[:30])}")

    fails = [x for x in findings if x["level"] == "FAIL"]
    report = {"verdict": "FAIL" if fails else "PASS", "draft": os.path.abspath(a.draft),
              "stats": {"cites": n_cites, "quotes_checked": n_quotes, "fails": len(fails),
                        "warns": len(findings) - len(fails), "sources_used": len(used_keys), "sources_total": len(src)},
              "findings": findings}
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"{'✅ PASS' if not fails else '🔴 FAIL'} — بەلگە {n_cites}، نەقىل {n_quotes}، FAIL {len(fails)}، WARN {len(findings)-len(fails)}")
    for x in findings:
        print(f"  [{x['level']}] {x['code']} (قۇر {x['line']}): {x['msg']}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
