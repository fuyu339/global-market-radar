"""Multi-timeframe key-level reaction study (registry v2).  python -u scripts/event_study_v2.py sealed|confirm"""
import collections
import datetime as dt
import json
import os
import random
import sqlite3
import sys

import bt_engine as E
import bt_run as R
import event_study as S1
import mtf as M
import p05_count as P

K = S1.K
NSIM = 1000


def collect2(iid, cls, tick, dates, O, H, L, C, n_limit):
    atr = P.atr_series(H, L, C)
    zones, zones_at = P.build_zones(H, L, C, atr, tick)
    adx, _, _ = E.adx_series(H, L, C)
    mt = M.MTF(dates[:n_limit], O[:n_limit], H[:n_limit], L[:n_limit], C[:n_limit], tick)
    d1_events, wm_events, ctrl = [], [], collections.defaultdict(list)
    seen_d1, seen_wm, last_d1, last_wm = set(), set(), {}, {}
    for t in range(E.WARM, n_limit - K - 1):
        ap = atr[t - 1]
        if not ap or ap <= 0:
            continue
        c0 = C[t]
        for d in (1, -1):
            tgt = P.target_for(zones, zones_at, t, "L" if d == 1 else "S", c0, ap, tick)
            ctrl[(iid, dates[t].year)].append(S1.outcome(d, c0, ap, H, L, C, t, tgt))
        act = [a for a in mt.active(t) if a["stars"] >= 3.5]
        # ---- weekly / monthly zone first touches
        cand = []
        for a in act:
            z = a["z"]
            if a["key"] in seen_wm or not (L[t] <= z["up"] and H[t] >= z["lo"]):
                continue
            cand.append(a)
        for a in cand:
            seen_wm.add(a["key"])
        for d, kind in ((1, "S"), (-1, "R")):
            zs = [a for a in cand if a["z"]["kind"] == kind]
            if not zs:
                continue
            a = max(zs, key=lambda q: (q["stars"], q["z"]["up"] if d == 1 else -q["z"]["lo"]))
            z = a["z"]
            if (d == 1 and C[t] <= z["lo"] - z["Bb"]) or (d == -1 and C[t] >= z["up"] + z["Bb"]):
                continue
            if (iid, d) in last_wm and t - last_wm[(iid, d)] < S1.MIN_GAP:
                continue
            last_wm[(iid, d)] = t
            tgt = P.target_for(zones, zones_at, t, "L" if d == 1 else "S", c0, ap, tick)
            o = S1.outcome(d, c0, ap, H, L, C, t, tgt)
            o["inv"] = False
            o.update({"iid": iid, "cls": cls, "kind": kind, "tf": a["tf"], "stars": a["stars"],
                      "year": dates[t].year, "date": dates[t], "adx": adx[t], "grp": P.GROUP[iid],
                      "ym": dates[t].strftime("%Y-%m"), "width": (z["up"] - z["lo"]) / ap})
            wm_events.append(o)
        # ---- D1 zone first touches (flag overlap with active W1/MN zones)
        cand = []
        for zi in zones_at.get(t, []):
            z = zones[zi]
            if zi in seen_d1 or z["sb"].get(t) != "INTACT":
                continue
            if not (L[t] <= z["up"] and H[t] >= z["lo"]):
                continue
            cand.append(zi)
        for zi in cand:
            seen_d1.add(zi)
        for d, kind in ((1, "S"), (-1, "R")):
            zs = [zones[zi] for zi in cand if zones[zi]["kind"] == kind]
            if not zs:
                continue
            z = max(zs, key=lambda q: q["up"]) if d == 1 else min(zs, key=lambda q: q["lo"])
            if (d == 1 and C[t] <= z["lo"] - z["Bb"]) or (d == -1 and C[t] >= z["up"] + z["Bb"]):
                continue
            if (iid, d) in last_d1 and t - last_d1[(iid, d)] < S1.MIN_GAP:
                continue
            last_d1[(iid, d)] = t
            tgt = P.target_for(zones, zones_at, t, "L" if d == 1 else "S", c0, ap, tick)
            o = S1.outcome(d, c0, ap, H, L, C, t, tgt)
            conf = [a for a in act if a["z"]["kind"] == kind and M.overlap_frac(a["z"], z) > 0]
            o["inv"] = False
            o.update({"iid": iid, "cls": cls, "kind": kind, "year": dates[t].year, "date": dates[t],
                      "adx": adx[t], "grp": P.GROUP[iid], "ym": dates[t].strftime("%Y-%m"),
                      "conf": bool(conf), "conf_stars": max((a["stars"] for a in conf), default=0)})
            d1_events.append(o)
    return d1_events, wm_events, ctrl


