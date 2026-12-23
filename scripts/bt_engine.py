"""Backtest engine (spec v4.2-V 1.1): plan generation for PA0 / GR0 / GB0 + variants and
baselines, conservative execution simulator, statistics helpers.
Reuses the zone/pattern logic of p05_count.py."""
import bisect
import collections
import datetime as dt
import math
import random
import statistics

import p05_count as P

WARM = P.WARM
MAX_HOLD = 20
ETF_T1 = True            # ETFs: no same-day exit on the entry bar (T+1), long only


# ------------------------------------------------------------------ indicators
def adx_series(H, L, C, n=14):
    N = len(C)
    adx = [None] * N
    pdi = [None] * N
    mdi = [None] * N
    if N < 2 * n + 2:
        return adx, pdi, mdi
    tr, pdm, mdm = [0.0] * N, [0.0] * N, [0.0] * N
    for i in range(1, N):
        up, dn = H[i] - H[i - 1], L[i - 1] - L[i]
        pdm[i] = up if (up > dn and up > 0) else 0.0
        mdm[i] = dn if (dn > up and dn > 0) else 0.0
        tr[i] = max(H[i] - L[i], abs(H[i] - C[i - 1]), abs(L[i] - C[i - 1]))
    str_, sp, sm = sum(tr[1:n + 1]), sum(pdm[1:n + 1]), sum(mdm[1:n + 1])
    dx = []
    for i in range(n, N):
        if i > n:
            str_ = str_ - str_ / n + tr[i]
            sp = sp - sp / n + pdm[i]
            sm = sm - sm / n + mdm[i]
        if str_ <= 0:
            dx.append(None)
            continue
        p, m = 100 * sp / str_, 100 * sm / str_
        pdi[i], mdi[i] = p, m
        dx.append(100 * abs(p - m) / (p + m) if (p + m) > 0 else None)
    # ADX: Wilder smoothing of DX
    vals = [(i, d) for i, d in zip(range(n, N), dx) if d is not None]
    if len(vals) < n:
        return adx, pdi, mdi
    a = sum(d for _, d in vals[:n]) / n
    adx[vals[n - 1][0]] = a
    for i, d in vals[n:]:
        a = (a * (n - 1) + d) / n
        adx[i] = a
    return adx, pdi, mdi


def adx_veto(adx, pdi, mdi, t, d):
    """True if the ADX filter vetoes direction d at bar t (strong trend against it)."""
    if adx[t] is None or adx[t - 1] is None or pdi[t] is None:
        return True              # missing -> not released
    if adx[t] >= 25 and adx[t] > adx[t - 1]:
        if pdi[t] > mdi[t]:
            return d != "L"
        if mdi[t] > pdi[t]:
            return d != "S"
        return True
    return False


def arrival_ok(C, t, d, start):
    """strict 3-bar arrival: closes strictly monotone into the signal (before `start`)."""
    a, b, c = C[start - 3], C[start - 2], C[start - 1]
    return (a > b > c) if d == "L" else (a < b < c)


