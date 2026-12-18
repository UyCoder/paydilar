---
name: ئاكادېمىك-تەتقىقات-ماقالىسى
description: >-
  Multi-agent orchestrator that turns a topic + a folder of source books/papers into a complete academic research paper
  (library indexing → source screening → statistics → independent stat audit → charts → outline → one sub-agent per section
  → natural-prose rewrite → assembly → abstract → zero-fabrication audit → citation verification → format review).
  Every claim is tied to a verbatim, page-checked source; scripts (not the model) are the final judge. Use when the user wants
  an academic paper / thesis chapter / literature-based research article written from a provided library, in Uyghur or any language.
  ئاكادېمىك ماقالە، تەتقىقات ماقالىسى، ئەدەبىيات تەھلىلى، مەنبە ئامبىرىدىن ماقالە يېزىش، ئېيجېنتلار زەنجىرى، ئوركېستراتور.
metadata:
  author: "Muhlis Research Lab (100-تەجرىبىخانا)"
  version: "1.0.0"
  category: "Enterprise Agent Skill — Orchestrator"
---

# ئاكادېمىك تەتقىقات ماقالىسى — ئېيجېنتلار ئوركېستراتورى

> **بىر جۈملە بىلەن:** تېما + كىتاب ئامبىرى كىرىدۇ → 14 باسقۇچ، 13 ئېيجېنت، 8 ئېنىقلىغۇچى سكىرىپت → ھەربىر جۈملىسى
> بەت-دەلىللىك مەنبەگە باغلانغان، توقۇلمىسىز، تەبىئىي تىللىق، ئاكادېمىك فورماتلىق تولۇق ماقالە چىقىدۇ.

سەن (Claude) بۇ سكىلدا **ئوركېستراتور**: ئۆزۈڭ ماقالە يازمايسەن؛ خىزمەت مۇھىتىنى قۇرىسەن، ئېيجېنتلارنى (Agent tool) تەرتىپ
بىلەن/پارالېل قوزغايسەن، دەرۋازىلارنى (gate) تەكشۈرىسەن، مەغلۇبىيەتنى توغرا باسقۇچقا قايتۇرىسەن، ئاخىرىدا ئىشلەتكۈچىگە تاپشۇرىسەن.

## 0. تۆمۈر قائىدىلەر (ھەرگىز بۇزۇلمايدۇ)

1. **پەقەت ئامباردىن.** ماقالىدىكى ھەر پاكىت/سان/نەقىل ئىشلەتكۈچى بەرگەن كىتاب ئامبىرىدىكى مەنبەدىن كېلىدۇ. ئامباردىن تاشقىرى بىلىم (ئەسلىمە) بىلەن «توقۇپ» تولدۇرۇش مەنئى.
2. **ھەر ئىددىيە = بەلگە.** `[@S001|p.12]` (مەنبە+بەت)، نەقىل `«…»[@S001|p.12]`، ستاتىستىكا `[#ST003]`. بەلگىسىز پاكىت جۈملىسى يوق. بەلگە فورماتى: [references/data-contracts.md](references/data-contracts.md).
3. **يېتىشمىسە — توختا، توقۇما.** ماتېرىيال يېتەرسىز بولسا يازغۇچى `[[ماتېرىيال-يېتەرسىز: …]]` دەپ بەلگە قويىدۇ؛ ئوركېستراتور ئىشلەتكۈچىدىن قوشۇمچە مەنبە سورايدۇ ياكى شۇ بۆلەكنى قىسقارتىدۇ.
4. **يازغۇچى پەقەت ئۆز «دەلىل بولىقى»نى كۆرىدۇ.** ھەر بۆلەك يازغۇچىسى `outline.json` دا ئۆزىگە بېرىلگەن `evidence_ids` ۋە `stat_ids` دىنلا پايدىلىنىدۇ (context ئايرىمىسى = توقۇلما ئازلىقى).
5. **ئېنىقلىغۇچى سكىرىپت ئەڭ ئاخىرقى سوتچى.** `verify_citations.py`، `check_evidence.py`، `stats_toolkit.py recheck`، `preserve_check.py` نىڭ FAIL ى ئېيجېنتنىڭ «ياخشى ئوخشايدۇ» دېگىنىدىن ئۈستۈن. ئېيجېنت FAIL نى ئۆزى «كەچۈرۈم» قىلالمايدۇ.
6. **ئىككى كۆز.** يازغۇچى ≠ تەكشۈرگۈچى. ستاتىستىكىنى ھېسابلىغان ئېيجېنت ئۆزى تەستىقلىمايدۇ؛ ماقالىنى يازغان ئېيجېنت ئۆزى توقۇلما تەكشۈرمەيدۇ — ھەر بىرى يېڭى (fresh) Agent.
7. **سان ئويدۇرۇش مەنئى.** ھەرقانداق ئۆزلۈكىدىن ھېسابلانغان سان `stats_toolkit.py` ئارقىلىق `stats_results.json` غا چۈشىدۇ. «تەخمىنەن/كۆپىنچە» ئارقىلىق سان يوشۇرۇش يوق.
8. **ئۆز ئاۋازىنى ساقلا.** ماقالە ئىشلەتكۈچىنىڭ تىلىدا، ئاپتورنىڭ تەبىئىي ئاكادېمىك ئاۋازىدا؛ ئەمما مەزمۇن/بەلگە/سان/نەقىل ئۆزگەرمەيدۇ (تەبىئىيلەشتۈرگەندىن كېيىن `preserve_check.py`).

