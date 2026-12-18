#!/usr/bin/env python3
"""stats_toolkit.py — ئەسلىگە كەلتۈرگىلى بولىدىغان (reproducible) ستاتىستىكا قورالى.

ھەر ھېسابلاش stats_results.json غا ST001، ST002… id بىلەن، CSV نىڭ sha256 ى، n، ئەسلى بۇيرۇقى ۋە پەرەز تەكشۈرۈشى بىلەن
خاتىرىلىنىدۇ — شۇنىڭ ئۈچۈن تەستىقلىغۇچى (stat-auditor) `recheck` ئارقىلىق قايتا ھېسابلىيالايدۇ.

كىچىك بۇيرۇقلار (scipy بولسا scipy ئىشلىتىلىدۇ؛ بولمىسا stdlib ئەمەلىيىتى):
  describe --csv F --col X
  freq     --csv F --col X
  trend    --csv F --year Y [--count N]       يىللىق ئېقىم (ئەگەر --count بولمىسا ھەر قۇر = 1 ھۆججەت)
  welch    --csv F --value V --group G         ئىككى گۇرۇپپا (Welch t، Cohen d / Hedges g، 95% CI)
  pearson  --csv F --x X --y Y                 r، p، r²، 95% CI (Fisher z)
  chi2     --csv F --row R --col C             مۇستەقىللىق (Cramér V)
  recheck  --results stats_results.json        ھەممىنى قايتا ھېسابلاپ سېلىشتۇرىدۇ
ھەممىسىدە:  --out stats_results.json  [--label "..."]
"""
import argparse, csv, hashlib, json, math, os, shlex, statistics as st, sys, datetime
from collections import Counter

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

try:
    from scipy import stats as sps
    HAVE_SCIPY = True
except Exception:
    HAVE_SCIPY = False


# ---------- stdlib ئەمەلىيەتلىرى (scipy بولمىسا) ----------
def _betacf(a, b, x):
    MAXIT, EPS, FPMIN = 300, 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > FPMIN else FPMIN)
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d; d = d if abs(d) > FPMIN else FPMIN
        c = 1 + aa / c; c = c if abs(c) > FPMIN else FPMIN
        d = 1 / d; h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d; d = d if abs(d) > FPMIN else FPMIN
        c = 1 + aa / c; c = c if abs(c) > FPMIN else FPMIN
        d = 1 / d; de = d * c; h *= de
        if abs(de - 1) < EPS:
            break
    return h


def betainc(a, b, x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return bt * _betacf(a, b, x) / a
    return 1 - bt * _betacf(b, a, 1 - x) / b


def t_sf2(t, df):
    """ئىككى تەرەپلىك p"""
    return betainc(df / 2, 0.5, df / (df + t * t))


def t_ppf975(df):
    if HAVE_SCIPY:
        return float(sps.t.ppf(0.975, df))
    lo, hi = 0.0, 100.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if t_sf2(mid, df) > 0.05: lo = mid
        else: hi = mid
    return (lo + hi) / 2


def gammainc_q(a, x):
    """يۇقىرى قىسمەن تولۇق گامما Q(a,x)"""
    if x <= 0: return 1.0
    if x < a + 1:
        ap, s, d = a, 1 / a, 1 / a
        for _ in range(1000):
            ap += 1; d *= x / ap; s += d
            if abs(d) < abs(s) * 1e-14: break
        return 1 - s * math.exp(-x + a * math.log(x) - math.lgamma(a))
    b, c, d = x + 1 - a, 1e300, 1 / (x + 1 - a)
    h = d
    for i in range(1, 1000):
        an = -i * (i - a); b += 2
        d = an * d + b; d = d if abs(d) > 1e-300 else 1e-300
        c = b + an / c; c = c if abs(c) > 1e-300 else 1e-300
        d = 1 / d; de = d * c; h *= de
        if abs(de - 1) < 1e-14: break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


# ---------- ياردەمچىلەر ----------
def read_csv(path):
    for enc in ("utf-8-sig", "utf-8", "cp1256", "latin-1"):
        try:
            with open(path, encoding=enc, newline="") as f:
                return list(csv.DictReader(f))
        except Exception:
            continue
    raise SystemExit(f"CSV ئوقۇغىلى بولمىدى: {path}")


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]


