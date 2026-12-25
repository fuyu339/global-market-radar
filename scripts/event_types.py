"""Location types 2-7 on D1 (registry v3).  python -u scripts/event_types.py sealed|confirm"""
import bisect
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
import event_study_v2 as V2
import p05_count as P

K, WIN, MIN_GAP, NSIM = S1.K, 60, 5, 1000
TYPES = ["T2_role_reversal", "T3_trendline", "T4_density", "T5_impulse_origin", "T7_gap"]


def overlap(L_, H_, lo, up):
    return L_ <= up and H_ >= lo


def raw_events(iid, tick, O, H, L, C, atr, zones, zones_at, n_limit):
    """Return {type: [(t, d, extra)]} before min-gap filtering. Only data up to bar t is used."""
    out = {k: [] for k in TYPES}
    hi_t = n_limit - K - 2
    # ---- T2 role reversal
    for zi, z in enumerate(zones):
        inv = next((t for t in sorted(z["sb"]) if z["sb"][t] == "INVALID"), None)
        if inv is None:
            continue
        for t in range(inv + 1, min(inv + WIN, hi_t) + 1):
            if not overlap(L[t], H[t], z["lo"], z["up"]):
                continue
            if z["kind"] == "R" and C[t - 1] > z["up"]:
                if C[t] > z["lo"] - z["Bb"]:
                    out["T2_role_reversal"].append((t, 1, {}))
                break
            if z["kind"] == "S" and C[t - 1] < z["lo"]:
                if C[t] < z["up"] + z["Bb"]:
                    out["T2_role_reversal"].append((t, -1, {}))
                break
    # ---- T3 trendlines
    N = len(C)
    hp = [i for i in range(2, N - 2) if H[i] >= H[i - 1] and H[i] > H[i - 2] and H[i] > H[i + 1] and H[i] > H[i + 2]]
    lp = [i for i in range(2, N - 2) if L[i] <= L[i - 1] and L[i] < L[i - 2] and L[i] < L[i + 1] and L[i] < L[i + 2]]
    for piv, price, kind in ((lp, L, "S"), (hp, H, "R")):
        for a, b in zip(piv, piv[1:]):
            gap = b - a
            if gap < 5 or gap > 120:
                continue
            if kind == "S" and not price[b] > price[a]:
                continue
            if kind == "R" and not price[b] < price[a]:
                continue
            ac = atr[b + 2] if b + 2 < N else None
            if not ac:
                continue
            slope = (price[b] - price[a]) / gap
            for t in range(b + 3, min(b + 120, hi_t) + 1):
                v = price[a] + slope * (t - a)
                vprev = price[a] + slope * (t - 1 - a)
                if (kind == "S" and C[t] <= v - 0.5 * ac) or (kind == "R" and C[t] >= v + 0.5 * ac):
                    break
                Bb = max(tick, 0.1 * ac)
                if kind == "S" and L[t] <= v + 0.25 * ac and C[t - 1] >= vprev and C[t] >= v - Bb:
                    out["T3_trendline"].append((t, 1, {})); break
                if kind == "R" and H[t] >= v - 0.25 * ac and C[t - 1] <= vprev and C[t] <= v + Bb:
                    out["T3_trendline"].append((t, -1, {})); break
    # ---- T4 density zones
    active = []          # (lo, up, t_c)
    for tc in range(max(E.WARM, 21), hi_t):
        ap = atr[tc - 1]
        if not ap:
            continue
        bw = 0.25 * ap
        cnt = collections.Counter(int(C[i] // bw) for i in range(tc - 20, tc))
        best = None
        for b0 in sorted(cnt):
            tot, nb = 0, 0
            for b in range(b0, b0 + 4):
                tot += cnt.get(b, 0); nb += 1
                if tot >= 6:
                    if best is None or tot > best[0]:
                        best = (tot, b0, nb)
                    break
        if best is None:
            continue
        lo, up = best[1] * bw, (best[1] + best[2]) * bw
        if any(overlap_frac(lo, up, a_lo, a_up) > 0.5 and tc - a_t <= WIN for a_lo, a_up, a_t in active):
            continue
        active.append((lo, up, tc))
        Bb = max(tick, 0.1 * ap)
        for t in range(tc + 1, min(tc + WIN, hi_t) + 1):
            if overlap(L[t], H[t], lo, up) and (C[t - 1] > up or C[t - 1] < lo):
                if C[t - 1] > up and C[t] > lo - Bb:
                    out["T4_density"].append((t, 1, {}))
                elif C[t - 1] < lo and C[t] < up + Bb:
                    out["T4_density"].append((t, -1, {}))
                break
    # ---- T5 impulse origin
    j, run_dir, run_len = 1, 0, 0
    for t in range(1, N - 1):
        d = 1 if C[t] > C[t - 1] else (-1 if C[t] < C[t - 1] else 0)
        if d != 0 and d == run_dir:
            run_len += 1
            continue
        # the run (ending at t-1) is broken at t
        if run_len >= 3 and t - 1 >= 1:
            e = t - 1
            s = e - run_len + 1
            a0 = atr[s - 1] if s - 1 >= 0 else None
            if a0 and (C[e] - C[s - 1]) * run_dir >= 1.5 * a0:
                lo, up = L[s - 1], H[s - 1]
                Bb = max(tick, 0.1 * a0)
                for u in range(t + 1, min(t + WIN, hi_t) + 1):
                    if overlap(L[u], H[u], lo, up):
                        if run_dir == 1 and C[u] > lo - Bb:
                            out["T5_impulse_origin"].append((u, 1, {}))
                        elif run_dir == -1 and C[u] < up + Bb:
                            out["T5_impulse_origin"].append((u, -1, {}))
                        break
        run_dir, run_len = d, (1 if d != 0 else 0)
    # ---- T7 gaps
    for t0 in range(1, N - 1):
        a0 = atr[t0 - 1]
        if not a0:
            continue
        if L[t0] - H[t0 - 1] >= 0.5 * a0:
            lo, up, d = H[t0 - 1], L[t0], 1
        elif L[t0 - 1] - H[t0] >= 0.5 * a0:
            lo, up, d = H[t0], L[t0 - 1], -1
        else:
            continue
        Bb = max(tick, 0.1 * a0)
        for t in range(t0 + 1, min(t0 + WIN, hi_t) + 1):
            if overlap(L[t], H[t], lo, up):
                if (d == 1 and C[t] > lo - Bb) or (d == -1 and C[t] < up + Bb):
                    out["T7_gap"].append((t, d, {}))
                break
    return out


def overlap_frac(lo1, up1, lo2, up2):
    lo, up = max(lo1, lo2), min(up1, up2)
    if up <= lo:
        return 0.0
    return (up - lo) / max(min(up1 - lo1, up2 - lo2), 1e-12)


def fib_flag(t, ap, zlo, zup, hp_conf, lp_conf, hp_idx, lp_idx, H, L):
    """Any retracement level of the latest confirmed swing leg within 0.25 ATR of the zone."""
    ih = bisect.bisect_right(hp_conf, t - 1) - 1
    il = bisect.bisect_right(lp_conf, t - 1) - 1
    if ih < 0 or il < 0:
        return False
    ph, pl = hp_idx[ih], lp_idx[il]
    leg = H[ph] - L[pl]
    if leg < 2 * ap:
        return False
    for f in (0.382, 0.5, 0.618, 0.786):
        lvl = (H[ph] - f * leg) if ph > pl else (L[pl] + f * leg)
        if zlo - 0.25 * ap <= lvl <= zup + 0.25 * ap:
            return True
    return False


def collect_types(iid, cls, tick, dates, O, H, L, C, n_limit):
    atr = P.atr_series(H, L, C)
    zones, zones_at = P.build_zones(H, L, C, atr, tick)
    adx, _, _ = E.adx_series(H, L, C)
    raw = raw_events(iid, tick, O, H, L, C, atr, zones, zones_at, n_limit)
    N = len(C)
    hp = [i for i in range(2, N - 2) if H[i] >= H[i - 1] and H[i] > H[i - 2] and H[i] > H[i + 1] and H[i] > H[i + 2]]
    lp = [i for i in range(2, N - 2) if L[i] <= L[i - 1] and L[i] < L[i - 2] and L[i] < L[i + 1] and L[i] < L[i + 2]]
    hp_conf, lp_conf = [i + 2 for i in hp], [i + 2 for i in lp]
    events, ctrl = collections.defaultdict(list), collections.defaultdict(list)
    last = {}
    def base(t, d, typ, extra=None):
        ap = atr[t - 1]
        o = S1.outcome(d, C[t], ap, H, L, C, t, None)
        o["inv"] = False
        o.update({"iid": iid, "cls": cls, "type": typ, "kind": "S" if d == 1 else "R", "year": dates[t].year,
                  "date": dates[t], "adx": adx[t], "grp": P.GROUP[iid], "ym": dates[t].strftime("%Y-%m")})
        if extra:
            o.update(extra)
        return o
    for typ, lst in raw.items():
        for (t, d, ex) in sorted(lst):
            if t < E.WARM or t > n_limit - K - 2 or not atr[t - 1]:
                continue
            if (typ, d) in last and t - last[(typ, d)] < MIN_GAP:
                continue
            last[(typ, d)] = t
            events[typ].append(base(t, d, typ, ex))
    # D1 zone first touches with a Fibonacci-confluence flag (T6)
    seen, lastd = set(), {}
    for t in range(E.WARM, n_limit - K - 1):
        ap = atr[t - 1]
        if not ap or ap <= 0:
            continue
        for d in (1, -1):
            ctrl[(iid, dates[t].year)].append(S1.outcome(d, C[t], ap, H, L, C, t, None))
        cand = [zi for zi in zones_at.get(t, []) if zi not in seen and zones[zi]["sb"].get(t) == "INTACT"
                and overlap(L[t], H[t], zones[zi]["lo"], zones[zi]["up"])]
        for zi in cand:
            seen.add(zi)
        for d, kind in ((1, "S"), (-1, "R")):
            zs = [zones[zi] for zi in cand if zones[zi]["kind"] == kind]
            if not zs:
                continue
            z = max(zs, key=lambda q: q["up"]) if d == 1 else min(zs, key=lambda q: q["lo"])
            if (d == 1 and C[t] <= z["lo"] - z["Bb"]) or (d == -1 and C[t] >= z["up"] + z["Bb"]):
                continue
            if (iid, d) in lastd and t - lastd[(iid, d)] < MIN_GAP:
                continue
            lastd[(iid, d)] = t
            events["D1_zone"].append(base(t, d, "D1_zone", {"fib": fib_flag(t, ap, z["lo"], z["up"], hp_conf, lp_conf, hp, lp, H, L)}))
    return events, ctrl


def main(mode):
    if mode == "confirm" and not os.path.exists("config/frozen_event_types_v3.yaml"):
        print("REFUSING: config/frozen_event_types_v3.yaml missing"); sys.exit(2)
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
    allev, ctrl = collections.defaultdict(list), collections.defaultdict(list)
    for iid, (cls, tick, dates, O, H, L, C) in data.items():
        for (s0, s1) in R.segments(dates):
            dd, oo, hh, ll, cc = dates[s0:s1 + 1], O[s0:s1 + 1], H[s0:s1 + 1], L[s0:s1 + 1], C[s0:s1 + 1]
            n_limit = sum(1 for d in dd if d <= b2) if mode == "sealed" else len(dd)
            if n_limit < E.WARM + 30:
                continue
            ev, ct = collect_types(iid, cls, tick, dd, oo, hh, ll, cc, n_limit)
            for k, v in ev.items():
                allev[k] += v
            for k, v in ct.items():
                ctrl[k] += v
    keep = (lambda e: e["date"] <= b2) if mode == "sealed" else (lambda e: e["date"] > b2)
    for k in list(allev):
        allev[k] = [e for e in allev[k] if keep(e)]
    rnd = random.Random(8)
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
        cl = len({(e["grp"], e["ym"]) for e in evs}); m = a["N"] / cl
        a["N_eff"] = round(min(cl, a["N"] / (1 + (m - 1) * 0.3)), 1); a["label"] = label
        if a["N"] >= 30:
            for metric in ("edge", "dir_acc"):
                sims = control_sims(evs, metric)
                a["ctrl_" + metric] = {"mean": sum(sims) / len(sims), "p95": sims[int(0.95 * len(sims)) - 1],
                                       "p_ctrl_ge_actual": sum(1 for s in sims if s >= a[metric]) / len(sims)}
        return a
    rep = {"mode": mode, "run_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
           "split": {"train_end": b1.isoformat(), "valid_end": b2.isoformat()}, "types": {}}
    for typ in TYPES:
        rep["types"][typ] = block(allev[typ], typ)
        rep["types"][typ + "|support"] = block([e for e in allev[typ] if e["kind"] == "S"], typ + " support/long")
        rep["types"][typ + "|resist"] = block([e for e in allev[typ] if e["kind"] == "R"], typ + " resistance/short")
    fib = [e for e in allev["D1_zone"] if e["fib"]]
    nofib = [e for e in allev["D1_zone"] if not e["fib"]]
    rep["T6_fib"] = block(fib, "D1 zone touches WITH fib confluence")
    rep["T6_nofib"] = block(nofib, "D1 zone touches WITHOUT fib confluence")
    rep["T6_diff"] = V2.cluster_boot_diff(fib, nofib)
    os.makedirs("results/event", exist_ok=True)
    fm = lambda x, p=3: "-" if x is None else "%.*f" % (p, x)
    L_ = ["# Location types 2-7 on D1 (%s)" % mode, "", "Run at (UTC): " + rep["run_at_utc"],
          "Split: train <= %s, valid <= %s%s" % (b1, b2, " | CONFIRMATION RUN" if mode == "confirm" else " | development"),
          "edge = P(+1 ATR first) - P(-1 ATR first) over %d D1 bars. Control: random bars, same instrument/year." % K, "",
          "| Type | N | N_eff | edge | ctrl edge (p95) | p(ctrl>=) | dir.acc | ctrl | p | MFE-MAE |", "|---|---|---|---|---|---|---|---|---|---|"]
    for k, a in rep["types"].items():
        if not a.get("N"):
            L_.append("| %s | 0 |" % a["label"]); continue
        ce, cd = a.get("ctrl_edge", {}), a.get("ctrl_dir_acc", {})
        L_.append("| %s | %s | %s | %s | %s (%s) | %s | %s | %s | %s | %s |" % (
            a["label"], a["N"], a["N_eff"], fm(a["edge"]), fm(ce.get("mean")), fm(ce.get("p95")),
            fm(ce.get("p_ctrl_ge_actual")), fm(a["dir_acc"]), fm(cd.get("mean")), fm(cd.get("p_ctrl_ge_actual")), fm(a["mfe_minus_mae"])))
    for a in (rep["T6_fib"], rep["T6_nofib"]):
        if a.get("N"):
            L_.append("| %s | %s | %s | %s | | | %s | | | %s |" % (a["label"], a["N"], a["N_eff"], fm(a["edge"]), fm(a["dir_acc"]), fm(a["mfe_minus_mae"])))
    t6 = rep["T6_diff"]
    L_ += ["", "## T6 Fibonacci confluence increment: edge(with) - edge(without)", "",
           "n/a" if not t6 else "diff = %s, 95%% CI [%s, %s], p(diff<=0) = %s" % (fm(t6["diff"]), fm(t6["lo"]), fm(t6["hi"]), fm(t6["p_le_0"]))]
    if mode == "confirm":
        P_ = {}
        for typ in TYPES:
            a = rep["types"][typ]
            P_[typ] = a.get("ctrl_edge", {}).get("p_ctrl_ge_actual", 1.0) if a.get("N_eff", 0) >= 30 else 1.0
        P_["T6"] = t6["p_le_0"] if (t6 and rep["T6_fib"].get("N_eff", 0) >= 30 and rep["T6_nofib"].get("N_eff", 0) >= 30) else 1.0
        ps = sorted(P_.items(), key=lambda kv: kv[1])
        res, ok = {}, True
        for i, (k, p) in enumerate(ps):
            thr = 0.05 / (len(ps) - i); ok = ok and p <= thr
            res[k] = {"p": p, "holm_threshold": thr, "reject_H0": ok,
                      "N_eff": rep["types"][k]["N_eff"] if k in rep["types"] and rep["types"][k].get("N") else None}
        rep["holm"] = res
        L_ += ["", "## Holm (alpha 0.05) over six tests (N_eff < 30 counts as p = 1)", ""] + [
            "- %s: p=%s threshold=%s N_eff=%s reject=%s" % (k, fm(v["p"], 4), fm(v["holm_threshold"], 4), v["N_eff"], v["reject_H0"]) for k, v in sorted(res.items())]
    with open("results/event/event_types_%s.json" % mode, "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1, default=str)
    with open("results/event/event_types_%s.md" % mode, "w", encoding="utf-8") as f:
        f.write("\n".join(L_) + "\n")
    print("done", {k: len(v) for k, v in allev.items()}, flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sealed")
