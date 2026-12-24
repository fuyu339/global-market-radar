"""Key-level reaction study (independent of entry/exit mechanics).
Unit = FIRST touch of an INTACT zone. Outcome measured on the next K bars from the touch bar's close.
Control = random bars (same instrument and year), random direction.
Usage: python -u scripts/event_study.py sealed|confirm
sealed : train+valid only.  confirm: OOS segment, needs config/frozen_event_study.yaml."""
import collections
import datetime as dt
import json
import os
import random
import sqlite3
import sys

import bt_engine as E
import bt_run as R
import p05_count as P

K = 10
DIR_BARS = 5
NSIM = 1000
MIN_GAP = 5


def outcome(d, c0, ap, H, L, C, t, tgt):
    fav_first, mfe, mae, hit = None, 0.0, 0.0, False
    for j in range(t + 1, t + K + 1):
        f = (H[j] - c0) / ap if d == 1 else (c0 - L[j]) / ap
        a = (c0 - L[j]) / ap if d == 1 else (H[j] - c0) / ap
        mfe, mae = max(mfe, f), max(mae, a)
        if fav_first is None:
            if a >= 1:
                fav_first = 0
            elif f >= 1:
                fav_first = 1
        if tgt is not None and not hit and ((H[j] >= tgt) if d == 1 else (L[j] <= tgt)):
            hit = True
    dacc = 1 if d * (C[t + DIR_BARS] - c0) > 0 else 0
    return {"ff": fav_first, "mfe": mfe, "mae": mae, "dacc": dacc, "hit": hit, "has_t": tgt is not None}


def agg(items):
    n = len(items)
    if n == 0:
        return {"N": 0}
    pf = sum(1 for x in items if x["ff"] == 1) / n
    pa = sum(1 for x in items if x["ff"] == 0) / n
    tg = [x for x in items if x["has_t"]]
    return {"N": n, "p_fav_first": pf, "p_adv_first": pa, "p_neither": 1 - pf - pa, "edge": pf - pa,
            "mfe": sum(x["mfe"] for x in items) / n, "mae": sum(x["mae"] for x in items) / n,
            "mfe_minus_mae": sum(x["mfe"] - x["mae"] for x in items) / n,
            "dir_acc": sum(x["dacc"] for x in items) / n,
            "target_reach": (sum(1 for x in tg if x["hit"]) / len(tg)) if tg else None, "N_target": len(tg),
            "zone_invalid_rate": sum(1 for x in items if x.get("inv")) / n if "inv" in items[0] else None}


def collect(iid, cls, tick, dates, O, H, L, C, n_limit):
    atr = P.atr_series(H, L, C)
    zones, zones_at = P.build_zones(H, L, C, atr, tick)
    adx, pdi, mdi = E.adx_series(H, L, C)
    events, ctrl = [], collections.defaultdict(list)
    seen, last_kept = set(), {}
    for t in range(E.WARM, n_limit - K - 1):
        ap = atr[t - 1]
        if not ap or ap <= 0:
            continue
        c0 = C[t]
        for d in (1, -1):                       # controls: every bar, both directions
            tgt = P.target_for(zones, zones_at, t, "L" if d == 1 else "S", c0, ap, tick)
            ctrl[(iid, dates[t].year)].append(outcome(d, c0, ap, H, L, C, t, tgt))
        cand = []
        for zi in zones_at.get(t, []):
            z = zones[zi]
            if zi in seen or z["sb"].get(t) != "INTACT":
                continue
            if not (L[t] <= z["up"] and H[t] >= z["lo"]):
                continue
            cand.append(zi)
        if not cand:
            continue
        for zi in cand:
            seen.add(zi)
        # one event per bar and direction: the zone whose edge is nearest to the close
        for d, kind in ((1, "S"), (-1, "R")):
            zs = [zones[zi] for zi in cand if zones[zi]["kind"] == kind]
            if not zs:
                continue
            z = max(zs, key=lambda q: q["up"]) if d == 1 else min(zs, key=lambda q: q["lo"])
            if (d == 1 and C[t] <= z["lo"] - z["Bb"]) or (d == -1 and C[t] >= z["up"] + z["Bb"]):
                continue
            if (iid, d) in last_kept and t - last_kept[(iid, d)] < MIN_GAP:
                continue
            last_kept[(iid, d)] = t
            tgt = P.target_for(zones, zones_at, t, "L" if d == 1 else "S", c0, ap, tick)
            o = outcome(d, c0, ap, H, L, C, t, tgt)
            o["inv"] = any(z["sb"].get(j) == "INVALID" for j in range(t + 1, t + K + 2))
            o.update({"iid": iid, "cls": cls, "kind": kind, "year": dates[t].year, "date": dates[t],
                      "width": (z["up"] - z["lo"]) / ap, "age": t - z["b"], "adx": adx[t],
                      "grp": P.GROUP[iid], "ym": dates[t].strftime("%Y-%m")})
            events.append(o)
    return events, ctrl