# ------------------------------------------------------------------ plan generation
def gen_plans(iid, cls, tick, O, H, L, C, opts=None):
    """Return legal plans (target exists, stop<entry<target). RR filter is applied later."""
    opts = opts or {}
    n = len(C)
    atr = P.atr_series(H, L, C)
    zones, zones_at = P.build_zones(H, L, C, atr, tick)
    adx, pdi, mdi = adx_series(H, L, C)
    plans = []
    last = n - 5

    def add(strat, d, t, mode, entry, stop, tgt, ap, t_entry=None, valid=0, extra=None):
        D = abs(entry - stop)
        if D <= 0:
            return
        rr = P.rr_net(iid, d, entry, stop, tgt)
        w = [a for a in atr[max(0, t - 251):t - 1] if a]
        vp = (sum(1 for a in w if a <= ap) / len(w)) if w else None
        plans.append({"iid": iid, "cls": cls, "strat": strat, "dir": d, "t_sig": t, "mode": mode,
                      "entry": entry, "stop": stop, "target": tgt, "ap": ap, "vol_pct": vp,
                      "t_entry": t_entry, "valid": valid, "rr_net": rr,
                      "rr_plan": abs(tgt - entry) / D, "adx": adx[t], **(extra or {})})

    for t in range(WARM, last + 1):
        ap = atr[t - 1]
        if ap is None or ap <= 0:
            continue
        buf = max(tick, 0.1 * ap)
        for d in ("L", "S"):
            if cls == "ETF" and d == "S":
                continue_short = True
            else:
                continue_short = False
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
            if cands:
                z = max(cands, key=lambda q: q["up"]) if d == "L" else min(cands, key=lambda q: q["lo"])
                # ---- PA0 (+ strict arrival variant)
                p_pin, p_eng = P.pin(O, H, L, C, t, d), P.eng(O, H, L, C, t, d)
                if p_pin or p_eng:
                    if p_pin:
                        hs, ls, start = H[t], L[t], t
                    else:
                        hs, ls, start = max(H[t - 1], H[t]), min(L[t - 1], L[t]), t - 1
                    entry = hs + tick if d == "L" else ls - tick
                    stop = min(ls, z["lo"]) - buf if d == "L" else max(hs, z["up"]) + buf
                    tgt = P.target_for(zones, zones_at, t, d, entry, ap, tick)
                    ok = tgt is not None and ((stop < entry < tgt) if d == "L" else (tgt < entry < stop))
                    if ok and start >= 4:
                        add("PA0", d, t, "stop", entry, stop, tgt, ap, valid=3,
                            extra={"strict3": arrival_ok(C, t, d, start), "zone_w": (z["up"] - z["lo"]) / ap})
                # ---- GR0 simple guard (+ ADX variant flag, + simple reversal baseline)
                guard = (C[t] > O[t] and C[t] > z["up"]) if d == "L" else (C[t] < O[t] and C[t] < z["lo"])
                entry = O[t + 1]
                stop = min(z["lo"], L[t]) - buf if d == "L" else max(z["up"], H[t]) + buf
                tgt = P.target_for(zones, zones_at, t, d, entry, ap, tick)
                ok = tgt is not None and ((stop < entry < tgt) if d == "L" else (tgt < entry < stop))
                if ok and guard:
                    add("GR0", d, t, "open", entry, stop, tgt, ap, t_entry=t + 1,
                        extra={"adx_veto": adx_veto(adx, pdi, mdi, t, d)})
                # simple reversal baseline: bullish/bearish bar closing back at/above zone lower
                simple = (C[t] > O[t] and C[t] > z["lo"]) if d == "L" else (C[t] < O[t] and C[t] < z["up"])
                if ok and simple:
                    add("SIMPLE", d, t, "open", entry, stop, tgt, ap, t_entry=t + 1)
                # ---- GR0 + half-bar confirmation
                if guard and t >= 12:
                    Pb = t - 1
                    bearP = C[Pb] < O[Pb] if d == "L" else C[Pb] > O[Pb]
                    bodyP = abs(C[Pb] - O[Pb])
                    mean_body = sum(abs(C[i] - O[i]) for i in range(Pb - 10, Pb)) / 10.0
                    if bearP and bodyP > 0 and bodyP >= mean_body:
                        M = (O[Pb] + C[Pb]) / 2.0
                        stop_h = min(z["lo"], L[t]) - buf if d == "L" else max(z["up"], H[t]) + buf
                        for k in range(t + 1, min(t + 3, n - 2) + 1):
                            if (d == "L" and L[k] <= stop_h) or (d == "S" and H[k] >= stop_h):
                                break
                            conf = (C[k] > M and C[k] > z["up"]) if d == "L" else (C[k] < M and C[k] < z["lo"])
                            if conf:
                                e2 = O[k + 1]
                                apk = atr[k - 1] or ap
                                tg2 = P.target_for(zones, zones_at, k, d, e2, apk, tick)
                                ok2 = tg2 is not None and ((stop_h < e2 < tg2) if d == "L" else (tg2 < e2 < stop_h))
                                if ok2:
                                    add("GR0HB", d, k, "open", e2, stop_h, tg2, apk, t_entry=k + 1,
                                        extra={"adx_veto": adx_veto(adx, pdi, mdi, k, d)})
                                break
        # ---- GB0 breakout events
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
            apk = atr[rt - 1] or ap
            bufk = max(tick, 0.1 * apk)
            entry = O[rt + 1]
            stop = min(z["lo"], L[rt]) - bufk if d == "L" else max(z["up"], H[rt]) + bufk
            tgt = P.target_for(zones, zones_at, rt, d, entry, apk, tick, exclude=zi)
            ok = tgt is not None and ((stop < entry < tgt) if d == "L" else (tgt < entry < stop))
            if ok:
                add("GB0", d, rt, "open", entry, stop, tgt, apk, t_entry=rt + 1,
                    extra={"adx_veto": adx_veto(adx, pdi, mdi, rt, d)})
        # ---- Z01 baseline: same patterns, no key-level requirement (target set later)
        for d in ("L", "S"):
            if P.pin(O, H, L, C, t, d) or P.eng(O, H, L, C, t, d):
                if P.pin(O, H, L, C, t, d):
                    hs, ls = H[t], L[t]
                else:
                    hs, ls = max(H[t - 1], H[t]), min(L[t - 1], L[t])
                entry = hs + tick if d == "L" else ls - tick
                stop = ls - buf if d == "L" else hs + buf
                w = [a for a in atr[max(0, t - 251):t - 1] if a]
                vp = (sum(1 for a in w if a <= ap) / len(w)) if w else None
                plans.append({"iid": iid, "cls": cls, "strat": "Z01", "dir": d, "t_sig": t, "vol_pct": vp,
                              "mode": "stop", "entry": entry, "stop": stop, "target": None, "ap": ap,
                              "t_entry": None, "valid": 3, "rr_net": None, "rr_plan": None,
                              "adx": adx[t]})
    plans.sort(key=lambda p: (p["t_sig"], p["strat"], p["dir"]))
    return plans


