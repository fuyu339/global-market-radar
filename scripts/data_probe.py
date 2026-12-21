"""Data probe v2: download history, decode, validate, write a SUMMARY only.
Usage: python -u scripts/data_probe.py etf|duka
Raw market data is NOT written to the repository."""
import datetime as dt
import json
import lzma
import os
import statistics
import struct
import sys
import time
import urllib.error
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (research data probe)"}
T0 = time.time()
DUKA_DEADLINE_SEC = 540  # 9 minutes total budget for Dukascopy
OUT = "results/probe"

DUKA = [
    ("EURUSD", "EURUSD", (0.5, 2.0)),
    ("GBPUSD", "GBPUSD", (0.8, 2.2)),
    ("USDJPY", "USDJPY", (50.0, 200.0)),
    ("AUDUSD", "AUDUSD", (0.4, 1.2)),
    ("EURGBP", "EURGBP", (0.5, 1.2)),
    ("XAUUSD", "XAUUSD", (500.0, 6000.0)),
]
ETFS = [
    ("510300", "1.510300"),
    ("159915", "0.159915"),
    ("512480", "1.512480"),
    ("513100", "1.513100"),
]


def log(msg):
    print("[%6.1fs] %s" % (time.time() - T0, msg), flush=True)


def http_get(url, tries=2, timeout=20):
    status = None
    for i in range(tries):
        t = time.time()
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
                log("GET %s -> %s, %d bytes, %.1fs" % (url[-70:], r.status,
                                                        len(body), time.time() - t))
                return r.status, body
        except urllib.error.HTTPError as e:
            status = e.code
            log("GET %s -> HTTP %s, %.1fs" % (url[-70:], e.code, time.time() - t))
            if e.code == 404:
                return 404, None
        except Exception as e:
            status = "ERR:" + str(e)[:80]
            log("GET %s -> %s, %.1fs" % (url[-70:], status, time.time() - t))
        time.sleep(2)
    return status, None


def decode_records(raw):
    n = len(raw) // 24
    return [struct.unpack(">IIIIIf", raw[i * 24:(i + 1) * 24]) for i in range(n)]


def env_ok(o, h, l, c):
    return l <= min(o, c) and h >= max(o, c) and h >= l


def interpret_year(recs, year, price_range):
    best = None
    for div in (1e5, 1e3):
        for order in ("ocLh", "ohlc"):
            ok = 0
            closes = []
            for (t, a, b, c, d, v) in recs:
                if order == "ocLh":
                    o, cl, lo, hi = a, b, c, d
                else:
                    o, hi, lo, cl = a, b, c, d
                o, cl, lo, hi = o / div, cl / div, lo / div, hi / div
                closes.append(cl)
                if env_ok(o, hi, lo, cl):
                    ok += 1
            if not recs:
                continue
            med = statistics.median(closes)
            plausible = price_range[0] <= med <= price_range[1]
            score = (plausible, ok / len(recs))
            if best is None or score > best[0]:
                best = (score, div, order)
    return best


def build_bars(recs, year, div, order):
    base = dt.datetime(year, 1, 1, tzinfo=dt.timezone.utc)
    bars = []
    for (t, a, b, c, d, v) in recs:
        if order == "ocLh":
            o, cl, lo, hi = a, b, c, d
        else:
            o, hi, lo, cl = a, b, c, d
        start = base + dt.timedelta(seconds=t)
        trade_date = (start + dt.timedelta(hours=3)).date()
        bars.append({"start": start.isoformat(), "date": trade_date.isoformat(),
                     "o": o / div, "h": hi / div, "l": lo / div, "c": cl / div,
                     "v": float(v)})
    return bars


