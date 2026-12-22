"""Stage A close: fetch 2026 hourly files, cross-check hourly->daily against the
official daily files, and build the clean D1 series (UTC day, flats dropped,
Sunday stub merged into Monday). Raw data stays in cache/ (NOT committed).
Requires scripts/duka_fetch.py. Run: python -u scripts/duka_hourly.py"""
import collections
import csv
import datetime as dt
import json
import os
import statistics

import duka_fetch as D

CACHE = D.CACHE
SYMS = D.SYMS
DAY_YEARS = list(range(2016, 2026))
HOUR_YEAR = 2026
VALID_YEAR = 2025
VALID_SYMS = ["EURUSD", "XAUUSD"]
TICK = {"EURUSD": 1e-5, "GBPUSD": 1e-5, "AUDUSD": 1e-5, "EURGBP": 1e-5,
        "USDJPY": 1e-3, "XAUUSD": 1e-3}
OUT = "results/probe"
UTC = dt.timezone.utc


def hour_path(sym, y, m):
    return "%s/hour/%s_%d_%02d.bi5" % (CACHE, sym, y, m)


def hour_url(sym, y, m):
    return "%s%s/%d/%02d/BID_candles_hour_1.bi5" % (D.BASE, sym, y, m)


def is_flat(b):
    return b["o"] == b["h"] == b["l"] == b["c"] and b["v"] == 0


def params(sym, prange):
    for y in DAY_YEARS:
        p = "%s/%s_%d.bi5" % (CACHE, sym, y)
        if os.path.exists(p):
            best = D.interpret(D.decode(p), prange)
            return best[1], best[2]
    return None


def load_day_bars(sym, div, order):
    out = []
    for y in DAY_YEARS:
        p = "%s/%s_%d.bi5" % (CACHE, sym, y)
        if not os.path.exists(p):
            continue
        for b in D.bars_from(D.decode(p), dt.datetime(y, 1, 1, tzinfo=UTC), div, order):
            out.append({"date": b["start"].date(), "o": b["o"], "h": b["h"],
                        "l": b["l"], "c": b["c"], "v": b["v"]})
    return sorted(out, key=lambda x: x["date"])


def load_hour_bars(sym, y, div, order):
    bars, months = [], []
    for m in range(12):
        p = hour_path(sym, y, m)
        if os.path.exists(p):
            months.append(m)
            base = dt.datetime(y, m + 1, 1, tzinfo=UTC)
            bars += D.bars_from(D.decode(p), base, div, order)
    return sorted(bars, key=lambda x: x["start"]), months


def agg_hours(hbars):
    days = collections.OrderedDict()
    for b in hbars:
        if is_flat(b):
            continue
        days.setdefault(b["start"].date(), []).append(b)
    out = {}
    for d, hs in days.items():
        out[d] = {"date": d, "o": hs[0]["o"], "h": max(x["h"] for x in hs),
                  "l": min(x["l"] for x in hs), "c": hs[-1]["c"],
                  "v": sum(x["v"] for x in hs)}
    return out


def crosscheck(sym, day_bars, hour_days, months, year):
    covered = {(year, m + 1) for m in months}
    day_map = {b["date"]: b for b in day_bars}
    n = over = miss_hour = miss_day = 0
    mx = {k: 0.0 for k in "ohlc"}
    sm = {k: 0.0 for k in "ohlc"}
    for d, hb in hour_days.items():
        if (d.year, d.month) not in covered or d.year != year:
            continue
        db = day_map.get(d)
        if db is None or is_flat(db):
            miss_day += 1
            continue
        n += 1
        diffs = {k: abs(hb[k] - db[k]) for k in "ohlc"}
        for k in "ohlc":
            mx[k] = max(mx[k], diffs[k])
            sm[k] += diffs[k]
        if max(diffs.values()) > 2 * TICK[sym]:
            over += 1
    for d, db in day_map.items():
        if (d.year, d.month) in covered and d.year == year and not is_flat(db) \
                and d not in hour_days:
            miss_hour += 1
    return {"days_compared": n, "days_diff_over_2ticks": over,
            "max_abs_diff": mx, "mean_abs_diff": {k: (sm[k] / n if n else None) for k in "ohlc"},
            "active_in_hourly_only": miss_day, "active_in_daily_only": miss_hour,
            "months_covered": months}


def clean_series(raw_days):
    dropped = collections.Counter()
    active = []
    for b in raw_days:
        if is_flat(b):
            dropped[b["date"].weekday()] += 1
        else:
            active.append(b)
    out, merged, unmerged, sat_nonflat = [], 0, 0, 0
    i = 0
    while i < len(active):
        b = active[i]
        wd = b["date"].weekday()
        if wd == 5:
            sat_nonflat += 1
        if wd == 6:
            nxt = active[i + 1] if i + 1 < len(active) else None
            if nxt and (nxt["date"] - b["date"]).days == 1:
                out.append({"date": nxt["date"], "o": b["o"], "h": max(b["h"], nxt["h"]),
                            "l": min(b["l"], nxt["l"]), "c": nxt["c"], "v": b["v"] + nxt["v"]})
                merged += 1
                i += 2
                continue
            unmerged += 1
        out.append(b)
        i += 1
    return out, dropped, merged, unmerged, sat_nonflat