## 1. بېشىدا — Intake (ئەڭ كۆپ 1 قېتىم سورا)

تۆۋەندىكىلەرنىڭ يوقلىرىنى بىرلا قېتىمدا سورا (بار نەرسىنى قايتا سورىما):

| # | سوئال | سۈكۈتتىكى قىممەت |
|---|---|---|
| 1 | تېما / تەتقىقات سوئالى (RQ) | — مەجبۇرىي |
| 2 | كىتاب ئامبىرى فولدېرى (PDF/DOCX/TXT/MD/HTML) | — مەجبۇرىي |
| 3 | ماقالە تىلى | ug |
| 4 | پايدىلانما ئۇسلۇبى | apa (يەنە: numeric) |
| 5 | ھەجىم (سۆز) ۋە تۈرى (ئەدەبىيات تەھلىلى / تەجرىبە / ئارىلاشما) | 6000، ئەدەبىيات تەھلىلى |
| 6 | ئۆزىنىڭ ساندان-جەدۋىلى (CSV) بارمۇ؟ (بولمىسا، ستاتىستىكا ئامباردىن چىققان مېتا-سانلاردىن بولىدۇ) | يوق |
| 7 | ئىلىم ساھەسى / ئوقۇرمەن | — |
| 8 | چىقىرىش مۇندەرىجىسى | `100-تەجرىبىخانا/ئاكادېمىك-تەتقىقات-ماقالىلىرى/<slug>/` |

ئاندىن:
```
python "<SKILL_DIR>/scripts/workspace.py" init --root "<OUT>" --topic "<تېما>" --library "<ئامبار>" --style apa --lang ug --words 6000
python "<SKILL_DIR>/scripts/workspace.py" done --root "<OUT>" --phase P0
```
(`<SKILL_DIR>` = مۇشۇ SKILL.md تۇرغان مۇندەرىجە.) ئىشلەتكۈچى يەنە RQ بەرمىگەن بولسا، P6 دا ئارخىتېكتور 2–4 RQ تەكلىپ قىلىدۇ ۋە ئىشلەتكۈچىدىن تەستىق ئالىسەن.

## 2. خىزمەت ئېقىمى