# ------------------------------------------------------------------ execution
def _exit_scan(d, fp, stop, tgt, O, H, L, b0, n_limit, e, hold_max, conservative, first_open):
    """Scan bars from b0. Returns (exit_idx, exit_px, reason, ambiguous)."""
    amb = False
    for b in range(b0, min(e + hold_max, n_limit)):
        gap_ok = not (first_open and b == e)       # no gap check on the entry bar itself
        if d == "L":
            if gap_ok and O[b] <= stop:
                return b, O[b], "stop_gap", amb
            hit_s, hit_t = L[b] <= stop, H[b] >= tgt
            if gap_ok and O[b] >= tgt:
                return b, O[b], "target_gap", amb
        else:
            if gap_ok and O[b] >= stop:
                return b, O[b], "stop_gap", amb
            hit_s, hit_t = H[b] >= stop, L[b] <= tgt
            if gap_ok and O[b] <= tgt:
                return b, O[b], "target_gap", amb
        if hit_s and hit_t:
            amb = True
            return (b, stop, "stop", amb) if conservative else (b, tgt, "target", amb)
        if hit_s:
            return b, stop, "stop", amb
        if hit_t:
            return b, tgt, "target", amb
    bt = e + hold_max
    if bt < n_limit:
        return bt, O[bt], "time", amb
    return None, None, "open_at_end", amb


