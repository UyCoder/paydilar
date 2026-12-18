---
name: muhlis-geopolitical-analysis
description: بىلىك جىوپولىتىك ئانالىز قۇرالى (Bilik Geopolitical Analysis Tool) — ھەر كۈنى دۇنيانىڭ ئەڭ نوپۇزلۇق ئەقىل ئامبىرى (Brookings, CFR, CSIS, Foreign Affairs, Foreign Policy, Politico, Jamestown, Hudson, UHRP ...) ۋە شەرقىي تۈركىستاندىكى ئورگان تورلىرىدىن يېڭى ئۇچۇرلارنى (تەكرارسىز) ئەسلى تىلدا يىغىپ md قىلىپ ساقلايدۇ، مۇستەقىل تەكشۈرگۈچى بىلەن راستلايدۇ، ساھە ئانالىزچى ئېيجېنتلار (ئوتتۇرا شەرق، ئامېرىكا-خىتاي، شەرقىي تۈركىستان، تور بىخەتەرلىك، مائارىپ، شەرئىي ئىلىم، ئىقتىساد، ئاكادېمىك ...) تەھلىل قىلىپ، ھەر ئېيجېنت ئۈچۈن بىر دانە Awwwards سەۋىيەلىك ئۇيغۇرچە RTL HTML دوكلات (كۈندۈز/كېچە، ≥3 mermaid) چىقىرىدۇ. Use when the user asks "بۈگۈن نېمە يېڭىلىق بار", "what's new today", geopolitics daily brief, think-tank monitoring, adding/removing a news source, or whether a think tank has published a report / a publisher a new book.
---

# بىلىك جىوپولىتىك ئانالىز قۇرالى (Bilik Geopolitical Analysis Tool)

![Bilik](assets/BiliklogoWithBlackLetters.png)

بىلىك تەتقىقات مەركىزىنىڭ كۈندىلىك جۇغراپىيەلىك سىياسەت ئىستىخبارات سىستېمىسى (سكىل ID: `muhlis-geopolitical-analysis`). لوگو: `assets/BiliklogoWithBlackLetters.png` (تولۇق)، `assets/BiliklogoWithBlackLetters...png` (كىچىك بەلگە) — `build_report.py` ئۇلارنى ھەر HTML غا ئۆزى سالىدۇ (قاراڭغۇ ھالەتتە ئاق قۇتا ئىچىدە)، ئېيجېنتلار قول بىلەن ئۆزگەرتمەيدۇ.

كۈندىلىك ئايلانما: **يىغ → تەكشۈر → ساھە بويىچە ئانالىز قىل → ئۇيغۇرچە HTML دوكلات**.

## تېز ئىشلىتىش
| ئىشلەتكۈچى ئېيتقاندا | قىلىدىغىنى |
|---|---|
| «بۈگۈن نېمە يېڭىلىق بار؟» / "what's new today" | تولۇق كۈندىلىك ئايلانما (ئاستىدىكى 7 باسقۇچ) |
| «X مەنبەنى Y ئېيجېنتقا قوش» | `gstate.py table add --agent Y --id X --url ...` ئاندىن Source-onboarding سىنىقى (`references/agents.md` §F) |
| «X مەنبەنى Y دىن ئېلىۋەت / ۋاقىتلىق توختات» | `gstate.py table remove|disable --agent Y --id X` |
| «Y ئېيجېنتنىڭ مەنبىسىنى كۆرسەت» | `gstate.py table list --agent Y` (ياكى `agents/Y/sources.md` نى ئاچ) |
| «Y ئاقىللار ئامبىرى دوكلات چىقاردىمۇ؟» | Report-Watch ئېيجېنتى |
| «يېڭى كىتابلار» | Books-Scout ئېيجېنتى |
| «ئارخىپ» | `build_report.py --index` |

