"""Backtest runner.  python -u scripts/bt_run.py sealed|oos
sealed: uses ONLY data up to the validation end (OOS and holdout are never loaded).
oos   : single confirmatory run on the out-of-sample segment (requires config/frozen_rules.yaml).
Fills use conservative path assumptions; costs are the spec's trial assumptions."""
import collections
import datetime as dt
import json
import os
import sqlite3
import sys
import time

import bt_engine as E
import p05_count as P

DB = "cache/data/radar.db"
OUT = "results/bt"
GAP_DAYS = 15
NSIM = 1000
BASE = ["PA0", "GR0", "GB0"]
VARIANTS = {   # name -> (plan strat, filter)
    "PA0": ("PA0", None), "PA0_strict3": ("PA0", lambda p: p.get("strict3")),
    "GR0": ("GR0", None), "GR0_halfbar": ("GR0HB", None),
    "GR0_adx25": ("GR0", lambda p: not p.get("adx_veto")),
    "GB0": ("GB0", None), "GB0_adx25": ("GB0", lambda p: not p.get("adx_veto")),
    "SIMPLE": ("SIMPLE", None),
}


def segments(dates):
    segs, s = [], 0
    for i in range(1, len(dates)):
        if (dates[i] - dates[i - 1]).days > GAP_DAYS:
            segs.append((s, i - 1))
            s = i
    segs.append((s, len(dates) - 1))
    return segs


def holm(ps, alpha=0.05):
    items = sorted(ps.items(), key=lambda kv: kv[1])
    m = len(items)
    out, rejecting = {}, True
    for i, (k, p) in enumerate(items):
        thr = alpha / (m - i)
        rejecting = rejecting and p <= thr
        out[k] = {"p": p, "holm_threshold": thr, "reject_H0": bool(rejecting)}
    return out


