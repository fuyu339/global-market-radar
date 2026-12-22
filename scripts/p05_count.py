"""P0.5 signal-count rehearsal (spec v4.2-V 1.1, chapter 05).
Counts how many signals survive each funnel stage for PA0 / GR0 / GB0 on the research
snapshot. It does NOT compute profit, win rate, net R or any equity curve.
Fills are estimated only from order-trigger geometry (next 3 bars), never from outcomes.
Run: python -u scripts/p05_count.py"""
import collections
import datetime as dt
import json
import os
import sqlite3

DB = "cache/data/radar.db"
OUT = "results/p05"
WARM = 250
MIN_GAP = 5      # de-dup: min bars between counted fills (same strategy+direction)
PIP = {"EURUSD": 1e-4, "GBPUSD": 1e-4, "AUDUSD": 1e-4, "EURGBP": 1e-4, "USDJPY": 1e-2}
COST_PIPS = {"EURUSD": 2, "GBPUSD": 2, "AUDUSD": 2, "USDJPY": 2, "EURGBP": 4}
GROUP = {"EURUSD": "FX_USD", "GBPUSD": "FX_USD", "AUDUSD": "FX_USD", "USDJPY": "FX_USD",
         "EURGBP": "FX_USD", "XAUUSD": "GOLD", "510300": "ETF_WIDE", "159915": "ETF_WIDE",
         "512480": "ETF_IND", "513100": "ETF_CROSS"}
RHO = 0.3        # conservative intra-cluster correlation for method B


def cost(iid, entry):
    if iid in COST_PIPS:
        return COST_PIPS[iid] * PIP[iid]
    if iid == "XAUUSD":
        return 0.0005 * entry
    return 0.001 * entry


def load(con, iid, cls):
    cols = "adj_open,adj_high,adj_low,adj_close" if cls == "ETF" else "open,high,low,close"
    rows = con.execute("SELECT date,%s FROM clean_bars WHERE instrument=? ORDER BY date" % cols,
                       (iid,)).fetchall()
    rows = [r for r in rows if None not in r]
    return ([dt.date.fromisoformat(r[0]) for r in rows], [r[1] for r in rows],
            [r[2] for r in rows], [r[3] for r in rows], [r[4] for r in rows])


def atr_series(H, L, C):
    n = len(C)
    tr = [H[0] - L[0]] + [max(H[i] - L[i], abs(H[i] - C[i - 1]), abs(L[i] - C[i - 1]))
                          for i in range(1, n)]
    atr = [None] * n
    for k in range(19, n):
        atr[k] = sum(tr[k - 19:k + 1]) / 20.0
    return atr


def build_zones(H, L, C, atr, tick):
    n = len(C)
    hp = [i for i in range(2, n - 2) if H[i] >= H[i - 1] and H[i] > H[i - 2]
          and H[i] > H[i + 1] and H[i] > H[i + 2]]
    lp = [i for i in range(2, n - 2) if L[i] <= L[i - 1] and L[i] < L[i - 2]
          and L[i] < L[i + 1] and L[i] < L[i + 2]]
    zones = []
    for kind, piv, price in (("R", hp, H), ("S", lp, L)):
        for bi, b in enumerate(piv):
            k = b + 2
            if k >= n or atr[k] is None:
                continue
            ac = atr[k]
            for a in reversed(piv[:bi]):
                if b - a > 119:
                    break
                if b - a < 5 or abs(price[a] - price[b]) > 0.5 * ac:
                    continue
                lo = min(price[a], price[b]) - 0.1 * ac
                up = max(price[a], price[b]) + 0.1 * ac
                if up - lo > ac:
                    continue
                zones.append({"kind": kind, "lo": lo, "up": up, "ac": ac, "a": a, "b": b,
                              "start": b + 3, "end": min(a + 119, n - 1)})
    zones_at = collections.defaultdict(list)
    for zi, z in enumerate(zones):
        Bb, Ib = max(tick, 0.1 * z["ac"]), 0.5 * z["ac"]
        st, sb = "INTACT", {}
        for t in range(z["b"] + 1, z["end"] + 1):
            if t >= z["start"]:
                sb[t] = st
                zones_at[t].append(zi)
            if st == "INVALID":
                continue
            c = C[t]
            if z["kind"] == "R":
                st = "INVALID" if c >= z["up"] + Ib else ("BROKEN" if c >= z["up"] + Bb else "INTACT")
            else:
                st = "INVALID" if c <= z["lo"] - Ib else ("BROKEN" if c <= z["lo"] - Bb else "INTACT")
        z["sb"] = sb
        z["Bb"] = Bb
    return zones, zones_at