def num(v):
    try:
        return float(str(v).strip().replace(",", ""))
    except Exception:
        return None


def finish(entry, args):
    entry["csv"] = os.path.abspath(args.csv) if getattr(args, "csv", None) else None
    entry["csv_sha256"] = sha(args.csv) if getattr(args, "csv", None) else None
    entry["created"] = datetime.datetime.now().isoformat(timespec="seconds")
    entry["label"] = getattr(args, "label", "") or ""
    av, keep, skip = sys.argv[1:], [], False
    for x in av:  # --out <path> نى چىقىرىۋېتىمىز
        if skip: skip = False; continue
        if x == "--out": skip = True; continue
        keep.append(x)
    entry["reproduce"] = "python stats_toolkit.py " + " ".join(shlex.quote(x) for x in keep)
    entry["engine"] = "scipy" if HAVE_SCIPY else "stdlib"
    out = args.out
    data = {"results": []}
    if out and os.path.exists(out):
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
    entry["id"] = f"ST{len(data['results']) + 1:03d}"
    data["results"].append(entry)
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    print(json.dumps(entry, ensure_ascii=False, indent=2))
    return entry


# ---------- بۇيرۇقلار ----------
def c_describe(a):
    rows = read_csv(a.csv)
    vals = [num(r[a.col]) for r in rows]
    x = [v for v in vals if v is not None]
    dropped = len(vals) - len(x)
    if len(x) < 2: raise SystemExit("n < 2")
    res = {"n": len(x), "mean": st.mean(x), "median": st.median(x), "sd": st.stdev(x), "min": min(x), "max": max(x),
           "q1": st.quantiles(x, n=4)[0] if len(x) >= 4 else None, "q3": st.quantiles(x, n=4)[2] if len(x) >= 4 else None}
    res["sem"] = res["sd"] / math.sqrt(len(x))
    h = t_ppf975(len(x) - 1) * res["sem"]
    res["ci95_mean"] = [res["mean"] - h, res["mean"] + h]
    if HAVE_SCIPY and len(x) >= 8:
        res["shapiro_p"] = float(sps.shapiro(x).pvalue)
    return finish({"test": "describe", "params": {"col": a.col}, "n": len(x), "dropped_missing": dropped, "result": res}, a)


def c_freq(a):
    rows = read_csv(a.csv)
    c = Counter((r[a.col] or "").strip() for r in rows)
    n = sum(c.values())
    res = [{"value": k, "count": v, "percent": round(100 * v / n, 2)} for k, v in c.most_common()]
    return finish({"test": "freq", "params": {"col": a.col}, "n": n, "dropped_missing": 0, "result": res}, a)


def c_trend(a):
    rows = read_csv(a.csv)
    cnt = Counter()
    for r in rows:
        y = num(r[a.year])
        if y is None: continue
        cnt[int(y)] += (num(r[a.count]) or 0) if a.count else 1
    ys = sorted(cnt)
    xs, vs = ys, [cnt[y] for y in ys]
    if len(xs) < 3: raise SystemExit("كەم دېگەندە 3 يىل لازىم")
    mx, mv = st.mean(xs), st.mean(vs)
    sxx = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (v - mv) for x, v in zip(xs, vs)) / sxx
    icpt = mv - slope * mx
    ss_res = sum((v - (icpt + slope * x)) ** 2 for x, v in zip(xs, vs))
    ss_tot = sum((v - mv) ** 2 for v in vs)
    df = len(xs) - 2
    se = math.sqrt(ss_res / df / sxx) if df > 0 and ss_res > 0 else 0.0
    p = (float(sps.t.sf(abs(slope / se), df) * 2) if HAVE_SCIPY else t_sf2(abs(slope / se), df)) if se > 0 else 0.0
    res = {"by_year": {str(y): cnt[y] for y in ys}, "slope_per_year": slope, "intercept": icpt,
           "r2": 1 - ss_res / ss_tot if ss_tot else 1.0, "p": p, "se_slope": se}
    return finish({"test": "trend_ols", "params": {"year": a.year, "count": a.count}, "n": sum(vs), "dropped_missing": 0, "result": res}, a)