## ئاساسىي قائىدىلەر (buzulmasliq)
1. **يىغىش ئەسلى تىلدا** (en/zh/ug...) — تەرجىمە قىلمايدۇ. **ئۇيغۇرچە پەقەت خۇلاسە/ئانالىزدا**، راۋان، ئاددىي ئۇيغۇرچە.
2. **تەكرارسىز**: ھەر ئېيجېنت يىغىشتىن ئاۋۋال `gstate.py seen filter`، ساقلىغاندىن كېيىن `seen mark`. ئىككىنچى قېتىمدا پەقەت يېڭىلىق.
3. **تەكشۈرۈلمىگەن خەۋەر دوكلاتقا كىرمەيدۇ**: مۇستەقىل Verifier ئېيجېنتى `pass` بەرمىسە `build_report.py` رەت قىلىدۇ (exit 2).
4. **HTML نى ئېيجېنت قولدا يازمايدۇ**. پەقەت `REPORT.json` يازىدۇ؛ `scripts/build_report.py` ھەر قېتىم ئوخشاش ئۇسلۇبتا چىقىرىدۇ (RTL، ئوڭ-سول تەڭشەلگەن justify، بىرىنچى قۇر 2 ھەرپ كىرىنتى، كۈندۈز/كېچە، ئۇيغۇرچە خەت). ئۇسلۇبنى ئۆزگەرتمەكچى بولسا `build_report.py` دىكى CSS نى ئۆزگەرتىڭ — شۇ ۋاقىتتا بارلىق كېيىنكى دوكلاتلار ئاپتوماتىك ئۆزگىرىدۇ.
5. **ھەر كۈندىلىك دوكلاتتا ≥ 3 mermaid** (flowchart / timeline / sequenceDiagram / mindmap). `xychart-beta` ئىشلەتمەيدۇ (ئۇيغۇرچە خەت كېسىلىپ كېتىدۇ).
6. **خالىسىناتسىيە يوق**: ھەر ئىسپات ئەسلى URL غا ئۇلانغان بولۇشى؛ ئۇچۇر يوق يەرگە «ئۇچۇر يوق» دەپ يازىدۇ؛ تەخمىن بىلەن پاكىتنى ئايرىيدۇ.
7. **دۆلەت ئاخباراتى (tier 3, مەسىلەن Tianshan Net)** ھەمىشە «خىتاي رەسمىي ئاخبارات ۋاسىتىسى مۇنداق دەيدۇ» دەپ ئاتىلىدۇ؛ ھەرگىز مۇستەقىل ئىسپات سۈپىتىدە ئەمەس. بۇ ئۇچۇرلار شەرقىي تۈركىستان ئېيجېنتى ئۈچۈن ئۇچۇر مەنبەسى، ھەم ئۇنىڭ تەشۋىقات تەھلىلى ئۈچۈن ماتېرىيال.
8. **ئانالىزچى ئېيجېنت كۆز قاراشى ئوچۇق ئېلان قىلىنىدۇ** (مەسىلەن «شەرقىي تۈركىستان مۇستەقىلچىسى» ئېيجېنتى). كۆز قاراش پەقەت «ئانالىز / تەۋسىيە» بۆلىكىدە؛ «پاكىت» بۆلىكى ئوخشاش تەكشۈرۈلىدۇ ۋە پاكىتنى ئەگمەيدۇ.

## ساقلاش قۇرۇلمىسى
Root = `$MUHLIS_GEO_ROOT` ياكى `~/muhlis-geopolitics` (`python scripts/gstate.py init`):
```
agents/<agent>/agent.md   # ئېيجېنت كارتىسى (رول، كۆز قاراش)
agents/<agent>/sources.md # ⭐ شۇ ئېيجېنتنىڭ ئۆز مەنبە جەدۋىلى (| id | name | url | feed | lang | tier | enabled | notes |)
state/seen.json           # يىغىش تەكرارسىزلىقى (URL)
state/consumed.json       # ھەر ئېيجېنت ئاللىبۇرۇن خۇلاسىلىگەن ماتېرىيال
raw/YYYY-MM-DD/<source>/  # ئەسلى تىلدىكى md (+img/)   ← references/item-format.md
summaries/YYYY-MM-DD/     # ئانالىزچى ئېيجېنت JSON/MD
reports/YYYY-MM-DD/<agent>.html + index.html
audits/YYYY-MM-DD/        # verifier + report-watch + books
```

