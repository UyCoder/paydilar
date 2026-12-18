#!/usr/bin/env python3
"""make_charts.py — دىئاگرامما ياسىغۇچى (Mermaid + ئىنكار تاش SVG، سىرتقى كۈتۈپخانىسىز).

پەقەت تەستىقلانغان (stats_audit PASS) ستاتىستىكا id سىدىن دىئاگرامما ياسىلىدۇ.

spec JSON:
  {"id":"F01","type":"bar|line|pie","title":"...","x_label":"...","y_label":"...",
   "labels":["2019","2020"],"values":[3,5],"source_stat":"ST002","caption":"..."}

  python make_charts.py --spec F01.json --outdir 03_stats/figures
  → F01.mmd.md (Mermaid)، F01.svg، figures.json (رەستر تىزىملىك، ئاپتوماتىك يېڭىلىنىدۇ)

CLAUDE.md قائىدىسى: .md ئىچىدە Mermaid ئىشلىتىلىدۇ؛ SVG بولسا DOCX/HTML/PDF ئېكسپورتى ئۈچۈن.
"""
import argparse, json, math, os, sys
from xml.sax.saxutils import escape

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

PALETTE = ["#2b6cb0", "#c05621", "#2f855a", "#805ad5", "#b83280", "#718096", "#d69e2e", "#2c7a7b"]


def mermaid(s):
    t, L, V = s["type"], s["labels"], s["values"]
    ttl = s["title"].replace('"', "'")
    if t == "pie":
        body = "\n".join(f'    "{str(l).replace(chr(34), chr(39))}" : {v}' for l, v in zip(L, V))
        return f"```mermaid\npie showData title {ttl}\n{body}\n```\n"
    xs = ", ".join(f'"{str(l).replace(chr(34), chr(39))}"' for l in L)
    top = max(V) * 1.1 if V else 1
    return (f"```mermaid\nxychart-beta\n    title \"{ttl}\"\n    x-axis [{xs}]\n"
            f"    y-axis \"{s.get('y_label', '')}\" 0 --> {math.ceil(top)}\n    {t} [{', '.join(str(v) for v in V)}]\n```\n")


def svg_axes(s, W=720, H=420):
    L, V = s["labels"], s["values"]
    ml, mr, mt, mb = 60, 20, 50, 70
    pw, ph = W - ml - mr, H - mt - mb
    top = max(V) * 1.1 if V else 1
    step = 10 ** math.floor(math.log10(top)) if top > 0 else 1
    for m in (1, 2, 2.5, 5, 10):
        if top / (step * m) <= 6:
            step *= m
            break
    ticks = [i * step for i in range(int(top / step) + 1)]
    top = max(top, ticks[-1])
    y = lambda v: mt + ph - ph * v / top
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif" font-size="12" direction="rtl">',
           f'<rect width="{W}" height="{H}" fill="#fff"/>',
           f'<text x="{W/2}" y="26" text-anchor="middle" font-size="16" font-weight="bold">{escape(s["title"])}</text>']
    for t in ticks:
        out.append(f'<line x1="{ml}" x2="{W-mr}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="#e2e8f0"/>'
                   f'<text x="{ml-6}" y="{y(t)+4:.1f}" text-anchor="end" fill="#4a5568">{t:g}</text>')
    n = len(V)
    bw = pw / max(n, 1)
    if s["type"] == "bar":
        for i, (l, v) in enumerate(zip(L, V)):
            x0 = ml + i * bw + bw * 0.15
            out.append(f'<rect x="{x0:.1f}" y="{y(v):.1f}" width="{bw*0.7:.1f}" height="{mt+ph-y(v):.1f}" fill="{PALETTE[0]}"/>'
                       f'<text x="{x0+bw*0.35:.1f}" y="{y(v)-5:.1f}" text-anchor="middle">{v:g}</text>')
    else:
        pts = [(ml + i * bw + bw / 2, y(v)) for i, v in enumerate(V)]
        out.append(f'<polyline fill="none" stroke="{PALETTE[0]}" stroke-width="2.5" points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}"/>')
        for (a, b), v in zip(pts, V):
            out.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="4" fill="{PALETTE[0]}"/><text x="{a:.1f}" y="{b-9:.1f}" text-anchor="middle">{v:g}</text>')
    for i, l in enumerate(L):
        out.append(f'<text x="{ml+i*bw+bw/2:.1f}" y="{mt+ph+18}" text-anchor="middle" fill="#2d3748">{escape(str(l))}</text>')
    out.append(f'<line x1="{ml}" x2="{W-mr}" y1="{mt+ph}" y2="{mt+ph}" stroke="#2d3748"/><line x1="{ml}" x2="{ml}" y1="{mt}" y2="{mt+ph}" stroke="#2d3748"/>')
    if s.get("x_label"):
        out.append(f'<text x="{ml+pw/2}" y="{H-12}" text-anchor="middle" fill="#4a5568">{escape(s["x_label"])}</text>')
    if s.get("y_label"):
        out.append(f'<text transform="translate(16,{mt+ph/2}) rotate(-90)" text-anchor="middle" fill="#4a5568">{escape(s["y_label"])}</text>')
    out.append("</svg>")
    return "\n".join(out)