```mermaid
flowchart TD
    P0[P0 Intake] --> P1[P1 مەنبە يىغقۇچى<br/>library_index]
    P1 --> P2[P2 مەنبە كۆرگۈچى<br/>screening + evidence_bank]
    P2 --> P3[P3 ستاتىستىكا ئېيجېنتى<br/>stats_results]
    P3 --> P4{P4 ستاتىستىكا تەستىقلىغۇچى}
    P4 -- FAIL --> P3
    P4 -- PASS --> P5[P5 دىئاگرامما ئېيجېنتى<br/>figures]
    P5 --> P6[P6 قۇرۇلما لايىھىلىگۈچى<br/>outline.json]
    P2 --> P6
    P6 --> P7[P7 بۆلەك يازغۇچىلار<br/>1 بۆلەك = 1 sub-agent، پارالېل]
    P7 --> P8[P8 تەبىئىيلەشتۈرگۈچى<br/>+ preserve_check]
    P8 --> P9[P9 بىرلەشتۈرگۈچى<br/>draft.md]
    P9 --> P10[P10 ئابستراكت يازغۇچى]
    P10 --> P11{P11 توقۇلما يوقلۇقىنى<br/>ئىسپاتلىغۇچى}
    P11 -- FAIL --> P7
    P11 -- PASS --> P12{P12 مەنبە دەلىللىگۈچى}
    P12 -- FAIL --> P7
    P12 -- PASS --> P13{P13 قۇرۇلما+فورمات تەكشۈرگۈچى}
    P13 -- FAIL --> P9
    P13 -- PASS --> P14[P14 تاپشۇرۇش<br/>paper.md]
```