def target_for(zones, zones_at, t, direction, entry, ap, tick, exclude=None):
    best = None
    for zi in zones_at.get(t, []):
        if zi == exclude:
            continue
        z = zones[zi]
        if z["sb"].get(t) not in ("INTACT", "BROKEN"):
            continue
        if direction == "L" and z["kind"] == "R" and z["lo"] > entry:
            if best is None or z["lo"] < best:
                best = z["lo"]
        if direction == "S" and z["kind"] == "S" and z["up"] < entry:
            if best is None or z["up"] > best:
                best = z["up"]
    if best is None:
        return None
    buf = max(tick, 0.05 * ap)
    if direction == "L":
        tgt = best - buf
        return tgt if tgt > entry and tgt - entry <= 4 * ap else None
    tgt = best + buf
    return tgt if tgt < entry and entry - tgt <= 4 * ap else None


def rr_net(iid, direction, entry, stop, target):
    c = cost(iid, entry)
    g = abs(target - entry)
    d = abs(entry - stop)
    if d + c <= 0:
        return None
    return (g - c) / (d + c)


def pin(O, H, L, C, t, d):
    f = H[t] - L[t]
    if f <= 0:
        return False
    upper, lower = H[t] - max(O[t], C[t]), min(O[t], C[t]) - L[t]
    return (lower > 2 * f / 3 and upper <= 0.2 * f) if d == "L" else \
           (upper > 2 * f / 3 and lower <= 0.2 * f)


def eng(O, H, L, C, t, d):
    if t < 1:
        return False
    if d == "L":
        return (C[t - 1] < O[t - 1] and C[t] > O[t] and O[t] <= C[t - 1] and C[t] >= O[t - 1]
                and (O[t] < C[t - 1] or C[t] > O[t - 1]))
    return (C[t - 1] > O[t - 1] and C[t] < O[t] and O[t] >= C[t - 1] and C[t] <= O[t - 1]
            and (O[t] > C[t - 1] or C[t] < O[t - 1]))


def dedup(events):
    out, last = [], {}
    for (t, d) in sorted(events):
        if d in last and t - last[d] < MIN_GAP:
            continue
        last[d] = t
        out.append((t, d))
    return out


