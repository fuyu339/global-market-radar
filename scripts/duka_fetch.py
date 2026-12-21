"""Resumable Dukascopy downloader + boundary diagnostics (v3).
Raw files go to cache/duka (NOT committed). Only a summary is written to results/probe.
Run:  python -u scripts/duka_fetch.py"""
import collections
import datetime as dt
import json
import lzma
import os
import statistics
import struct
import time
import urllib.error
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (research data fetch)"}
T0 = time.time()
BUDGET_SEC = 1020
SLEEP_BETWEEN = 2.5
BACKOFF = [10, 30, 60]
CACHE = "cache/duka"
OUT = "results/probe"
SYMS = [("EURUSD", (0.5, 2.0)), ("GBPUSD", (0.8, 2.2)), ("USDJPY", (50.0, 200.0)),
        ("AUDUSD", (0.4, 1.2)), ("EURGBP", (0.5, 1.2)), ("XAUUSD", (500.0, 6000.0))]
YEARS = list(range(2016, 2026))
BASE = "https://datafeed.dukascopy.com/datafeed/"


def log(m):
    print("[%6.1fs] %s" % (time.time() - T0, m), flush=True)


def one_request(url):
    t = time.time()
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=20) as r:
            body = r.read()
            log("GET ...%s -> %s %dB %.1fs" % (url[-52:], r.status, len(body), time.time() - t))
            return r.status, body
    except urllib.error.HTTPError as e:
        log("GET ...%s -> HTTP %s %.1fs" % (url[-52:], e.code, time.time() - t))
        return e.code, None
    except Exception as e:
        log("GET ...%s -> ERR %s" % (url[-52:], str(e)[:60]))
        return "ERR", None


def fetch(url, path):
    """Returns 'cached' | 'ok' | '404' | 'fail' | 'deadline'."""
    if os.path.exists(path):
        return "cached"
    if os.path.exists(path + ".404"):
        return "404"
    for attempt in range(len(BACKOFF) + 1):
        if time.time() - T0 > BUDGET_SEC:
            return "deadline"
        status, body = one_request(url)
        if status == 200 and body:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(body)
            time.sleep(SLEEP_BETWEEN)
            return "ok"
        if status == 404:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path + ".404", "w").close()
            time.sleep(SLEEP_BETWEEN)
            return "404"
        if attempt < len(BACKOFF):
            time.sleep(BACKOFF[attempt])
    return "fail"


def decode(path):
    raw = lzma.decompress(open(path, "rb").read())
    n = len(raw) // 24
    return [struct.unpack(">IIIIIf", raw[i * 24:(i + 1) * 24]) for i in range(n)]


def env_ok(o, h, l, c):
    return l <= min(o, c) and h >= max(o, c) and h >= l


def interpret(recs, prange):
    best = None
    for div in (1e5, 1e3):
        for order in ("ocLh", "ohlc"):
            ok, closes = 0, []
            for (t, a, b, c, d, v) in recs:
                if order == "ocLh":
                    o, cl, lo, hi = a, b, c, d
                else:
                    o, hi, lo, cl = a, b, c, d
                o, cl, lo, hi = o / div, cl / div, lo / div, hi / div
                closes.append(cl)
                ok += env_ok(o, hi, lo, cl)
            med = statistics.median(closes)
            score = (prange[0] <= med <= prange[1], ok / len(recs))
            if best is None or score > best[0]:
                best = (score, div, order)
    return best


def bars_from(recs, base, div, order):
    out = []
    for (t, a, b, c, d, v) in recs:
        if order == "ocLh":
            o, cl, lo, hi = a, b, c, d
        else:
            o, hi, lo, cl = a, b, c, d
        out.append({"t": t, "start": base + dt.timedelta(seconds=t),
                    "o": o / div, "h": hi / div, "l": lo / div, "c": cl / div, "v": float(v)})
    return out