def c_welch(a):
    rows = read_csv(a.csv)
    groups = {}
    dropped = 0
    for r in rows:
        v = num(r[a.value])
        if v is None: dropped += 1; continue
        groups.setdefault((r[a.group] or "").strip(), []).append(v)
    if len(groups) != 2: raise SystemExit(f"2 گۇرۇپپا لازىم، تېپىلغىنى: {list(groups)}")
    (g1, x1), (g2, x2) = sorted(groups.items())
    n1, n2, m1, m2, v1, v2 = len(x1), len(x2), st.mean(x1), st.mean(x2), st.variance(x1), st.variance(x2)
    se = math.sqrt(v1 / n1 + v2 / n2)
    t = (m1 - m2) / se
    df = (v1 / n1 + v2 / n2) ** 2 / ((v1 / n1) ** 2 / (n1 - 1) + (v2 / n2) ** 2 / (n2 - 1))
    p = float(sps.t.sf(abs(t), df) * 2) if HAVE_SCIPY else t_sf2(abs(t), df)
    sp = math.sqrt(((n1 - 1) * v1 + (n2 - 1) * v2) / (n1 + n2 - 2))
    d = (m1 - m2) / sp
    g = d * (1 - 3 / (4 * (n1 + n2) - 9))
    h = t_ppf975(df) * se
    ass = {"min_n_per_group": min(n1, n2), "var_ratio": max(v1, v2) / min(v1, v2) if min(v1, v2) > 0 else None}
    if HAVE_SCIPY:
        for gname, x in ((g1, x1), (g2, x2)):
            if len(x) >= 3: ass[f"shapiro_p[{gname}]"] = float(sps.shapiro(x).pvalue)
        if len(x1) >= 3 and len(x2) >= 3: ass["mannwhitney_p"] = float(sps.mannwhitneyu(x1, x2).pvalue)
    res = {"groups": {g1: {"n": n1, "mean": m1, "sd": math.sqrt(v1)}, g2: {"n": n2, "mean": m2, "sd": math.sqrt(v2)}},
           "t": t, "df": df, "p": p, "mean_diff": m1 - m2, "ci95_diff": [m1 - m2 - h, m1 - m2 + h], "cohen_d": d, "hedges_g": g}
    return finish({"test": "welch_t", "params": {"value": a.value, "group": a.group}, "n": n1 + n2, "dropped_missing": dropped,
                   "assumptions": ass, "result": res}, a)


def c_pearson(a):
    rows = read_csv(a.csv)
    pairs = [(num(r[a.x]), num(r[a.y])) for r in rows]
    ok = [(x, y) for x, y in pairs if x is not None and y is not None]
    dropped = len(pairs) - len(ok)
    n = len(ok)
    if n < 4: raise SystemExit("n < 4")
    xs, ys = zip(*ok)
    mx, my = st.mean(xs), st.mean(ys)
    sxy = sum((x - mx) * (y - my) for x, y in ok)
    r = sxy / math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
    t = r * math.sqrt((n - 2) / (1 - r * r)) if abs(r) < 1 else float("inf")
    p = float(sps.t.sf(abs(t), n - 2) * 2) if HAVE_SCIPY else (t_sf2(abs(t), n - 2) if abs(r) < 1 else 0.0)
    z, se = math.atanh(r) if abs(r) < 1 else 0, 1 / math.sqrt(n - 3)
    ci = [math.tanh(z - 1.959964 * se), math.tanh(z + 1.959964 * se)]
    ass = {}
    if HAVE_SCIPY: ass["spearman_rho"] = float(sps.spearmanr(xs, ys).statistic)
    return finish({"test": "pearson", "params": {"x": a.x, "y": a.y}, "n": n, "dropped_missing": dropped, "assumptions": ass,
                   "result": {"r": r, "r2": r * r, "t": t, "df": n - 2, "p": p, "ci95_r": ci}}, a)