def simulate(plan, O, H, L, C, n_limit, hold_max=MAX_HOLD, conservative=True):
    d = plan["dir"]
    stop, tgt = plan["stop"], plan["target"]
    etf = plan["cls"] == "ETF"
    t = plan["t_sig"]
    if plan["mode"] == "stop":
        e = None
        for k in range(1, plan["valid"] + 1):
            b = t + k
            if b >= n_limit:
                return None
            hit = H[b] >= plan["entry"] if d == "L" else L[b] <= plan["entry"]
            if hit:
                e = b
                fp = max(O[b], plan["entry"]) if d == "L" else min(O[b], plan["entry"])
                break
        if e is None:
            return {"status": "no_fill"}
        first_open = False
    else:
        e = plan["t_entry"]
        if e >= n_limit:
            return None
        fp = O[e]
        first_open = True
    if not ((stop < fp < tgt) if d == "L" else (tgt < fp < stop)):
        return {"status": "invalid_fill"}
    b0 = e + 1 if (etf and ETF_T1) else e
    xi, xp, reason, amb = _exit_scan(d, fp, stop, tgt, O, H, L, b0, n_limit, e, hold_max,
                                      conservative, first_open)
    if xi is None:
        return {"status": "open_at_end"}
    gross = (xp - fp) if d == "L" else (fp - xp)
    cost1 = P.cost(plan["iid"], fp)
    D = abs(fp - stop)
    risk = D + cost1
    lo = min(L[e:xi + 1]) if xi >= e else fp
    hi = max(H[e:xi + 1]) if xi >= e else fp
    mae = (fp - lo) if d == "L" else (hi - fp)
    mfe = (hi - fp) if d == "L" else (fp - lo)
    return {"status": "ok", "e": e, "x": xi, "fp": fp, "xp": xp, "reason": reason, "amb": amb,
            "gross": gross, "cost1": cost1, "risk": risk, "D": D,
            "R": (gross - cost1) / risk, "mae_r": mae / risk, "mfe_r": mfe / risk,
            "hold": xi - e}


def run_plans(plans, O, H, L, C, n_limit, rr_min=1.5, hold_max=MAX_HOLD, dates=None,
              strat_filter=None, plan_filter=None):
    """Sequentially simulate plans of ONE strategy on ONE series; one open position at a time."""
    out, skipped = [], collections.Counter()
    busy_until = -1
    for p in plans:
        if strat_filter and p["strat"] != strat_filter:
            continue
        if plan_filter and not plan_filter(p):
            continue
        if p["cls"] == "ETF" and p["dir"] == "S":
            skipped["etf_short_not_allowed"] += 1
            continue
        if p["rr_net"] is None or p["rr_net"] < rr_min:
            skipped["rr_below_min"] += 1
            continue
        s = simulate(p, O, H, L, C, n_limit, hold_max, True)
        if s is None:
            skipped["no_data"] += 1
            continue
        if s["status"] != "ok":
            skipped[s["status"]] += 1
            continue
        if s["e"] <= busy_until:
            skipped["overlap_open_position"] += 1
            continue
        so = simulate(p, O, H, L, C, n_limit, hold_max, False)
        busy_until = s["x"]
        tr = dict(s)
        tr.update({"iid": p["iid"], "cls": p["cls"], "strat": p["strat"], "dir": p["dir"],
                   "t_sig": p["t_sig"], "adx": p.get("adx"), "rr_net_plan": p["rr_net"],
                   "G": abs(p["target"] - s["fp"]) if p.get("target") is not None else None,
                   "vol_pct": p.get("vol_pct"),
                   "R_opt": so["R"] if so and so.get("status") == "ok" else s["R"]})
        if dates is not None:
            tr["entry_date"] = dates[s["e"]]
            tr["exit_date"] = dates[s["x"]]
        out.append(tr)
    return out, skipped


# ------------------------------------------------------------------ statistics helpers
def mean(x):
    return sum(x) / len(x) if x else None