def run_instrument(iid, cls, tick, dates, O, H, L, C):
    n = len(C)
    atr = atr_series(H, L, C)
    zones, zones_at = build_zones(H, L, C, atr, tick)
    F = {"PA0": collections.OrderedDict(), "GR0": collections.OrderedDict(),
         "GB0": collections.OrderedDict()}
    for k, names in (("PA0", ["bars", "touch_intact_zone", "pattern", "legal_target",
                              "rr_net_ge_1.5", "order", "fill_in_3_bars"]),
                     ("GR0", ["bars", "touch_intact_zone", "guard_close", "legal_target",
                              "rr_net_ge_1.5", "fill"]),
                     ("GB0", ["breakout_events", "retest_in_6_bars", "legal_target",
                              "rr_net_ge_1.5", "fill"])):
        for nm in names:
            F[k][nm] = 0
    extra = collections.Counter()
    fills = {"PA0": [], "GR0": [], "GB0": []}
    first = WARM
    last = n - 5
    nb = max(0, last - first + 1)
    F["PA0"]["bars"] = F["GR0"]["bars"] = nb
    for t in range(first, last + 1):
        ap = atr[t - 1]
        if ap is None or ap <= 0:
            continue
        buf = max(tick, 0.1 * ap)
        for d in ("L", "S"):
            need = "S" if d == "L" else "R"
            cands = []
            for zi in zones_at.get(t, []):
                z = zones[zi]
                if z["kind"] != need or z["sb"].get(t) != "INTACT":
                    continue
                if not (L[t] <= z["up"] and H[t] >= z["lo"]):
                    continue
                if d == "L" and C[t] <= z["lo"] - z["Bb"]:
                    continue
                if d == "S" and C[t] >= z["up"] + z["Bb"]:
                    continue
                cands.append(z)
            if not cands:
                continue
            z = max(cands, key=lambda q: q["up"]) if d == "L" else min(cands, key=lambda q: q["lo"])
            # ---- PA0
            F["PA0"]["touch_intact_zone"] += 1
            p_pin, p_eng = pin(O, H, L, C, t, d), eng(O, H, L, C, t, d)
            if p_pin or p_eng:
                F["PA0"]["pattern"] += 1
                extra["PA0_pin_only" if p_pin and not p_eng else
                      "PA0_eng_only" if p_eng and not p_pin else "PA0_both"] += 1
                if p_pin:
                    hs, ls = H[t], L[t]
                else:
                    hs, ls = max(H[t - 1], H[t]), min(L[t - 1], L[t])
                entry = hs + tick if d == "L" else ls - tick
                stop = min(ls, z["lo"]) - buf if d == "L" else max(hs, z["up"]) + buf
                tgt = target_for(zones, zones_at, t, d, entry, ap, tick)
                ok_order = (stop < entry) if d == "L" else (stop > entry)
                if tgt is None:
                    extra["PA0_no_target"] += 1
                elif ok_order:
                    F["PA0"]["legal_target"] += 1
                    rr = rr_net(iid, d, entry, stop, tgt)
                    if rr is not None and rr >= 1.5:
                        F["PA0"]["rr_net_ge_1.5"] += 1
                        F["PA0"]["order"] += 1
                        trig = None
                        for k in range(1, 4):
                            if t + k >= n:
                                break
                            hit = H[t + k] >= entry if d == "L" else L[t + k] <= entry
                            if hit:
                                trig = k
                                break
                        if trig is not None:
                            missed = any((H[t + j] >= tgt) if d == "L" else (L[t + j] <= tgt)
                                         for j in range(1, trig))
                            if missed:
                                extra["PA0_missed_before_entry"] += 1
                            else:
                                F["PA0"]["fill_in_3_bars"] += 1
                                fills["PA0"].append((t + trig, d))
            # ---- GR0
            F["GR0"]["touch_intact_zone"] += 1
            guard = (C[t] > O[t] and C[t] > z["up"]) if d == "L" else \
                    (C[t] < O[t] and C[t] < z["lo"])
            if guard:
                F["GR0"]["guard_close"] += 1
                entry = O[t + 1]
                stop = min(z["lo"], L[t]) - buf if d == "L" else max(z["up"], H[t]) + buf
                tgt = target_for(zones, zones_at, t, d, entry, ap, tick)
                legal = tgt is not None and ((stop < entry < tgt) if d == "L" else (tgt < entry < stop))
                if legal:
                    F["GR0"]["legal_target"] += 1
                    rr = rr_net(iid, d, entry, stop, tgt)
                    if rr is not None and rr >= 1.5:
                        F["GR0"]["rr_net_ge_1.5"] += 1
                        F["GR0"]["fill"] += 1
                        fills["GR0"].append((t + 1, d))
        # ---- GB0 breakout events (one per bar per direction)
        for d in ("L", "S"):
            kind = "R" if d == "L" else "S"
            ev = []
            for zi in zones_at.get(t, []):
                z = zones[zi]
                if z["kind"] != kind or z["sb"].get(t) != "INTACT":
                    continue
                if d == "L" and C[t] >= z["up"] + z["Bb"]:
                    ev.append((abs(C[t] - z["up"]), zi))
                if d == "S" and C[t] <= z["lo"] - z["Bb"]:
                    ev.append((abs(C[t] - z["lo"]), zi))
            if not ev:
                continue
            zi = min(ev)[1]
            z = zones[zi]
            F["GB0"]["breakout_events"] += 1
            rt = None
            for k in range(t + 1, min(t + 6, n - 2) + 1):
                if (d == "L" and C[k] < z["lo"]) or (d == "S" and C[k] > z["up"]):
                    break
                if d == "L" and L[k] <= z["up"] and C[k] > O[k] and C[k] > z["up"]:
                    rt = k
                    break
                if d == "S" and H[k] >= z["lo"] and C[k] < O[k] and C[k] < z["lo"]:
                    rt = k
                    break
            if rt is None:
                continue
            F["GB0"]["retest_in_6_bars"] += 1
            apk = atr[rt - 1] or ap
            bufk = max(tick, 0.1 * apk)
            entry = O[rt + 1]
            stop = min(z["lo"], L[rt]) - bufk if d == "L" else max(z["up"], H[rt]) + bufk
            tgt = target_for(zones, zones_at, rt, d, entry, apk, tick, exclude=zi)
            legal = tgt is not None and ((stop < entry < tgt) if d == "L" else (tgt < entry < stop))
            if not legal:
                continue
            F["GB0"]["legal_target"] += 1
            rr = rr_net(iid, d, entry, stop, tgt)
            if rr is not None and rr >= 1.5:
                F["GB0"]["rr_net_ge_1.5"] += 1
                F["GB0"]["fill"] += 1
                fills["GB0"].append((rt + 1, d))
    dd = {k: dedup(v) for k, v in fills.items()}
    return F, extra, dd, {"zones": len(zones), "bars": n}