def diagnose(sym, prange):
    files = {}
    for y in YEARS:
        p = "%s/%s_%d.bi5" % (CACHE, sym, y)
        files[y] = "have" if os.path.exists(p) else (
            "404" if os.path.exists(p + ".404") else "missing")
    have = [y for y in YEARS if files[y] == "have"]
    res = {"symbol": sym, "years": files, "years_have": len(have)}
    if not have:
        return res
    first = decode("%s/%s_%d.bi5" % (CACHE, sym, have[0]))
    best = interpret(first, prange)
    div, order = best[1], best[2]
    res.update({"divisor": div, "order": order, "check(plausible,envelope)": list(best[0])})
    bars = []
    for y in have:
        recs = decode("%s/%s_%d.bi5" % (CACHE, sym, y))
        bars += bars_from(recs, dt.datetime(y, 1, 1, tzinfo=dt.timezone.utc), div, order)
    bars.sort(key=lambda b: b["start"])
    res["bars"] = len(bars)
    res["invalid_ohlc"] = sum(1 for b in bars if not env_ok(b["o"], b["h"], b["l"], b["c"]))
    res["dup_start"] = len(bars) - len({b["start"] for b in bars})
    hours = collections.Counter(b["start"].hour for b in bars)
    wdays = collections.Counter(b["start"].weekday() for b in bars)
    res["start_hour_utc_counts"] = dict(sorted(hours.items()))
    res["start_weekday_counts(0=Mon)"] = dict(sorted(wdays.items()))
    wk = [b for b in bars if b["start"].weekday() >= 5]
    wd = [b for b in bars if b["start"].weekday() < 5]
    def rng(b):
        return b["h"] - b["l"]
    res["weekend_like_bars"] = len(wk)
    res["weekend_zero_range"] = sum(1 for b in wk if rng(b) == 0)
    res["weekend_avg_range"] = statistics.mean(rng(b) for b in wk) if wk else None
    res["weekday_avg_range"] = statistics.mean(rng(b) for b in wd) if wd else None
    res["weekend_avg_volume"] = statistics.mean(b["v"] for b in wk) if wk else None
    res["weekday_avg_volume"] = statistics.mean(b["v"] for b in wd) if wd else None
    res["first8"] = [[b["t"], b["start"].isoformat(), b["o"], b["h"], b["l"], b["c"], b["v"]]
                     for b in bars[:8]]
    return res


def hour_probe():
    """Is the current year available via monthly hourly files?"""
    out = []
    plan = [(2025, 0), (2025, 11)] + [(2026, m) for m in range(0, 12)]
    for (y, m) in plan:
        url = "%sEURUSD/%d/%02d/BID_candles_hour_1.bi5" % (BASE, y, m)
        path = "%s/hour/EURUSD_%d_%02d.bi5" % (CACHE, y, m)
        st = fetch(url, path)
        item = {"year": y, "month0": m, "status": st}
        if st in ("ok", "cached"):
            try:
                recs = decode(path)
                base = dt.datetime(y, m + 1, 1, tzinfo=dt.timezone.utc)
                item["records"] = len(recs)
                if recs:
                    item["first_start"] = (base + dt.timedelta(seconds=recs[0][0])).isoformat()
                    item["last_start"] = (base + dt.timedelta(seconds=recs[-1][0])).isoformat()
            except Exception as e:
                item["decode_error"] = str(e)[:80]
        out.append(item)
    return out


def main():
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    for sym, _ in SYMS:
        for y in YEARS:
            url = "%s%s/%d/BID_candles_day_1.bi5" % (BASE, sym, y)
            st = fetch(url, "%s/%s_%d.bi5" % (CACHE, sym, y))
            if st == "deadline":
                log("deadline reached; stopping downloads")
                break
        else:
            continue
        break
    hp = hour_probe()
    diag = [diagnose(s, r) for s, r in SYMS]
    os.makedirs(OUT, exist_ok=True)
    with open(OUT + "/duka_v3.json", "w", encoding="utf-8") as f:
        json.dump({"run_at_utc": now, "diagnostics": diag, "hour_probe": hp},
                  f, ensure_ascii=False, indent=2, default=str)
    L = ["# Dukascopy v3 diagnostics", "", "Run at (UTC): " + now, "",
         "| Symbol | Years have | Missing/404 | Bars | Invalid | Dup | Weekend-like | "
         "Weekend zero-range | Wkend avg range | Wkday avg range | Wkend avg vol | Wkday avg vol |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for d in diag:
        miss = [str(y) + ":" + s for y, s in d["years"].items() if s != "have"]
        L.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            d["symbol"], d["years_have"], ", ".join(miss), d.get("bars", ""),
            d.get("invalid_ohlc", ""), d.get("dup_start", ""), d.get("weekend_like_bars", ""),
            d.get("weekend_zero_range", ""), d.get("weekend_avg_range", ""),
            d.get("weekday_avg_range", ""), d.get("weekend_avg_volume", ""),
            d.get("weekday_avg_volume", "")))
    L += ["", "## Bar start hour (UTC) counts and weekday counts", ""]
    for d in diag:
        L.append("- %s: hours=%s weekdays=%s" % (d["symbol"], d.get("start_hour_utc_counts"),
                                               d.get("start_weekday_counts(0=Mon)")))
    L += ["", "## First 8 raw bars (offset_s, start_utc, o, h, l, c, v)", ""]
    for d in diag[:2]:
        L.append("### " + d["symbol"])
        for r in d.get("first8", []):
            L.append("- " + str(r))
    L += ["", "## Hourly-file availability (EURUSD)", "",
          "| Year | Month(0-based) | Status | Records | First | Last |", "|---|---|---|---|---|---|"]
    for h in hp:
        L.append("| {} | {} | {} | {} | {} | {} |".format(
            h["year"], h["month0"], h["status"], h.get("records", ""),
            h.get("first_start", ""), h.get("last_start", "")))
    with open(OUT + "/duka_v3.md", "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    log("done")


if __name__ == "__main__":
    main()