def metrics(Rs):
    n = len(Rs)
    if n == 0:
        return {"N": 0}
    wins = [r for r in Rs if r > 0]
    losses = [r for r in Rs if r <= 0]
    pf = (sum(wins) / abs(sum(losses))) if losses and sum(losses) != 0 else None
    cum, peak, mdd = 0.0, 0.0, 0.0
    for r in Rs:
        cum += r
        peak = max(peak, cum)
        mdd = max(mdd, peak - cum)
    return {"N": n, "win_rate": len(wins) / n, "avg_win_R": mean(wins), "avg_loss_R": mean(losses),
            "expectancy_R": mean(Rs), "profit_factor": pf, "cum_R": cum, "max_dd_R": mdd}


def block_boot_mean(Rs, block=10, B=2000, seed=12345):
    n = len(Rs)
    if n < 5:
        return None
    rnd = random.Random(seed)
    nb = max(1, math.ceil(n / block))
    means = []
    for _ in range(B):
        s = []
        for _ in range(nb):
            st = rnd.randrange(0, n)
            s.extend(Rs[(st + j) % n] for j in range(block))
        s = s[:n]
        means.append(sum(s) / n)
    means.sort()
    return {"mean": sum(Rs) / n, "lo": means[int(0.025 * B)], "hi": means[int(0.975 * B) - 1],
            "p_le_0": sum(1 for m in means if m <= 0) / B}


def block_boot_diff(A, Bv, block=10, B=2000, seed=12345, thr=0.0):
    """One-sided bootstrap for mean(A) - mean(B): returns (diff, lo, hi, p_diff_le_0)."""
    if len(A) < 5 or len(Bv) < 5:
        return None
    rnd = random.Random(seed)
    def draw(x):
        n = len(x)
        nb = max(1, math.ceil(n / block))
        s = []
        for _ in range(nb):
            st = rnd.randrange(0, n)
            s.extend(x[(st + j) % n] for j in range(block))
        s = s[:n]
        return sum(s) / n
    ds = sorted(draw(A) - draw(Bv) for _ in range(B))
    d0 = sum(A) / len(A) - sum(Bv) / len(Bv)
    p = sum(1 for x in ds if x <= thr) / B
    return {"diff": d0, "lo": ds[int(0.025 * B)], "hi": ds[int(0.975 * B) - 1], "p_le_0": p}


def neff_trades(items, rho=0.3):
    N = len(items)
    cl = len(set(items))
    if N == 0:
        return 0, 0.0
    m = N / cl
    return cl, round(min(cl, N / (1 + (m - 1) * rho)), 1)


def random_baseline(trades_meta, O, H, L, C, n_limit, dates, cls, iid, nsim, seed, lo, hi):
    """Matched random trades: same year, direction, risk and target distances, hold.
    Returns (sums, counts) per simulation so instruments can be pooled."""
    rnd = random.Random(seed)
    by_year = collections.defaultdict(list)
    for i in range(lo, hi):
        by_year[dates[i].year].append(i)
    sums, cnts = [0.0] * nsim, [0] * nsim
    for tm in trades_meta:
        yrs = by_year.get(tm["year"])
        if not yrs or tm.get("G") is None:
            continue
        for s_ in range(nsim):
            b = yrs[rnd.randrange(len(yrs))]
            fp = O[b]
            if tm["dir"] == "L":
                stop, tgt = fp - tm["D"], fp + tm["G"]
            else:
                stop, tgt = fp + tm["D"], fp - tm["G"]
            plan = {"iid": iid, "cls": cls, "dir": tm["dir"], "stop": stop, "target": tgt,
                    "t_sig": b - 1, "mode": "open", "t_entry": b, "entry": fp, "valid": 0}
            r = simulate(plan, O, H, L, C, n_limit, MAX_HOLD, True)
            if r and r.get("status") == "ok":
                sums[s_] += r["R"]
                cnts[s_] += 1
    return sums, cnts
