# سانلىق مەلۇمات كېلىشىملىرى (Data Contracts)

ھەممە ئېيجېنت مۇشۇ فورماتلار بويىچە ئىشلەيدۇ. UTF-8، `ensure_ascii=False`.

## 1. مەنبە key ۋە بەلگە (citation tags)

| بەلگە | مەنىسى | مىسال |
|---|---|---|
| `[@S004\|p.57]` | مەنبە S004، 57-بەت | جۈملە ئاخىرىدا |
| `[@S004\|p.57-58]` | بەت دائىرىسى | |
| `[@S004\|p.57; @S011\|p.12]` | كۆپ مەنبە | |
| `«ئەينەن نەقىل»[@S004\|p.57]` | نەقىل (quote مەنبەدە ئەينەن بولۇشى شەرت) | |
| `[#ST002]` | ستاتىستىكا نەتىجىسى | سان بىلەن بىللە |
| `{{FIG:F01}}` | رەسىم ئورنى | بۆلەك يازغۇچىسى قويىدۇ، بىرلەشتۈرگۈچى ئالماشتۇرىدۇ |
| `[[ماتېرىيال-يېتەرسىز: …]]` | تولدۇرۇلمىغان ئورۇن | ئاخىرقى ماقالىدە قالمايدۇ |

- `S###` — `index_library.py` ئاپتوماتىك بېرىدۇ (ھۆججەت يولى ئەلىپبە تەرتىپىدە). ئامبارغا ھۆججەت قوشۇلسا ئىندېكس قايتا ياسالسا key لار ئۆزگىرىپ كېتىدۇ — شۇڭا ئامبار ئۆزگەرگەندە ئوركېستراتور **P1 دىن باشلاپ** ھەممىنى قايتا ئىجرا قىلىدۇ (ياكى كونا ئىندېكستىن نەسىخە ساقلاپ قوشۇمچە ھۆججەتلەرنى ئاخىرىغا قوشىدۇ).
- `ST###` — `stats_toolkit.py`، `F##` — `make_charts.py` spec، `E###` — screener.

## 2. `00_intake.json`
```json
{"topic":"…","library":"D:/…/ambar","style":"apa","lang":"ug","target_words":6000,
 "research_questions":["RQ1 …"],"discipline":"…","notes":"","created":"…"}
```

## 3. `01_library/library_index.json`
```json
{"library":"…","count":23,"problems":[],
 "sources":[{"key":"S001","file":"qoshuma/ishsiz.pdf","ext":".pdf","pages":212,"chars":498321,"has_page_numbers":true,
   "status":"ok","sha256":"…",
   "meta":{"authors":["Yusup, A.","Karim, B."],"year":2019,"title":"…","container":"…","publisher":"…","doi":"10.…","meta_verified":true}}]}
```
- `texts/S001.txt` — بەتلەر `\f` (form feed) بىلەن ئايرىلغان. بەت نومۇرى = تەرتىپ نومۇرى (1 دىن).
- `has_page_numbers:false` (DOCX/HTML/TXT) — بەت دەلىللەش ئاتلىنىدۇ؛ قوشۇلغان بەت `p.1` ئىشلىتىلىدۇ، يازغۇچى ئورنىغا بۆلەك/ئابزاس ماۋزۇسىنى `[@S005|p.1]` بىلەن بىللە تېكىستتە كۆرسىتىدۇ.

## 4. `02_screening/screening.json`
```json
{"criteria":"بۇ ماقالىگە ماس كېلىش ئۆلچىمى (تېما، دائىرە، يىل)…",
 "sources":[{"key":"S001","decision":"include|maybe|exclude|unreadable","relevance":4,"reason":"…",
   "design":"سۈرۈشتۈرۈش","n":340,"year":2019,"quality_flags":["كىچىك n"],
   "stat_data":[{"what":"گۇرۇپپا ئوتتۇرىچىسى","page":44}]}]}
```

## 5. `02_screening/evidence_bank.json`
```json
{"items":[{"id":"E001","source":"S001","page":12,"quote":"مەنبەدىن ئەينەن","claim":"ئۆز سۆزۈڭ بىلەن ئىددىيە",
  "type":"finding","topics":["مەسىلە-1"],"verified":true}]}
```
`verified` نى `check_evidence.py --write` قويىدۇ. `verified:false` ئىشلىتىلمەيدۇ.

## 6. `03_stats/stats_results.json`
```json
{"results":[{"id":"ST002","test":"welch_t","params":{…},"n":120,"dropped_missing":3,
  "assumptions":{…},"result":{"t":-4.7,"df":7.3,"p":0.002,"cohen_d":…,"hedges_g":…,"ci95_diff":[…]},
  "csv":"…","csv_sha256":"…","reproduce":"python stats_toolkit.py welch …","engine":"scipy|stdlib","label":"RQ1"}]}
```

## 7. `03_stats/stats_audit.json` — ئېيجېنت 04
`{"verdict":"PASS|FAIL","checks":[…],"blocked_claims":[…],"required_fixes":[…]}`

## 8. `03_stats/figures/figures.json`
`{"figures":[{"id":"F01","title":"…","caption":"…","source_stat":"ST002","type":"line","mermaid":"F01.mmd.md","svg":"F01.svg"}]}`

## 9. `04_outline/outline.json`
```json
{"title":"…","thesis":"…","research_questions":["RQ1 …"],
 "sections":[{"id":"s01","title":"كىرىش","level":2,"purpose":"…","key_points":["…"],
   "evidence_ids":["E001"],"stat_ids":[],"figure_ids":[],"target_words":500,"prev":null,"next":"s02"}],
 "gaps":["RQ2 ئۈچۈن مەنبە يېتەرسىز"]}
```
`workspace.py gate` شۇ `sections[].id` لار ئۈچۈن `05_sections/<id>.md` ۋە `05_sections/natural/<id>.md` نى كۈتىدۇ.

## 10. دەلىللەش دوكلاتلىرى
`fabrication_report.json`, `citation_report.json`, `format_report.json` — ھەممىسىدە `"verdict":"PASS|FAIL"` مەجبۇرىي (gate شۇنى تەكشۈرىدۇ). `citation_report.json` نى `verify_citations.py` ياسايدۇ؛ ئېيجېنت 12 ئۇنىڭغا `unresolved`, `page_offsets` قاتارلىقنى قوشىدۇ (verdict نى ئۆزگەرتمەستىن، ئەگەر unresolved بولسا FAIL قىلىدۇ).
