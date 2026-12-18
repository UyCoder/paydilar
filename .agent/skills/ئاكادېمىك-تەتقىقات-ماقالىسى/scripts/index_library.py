#!/usr/bin/env python3
"""index_library.py — كىتاب ئامبىرىنى (PDF/DOCX/TXT/MD/HTML) ئوقۇپ بەت بەلگىلىك تېكىست + مېتا-ئۇچۇر ئىندېكسى ياسايدۇ.

ئىشلىتىش:
  python index_library.py --library <مۇندەرىجە> --out <خىزمەت>/01_library

چىقىرىش:
  library_index.json          — ھەر مەنبە: key (S001…), file, pages, status, meta (meta_verified=false)
  texts/S001.txt              — بەتلەر \f (form feed) بىلەن ئايرىلغان تولۇق تېكىست
ئىختىيارىي مېتا: ئامبار مۇندەرىجىسىدە `metadata.json` بولسا ئاپتوماتىك ئوقۇلىدۇ:
  { "<ھۆججەت-نامى>": {"authors":["Surname, G."],"year":2019,"title":"...","container":"...","publisher":"...","doi":"..."} }
"""
import argparse, json, os, re, sys, zipfile, hashlib, html

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

EXTS = {".pdf", ".docx", ".txt", ".md", ".html", ".htm"}


def read_pdf(path):
    pages = []
    try:
        import fitz  # PyMuPDF
        with fitz.open(path) as doc:
            for pg in doc:
                pages.append(pg.get_text())
        if any(p.strip() for p in pages):
            return pages, "ok"
    except Exception:
        pages = []
    try:
        from pypdf import PdfReader
        r = PdfReader(path)
        pages = [(p.extract_text() or "") for p in r.pages]
        if any(p.strip() for p in pages):
            return pages, "ok"
    except Exception:
        pass
    return pages, "needs_ocr"


def read_docx(path):
    try:
        with zipfile.ZipFile(path) as z:
            xml = z.read("word/document.xml").decode("utf-8", "ignore")
        xml = re.sub(r"</w:p>", "\n", xml)
        text = html.unescape(re.sub(r"<[^>]+>", "", xml))
        return [text], "ok_nopages"
    except Exception:
        return [""], "unreadable"


def read_text(path):
    for enc in ("utf-8", "utf-8-sig", "utf-16", "cp1256", "latin-1"):
        try:
            with open(path, encoding=enc) as f:
                t = f.read()
            break
        except Exception:
            t = ""
    if "\f" in t:
        return t.split("\f"), "ok"
    marks = re.split(r"\[\[p\.(\d+)\]\]", t)
    if len(marks) > 1:  # [[p.N]] بەلگىسى بار
        pages = []
        for i in range(1, len(marks), 2):
            pages.append(marks[i + 1])
        return pages, "ok"
    return [t], "ok_nopages"


def read_html(path):
    t, st = read_text(path)
    t = t[0]
    t = re.sub(r"(?is)<(script|style).*?</\1>", "", t)
    t = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</h\d>", "\n", t)
    return [html.unescape(re.sub(r"<[^>]+>", "", t))], "ok_nopages"


def guess_meta(first_text, filename):
    lines = [l.strip() for l in first_text.splitlines() if len(l.strip()) > 8]
    title = lines[0][:200] if lines else os.path.splitext(filename)[0]
    ym = re.search(r"\b(1[89]\d\d|20[0-3]\d)\b", first_text[:3000])
    dm = re.search(r"\b10\.\d{4,9}/[^\s\"<>]+", first_text[:6000])
    return {"authors": [], "year": int(ym.group(1)) if ym else None, "title": title,
            "container": "", "publisher": "", "doi": dm.group(0).rstrip(".,;)") if dm else "",
            "meta_verified": False}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--library", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    lib = os.path.abspath(a.library)
    os.makedirs(os.path.join(a.out, "texts"), exist_ok=True)

    sidecar = {}
    sp = os.path.join(lib, "metadata.json")
    if os.path.exists(sp):
        with open(sp, encoding="utf-8") as f:
            sidecar = json.load(f)

    files = []
    for dp, dn, fn in os.walk(lib):
        for n in fn:
            if os.path.splitext(n)[1].lower() in EXTS:
                files.append(os.path.join(dp, n))
    files.sort(key=lambda p: p.lower())

    entries, problems = [], []
    for i, path in enumerate(files, 1):
        ext = os.path.splitext(path)[1].lower()
        rel = os.path.relpath(path, lib)
        if ext == ".pdf":
            pages, st = read_pdf(path)
        elif ext == ".docx":
            pages, st = read_docx(path)
        elif ext in (".html", ".htm"):
            pages, st = read_html(path)
        else:
            pages, st = read_text(path)
        key = f"S{i:03d}"
        with open(os.path.join(a.out, "texts", f"{key}.txt"), "w", encoding="utf-8") as f:
            f.write("\f".join(pages))
        meta = guess_meta(pages[0] if pages else "", os.path.basename(path))
        side = sidecar.get(os.path.basename(path)) or sidecar.get(rel)
        if side:
            meta.update(side)
            meta["meta_verified"] = bool(side.get("meta_verified", True))
        chars = sum(len(p) for p in pages)
        if st in ("needs_ocr", "unreadable") or chars < 200:
            problems.append(f"{key} {rel}: تېكىست ئاز/ئوقۇلمىدى ({st}, {chars} ھەرپ) — OCR ياكى قولدا تەكشۈرۈڭ")
        entries.append({"key": key, "file": rel, "ext": ext, "pages": len(pages), "chars": chars,
                        "has_page_numbers": st != "ok_nopages", "status": st,
                        "sha256": hashlib.sha256(open(path, "rb").read()).hexdigest()[:16], "meta": meta})

    idx = {"library": lib, "count": len(entries), "sources": entries, "problems": problems}
    with open(os.path.join(a.out, "library_index.json"), "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False, indent=2)
    print(f"✅ {len(entries)} مەنبە ئىندېكسلاندى → {a.out}/library_index.json")
    for p in problems:
        print("⚠️", p)


if __name__ == "__main__":
    main()