def edge(items):
    n = len(items)
    return (sum(1 for x in items if x["ff"] == 1) - sum(1 for x in items if x["ff"] == 0)) / n if n else None


def cluster_boot_diff(A, B, B_=2000, seed=99):
    rnd = random.Random(seed)
    ca, cb = collections.defaultdict(list), collections.defaultdict(list)
    for x in A:
        ca[(x["grp"], x["ym"])].append(x)
    for x in B:
        cb[(x["grp"], x["ym"])].append(x)
    ka, kb = list(ca), list(cb)
    if len(ka) < 5 or len(kb) < 5:
        return None
    ds = []
    for _ in range(B_):
        sa = [x for k in (ka[rnd.randrange(len(ka))] for _ in ka) for x in ca[k]]
        sb = [x for k in (kb[rnd.randrange(len(kb))] for _ in kb) for x in cb[k]]
        ds.append(edge(sa) - edge(sb))
    ds.sort()
    d0 = edge(A) - edge(B)
    return {"diff": d0, "lo": ds[int(0.025 * B_)], "hi": ds[int(0.975 * B_) - 1],
            "p_le_0": sum(1 for x in ds if x <= 0) / B_, "p_ge_0": sum(1 for x in ds if x >= 0) / B_}


def main(mode):
    if mode == "confirm" and not os.path.exists("config/frozen_event_study_v2.yaml"):
        print("REFUSING: config/frozen_event_study_v2.yaml missing")
        sys.exit(2)
    con = sqlite3.connect(R.DB)
    insts = con.execute("SELECT id,cls,tick FROM instruments").fetchall()
    data, firsts, lasts = {}, [], []
    for iid, cls, tick in insts:
        dates, O, H, L, C = P.load(con, iid, cls)
        if len(C) >= E.WARM + 30:
            data[iid] = (cls, tick, dates, O, H, L, C); firsts.append(dates[0]); lasts.append(dates[-1])
    d0, d1 = min(firsts), max(lasts)
    span = (d1 - d0).days
    b1, b2 = d0 + dt.timedelta(days=int(0.6 * span)), d0 + dt.timedelta(days=int(0.8 * span))
    D1e, WMe, ctrl = [], [], collections.defaultdict(list)
    for iid, (cls, tick, dates, O, H, L, C) in data.items():
        for (s0, s1) in R.segments(dates):
            dd, oo, hh, ll, cc = dates[s0:s1 + 1], O[s0:s1 + 1], H[s0:s1 + 1], L[s0:s1 + 1], C[s0:s1 + 1]
            n_limit = sum(1 for d in dd if d <= b2) if mode == "sealed" else len(dd)
            if n_limit < E.WARM + 30:
                continue
            a, b, c = collect2(iid, cls, tick, dd, oo, hh, ll, cc, n_limit)
            D1e += a; WMe += b
            for k, v in c.items():
                ctrl[k] += v
    keep = (lambda e: e["date"] <= b2) if mode == "sealed" else (lambda e: e["date"] > b2)
    D1e = [e for e in D1e if keep(e)]
    WMe = [e for e in WMe if keep(e)]
    rnd = random.Random(31)

    def control_sims(evs, metric):
        cnt = collections.Counter((e["iid"], e["year"]) for e in evs)
        out = []
        for _ in range(NSIM):
            sample = []
            for k, n in cnt.items():
                pool = ctrl.get(k, [])
                if pool:
                    sample += [pool[rnd.randrange(len(pool))] for _ in range(n)]
            out.append(S1.agg(sample)[metric])
        return sorted(out)

    def block(evs, label):
        a = S1.agg(evs)
        if a["N"] == 0:
            return {"label": label, "N": 0}
        cl = len({(e["grp"], e["ym"]) for e in evs})
        m = a["N"] / cl
        a["N_eff"] = round(min(cl, a["N"] / (1 + (m - 1) * 0.3)), 1)
        a["label"] = label
        if a["N"] >= 30:
            for metric in ("edge", "dir_acc"):
                sims = control_sims(evs, metric)
                a["ctrl_" + metric] = {"mean": sum(sims) / len(sims), "p95": sims[int(0.95 * len(sims)) - 1],
                                       "p_ctrl_ge_actual": sum(1 for s in sims if s >= a[metric]) / len(sims),
                                       "p_ctrl_le_actual": sum(1 for s in sims if s <= a[metric]) / len(sims)}
        return a
    rep = {"mode": mode, "run_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
           "split": {"train_end": b1.isoformat(), "valid_end": b2.isoformat()}, "K": K}
    rep["M1_all_W1_MN_ge3.5"] = block(WMe, "W1/MN zones, stars>=3.5 (M1)")
    rep["groups"] = [block([e for e in WMe if f(e)], lab) for lab, f in (
        ("W1 only", lambda e: e["tf"] == "W1"), ("MN only", lambda e: e["tf"] == "MN"),
        ("stars 3.5", lambda e: e["stars"] == 3.5), ("stars 4.0", lambda e: e["stars"] == 4.0),
        ("stars >=4.5", lambda e: e["stars"] >= 4.5), ("support (up)", lambda e: e["kind"] == "S"),
        ("resistance (down)", lambda e: e["kind"] == "R"), ("FX", lambda e: e["cls"] == "FX"),
        ("Gold", lambda e: e["cls"] == "METAL"), ("ETF", lambda e: e["cls"] == "ETF"))]
    conf = [e for e in D1e if e["conf"]]
    nonc = [e for e in D1e if not e["conf"]]
    rep["D1_conf"] = block(conf, "D1 first touches overlapping W1/MN>=3.5")
    rep["D1_nonconf"] = block(nonc, "D1 first touches NOT overlapping")
    rep["M2"] = cluster_boot_diff(conf, nonc)
    os.makedirs("results/event", exist_ok=True)
    with open("results/event/event_v2_%s.json" % mode, "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1, default=str)
    fm = lambda x, p=3: "-" if x is None else "%.*f" % (p, x)
    L_ = ["# Multi-timeframe reaction study v2 (%s)" % mode, "", "Run at (UTC): " + rep["run_at_utc"],
          "Split: train <= %s, valid <= %s%s" % (b1, b2, " | CONFIRMATION RUN (bars after valid_end)" if mode == "confirm" else " | development: train+valid only"),
          "edge = P(+1 ATR first) - P(-1 ATR first) over %d D1 bars; control = random bars, same instrument/year." % K, "",
          "| Group | N | N_eff | edge | ctrl edge (p95) | p(ctrl>=) | dir.acc | ctrl | p | MFE-MAE | target reach |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for a in [rep["M1_all_W1_MN_ge3.5"]] + rep["groups"] + [rep["D1_conf"], rep["D1_nonconf"]]:
        if not a.get("N"):
            L_.append("| %s | 0 |" % a["label"]); continue
        ce, cd = a.get("ctrl_edge", {}), a.get("ctrl_dir_acc", {})
        L_.append("| %s | %s | %s | %s | %s (%s) | %s | %s | %s | %s | %s | %s |" % (
            a["label"], a["N"], a["N_eff"], fm(a["edge"]), fm(ce.get("mean")), fm(ce.get("p95")),
            fm(ce.get("p_ctrl_ge_actual")), fm(a["dir_acc"]), fm(cd.get("mean")), fm(cd.get("p_ctrl_ge_actual")),
            fm(a["mfe_minus_mae"]), fm(a["target_reach"])))
    m2 = rep["M2"]
    L_ += ["", "## M2 (confluence increment): edge(overlap) - edge(no overlap)", "",
           "n/a" if not m2 else "diff = %s, 95%% CI [%s, %s], p(diff<=0) = %s" % (fm(m2["diff"]), fm(m2["lo"]), fm(m2["hi"]), fm(m2["p_le_0"]))]
    if mode == "confirm":
        ce = rep["M1_all_W1_MN_ge3.5"].get("ctrl_edge", {})
        P_ = {"M1": ce.get("p_ctrl_ge_actual", 1.0), "M2": m2["p_le_0"] if m2 else 1.0,
              "M3": ce.get("p_ctrl_le_actual", 1.0), "M4": m2["p_ge_0"] if m2 else 1.0}
        ps = sorted(P_.items(), key=lambda kv: kv[1])
        res, ok = {}, True
        for i, (k, p) in enumerate(ps):
            thr = 0.05 / (len(ps) - i)
            ok = ok and p <= thr
            res[k] = {"p": p, "holm_threshold": thr, "reject_H0": ok}
        rep["holm"] = res
        L_ += ["", "## Holm (alpha 0.05) over M1-M4", "",
               "M1: high-timeframe reaction > control; M2: confluence increment > 0; M3: edge BELOW control (continuation through zone); M4: confluence increment < 0.", ""]
        L_ += ["- %s: p=%s threshold=%s reject=%s" % (k, fm(v["p"], 4), fm(v["holm_threshold"], 4), v["reject_H0"]) for k, v in sorted(res.items())]
        with open("results/event/event_v2_%s.json" % mode, "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1, default=str)
    with open("results/event/event_v2_%s.md" % mode, "w", encoding="utf-8") as f:
        f.write("\n".join(L_) + "\n")
    print("done", len(D1e), len(WMe), flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sealed")