def stats(sym, clean, dropped, merged, unmerged, sat_nonflat, hour_months):
    dates = [b["date"] for b in clean]
    invalid = sum(1 for b in clean if not D.env_ok(b["o"], b["h"], b["l"], b["c"]))
    gaps = []
    for a, b in zip(dates, dates[1:]):
        g = (b - a).days
        if g > 4:
            gaps.append([a.isoformat(), b.isoformat(), g])
    wk = sum(1 for d in range(0, (dates[-1] - dates[0]).days + 1)
             if (dates[0] + dt.timedelta(days=d)).weekday() < 5) if dates else 0
    return {"symbol": sym, "bars": len(clean),
            "first": dates[0].isoformat() if dates else None,
            "last": dates[-1].isoformat() if dates else None,
            "invalid_ohlc": invalid, "dup_dates": len(dates) - len(set(dates)),
            "flat_dropped_by_weekday(0=Mon)": dict(sorted(dropped.items())),
            "weekday_flat_dropped(holidays)": sum(v for k, v in dropped.items() if k < 5),
            "sunday_merged": merged, "sunday_unmerged": unmerged,
            "nonflat_saturday_bars": sat_nonflat,
            "expected_weekdays_in_range": wk,
            "coverage_vs_weekdays": round(len(clean) / wk, 4) if wk else None,
            "gaps_over_4d": len(gaps), "gap_examples": gaps[:8],
            "hour_year_months_present": hour_months,
            "first3": [[b["date"].isoformat(), b["o"], b["h"], b["l"], b["c"]] for b in clean[:3]],
            "last3": [[b["date"].isoformat(), b["o"], b["h"], b["l"], b["c"]] for b in clean[-3:]]}


def main():
    D.BUDGET_SEC = 3600
    D.SLEEP_BETWEEN = 5
    D.BACKOFF = [20, 60, 120]
    now = dt.datetime.now(UTC)
    today = now.date()
    plan = [(s, HOUR_YEAR, m) for m in range(12) for s, _ in SYMS]
    plan += [(s, VALID_YEAR, m) for s in VALID_SYMS for m in (0, 6, 11)]
    fstat = collections.Counter()
    for sym, y, m in plan:
        st = D.fetch(hour_url(sym, y, m), hour_path(sym, y, m))
        fstat[st] += 1
        if st == "deadline":
            D.log("deadline reached; stopping downloads")
            break
    os.makedirs(CACHE + "/clean", exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    clean_stats, checks = [], {}
    for sym, prange in SYMS:
        pr = params(sym, prange)
        if not pr:
            clean_stats.append({"symbol": sym, "error": "no daily files"})
            continue
        div, order = pr
        day_bars = load_day_bars(sym, div, order)
        h26, months26 = load_hour_bars(sym, HOUR_YEAR, div, order)
        raw = list(day_bars)
        h26_days = agg_hours(h26)
        raw += [h26_days[d] for d in sorted(h26_days)]
        raw = [b for b in raw if b["date"] < today]
        raw.sort(key=lambda x: x["date"])
        clean, dropped, merged, unmerged, satn = clean_series(raw)
        clean_stats.append(stats(sym, clean, dropped, merged, unmerged, satn, months26))
        with open("%s/clean/%s_D1_UTC_merged.csv" % (CACHE, sym), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["date", "open", "high", "low", "close", "volume"])
            for b in clean:
                w.writerow([b["date"].isoformat(), b["o"], b["h"], b["l"], b["c"], b["v"]])
        if sym in VALID_SYMS:
            h25, m25 = load_hour_bars(sym, VALID_YEAR, div, order)
            checks[sym] = crosscheck(sym, day_bars, agg_hours(h25), m25, VALID_YEAR)
    with open(OUT + "/duka_clean.json", "w", encoding="utf-8") as f:
        json.dump({"run_at_utc": now.isoformat(), "fetch_status": dict(fstat),
                   "clean": clean_stats, "crosscheck_hourly_vs_daily": checks},
                  f, ensure_ascii=False, indent=2)
    L = ["# Clean D1 (UTC day, flats dropped, Sunday merged into Monday)", "",
         "Run at (UTC): " + now.isoformat(), "Fetch status: " + str(dict(fstat)), "",
         "| Symbol | Bars | First | Last | Invalid | Dup | Holiday flats dropped | "
         "Sun merged | Sun unmerged | Non-flat Sat | Coverage vs weekdays | Gaps>4d | 2026 months present |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in clean_stats:
        if "error" in s:
            L.append("| %s | %s |" % (s["symbol"], s["error"]))
            continue
        L.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            s["symbol"], s["bars"], s["first"], s["last"], s["invalid_ohlc"], s["dup_dates"],
            s["weekday_flat_dropped(holidays)"], s["sunday_merged"], s["sunday_unmerged"],
            s["nonflat_saturday_bars"], s["coverage_vs_weekdays"], s["gaps_over_4d"],
            s["hour_year_months_present"]))
    L += ["", "## Gap examples", ""]
    for s in clean_stats:
        if s.get("gap_examples"):
            L.append("- %s: %s" % (s["symbol"], s["gap_examples"]))
    L += ["", "## Hourly->daily vs official daily file (2025)", "",
          "| Symbol | Days compared | Days diff>2 ticks | Max diff o/h/l/c | Mean diff o/h/l/c | "
          "Only in hourly | Only in daily | Months |", "|---|---|---|---|---|---|---|---|"]
    for sym, c in checks.items():
        L.append("| {} | {} | {} | {} | {} | {} | {} | {} |".format(
            sym, c["days_compared"], c["days_diff_over_2ticks"],
            [round(c["max_abs_diff"][k], 6) for k in "ohlc"],
            [None if c["mean_abs_diff"][k] is None else round(c["mean_abs_diff"][k], 7) for k in "ohlc"],
            c["active_in_hourly_only"], c["active_in_daily_only"], c["months_covered"]))
    with open(OUT + "/duka_clean.md", "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    D.log("done")


if __name__ == "__main__":
    main()