def summarize(bars, extra=None):
    if not bars:
        out = {"bars": 0}
        if extra:
            out.update(extra)
        return out
    bars = sorted(bars, key=lambda b: b["date"])
    dates = [b["date"] for b in bars]
    dups = len(dates) - len(set(dates))
    invalid = sum(1 for b in bars if not env_ok(b["o"], b["h"], b["l"], b["c"]))
    zero = sum(1 for b in bars if b["h"] == b["l"])
    weekend = sum(1 for d in set(dates) if dt.date.fromisoformat(d).weekday() >= 5)
    uniq = sorted(set(dates))
    gaps = []
    for a, b in zip(uniq, uniq[1:]):
        g = (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
        if g > 4:
            gaps.append([a, b, g])
    out = {
        "bars": len(bars), "first_date": dates[0], "last_date": dates[-1],
        "duplicate_dates": dups, "ohlc_invalid": invalid,
        "zero_range_bars": zero, "weekend_dated_bars": weekend,
        "gaps_over_4_days": len(gaps), "gap_examples": gaps[:5],
        "price_min": round(min(b["l"] for b in bars), 6),
        "price_max": round(max(b["h"] for b in bars), 6),
        "first3": [[b["date"], b["o"], b["h"], b["l"], b["c"]] for b in bars[:3]],
        "last3": [[b["date"], b["o"], b["h"], b["l"], b["c"]] for b in bars[-3:]],
    }
    if extra:
        out.update(extra)
    return out


def save(name, data, md_lines):
    os.makedirs(OUT, exist_ok=True)
    with open("%s/%s.json" % (OUT, name), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    with open("%s/%s.md" % (OUT, name), "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")


def duka_md(res, now, note):
    lines = ["# Dukascopy D1 probe", "", "Run at (UTC): " + now, note, "",
             "| Asset | Bars | First | Last | Invalid OHLC | Dup | Weekend | "
             "Gaps>4d | Divisor | Order | Skipped/Notes |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, v in res.items():
        lines.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            k, v.get("bars"), v.get("first_date", ""), v.get("last_date", ""),
            v.get("ohlc_invalid", ""), v.get("duplicate_dates", ""),
            v.get("weekend_dated_bars", ""), v.get("gaps_over_4_days", ""),
            v.get("divisor", ""), v.get("field_order", ""),
            "; ".join(v.get("year_notes", []))[:200]))
    return lines


def probe_dukascopy():
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    this_year = dt.datetime.now(dt.timezone.utc).year
    results = {}
    note = "Budget: %d s" % DUKA_DEADLINE_SEC
    for name, sym, prange in DUKA:
        all_bars, notes, chosen = [], [], None
        for year in range(2016, this_year + 1):
            if time.time() - T0 > DUKA_DEADLINE_SEC:
                notes.append("%d: skipped (deadline)" % year)
                continue
            url = ("https://datafeed.dukascopy.com/datafeed/%s/%d/"
                   "BID_candles_day_1.bi5" % (sym, year))
            status, body = http_get(url)
            if body is None:
                notes.append("%d: status %s" % (year, status))
                continue
            try:
                raw = lzma.decompress(body)
            except Exception as e:
                notes.append("%d: lzma error %s" % (year, str(e)[:60]))
                continue
            recs = decode_records(raw)
            if not recs:
                notes.append("%d: empty" % year)
                continue
            if chosen is None:
                best = interpret_year(recs, year, prange)
                chosen = (best[1], best[2], best[0])
                log("%s interpretation: div=%s order=%s check=%s" %
                    (name, chosen[0], chosen[1], chosen[2]))
            all_bars.extend(build_bars(recs, year, chosen[0], chosen[1]))
            time.sleep(0.5)
        extra = {"divisor": chosen[0] if chosen else None,
                 "field_order": chosen[1] if chosen else None,
                 "interpretation_check(plausible,envelope_rate)":
                     list(chosen[2]) if chosen else None,
                 "year_notes": notes}
        results[name] = summarize(all_bars, extra)
        save("duka_summary", {"run_at_utc": now, "results": results},
             duka_md(results, now, note))
        log("saved %s: %s bars" % (name, results[name].get("bars")))


def parse_em(text):
    d = json.loads(text)
    bars = []
    for line in d["data"]["klines"]:
        p = line.split(",")
        bars.append({"date": p[0], "o": float(p[1]), "c": float(p[2]),
                     "h": float(p[3]), "l": float(p[4]), "v": float(p[5]),
                     "amt": float(p[6])})
    return bars


def etf_md(res, now):
    lines = ["# ETF probe (Eastmoney)", "", "Run at (UTC): " + now, "",
             "| ETF | Series | Bars | First | Last | Invalid OHLC | Dup | Gaps>4d |",
             "|---|---|---|---|---|---|---|---|"]
    for k, v in res.items():
        for label in ("unadjusted", "forward_adjusted"):
            s = v.get(label, {})
            lines.append("| {} | {} | {} | {} | {} | {} | {} | {} |".format(
                k, label, s.get("bars", s.get("error", "")),
                s.get("first_date", ""), s.get("last_date", ""),
                s.get("ohlc_invalid", ""), s.get("duplicate_dates", ""),
                s.get("gaps_over_4_days", "")))
        if "adjustment_check" in v:
            a = v["adjustment_check"]
            lines.append("| {} | adj. check | common {} / differs {} | avg turnover "
                         "20d (CNY) {} | | | | |".format(
                             k, a["common_dates"], a["dates_where_close_differs"],
                             v.get("avg_turnover_last20_cny", "")))
    return lines


def probe_etfs():
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    results = {}
    for name, secid in ETFS:
        res, series = {}, {}
        for label, fqt in (("unadjusted", 0), ("forward_adjusted", 1)):
            url = ("https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=%s"
                   "&klt=101&fqt=%d&beg=19900101&end=20500101"
                   "&fields1=f1,f2,f3,f4,f5,f6"
                   "&fields2=f51,f52,f53,f54,f55,f56,f57" % (secid, fqt))
            status, body = http_get(url)
            if body is None:
                res[label] = {"error": "status %s" % status}
                continue
            try:
                bars = parse_em(body.decode("utf-8", errors="replace"))
            except Exception as e:
                res[label] = {"error": "parse " + str(e)[:80]}
                continue
            series[label] = bars
            res[label] = summarize(bars)
            time.sleep(1)
        if "unadjusted" in series and "forward_adjusted" in series:
            u = {b["date"]: b["c"] for b in series["unadjusted"]}
            f = {b["date"]: b["c"] for b in series["forward_adjusted"]}
            common = sorted(set(u) & set(f))
            diff = sum(1 for d in common if abs(u[d] - f[d]) > 1e-9)
            res["adjustment_check"] = {"common_dates": len(common),
                                       "dates_where_close_differs": diff}
            amts = [b["amt"] for b in series["unadjusted"][-20:]]
            if amts:
                res["avg_turnover_last20_cny"] = round(sum(amts) / len(amts))
        results[name] = res
        save("etf_summary", {"run_at_utc": now, "results": results},
             etf_md(results, now))
        log("saved ETF %s" % name)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "etf":
        probe_etfs()
    elif mode == "duka":
        probe_dukascopy()
    else:
        print("usage: data_probe.py etf|duka")
        sys.exit(1)


if __name__ == "__main__":
    main()
