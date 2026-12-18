# REPORT.json schema (input of `build_report.py`)

```json
{
  "kind": "daily",
  "agent_id": "mideast",
  "agent_name_ug": "ئوتتۇرا شەرق ئانالىزچىسى",
  "date": "2026-10-21",
  "headline": "ئۇيغۇرچە باش ماۋزۇ (نەتىجىنى ئېيتقان جۈملە)",
  "pills": ["12 خەۋەر", "5 مەنبە"],
  "lead": ["كىرىش ئابزاسى ... (بىرىنچى قۇر ئاپتوماتىك كىرىنتلىنىدۇ)"],
  "stats": [{"value": "12", "label": "يېڭى خەۋەر"}],
  "diagrams": [
    {"title": "ئۇيغۇرچە ماۋزۇ", "caption": "رەسىمگە ئىزاھات", "mermaid": "flowchart LR\n  A[\"...\"] --> B[\"...\"]"}
  ],
  "sections": [
    {
      "title": "1. ئاساسىي ۋەزىيەت",
      "paragraphs": ["..."],
      "note": "ئىختىيارىي: كۆز قاراش / ئاگاھلاندۇرۇش قۇتىسى (مەسىلەن «بۇ بۆلەك ئانالىز، پاكىت ئەمەس»)",
      "diagrams": [0, 1],
      "items": [
        {
          "title": "ئۇيغۇرچە ماۋزۇ", "original_title": "Original title",
          "url": "https://...", "source_name": "Brookings", "tier": 1,
          "published": "2026-10-20", "author": "Jane Doe", "author_bio": "...",
          "summary_ug": "ئابزاس 1\n\nئابزاس 2",
          "image": {"src": "../../raw/2026-10-21/brookings/img/x.jpg", "alt": "...", "credit": "..."},
          "verification": {"status": "pass", "checks": {"url_alive": true, "no_hallucination": true, "image_matches": true, "byline_date_ok": true, "bio_added": true, "source_cited": true}}
        }
      ]
    }
  ],
  "qc": {"يىغىلغان": "40", "رەت قىلىنغان": "6", "تەكرار": "11"}
}
```

Validation (exit 2): missing agent/date/headline; `<3` diagrams (kind=daily); unreferenced diagrams; `xychart-beta`; any item lacking title/url/source/date/author/summary/**image**, or `verification.status != "pass"`.

Image `src` is relative to the HTML (`reports/DATE/x.html`), so use `../../raw/DATE/<source>/img/<file>` (download with `verify_links.py images`). Remote image URLs are allowed only if the verifier confirmed them.

Mermaid rules for Uyghur: quote every label `A["..."]`; keep labels ≤ 6 words; one idea per diagram; allowed: `flowchart`, `sequenceDiagram`, `timeline`, `mindmap`, `stateDiagram-v2`, `quadrantChart` (labels ASCII axes only). Required minimum per daily report — pick 3 different kinds, e.g. (1) causal chain flowchart, (2) actors/relations flowchart or sequenceDiagram, (3) timeline of events; extras: scenarios tree, source-comparison matrix.
