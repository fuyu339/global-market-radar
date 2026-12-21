"""Data probe: download history, decode, validate, and write a SUMMARY only.
Raw market data is NOT written to the repository."""
import datetime as dt
import json
import lzma
import os
import statistics
import struct
import time
import urllib.error
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (research data probe)"}

# name, dukascopy symbol, plausible price range
DUKA = [
    ("EURUSD", "EURUSD", (0.5, 2.0)),
    ("GBPUSD", "GBPUSD", (0.8, 2.2)),
    ("USDJPY", "USDJPY", (50.0, 200.0)),
    ("AUDUSD", "AUDUSD", (0.4, 1.2)),
    ("EURGBP", "EURGBP", (0.5, 1.2)),
    ("XAUUSD", "XAUUSD", (500.0, 6000.0)),
]
# name, eastmoney secid
ETFS = [
    ("510300", "1.510300"),
    ("159915", "0.159915"),
    ("512480", "1.512480"),
    ("513100", "1.513100"),
]


def http_get(url, tries=3, timeout=30):
    status = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            status = e.code
            if e.code == 404:
                return 404, None
        except Exception as e:
            status = "ERR:" + str(e)[:80]
        time.sleep(2 * (i + 1))
    return status, None


def decode_records(raw):
    n = len(raw) // 24
    return [struct.unpack(">IIIIIf", raw[i * 24:(i + 1) * 24]) for i in range(n)]


def env_ok(o, h, l, c):
    return l <= min(o, c) and h >= max(o, c) and h >= l


def interpret_year(recs, year, price_range):
    """Try divisors and field orders; pick the best by plausibility."""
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
        return {"bars": 0}
    bars = sorted(bars, key=lambda b: b["date"])
    dates = [b["date"] for b in bars]
    dups = len(dates) - len(set(dates))
    invalid = sum(1 for b in bars if not env_ok(b["o"], b["h"], b["l"], b["c"]))
    zero = sum(1 for b in bars if b["h"] == b["l"])
    weekend = sum(1 for d in set(dates)
                  if dt.date.fromisoformat(d).weekday() >= 5)
    gaps = []
    uniq = sorted(set(dates))
    for a, b in zip(uniq, uniq[1:]):
        g = (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
        if g > 4:
            gaps.append([a, b, g])
    out = {
        "bars": len(bars),
        "first_date": dates[0],
        "last_date": dates[-1],
        "duplicate_dates": dups,
        "ohlc_invalid": invalid,
        "zero_range_bars": zero,
        "weekend_dated_bars": weekend,
        "gaps_over_4_days": len(gaps),
        "gap_examples": gaps[:5],
        "price_min": round(min(b["l"] for b in bars), 6),
        "price_max": round(max(b["h"] for b in bars), 6),
        "first3": [[b["date"], b["o"], b["h"], b["l"], b["c"]] for b in bars[:3]],
        "last3": [[b["date"], b["o"], b["h"], b["l"], b["c"]] for b in bars[-3:]],
    }
    if extra:
        out.update(extra)
    return out


def probe_dukascopy():
    this_year = dt.datetime.now(dt.timezone.utc).year
    results = {}
    for name, sym, prange in DUKA:
        all_bars, notes, chosen = [], [], None
        for year in range(2016, this_year + 1):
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
            div, order = chosen[0], chosen[1]
            all_bars.extend(build_bars(recs, year, div, order))
            time.sleep(0.5)
        extra = {"divisor": chosen[0] if chosen else None,
                 "field_order": chosen[1] if chosen else None,
                 "interpretation_check(plausible,envelope_rate)":
                     list(chosen[2]) if chosen else None,
                 "year_notes": notes}
        results[name] = summarize(all_bars, extra)
    return results


def parse_em(text):
    d = json.loads(text)
    klines = d["data"]["klines"]
    bars = []
    for line in klines:
        p = line.split(",")
        # f51 date, f52 open, f53 close, f54 high, f55 low, f56 volume, f57 amount
        bars.append({"date": p[0], "o": float(p[1]), "c": float(p[2]),
                     "h": float(p[3]), "l": float(p[4]), "v": float(p[5]),
                     "amt": float(p[6])})
    return bars


def probe_etfs():
    results = {}
    for name, secid in ETFS:
        res = {}
        series = {}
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
            res["adjustment_check"] = {
                "common_dates": len(common),
                "dates_where_close_differs": diff,
                "note": "differs>0 means adjustment factors exist; unadjusted "
                        "prices must be used for fills",
            }
            amts = [b["amt"] for b in series["unadjusted"][-20:]]
            if amts:
                res["avg_turnover_last20_cny"] = round(sum(amts) / len(amts))
        results[name] = res
    return results


def main():
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    out = {"run_at_utc": now,
           "dukascopy": probe_dukascopy(),
           "etf_eastmoney": probe_etfs()}
    os.makedirs("results/probe", exist_ok=True)
    with open("results/probe/probe_summary.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    lines = ["# Data probe summary", "", "Run at (UTC): " + now, "",
             "## Dukascopy D1 (BID)", "",
             "| Asset | Bars | First | Last | Invalid OHLC | Dup dates | "
             "Weekend bars | Gaps>4d | Divisor | Order |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for k, v in out["dukascopy"].items():
        lines.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            k, v.get("bars"), v.get("first_date", ""), v.get("last_date", ""),
            v.get("ohlc_invalid", ""), v.get("duplicate_dates", ""),
            v.get("weekend_dated_bars", ""), v.get("gaps_over_4_days", ""),
            v.get("divisor", ""), v.get("field_order", "")))
    lines += ["", "## ETF (Eastmoney)", "",
              "| ETF | Series | Bars | First | Last | Invalid OHLC | Dup | Gaps>4d |",
              "|---|---|---|---|---|---|---|---|"]
    for k, v in out["etf_eastmoney"].items():
        for label in ("unadjusted", "forward_adjusted"):
            s = v.get(label, {})
            lines.append("| {} | {} | {} | {} | {} | {} | {} | {} |".format(
                k, label, s.get("bars", s.get("error", "")),
                s.get("first_date", ""), s.get("last_date", ""),
                s.get("ohlc_invalid", ""), s.get("duplicate_dates", ""),
                s.get("gaps_over_4_days", "")))
        if "adjustment_check" in v:
            lines.append("| {} | adj. check | common {} / differs {} | | | | | |".format(
                k, v["adjustment_check"]["common_dates"],
                v["adjustment_check"]["dates_where_close_differs"]))
    with open("results/probe/probe_summary.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