## كۈندىلىك 7 باسقۇچ (تەپسىلىي: `references/workflow.md`، mermaid بىلەن)
0. `gstate.py init`; `gstate.py plan` = بارلىق ئېيجېنت جەدۋەللىرىدىكى `enabled` مەنبەلەرنىڭ بىرلەشمىسى (ھەر مەنبە بىر قېتىم، قايسى ئېيجېنتلار ئىشلىتىدىغانلىقى بىلەن). بۈگۈنكى `raw/`, `summaries/`, `reports/` ئاچ. Orchestrator (سەن) ئېيجېنتلارنى **پاراللېل** قوزغىتىدۇ.
1. **COLLECT** — `enabled` ھەر مەنبەگە بىر Collector ئېيجېنتى (Agent tool، ئوخشاش ۋاقىتتا، بىر ئۇچرىشىشتا 8-10 دىن ئارتۇق ئەمەس؛ قالغانلىرى كېيىنكى ئۇرۇنۇشتا). `references/agents.md` §Collector prompt.
2. **VERIFY** — مۇستەقىل Verifier: `verify_links.py check` + مەزمۇن/رەسىم/ئاپتور/ۋاقىت/خالىسىناتسىيە تەكشۈرۈشى. `pass|fix|drop`. `fix` بولسا Collector قايتا ئىشلەيدۇ (1 قېتىم)، بولمىسا drop.
3. **ROUTE** — ھەر ئانالىزچى ئۆز `sources.md` جەدۋىلىدىكى مەنبەلەردىن چىققان `pass` خەۋەرلەرنى (راست ئىشلىتىش: `consumed filter --agent`) ئالىدۇ؛ `tags` ئارقىلىق باشقا ساھەلەردىن كەلگەن مۇناسىۋەتلىك خەۋەرمۇ قوشۇلىدۇ.
4. **ANALYZE** — ئانالىزچى ئېيجېنتلار پاراللېل (`references/agents.md` رۇسخېتى): ئۆز ساھەسىگە ئالاقىدار خەۋەرلەرنى ئۇيغۇرچە خۇلاسىلەپ `REPORT.json` يازىدۇ (≥3 mermaid).
5. **AUDIT** — Report-Watch (ئەقىل ئامبىرى دوكلات چىقاردىمۇ؟)، Books-Scout (نەشرىياتلار يېڭى كىتاب).
6. **BUILD** — `build_report.py REPORT.json reports/DATE/<agent>.html`; ئاندىن `--index`.
7. **REPORT** — ئىشلەتكۈچىگە: قايسى HTML لار تەييار، قانچە يېڭى/تەكرار/رەت قىلىنغان، مەنبە ئۇلىنالمىغانلار.

## ھۆججەتلەر
- `references/agents.md` — بارلىق ئېيجېنت رولى + prompt ئۈلگىسى (Collector، Verifier، 20 ئانالىزچى، Report-Watch، Books-Scout، Source-onboarding)
- `references/workflow.md` — mermaid ۋورك فلو + ئىلمىي ئۇسۇل (triangulation، source tiers، claim-evidence)
- `references/item-format.md` — raw md فورماتى
- `references/report-schema.md` — REPORT.json
- `assets/agents.seed.json` — 22 ئېيجېنت + ھەربىرىنىڭ دەسلەپكى مەنبە تىزىمى (`gstate.py init` شۇنىڭدىن ھەر ئېيجېنت ئۈچۈن فولدېر + جەدۋەل ياسايدۇ، مەۋجۇت جەدۋەلنى ھەرگىز ئۈستىگە يازمايدۇ)
- `assets/sources.seed.json` — مەنبە كاتالوگى (49)
- `scripts/gstate.py`, `verify_links.py`, `build_report.py`

## ئوچۇق قالغان نەرسىلەر (بىرىنچى ئىجرادا ئىشلەتكۈچىدىن سوراش)
`uyghur-research-institute`, `otuken-policy`, `tianshannet-ug`, `xjdaily` نىڭ رەسمىي URL ى (`agents/east-turkistan/sources.md` دا بوش؛ `gstate.py table set --id X --url ...` بىلەن تولدۇرىدۇ)؛ ئىشلەتكۈچى بەرمىسە onboarding ئېيجېنتى ئىزدەپ تەستىققا سۇنىدۇ.
