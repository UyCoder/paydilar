# كىچىك مىسال — ئىجرا (smoke test)

ھەممە سكىرىپت 2 كىچىك ھۆججەتلىك ئامباردا سىنالغان. ئۆزىڭىز تەكرارلاش:

```bash
S="<SKILL_DIR>/scripts"; mkdir t && cd t && mkdir lib
printf 'Smith, J. 2019. Education study.\nThe average score rose by 12.5 percent in 2019 among 340 students.\fLearning outcomes improved significantly in schools with mother tongue instruction.\n' > lib/a.txt
python $S/workspace.py init --root ws --topic "test" --library lib
python $S/index_library.py --library lib --out ws/01_library
```

`draft.md`:
```
## Introduction
Scores rose by 12.5 percent in 2019 [@S001|p.1]. «Learning outcomes improved significantly in schools with mother tongue instruction»[@S001|p.2].
Fake: «Students learned quantum physics in kindergarten»[@S001|p.2]  unknown [@S009|p.1]  page [@S001|p.7].
```
```bash
python $S/verify_citations.py --draft draft.md --index ws/01_library/library_index.json
```
كۈتۈلگەن نەتىجە: `🔴 FAIL` — `UNKNOWN_KEY` (S009)، `PAGE_OUT_OF_RANGE` (p.7)، `QUOTE_NOT_FOUND` (توقۇلما نەقىل)، 12.5 ۋە ئەسلى نەقىل بولسا ✅.

## ستاتىستىكا
```bash
python $S/stats_toolkit.py welch --csv data.csv --value score --group group --out ws/03_stats/stats_results.json
python $S/stats_toolkit.py recheck --results ws/03_stats/stats_results.json   # → PASS
python $S/make_charts.py --spec F01.json --outdir ws/03_stats/figures
```