def c_chi2(a):
    rows = read_csv(a.csv)
    tab = Counter(((r[a.row] or "").strip(), (r[a.col] or "").strip()) for r in rows)
    R = sorted({k[0] for k in tab}); C = sorted({k[1] for k in tab})
    obs = [[tab[(r, c)] for c in C] for r in R]
    n = sum(map(sum, obs))
    rs = [sum(r) for r in obs]; cs = [sum(obs[i][j] for i in range(len(R))) for j in range(len(C))]
    exp = [[rs[i] * cs[j] / n for j in range(len(C))] for i in range(len(R))]
    chi = sum((obs[i][j] - exp[i][j]) ** 2 / exp[i][j] for i in range(len(R)) for j in range(len(C)) if exp[i][j] > 0)
    df = (len(R) - 1) * (len(C) - 1)
    p = float(sps.chi2.sf(chi, df)) if HAVE_SCIPY else gammainc_q(df / 2, chi / 2)
    v = math.sqrt(chi / (n * min(len(R) - 1, len(C) - 1))) if min(len(R), len(C)) > 1 else None
    low = sum(1 for row in exp for e in row if e < 5)
    ass = {"cells_expected_lt5": low, "cells_total": len(R) * len(C), "warn": "كۈتۈلگەن چاستوتا < 5 كۆپ — Fisher/بىرلەشتۈرۈش ئويلىنىڭ" if low / (len(R) * len(C)) > 0.2 else ""}
    return finish({"test": "chi2_independence", "params": {"row": a.row, "col": a.col}, "n": n, "dropped_missing": 0, "assumptions": ass,
                   "result": {"chi2": chi, "df": df, "p": p, "cramers_v": v, "rows": R, "cols": C, "observed": obs}}, a)


def flat(d, pre=""):
    out = {}
    if isinstance(d, dict):
        for k, v in d.items(): out.update(flat(v, f"{pre}{k}."))
    elif isinstance(d, list):
        for i, v in enumerate(d): out.update(flat(v, f"{pre}{i}."))
    elif isinstance(d, (int, float)) and not isinstance(d, bool):
        out[pre.rstrip(".")] = float(d)
    return out


def c_recheck(a):
    with open(a.results, encoding="utf-8") as f:
        data = json.load(f)
    tmp = a.results + ".recheck.tmp"
    if os.path.exists(tmp): os.remove(tmp)
    bad = 0
    report = []
    for e in data["results"]:
        if e.get("csv") and os.path.exists(e["csv"]) and sha(e["csv"]) != e["csv_sha256"]:
            report.append({"id": e["id"], "status": "CSV_CHANGED"}); bad += 1; continue
        cmd = shlex.split(e["reproduce"])[2:]
        import io, contextlib
        buf = io.StringIO()
        sys.argv = ["stats_toolkit.py"] + cmd + ["--out", tmp]
        try:
            with contextlib.redirect_stdout(buf):
                main(argv=sys.argv[1:])
        except SystemExit as ex:
            report.append({"id": e["id"], "status": f"ERROR {ex}"}); bad += 1; continue
        with open(tmp, encoding="utf-8") as f:
            new = json.load(f)["results"][-1]
        os.remove(tmp)
        f1, f2 = flat(e["result"]), flat(new["result"])
        diffs = {k: (f1[k], f2.get(k)) for k in f1 if f2.get(k) is None or abs(f1[k] - f2[k]) > 1e-9 * max(1, abs(f1[k]))}
        report.append({"id": e["id"], "status": "OK" if not diffs else "MISMATCH", "diffs": diffs})
        bad += bool(diffs)
    print(json.dumps({"verdict": "PASS" if not bad else "FAIL", "checked": report}, ensure_ascii=False, indent=2))
    sys.exit(1 if bad else 0)


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    def add(name, fn, *opts):
        p = sub.add_parser(name); p.set_defaults(fn=fn)
        if name != "recheck":
            p.add_argument("--csv", required=True)
            p.add_argument("--out"); p.add_argument("--label")
        for o in opts: p.add_argument(f"--{o}", required=(o not in ("count",)))
        return p
    add("describe", c_describe, "col"); add("freq", c_freq, "col"); add("trend", c_trend, "year", "count")
    add("welch", c_welch, "value", "group"); add("pearson", c_pearson, "x", "y"); add("chi2", c_chi2, "row", "col")
    r = sub.add_parser("recheck"); r.add_argument("--results", required=True); r.set_defaults(fn=c_recheck)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
