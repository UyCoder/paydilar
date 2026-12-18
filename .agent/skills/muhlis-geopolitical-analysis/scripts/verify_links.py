#!/usr/bin/env python3
"""Mechanical checks for raw news items (stdlib only). The verifier agent adds the
semantic checks (hallucination, image/story match) on top of this.

  verify_links.py check  RAW_DIR            # every *.md item: url alive, image alive, required fields
  verify_links.py images RAW_DIR            # download each item's image next to the .md (img/<id>.<ext>)

Item front-matter is simple `key: value` lines between `---` fences (see references/item-format.md).
Exit code 1 if any item FAILS; results written to RAW_DIR/_verify.json
"""
import json, re, sys, urllib.request, urllib.error
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0 (muhlis-geopolitical-analysis verifier)"}
REQUIRED = ["id", "source", "url", "title", "published", "author", "image_url", "language"]


def front(md: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---", md, re.S)
    out = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip().strip('"')
    return out


def fetch(url, method="HEAD", timeout=20):
    req = urllib.request.Request(url, headers=UA, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.headers.get("Content-Type", ""), r.geturl()
    except urllib.error.HTTPError as e:
        if method == "HEAD" and e.code in (403, 405, 400):
            return fetch(url, "GET", timeout)
        return e.code, "", url
    except Exception as e:  # noqa
        return 0, str(e), url


def check(d: Path):
    res, bad = {}, 0
    for f in sorted(d.rglob("*.md")):
        fm = front(f.read_text(encoding="utf-8"))
        issues = [f"missing:{k}" for k in REQUIRED if not fm.get(k)]
        if fm.get("url"):
            st, ct, final = fetch(fm["url"])
            if st >= 400 or st == 0:
                issues.append(f"url_status:{st}")
            elif "paywall" in fm.get("flags", ""):
                issues.append("paywalled(note)")
        if fm.get("image_url"):
            st, ct, _ = fetch(fm["image_url"])
            if st >= 400 or st == 0 or not ct.startswith("image"):
                issues.append(f"image_bad:{st}:{ct[:30]}")
        status = "FAIL" if any(not i.endswith("(note)") for i in issues) else "PASS"
        bad += status == "FAIL"
        res[str(f.relative_to(d))] = {"status": status, "issues": issues}
        print(f"{status}  {f.name}  {' '.join(issues)}")
    (d / "_verify.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    return bad


def images(d: Path):
    for f in sorted(d.rglob("*.md")):
        fm = front(f.read_text(encoding="utf-8"))
        u = fm.get("image_url")
        if not u:
            continue
        req = urllib.request.Request(u, headers=UA)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                ct = r.headers.get("Content-Type", "image/jpeg")
                ext = {"image/png": "png", "image/webp": "webp", "image/gif": "gif"}.get(ct.split(";")[0], "jpg")
                out = f.parent / "img" / f"{fm.get('id', f.stem)}.{ext}"
                out.parent.mkdir(exist_ok=True)
                out.write_bytes(r.read())
                print("saved", out)
        except Exception as e:  # noqa
            print("FAILED", u, e)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("check", "images"):
        sys.exit(__doc__)
    p = Path(sys.argv[2])
    sys.exit(1 if (check(p) if sys.argv[1] == "check" else images(p)) else 0)