def neff(items):
    """items: list of (group, 'YYYY-MM'). Returns (N, clusters, neff_A, neff_B, neff)."""
    N = len(items)
    cl = len(set(items))
    if N == 0:
        return 0, 0, 0, 0.0, 0.0
    m = N / cl
    b = N / (1 + (m - 1) * RHO)
    return N, cl, cl, round(b, 1), round(min(cl, b), 1)


def label(rate):
    if rate < 5:
        return "severe shortage (<5/yr)"
    if rate < 10:
        return "few (5-10/yr)"
    if rate < 20:
        return "observable (10-20/yr)"
    if rate <= 40:
        return "useful (20-40/yr)"
    return "good (>40/yr)"


def main():
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    con = sqlite3.connect(DB)
    insts = con.execute("SELECT id,cls,tick FROM instruments").fetchall()
    allres, dated = {}, collections.defaultdict(list)
    spans = []
    for iid, cls, tick in insts:
        dates, O, H, L, C = load(con, iid, cls)
        if len(C) < WARM + 20:
            allres[iid] = {"error": "too few bars (%d)" % len(C)}
            continue
        F, extra, dd, info = run_instrument(iid, cls, tick, dates, O, H, L, C)
        years = (dates[-5] - dates[WARM]).days / 365.25
        allres[iid] = {"funnel": F, "extra": dict(extra), "info": info, "years": round(years, 2),
                       "fills_dedup": {k: len(v) for k, v in dd.items()},
                       "per_year": {k: round(len(v) / years, 2) for k, v in dd.items()}}
        for k, v in dd.items():
            for (t, d) in v:
                dated[k].append((iid, dates[t], d))
        spans.append((dates[0], dates[-1]))
    d0 = min(s[0] for s in spans)
    d1 = max(s[1] for s in spans)
    span = (d1 - d0).days
    b1 = d0 + dt.timedelta(days=int(0.6 * span))
    b2 = d0 + dt.timedelta(days=int(0.8 * span))

    def period(d):
        return "train" if d <= b1 else ("valid" if d <= b2 else "oos")
    dated["OR"] = []
    seen = []
    for k in ("PA0", "GR0", "GB0"):
        dated["OR"] += dated[k]
    # OR: de-dup same instrument+direction within 5 calendar-bar-equivalents (~7 days)
    dated["OR"].sort(key=lambda x: (x[0], x[2], x[1]))
    orl, lastk = [], {}
    for (iid, d, dr) in dated["OR"]:
        key = (iid, dr)
        if key in lastk and (d - lastk[key]).days < 7:
            continue
        lastk[key] = d
        orl.append((iid, d, dr))
    dated["OR"] = orl
    summary = {}
    for k in ("PA0", "GR0", "GB0", "OR"):
        row = {}
        for per in ("all", "train", "valid", "oos"):
            items = [(GROUP[i], d.strftime("%Y-%m")) for (i, d, _) in dated[k]
                     if per == "all" or period(d) == per]
            N, cl, na, nb, ne = neff(items)
            row[per] = {"N": N, "clusters": cl, "N_eff": ne, "N_eff_A": na, "N_eff_B": nb}
        a, o = row["all"], row["oos"]
        if a["N"] >= 200 and a["N_eff"] >= 100 and o["N"] >= 50 and o["N_eff"] >= 30:
            verdict = "FEASIBLE (meets ideal targets)"
        elif a["N"] >= 100 and a["N_eff"] >= 50 and o["N"] >= 30 and o["N_eff"] >= 20:
            verdict = "MARGINAL (between floor and ideal targets)"
        else:
            verdict = "INSUFFICIENT (below floor; max grade INCONCLUSIVE)"
        row["verdict"] = verdict
        summary[k] = row
    # strictest stage per strategy (aggregate over instruments)
    strict = {}
    for k in ("PA0", "GR0", "GB0"):
        agg = collections.OrderedDict()
        for iid, r in allres.items():
            if "funnel" not in r:
                continue
            for nm, v in r["funnel"][k].items():
                agg[nm] = agg.get(nm, 0) + v
        names = list(agg)
        worst = None
        for x, y in zip(names, names[1:]):
            if x == "bars" or agg[x] == 0:
                continue
            ratio = agg[y] / agg[x]
            if worst is None or ratio < worst[2]:
                worst = (x, y, round(ratio, 4))
        strict[k] = {"totals": dict(agg), "strictest_step": worst}
    os.makedirs(OUT, exist_ok=True)
    with open(OUT + "/p05_counts.json", "w", encoding="utf-8") as f:
        json.dump({"run_at_utc": now, "split": {"train_end": b1.isoformat(),
                   "valid_end": b2.isoformat()}, "instruments": allres, "summary": summary,
                   "strict": strict}, f, ensure_ascii=False, indent=2, default=str)
    L_ = ["# P0.5 signal-count rehearsal", "", "Run at (UTC): " + now,
          "No profit, win rate or net R is computed here. Fills = order-trigger geometry only.",
          "De-dup rule: fills of the same strategy+direction closer than %d bars count once." % MIN_GAP,
          "Time split (calendar): train <= %s, valid <= %s, oos after." % (b1, b2), ""]
    for k in ("PA0", "GR0", "GB0"):
        names = list(strict[k]["totals"])
        L_ += ["## Funnel: " + k, "", "| Instrument | " + " | ".join(names) + " | fills (dedup) | per year |",
               "|---|" + "---|" * (len(names) + 2)]
        for iid, r in allres.items():
            if "funnel" not in r:
                L_.append("| %s | %s |" % (iid, r.get("error")))
                continue
            L_.append("| %s | %s | %d | %s |" % (
                iid, " | ".join(str(r["funnel"][k][nm]) for nm in names),
                r["fills_dedup"][k], r["per_year"][k]))
        L_ += ["", "Total: %s" % strict[k]["totals"],
               "Strictest step (lowest pass ratio): %s" % (strict[k]["strictest_step"],), ""]
    L_ += ["## Frequency rating (doc table 25.4), per instrument, fills per year", "",
           "| Instrument | PA0 | GR0 | GB0 |", "|---|---|---|---|"]
    for iid, r in allres.items():
        if "per_year" in r:
            L_.append("| %s | %s (%s) | %s (%s) | %s (%s) |" % (
                iid, r["per_year"]["PA0"], label(r["per_year"]["PA0"]),
                r["per_year"]["GR0"], label(r["per_year"]["GR0"]),
                r["per_year"]["GB0"], label(r["per_year"]["GB0"])))
    L_ += ["", "## Effective sample size (N_eff = min(cluster count, design-effect method, rho=%.1f))" % RHO, "",
           "| Strategy | Period | N fills | Clusters | N_eff | Verdict (all periods) |",
           "|---|---|---|---|---|---|"]
    for k in ("PA0", "GR0", "GB0", "OR"):
        for per in ("all", "train", "valid", "oos"):
            s = summary[k][per]
            L_.append("| %s | %s | %d | %d | %s | %s |" % (
                k, per, s["N"], s["clusters"], s["N_eff"],
                summary[k]["verdict"] if per == "all" else ""))
    L_ += ["", "## Notes and limits", "",
           "- ETF structure uses forward-adjusted (qfq) prices; FX/gold use raw prices.",
           "- Zone state uses the zone's frozen ATR20; signal thresholds use ATR20 of the previous bar.",
           "- Plateau pivots: last bar of an equal-high/low plateau is the anchor (approximation).",
           "- Costs used for RR_net are the spec's trial assumptions, not real costs.",
           "- This is a counting rehearsal only; it says nothing about profitability."]
    with open(OUT + "/p05_report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(L_) + "\n")
    print("done", flush=True)


if __name__ == "__main__":
    main()