| باسقۇچ | ئېيجېنت (ھۆججەت) | كىرىش | چىقىش | دەرۋازە |
|---|---|---|---|---|
| P1 | [01-مەنبە-يىغقۇچى](agents/01-source-harvester.md) | ئامبار | `01_library/library_index.json`, `texts/` | ھۆججەت بار |
| P2 | [02-مەنبە-كۆرگۈچى](agents/02-source-screener.md) (پارتىيەلەپ پارالېل) | index+texts+تېما | `screening.json`, `evidence_bank.json` | `check_evidence.py` PASS |
| P3 | [03-ستاتىستىكا](agents/03-statistician.md) | screening, CSV | `stats_results.json` | ھۆججەت بار |
| P4 | [04-ستاتىستىكا-تەستىقلىغۇچى](agents/04-stat-auditor.md) | P3 | `stats_audit.json` | `verdict=PASS` |
| P5 | [05-دىئاگرامما](agents/05-visualizer.md) | PASS بولغان stats | `figures/*.mmd.md, *.svg, figures.json` | ھۆججەت بار |
| P6 | [06-قۇرۇلما-لايىھىلىگۈچى](agents/06-architect.md) | RQ, evidence, stats, figures | `outline.json` | ھەر بۆلەكتە evidence بار |
| P7 | [07-بۆلەك-يازغۇچى](agents/07-section-writer.md) (×N پارالېل) | brief | `05_sections/sNN.md` | ھەر بۆلەك ھۆججىتى بار |
| P8 | [08-تەبىئىيلەشتۈرگۈچى](agents/08-naturalizer.md) | sNN.md | `05_sections/natural/sNN.md` | `preserve_check.py` PASS |
| P9 | [09-بىرلەشتۈرگۈچى](agents/09-assembler.md) | natural/*, figures | `06_assembly/draft.md` | ھۆججەت بار |
| P10 | [10-ئابستراكت](agents/10-abstract-writer.md) | draft | `06_assembly/abstract.md` | ھۆججەت بار |
| P11 | [11-توقۇلما-يوقلۇقى](agents/11-zero-fabrication-auditor.md) | draft+abstract | `fabrication_report.json` | `PASS` |
| P12 | [12-مەنبە-دەلىللىگۈچى](agents/12-citation-verifier.md) | draft | `citation_report.json` | `PASS` |
| P13 | [13-قۇرۇلما-فورمات](agents/13-format-reviewer.md) | render نەتىجىسى | `format_report.json` | `PASS` |
| P14 | ئوركېستراتور | — | `08_final/paper.md` (+ `.docx` ئىختىيارىي) | — |

ھەر باسقۇچ ئاخىرىدا: `python "<SKILL_DIR>/scripts/workspace.py" done --root "<OUT>" --phase Pn` — دەرۋازا ئوچۇق بولمىسا بۇ بۇيرۇق رەت قىلىدۇ؛ ئاشۇ ۋاقىتتا كېيىنكى باسقۇچقا ئۆتمەيسەن.

## 3. ئېيجېنتنى قانداق قوزغىتىش

ھەر ئېيجېنت ئۈچۈن `Agent` قورالى (subagent_type: general-purpose) ئىشلىتىلىدۇ. Prompt قۇرۇلمىسى:

```
[ئېيجېنت ھۆججىتىنىڭ تولۇق مەزمۇنى — agents/NN-*.md]

— خىزمەت مۇھىتى: <OUT>
— SKILL_DIR: <SKILL_DIR>
— (بۆلەك يازغۇچىغا) بۆلەك id: s03، brief: <OUT>/04_outline/briefs/s03.md
ئىشىڭ تۈگىگەندە: چىقىرىلغان ھۆججەت يوللىرى + 5 قۇردىن ئاشمايدىغان ھال-ئەھۋال دوكلاتى قايتۇر.
```

- **پارالېل:** P2 (مەنبە پارتىيەلىرى، ھەر پارتىيە ≤8 مەنبە) ۋە P7/P8 (بۆلەكلەر) بىر ئۇچۇردا كۆپ `Agent` چاقىرىقى بىلەن پارالېل قوزغىتىلىدۇ.
- **P7 brief** نى ئوركېستراتور `outline.json` دىن ھەر بۆلەككە ئايرىم ياسايدۇ: [templates/section-brief.md](templates/section-brief.md) بويىچە (بۆلەك مەقسىدى، evidence items نىڭ تولۇق تېكىستى، ئىشلەتكىلى بولىدىغان ST/F id لىرى، ئالدىدىكى/كەيندىكى بۆلەك ئىسمى، سۆز نىشانى). يازغۇچى `outline.json` ياكى باشقا بۆلەكنى ئوقۇمايدۇ.
- **تەكشۈرگۈچىلەر (P4, P11, P12, P13)** ھەمىشە يېڭى Agent — ئالدىنقى ئېيجېنتنىڭ ئويلىرىنى بىلمەيدۇ، پەقەت ھۆججەتلەرنى كۆرىدۇ.
- ئېيجېنت قايتۇرغان «تامام» دېگەن سۆزگە ئىشەنمە؛ دەرۋازا بۇيرۇقى ۋە ھۆججەتنىڭ ئۆزىنى تەكشۈر.

## 4. مەغلۇبىيەتنى قانداق قايتۇرىمىز (Fix loops)

| قانداق FAIL | قايسىغا قايتىدۇ | ئىش |
|---|---|---|
| P2 `check_evidence` — quote ئەينەن ئەمەس | P2 | شۇ ئىتېمنى قايتا چىقىرىش ياكى ئۆچۈرۈش |
| P4 — ھېساب/پەرەز/ئىزاھات خاتا | P3 | P4 `blocked_claims` ۋە سەۋەبلىرى بىلەن قايتا ھېسابلاش |
| P8 `preserve_check` FAIL | P8 | پەرق كۆرسىتىلگەن بۆلەكنى قايتا تەبىئىيلەشتۈرۈش (بەلگە/سان/نەقىل قولدا ئەسلىگە) |
| P11/P12 — `QUOTE_NOT_FOUND`, `UNKNOWN_KEY`, `OUTSIDE_EVIDENCE`, ئاساسسىز ئىددىيە | P7 (شۇ بۆلەك) → P8 → P9 | شۇ بۆلەك يازغۇچىسىغا ئېنىق جۈملە + سەۋەب بىلەن «ئوڭشا ياكى ئۆچۈر» تاپشۇرۇقى |
| P13 — فورمات/قۇرۇلما | P9 (ياكى render) | ئىككىلەمچى ئوڭشاش |
| `[[ماتېرىيال-يېتەرسىز]]` قالغان | ئىشلەتكۈچى | قوشۇمچە مەنبە سورا ياكى بۆلەكنى قىسقارت |

**ئەڭ كۆپ 3 ئايلىنىش** ھەر باسقۇچتا. 3 دىن كېيىنمۇ FAIL بولسا — توختاپ ئىشلەتكۈچىگە ئېنىق سەۋەب + تاللاش (قوشۇمچە مەنبە / تېمىنى تارايتىش / بۇ جۈملىنى ئېلىۋېتىش) بىلەن دوكلات قىل. DEADLINE ئۈچۈن دەرۋازىنى ئاتلاپ ئۆتۈپ كەتمە.

## 5. ئاخىرقى تاپشۇرۇش (P14)

```
python "<SKILL_DIR>/scripts/verify_citations.py" --draft "<OUT>/06_assembly/draft.md" --index "<OUT>/01_library/library_index.json" \
   --evidence "<OUT>/02_screening/evidence_bank.json" --stats "<OUT>/03_stats/stats_results.json" --final --out "<OUT>/07_verification/citation_report.json"
python "<SKILL_DIR>/scripts/render_citations.py" --draft "<OUT>/06_assembly/draft.md" --index "<OUT>/01_library/library_index.json" \
   --style <apa|numeric> --lang <ug|en|tr|zh> --strict --out "<OUT>/08_final/paper.md"
```
`render_citations --strict` مېتا-ئۇچۇرى تولۇق/دەلىللەنمىگەن مەنبەدە توختايدۇ (exit 2) — P12 ئېيجېنتى `library_index.json` دىكى `meta` نى مەنبەنىڭ ئۆزىدىن (ماۋزۇ بېتى/DOI) دەلىللەپ `meta_verified:true` قويغان بولۇشى كېرەك.

ئىشلەتكۈچىگە قايتۇرىدىغان: (1) `paper.md` يولى، (2) 10 قۇرلۇق دوكلات — مەنبە سانى/ئىشلىتىلگىنى، ستاتىستىكا ۋە دىئاگرامما سانى، توقۇلما تەكشۈرۈش نەتىجىسى، WARN لار، (3) ئىشلەتكۈچى قولدا قارىشى كېرەك نۇقتىلار. Word/PDF كېرەك بولسا، `anthropic-skills:docx` / `pdf` سكىلى بىلەن ئايلاندۇر (Mermaid ئورنىغا `figures/*.svg` ئىشلىتىلىدۇ).

## 6. قوشۇمچە ھۆججەتلەر

- [references/data-contracts.md](references/data-contracts.md) — بارلىق JSON/بەلگە فورماتلىرى.
- [references/zero-fabrication-protocol.md](references/zero-fabrication-protocol.md) — توقۇلما يوقلۇقىنى ئىسپاتلاش پروتوكولى.
- [references/natural-prose-guide.md](references/natural-prose-guide.md) — ئۇيغۇرچە تەبىئىي ئاكادېمىك ئۇسلۇب قوللانمىسى.
- [references/citation-styles.md](references/citation-styles.md) — APA 7 / numeric قائىدىلىرى ۋە ئاكادېمىك تەكشۈرۈش تىزىملىكى.
- [references/statistics-guide.md](references/statistics-guide.md) — قايسى ئەھۋالدا قايسى سىناق.
- [templates/](templates/) — intake، outline، section-brief، ئاخىرقى دوكلات قېلىپلىرى. [examples/](examples/) — كىچىك ئۈلگە.

## 7. ئوركېستراتورنىڭ ئۆزىنى تەكشۈرۈش

- [ ] ھەر دەرۋازا `workspace.py done` بىلەن ئۆتتىمۇ؟ (`status` بىلەن كۆر)
- [ ] ھېچبىر ئېيجېنتقا ئامباردىن تاشقىرى مەنبە/ئىنتېرنېت ئىشلىتىش رۇخسەت قىلىنمىغانمۇ؟ (قوشۇمچە مەنبە ئىشلەتكۈچىدىن كېلىدۇ ۋە P1 دىن قايتا ئۆتىدۇ)
- [ ] يازغۇچى ئېيجېنتلار ئۆز brief ىدىن باشقا نەرسە كۆرمىدىمۇ؟
- [ ] P11/P12/P13 يېڭى Agent بىلەنمۇ؟
- [ ] ئاخىرقى `paper.md` دا `[@`، `[#`، `[[` قالمىدىمۇ؟ (`grep` بىلەن)