def main(mode):
    if mode == "confirm" and not os.path.exists("config/frozen_event_study.yaml"):
        print("REFUSING: config/frozen_event_study.yaml missing")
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
    events, ctrl = [], collections.defaultdict(list)
    for iid, (cls, tick, dates, O, H, L, C) in data.items():
        for (s0, s1) in R.segments(dates):
            dd, oo, hh, ll, cc = dates[s0:s1 + 1], O[s0:s1 + 1], H[s0:s1 + 1], L[s0:s1 + 1], C[s0:s1 + 1]
            n_limit = sum(1 for d in dd if d <= b2) if mode == "sealed" else len(dd)
            if n_limit < E.WARM + 30:
                continue
            ev, ct = collect(iid, cls, tick, dd, oo, hh, ll, cc, n_limit)
            events += ev
            for k, v in ct.items():
                ctrl[k] += v
    def in_period(d):
        return d <= b2 if mode == "sealed" else d > b2
    events = [e for e in events if in_period(e["date"])]
    if mode == "confirm":
        ctrl = {k: [x for x in v] for k, v in ctrl.items()}   # control pool restricted below by year only
    rnd = random.Random(2024)

    def control_sims(evs, metric):
        cnt = collections.Counter((e["iid"], e["year"]) for e in evs)
        pools = {k: ctrl.get(k, []) for k in cnt}
        out = []
        for _ in range(NSIM):
            sample = []
            for k, n in cnt.items():
                pool = pools[k]
                if pool:
                    sample += [pool[rnd.randrange(len(pool))] for _ in range(n)]
            a = agg(sample)
            out.append(a[metric])
        return sorted(out)

    def block(evs, label, with_control=True):
        a = agg(evs)
        if a["N"] == 0:
            return {"label": label, "N": 0}
        cl = len({(e["grp"], e["ym"]) for e in evs})
        m = a["N"] / cl
        a["N_eff"] = round(min(cl, a["N"] / (1 + (m - 1) * 0.3)), 1)
        a["label"] = label
        if with_control and a["N"] >= 30:
            for metric in ("edge", "dir_acc", "mfe_minus_mae"):
                sims = control_sims(evs, metric)
                a["ctrl_" + metric] = {"mean": sum(sims) / len(sims),
                                       "p95": sims[int(0.95 * len(sims)) - 1],
                                       "p_ctrl_ge_actual": sum(1 for s in sims if s >= a[metric]) / len(sims)}
        return a
    rep = {"mode": mode, "run_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
           "split": {"train_end": b1.isoformat(), "valid_end": b2.isoformat()}, "K": K,
           "overall": block(events, "all events"), "groups": []}
    for label, fn in (("support (up)", lambda e: e["kind"] == "S"), ("resistance (down)", lambda e: e["kind"] == "R"),
                      ("FX", lambda e: e["cls"] == "FX"), ("Gold", lambda e: e["cls"] == "METAL"), ("ETF", lambda e: e["cls"] == "ETF"),
                      ("ADX>=25", lambda e: e["adx"] is not None and e["adx"] >= 25),
                      ("ADX<25", lambda e: e["adx"] is not None and e["adx"] < 25)):
        rep["groups"].append(block([e for e in events if fn(e)], label))
    if events:
        ws = sorted(e["width"] for e in events); ag = sorted(e["age"] for e in events)
        w1, w2 = ws[len(ws) // 3], ws[2 * len(ws) // 3]
        a1, a2 = ag[len(ag) // 3], ag[2 * len(ag) // 3]
        for label, fn in ((f"narrow zone (<= {w1:.2f} ATR)", lambda e: e["width"] <= w1),
                          (f"wide zone (> {w2:.2f} ATR)", lambda e: e["width"] > w2),
                          (f"young zone (<= {a1} bars)", lambda e: e["age"] <= a1),
                          (f"old zone (> {a2} bars)", lambda e: e["age"] > a2)):
            rep["groups"].append(block([e for e in events if fn(e)], label))
    os.makedirs("results/event", exist_ok=True)
    with open("results/event/event_%s.json" % mode, "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1, default=str)
    def fm(x, p=3):
        return "-" if x is None else "%.*f" % (p, x)
    L_ = ["# Key-level reaction study (%s)" % mode, "", "Run at (UTC): " + rep["run_at_utc"],
          "Window: first touch of an INTACT horizontal zone; outcomes over the next %d bars; ATR20 units." % K,
          "edge = P(+1 ATR first) - P(-1 ATR first); 0 under a symmetric random walk. Control = random bars, same instrument/year, random direction (1000 sims).",
          "Subgroups are EXPLORATORY (no multiple-testing correction).", "",
          "| Group | N | N_eff | P(fav first) | P(adv first) | edge | ctrl edge (p95) | p(ctrl>=) | MFE-MAE | ctrl | p | dir.acc 5b | ctrl | p | target reach (N) | zone invalid |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for a in [rep["overall"]] + rep["groups"]:
        if a.get("N", 0) == 0:
            L_.append("| %s | 0 |" % a["label"]); continue
        ce, cm, cd = a.get("ctrl_edge", {}), a.get("ctrl_mfe_minus_mae", {}), a.get("ctrl_dir_acc", {})
        L_.append("| {} | {} | {} | {} | {} | {} | {} ({}) | {} | {} | {} | {} | {} | {} | {} | {} ({}) | {} |".format(
            a["label"], a["N"], a["N_eff"], fm(a["p_fav_first"]), fm(a["p_adv_first"]), fm(a["edge"]),
            fm(ce.get("mean")), fm(ce.get("p95")), fm(ce.get("p_ctrl_ge_actual")), fm(a["mfe_minus_mae"]),
            fm(cm.get("mean")), fm(cm.get("p_ctrl_ge_actual")), fm(a["dir_acc"]), fm(cd.get("mean")),
            fm(cd.get("p_ctrl_ge_actual")), fm(a["target_reach"]), a["N_target"], fm(a["zone_invalid_rate"])))
    with open("results/event/event_%s.md" % mode, "w", encoding="utf-8") as f:
        f.write("\n".join(L_) + "\n")
    print("done", len(events), "events", flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sealed")
