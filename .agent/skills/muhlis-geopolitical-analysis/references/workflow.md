# Workflow and method

## 1. End-to-end pipeline

```mermaid
flowchart TD
  U["ئىشلەتكۈچى: بۈگۈن نېمە يېڭىلىق بار؟"] --> O["Orchestrator"]
  O --> R[("agents/*/sources.md
ھەر ئېيجېنتنىڭ جەدۋىلى")]
  R -- "gstate plan" --> C1["Collector ×N (پاراللېل، ھەر مەنبەگە بىر)"]
  C1 --> D{"gstate seen filter\nيېڭىمۇ؟"}
  D -- "تەكرار" --> X["ئاتلا"]
  D -- "يېڭى" --> RAW["raw/DATE/source/*.md\n(ئەسلى تىل)"]
  RAW --> V["Verifier (مۇستەقىل)\nverify_links.py + مەزمۇن تەكشۈرۈش"]
  V -- "drop" --> L["audits/ (سەۋەب خاتىرىسى)"]
  V -- "fix" --> C1
  V -- "pass" --> M["seen mark + route by tags"]
  M --> A1["ئانالىزچى ئېيجېنتلار ×22 (ھەربىرى ئۆز جەدۋىلىدىن)"]
  A1 --> J["REPORT.json"]
  P1["Report-Watch"] --> J2["audits/DATE/thinktank-watch.json"]
  P2["Books-Scout"] --> J3["audits/DATE/books.json"]
  J --> B["build_report.py\n(تەستىقلاش + HTML)"]
  J2 --> B
  J3 --> B
  B --> H["reports/DATE/agent.html + index.html"]
  H --> U2["ئىشلەتكۈچىگە يىغىنچاق"]
```

## 2. Verifier gate (state machine of one item)

```mermaid
stateDiagram-v2
  [*] --> Collected
  Collected --> MechCheck: verify_links.py
  MechCheck --> Rejected: url/image dead, fields missing x2
  MechCheck --> SemCheck: ok
  SemCheck --> Fix: بايان مەنبەدە يوق / رەسىم ماس ئەمەس / ئاپتور-ۋاقىت خاتا
  Fix --> MechCheck: 1 قېتىم
  Fix --> Rejected: ئىككىنچى قېتىممۇ مەغلۇب
  SemCheck --> Passed
  Passed --> [*]
  Rejected --> [*]
```

## 3. Roles and data flow (who talks to whom)

```mermaid
sequenceDiagram
  participant O as Orchestrator
  participant C as Collector
  participant S as state/seen.json
  participant V as Verifier
  participant A as Analyst
  participant B as build_report.py
  O->>C: source id + بۈگۈنكى كۈن
  C->>S: filter(urls)
  S-->>C: پەقەت يېڭى URL لار
  C->>C: fetch + raw md + image
  C->>V: raw dir
  V-->>O: pass/fix/drop تەلەپنامىسى
  O->>S: mark(pass)
  O->>A: tag بويىچە خەۋەرلەر
  A->>B: REPORT.json
  B-->>O: HTML ياكى exit 2 + مەسىلە تىزىمى
```

## 4. Scientific method (what makes the output defensible)

1. **Source tiering**: tier 1 = primary/authoritative org; 2 = reputable secondary; 3 = state media/advocacy. Tier is printed on every card; claims resting solely on tier 3 are labelled "reported by X".
2. **Claim–evidence tables**: analysts first extract atomic claims, each with `url + short verbatim quote`, then write prose only from that table. A sentence without a table row may not appear as fact.
3. **Triangulation**: an important factual claim needs ≥2 independent sources (not the same wire story re-posted); otherwise mark "بىر مەنبەلىك".
4. **Fact / inference / stance separation**: sections are labelled الحقائق (facts) → ئانالىز (inference, with confidence high/medium/low) → كۆز قاراش/تەۋسىيە (stance of that analyst).
5. **Competing hypotheses**: for any forecast, list ≥2 alternative explanations and what evidence would distinguish them (ACH-lite); one of the 3 mermaid diagrams should show this tree when the report contains a forecast.
6. **Provenance & dates**: publication date comes from the page; stale (> 14 days, not an update) items are tagged "ئۇزۇن ئالدىن" and excluded from "today".
7. **Independent verification**: the Verifier has no access to the collector's reasoning and re-opens every URL itself; for 20% random items (min 3) it re-derives the key claim from the page.
8. **Reproducibility**: raw md + `_verify.json` + seen.json let anyone re-trace any sentence in an HTML to a URL.
9. **Bias disclosure**: each report states the perspective of its agent and of the sources used (liberal / realist / state media / diaspora advocacy).

## 5. East Turkistan agent: required direct-source rule
Collectors for `eastturkistan-cn` sources fetch **directly from the sites inside East Turkistan** (Tianshan Net, Xinjiang Daily, Xinhua Xinjiang channel, Uyghur-language editions) — never via a secondary aggregator. Capture Chinese/Uyghur originals; cite the exact page. Use them for: official policy announcements, statistics, personnel changes, propaganda narratives, security/education/religion rules. The analyst then (a) states what the state says, (b) cross-checks with independent sources (UHRP, Jamestown, ASPI, satellite/FOIA/leak research), (c) points out gaps/contradictions, (d) frames implications for Uyghurs from the "peaceful return to the independent 1933 East Turkistan Republic position" perspective, with care for the Uyghur people (humanitarian watch list: detentions, family separation, language/education/religion restrictions, transnational repression, forced labour supply-chain news).
Collector must handle: Chinese-language encoding (UTF-8), regional blocking (if fetch fails, record `unreachable` in audits, don't guess), and slow sites (retry ×2).