def main(mode):
    t0 = time.time()
    if mode == "oos" and not os.path.exists("config/frozen_rules.yaml"):
        print("REFUSING: config/frozen_rules.yaml missing - rules must be frozen before the OOS run")
        sys.exit(2)
    con = sqlite3.connect(DB)
    insts = con.execute("SELECT id,cls,tick FROM instruments").fetchall()
    data, firsts, lasts = {}, [], []
    for iid, cls, tick in insts:
        dates, O, H, L, C = P.load(con, iid, cls)
        if len(C) < E.WARM + 30:
            continue
        data[iid] = (cls, tick, dates, O, H, L, C)
        firsts.append(dates[0]); lasts.append(dates[-1])
    d0, d1 = min(firsts), max(lasts)
    span = (d1 - d0).days
    b1 = d0 + dt.timedelta(days=int(0.6 * span))
    b2 = d0 + dt.timedelta(days=int(0.8 * span))

    def period(d):
        return "train" if d <= b1 else ("valid" if d <= b2 else "oos")
    results = {v: [] for v in list(VARIANTS) + ["Z01", "OR"]}
    sweeps = collections.defaultdict(list)
    skips = collections.defaultdict(collections.Counter)
    rand_meta = collections.defaultdict(list)       # (strat) -> list of (iid, meta list)
    series_store = {}
    for iid, (cls, tick, dates, O, H, L, C) in data.items():
        for (s0, s1) in segments(dates):
            dd, oo, hh, ll, cc = dates[s0:s1 + 1], O[s0:s1 + 1], H[s0:s1 + 1], L[s0:s1 + 1], C[s0:s1 + 1]
            if mode == "sealed":
                n_limit = sum(1 for d in dd if d <= b2)
                dd, oo, hh, ll, cc = dd[:n_limit], oo[:n_limit], hh[:n_limit], ll[:n_limit], cc[:n_limit]
            else:
                n_limit = len(dd)
            if n_limit < E.WARM + 30:
                continue
            plans = E.gen_plans(iid, cls, tick, oo, hh, ll, cc)
            # Z01 targets: fixed multiple matched to this series' median PA0 plan RR (geometry only)
            pa_rr = sorted(p["rr_plan"] for p in plans if p["strat"] == "PA0")
            m = max(1.0, pa_rr[len(pa_rr) // 2]) if pa_rr else 2.0
            for p in plans:
                if p["strat"] == "Z01":
                    D = abs(p["entry"] - p["stop"])
                    p["target"] = p["entry"] + m * D if p["dir"] == "L" else p["entry"] - m * D
                    p["rr_net"] = P.rr_net(iid, p["dir"], p["entry"], p["stop"], p["target"])
                    p["rr_plan"] = m
            key = (iid, s0)
            series_store[key] = (cls, dd, oo, hh, ll, cc, n_limit)
            for name, (strat, flt) in VARIANTS.items():
                tr, sk = E.run_plans(plans, oo, hh, ll, cc, n_limit, 1.5, E.MAX_HOLD, dd, strat, flt)
                results[name] += tr
                skips[name].update(sk)
            tr, sk = E.run_plans(plans, oo, hh, ll, cc, n_limit, 0.0, E.MAX_HOLD, dd, "Z01")   # baseline: no RR filter
            results["Z01"] += tr; skips["Z01"].update(sk)
            tr, sk = E.run_plans(plans, oo, hh, ll, cc, n_limit, 1.5, E.MAX_HOLD, dd,
                                 plan_filter=lambda p: p["strat"] in BASE)
            results["OR"] += tr; skips["OR"].update(sk)
            # exploratory sweeps (RR threshold, holding period) on base strategies and OR
            for nm, flt in (("PA0", lambda p: p["strat"] == "PA0"), ("GR0", lambda p: p["strat"] == "GR0"),
                            ("GB0", lambda p: p["strat"] == "GB0"), ("OR", lambda p: p["strat"] in BASE)):
                for rr in (1.2, 2.0, 2.5):
                    tr, _ = E.run_plans(plans, oo, hh, ll, cc, n_limit, rr, E.MAX_HOLD, dd, plan_filter=flt)
                    sweeps[(nm, "rr_min", rr)] += tr
                for hm in (12, 40):
                    tr, _ = E.run_plans(plans, oo, hh, ll, cc, n_limit, 1.5, hm, dd, plan_filter=flt)
                    sweeps[(nm, "max_hold", hm)] += tr
    # keep only trades of the period under test
    def keep(tr):
        if mode == "sealed":
            return [t for t in tr if period(t["entry_date"]) in ("train", "valid")]
        return [t for t in tr if period(t["entry_date"]) == "oos"]
    for k in results:
        results[k] = sorted(keep(results[k]), key=lambda t: (t["exit_date"], t["iid"]))
    for k in sweeps:
        sweeps[k] = sorted(keep(sweeps[k]), key=lambda t: (t["exit_date"], t["iid"]))

    def Rs(tr, f="R"):
        return [t[f] for t in tr]

    def summ(tr):
        r = Rs(tr)
        out = E.metrics(r)
        if r:
            out["boot"] = E.block_boot_mean(r)
            out["R_optimistic_mean"] = E.mean(Rs(tr, "R_opt"))
            out["ambiguous_bars_share"] = sum(1 for t in tr if t["amb"]) / len(tr)
            out["avg_hold"] = E.mean([t["hold"] for t in tr])
            out["avg_mae_r"] = E.mean(Rs(tr, "mae_r")); out["avg_mfe_r"] = E.mean(Rs(tr, "mfe_r"))
            cl, ne = E.neff_trades([(P.GROUP[t["iid"]], t["entry_date"].strftime("%Y-%m")) for t in tr])
            out["clusters"], out["N_eff"] = cl, ne
            out["exits"] = dict(collections.Counter(t["reason"] for t in tr))
        return out
    report = {"mode": mode, "run_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
              "split": {"d0": d0.isoformat(), "train_end": b1.isoformat(), "valid_end": b2.isoformat(),
                        "d1": d1.isoformat()},
              "git_sha": os.environ.get("GITHUB_SHA"), "strategies": {}, "skips": {k: dict(v) for k, v in skips.items()}}
    for name, tr in results.items():
        e = {"all": summ(tr)}
        if mode == "sealed":
            e["train"] = summ([t for t in tr if period(t["entry_date"]) == "train"])
            e["valid"] = summ([t for t in tr if period(t["entry_date"]) == "valid"])
        e["by_class"] = {c: summ([t for t in tr if t["cls"] == c]) for c in ("FX", "METAL", "ETF")}
        e["by_asset"] = {i: summ([t for t in tr if t["iid"] == i]) for i in data}
        e["cost_stress_expectancy"] = {
            "C%d" % i: (E.mean([(t["gross"] - mult * t["cost1"]) / t["risk"] for t in tr]) if tr else None)
            for i, mult in enumerate((0.0, 1.0, 1.5, 2.0, 3.0))}
        def strat_by(fn):
            g = collections.defaultdict(list)
            for t in tr:
                g[fn(t)].append(t["R"])
            return {k: {"N": len(v), "exp": E.mean(v)} for k, v in sorted(g.items(), key=lambda kv: str(kv[0]))}
        e["strat_trend"] = strat_by(lambda t: "na" if t["adx"] is None else ("trend" if t["adx"] >= 25 else "range"))
        e["strat_vol"] = strat_by(lambda t: "na" if t["vol_pct"] is None else (
            "high" if t["vol_pct"] >= 0.67 else ("low" if t["vol_pct"] < 0.33 else "mid")))
        e["strat_year"] = strat_by(lambda t: t["entry_date"].year)
        e["strat_direction"] = strat_by(lambda t: t["dir"])
        report["strategies"][name] = e
    report["sweeps"] = {"|".join(map(str, k)): summ(v) for k, v in sweeps.items()}
    # random matched baselines for the three base strategies
    report["random"] = {}
    for name in BASE:
        tr = results[name]
        sums_tot, cnt_tot = [0.0] * NSIM, [0] * NSIM
        for iid in data:
            tms = [{"year": t["entry_date"].year, "dir": t["dir"], "D": t["D"], "G": t["G"]}
                   for t in tr if t["iid"] == iid and t["G"] is not None]
            if not tms:
                continue
            for (s0, s1), key in ((sg, (iid, sg[0])) for sg in segments(data[iid][2])):
                if key not in series_store:
                    continue
                cls, dd, oo, hh, ll, cc, nl = series_store[key]
                yrs = {t["entry_date"] for t in tr if t["iid"] == iid}
                lo = E.WARM if mode == "sealed" else next((i for i, d in enumerate(dd) if d > b2), nl)
                hi = nl - E.MAX_HOLD - 2
                if hi <= lo:
                    continue
                seg_dates = set(dd)
                tms_seg = [tm for tm, t in zip(tms, [t for t in tr if t["iid"] == iid and t["G"] is not None])
                           if t["entry_date"] in seg_dates]
                sm, ct = E.random_baseline(tms_seg, oo, hh, ll, cc, nl, dd, cls, iid, NSIM, 777 + s0, lo, hi)
                for i in range(NSIM):
                    sums_tot[i] += sm[i]; cnt_tot[i] += ct[i]
        means = sorted(sums_tot[i] / cnt_tot[i] for i in range(NSIM) if cnt_tot[i])
        actual = E.mean(Rs(tr)) if tr else None
        report["random"][name] = {
            "sims": len(means), "random_mean": E.mean(means) if means else None,
            "p05": means[int(0.05 * len(means))] if means else None,
            "p95": means[int(0.95 * len(means)) - 1] if means else None,
            "actual": actual,
            "p_random_ge_actual": (sum(1 for m in means if actual is not None and m >= actual) / len(means)) if means else None}
    # enhancement vs base (descriptive in sealed mode, confirmatory in oos mode)
    comps = {}
    for enh, base in (("PA0_strict3", "PA0"), ("GR0_halfbar", "GR0"), ("GR0_adx25", "GR0"),
                      ("GB0_adx25", "GB0"), ("PA0", "Z01"), ("GR0", "SIMPLE")):
        a, b = Rs(results[enh]), Rs(results[base])
        comps["%s_vs_%s" % (enh, base)] = E.block_boot_diff(a, b) if a and b else None
    report["comparisons"] = comps
    if mode == "oos":
        P_ = {}
        pa, gr, gb, orr = (Rs(results[k]) for k in ("PA0", "GR0", "GB0", "OR"))
        c = comps
        P_["H1"] = c["PA0_vs_Z01"]["p_le_0"] if c["PA0_vs_Z01"] else 1.0
        bm = E.block_boot_mean(gr)
        P_["H2"] = max(bm["p_le_0"] if bm else 1.0, c["GR0_vs_SIMPLE"]["p_le_0"] if c["GR0_vs_SIMPLE"] else 1.0)
        bm3 = E.block_boot_mean(gb)
        P_["H3"] = max(bm3["p_le_0"] if bm3 else 1.0, report["random"]["GB0"]["p_random_ge_actual"] or 1.0)
        h4 = [c[k]["p_le_0"] if c[k] else 1.0 for k in ("PA0_strict3_vs_PA0", "GR0_halfbar_vs_GR0", "GR0_adx25_vs_GR0")]
        P_["H4"] = max(h4)
        best = max(("PA0", "GR0", "GB0"), key=lambda k: E.mean(Rs(results[k])) if results[k] else -9)
        d5 = E.block_boot_diff(orr, Rs(results[best]), thr=-0.05) if orr and results[best] else None
        P_["H5"] = d5["p_le_0"] if d5 else 1.0
        report["hypotheses"] = {"holm": holm(P_), "best_single_for_H5": best, "H5_diff": d5,
                                "H4_components": dict(zip(("PA0_strict3", "GR0_halfbar", "GR0_adx25"), h4))}
    os.makedirs(OUT, exist_ok=True)
    with open("%s/bt_%s.json" % (OUT, mode), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1, default=str)
    with open("%s/trades_%s.csv" % (OUT, mode), "w", encoding="utf-8") as f:
        f.write("variant,instrument,dir,entry_date,exit_date,reason,hold,R,R_optimistic,rr_net_plan\n")
        for name in ("PA0", "GR0", "GB0", "OR", "Z01", "SIMPLE"):
            for t in results[name]:
                f.write("%s,%s,%s,%s,%s,%s,%d,%.4f,%.4f,%.3f\n" % (
                    name, t["iid"], t["dir"], t["entry_date"], t["exit_date"], t["reason"], t["hold"],
                    t["R"], t["R_opt"], t["rr_net_plan"] or 0))
    write_md(report, mode)
    print("done in %.0fs" % (time.time() - t0), flush=True)


def fmt(x, p=3):
    return "-" if x is None else ("%.*f" % (p, x))


def write_md(rep, mode):
    sp = rep["split"]
    L = ["# Backtest report (%s)" % mode, "", "Run at (UTC): " + rep["run_at_utc"],
         "Split: train <= %s, valid <= %s%s" % (sp["train_end"], sp["valid_end"],
             ", OOS after (SEALED in this run: never loaded)" if mode == "sealed" else " | THIS RUN = OOS ONLY"),
         "Results are net of the spec's trial cost assumptions; conservative same-bar path (stop first).",
         "All figures here are EXPLORATORY unless listed under 'Hypotheses'.", "",
         "## Strategy summary (R = net result / planned risk)", "",
         "| Variant | N | N_eff | Win% | AvgWin | AvgLoss | Expectancy | 95% CI | PF | CumR | MaxDD(R) | Opt.Exp | Amb.bars% | Hold |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, e in rep["strategies"].items():
        a = e["all"]
        if not a.get("N"):
            L.append("| %s | 0 |" % name); continue
        b = a["boot"] or {}
        L.append("| {} | {} | {} | {} | {} | {} | {} | [{}, {}] | {} | {} | {} | {} | {} | {} |".format(
            name, a["N"], a["N_eff"], fmt(100 * a["win_rate"], 1), fmt(a["avg_win_R"]), fmt(a["avg_loss_R"]),
            fmt(a["expectancy_R"]), fmt(b.get("lo")), fmt(b.get("hi")), fmt(a["profit_factor"], 2),
            fmt(a["cum_R"], 1), fmt(a["max_dd_R"], 1), fmt(a["R_optimistic_mean"]),
            fmt(100 * a["ambiguous_bars_share"], 1), fmt(a["avg_hold"], 1)))
    if mode == "sealed":
        L += ["", "## Train vs validation expectancy", "", "| Variant | Train N | Train Exp | Valid N | Valid Exp |", "|---|---|---|---|---|"]
        for name, e in rep["strategies"].items():
            L.append("| %s | %s | %s | %s | %s |" % (name, e["train"].get("N"), fmt(e["train"].get("expectancy_R")),
                                                      e["valid"].get("N"), fmt(e["valid"].get("expectancy_R"))))
    L += ["", "## Cost stress (expectancy in R)", "", "| Variant | C0 zero | C1 base | C2 x1.5 | C3 x2 | C4 x3 |", "|---|---|---|---|---|---|"]
    for name, e in rep["strategies"].items():
        c = e["cost_stress_expectancy"]
        L.append("| %s | %s |" % (name, " | ".join(fmt(c["C%d" % i]) for i in range(5))))
    L += ["", "## By asset class (N / expectancy)", "", "| Variant | FX | Gold | ETF |", "|---|---|---|---|"]
    for name, e in rep["strategies"].items():
        bc = e["by_class"]
        L.append("| %s | %s | %s | %s |" % (name, *(("%s / %s" % (bc[c].get("N"), fmt(bc[c].get("expectancy_R"))))
                                                   for c in ("FX", "METAL", "ETF"))))
    L += ["", "## Baselines", "", "| Strategy | Actual mean R | Random mean | Random 5-95% | P(random >= actual) |", "|---|---|---|---|---|"]
    for name, r in rep["random"].items():
        L.append("| %s | %s | %s | [%s, %s] | %s |" % (name, fmt(r["actual"]), fmt(r["random_mean"]), fmt(r["p05"]), fmt(r["p95"]), fmt(r["p_random_ge_actual"])))
    L += ["", "## Pairwise comparisons (block bootstrap, mean R difference)", "", "| Comparison | Diff | 95% CI | P(diff<=0) |", "|---|---|---|---|"]
    for k, v in rep["comparisons"].items():
        L.append("| %s | %s | [%s, %s] | %s |" % ((k, "n/a", "", "", "") if not v else (k, fmt(v["diff"]), fmt(v["lo"]), fmt(v["hi"]), fmt(v["p_le_0"]))))
    L += ["", "## Exploratory sweeps (N / expectancy)", "", "| Strategy | Param | Value | N | Expectancy |", "|---|---|---|---|---|"]
    for k, v in sorted(rep["sweeps"].items()):
        nm, par, val = k.split("|")
        L.append("| %s | %s | %s | %s | %s |" % (nm, par, val, v.get("N"), fmt(v.get("expectancy_R"))))
    for key, title in (("strat_trend", "ADX regime (trend>=25)"), ("strat_vol", "Volatility regime"), ("strat_direction", "Direction")):
        L += ["", "## Stratified by " + title, ""]
        for name in ("PA0", "GR0", "GB0", "OR"):
            L.append("- %s: %s" % (name, rep["strategies"][name][key]))
    L += ["", "## Skipped plans (reasons)", ""]
    for k, v in rep["skips"].items():
        L.append("- %s: %s" % (k, v))
    if mode == "oos":
        L += ["", "## HYPOTHESES (confirmatory, Holm alpha=0.05, one-sided)", "", "| H | p | Holm threshold | Reject H0? |", "|---|---|---|---|"]
        for h, v in sorted(rep["hypotheses"]["holm"].items()):
            L.append("| %s | %s | %s | %s |" % (h, fmt(v["p"], 4), fmt(v["holm_threshold"], 4), v["reject_H0"]))
        L.append("")
        L.append("H5 best single = %s; non-inferiority margin 0.05R." % rep["hypotheses"]["best_single_for_H5"])
    with open("%s/bt_%s.md" % (OUT, mode), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sealed")