def svg_pie(s, W=620, H=420):
    L, V = s["labels"], s["values"]
    tot = sum(V) or 1
    cx, cy, r = 190, 225, 140
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif" font-size="13">',
           f'<rect width="{W}" height="{H}" fill="#fff"/><text x="{W/2}" y="28" text-anchor="middle" font-size="16" font-weight="bold">{escape(s["title"])}</text>']
    ang = -math.pi / 2
    for i, (l, v) in enumerate(zip(L, V)):
        a2 = ang + 2 * math.pi * v / tot
        if len(V) == 1:
            out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{PALETTE[0]}"/>')
        else:
            x1, y1, x2, y2 = cx + r * math.cos(ang), cy + r * math.sin(ang), cx + r * math.cos(a2), cy + r * math.sin(a2)
            out.append(f'<path d="M{cx},{cy} L{x1:.1f},{y1:.1f} A{r},{r} 0 {1 if a2-ang>math.pi else 0} 1 {x2:.1f},{y2:.1f} Z" fill="{PALETTE[i%len(PALETTE)]}" stroke="#fff"/>')
        out.append(f'<rect x="400" y="{70+i*26}" width="14" height="14" fill="{PALETTE[i%len(PALETTE)]}"/>'
                   f'<text x="422" y="{82+i*26}">{escape(str(l))} — {v:g} ({100*v/tot:.1f}%)</text>')
        ang = a2
    out.append("</svg>")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--outdir", required=True)
    a = ap.parse_args()
    with open(a.spec, encoding="utf-8") as f:
        s = json.load(f)
    assert s["type"] in ("bar", "line", "pie"), "type: bar|line|pie"
    assert len(s["labels"]) == len(s["values"]) and s["values"], "labels/values ئۇزۇنلۇقى تەڭ ئەمەس"
    assert s.get("source_stat"), "source_stat (ST id) مەجبۇرىي — دىئاگراممىنىڭ سان مەنبەسى"
    os.makedirs(a.outdir, exist_ok=True)
    fid = s["id"]
    with open(os.path.join(a.outdir, f"{fid}.mmd.md"), "w", encoding="utf-8") as f:
        f.write(mermaid(s))
    with open(os.path.join(a.outdir, f"{fid}.svg"), "w", encoding="utf-8") as f:
        f.write(svg_pie(s) if s["type"] == "pie" else svg_axes(s))
    reg_path = os.path.join(a.outdir, "figures.json")
    reg = {"figures": []}
    if os.path.exists(reg_path):
        with open(reg_path, encoding="utf-8") as f:
            reg = json.load(f)
    reg["figures"] = [x for x in reg["figures"] if x["id"] != fid] + [
        {"id": fid, "title": s["title"], "caption": s.get("caption", ""), "source_stat": s["source_stat"],
         "mermaid": f"{fid}.mmd.md", "svg": f"{fid}.svg", "type": s["type"]}]
    reg["figures"].sort(key=lambda x: x["id"])
    with open(reg_path, "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=2)
    print(f"✅ {fid}: {a.outdir}/{fid}.mmd.md + {fid}.svg")


if __name__ == "__main__":
    main()
