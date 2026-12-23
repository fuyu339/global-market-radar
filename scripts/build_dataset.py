"""Stage B: build the research dataset (SQLite) and a data-quality report.
Inputs : cache/duka/clean/*_D1_UTC_merged.csv (FX/gold), Eastmoney (ETFs)
Outputs: cache/data/radar.db (NOT committed), results/dataset/* (summary + hashes only)
Run: python -u scripts/build_dataset.py"""
import collections
import csv
import datetime as dt
import hashlib
import json
import os
import bisect
import sqlite3
import statistics
import time
import urllib.error
import urllib.request

CUTOFF = dt.date(2026, 7, 31)   # research snapshot end; later bars = holdout
CLEAN_DIR = "cache/duka/clean"
DB = "cache/data/radar.db"
OUT = "results/dataset"
UA = {"User-Agent": "Mozilla/5.0 (research dataset build)"}
FX = [("EURUSD", "EUR/USD", "FX", 1e-5), ("GBPUSD", "GBP/USD", "FX", 1e-5),
      ("USDJPY", "USD/JPY", "FX", 1e-3), ("AUDUSD", "AUD/USD", "FX", 1e-5),
      ("EURGBP", "EUR/GBP", "FX", 1e-5), ("XAUUSD", "XAU/USD", "METAL", 1e-3)]
ETFS = [("510300", "1.510300"), ("159915", "0.159915"),
        ("512480", "1.512480"), ("513100", "1.513100")]


LAST_ERR = {"msg": ""}


def get(url, tries=4):
    waits = [5, 15, 30, 60]
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", errors="replace")
        except Exception as e:
            LAST_ERR["msg"] = str(e)[:100]
            print("GET failed:", LAST_ERR["msg"], flush=True)
            time.sleep(waits[min(i, len(waits) - 1)])
    return None


def fetch_cached(secid, fqt, url):
    """Fresh download if possible (3 s pacing); fall back to the cached raw response.
    Cached data is valid for the research snapshot because its cutoff is fixed."""
    os.makedirs("cache/data/etf_raw", exist_ok=True)
    path = "cache/data/etf_raw/%s_%d.json" % (secid, fqt)
    text = get(url % (secid, fqt))
    time.sleep(3)
    if text:
        try:
            parse_em(text)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            return text, "fresh"
        except Exception as e:
            LAST_ERR["msg"] = "parse: " + str(e)[:80]
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read(), "cache"
    return None, "none"


def env_ok(o, h, l, c):
    return l <= min(o, c) and h >= max(o, c) and h >= l


def load_fx(sym):
    p = "%s/%s_D1_UTC_merged.csv" % (CLEAN_DIR, sym)
    if not os.path.exists(p):
        return None
    rows = []
    with open(p) as f:
        for r in csv.DictReader(f):
            rows.append({"date": dt.date.fromisoformat(r["date"]),
                         "o": float(r["open"]), "h": float(r["high"]),
                         "l": float(r["low"]), "c": float(r["close"]),
                         "v": float(r["volume"]), "amt": None,
                         "ao": None, "ah": None, "al": None, "ac": None})
    return rows


def parse_em(text):
    d = json.loads(text)["data"]
    bars = {}
    for line in d["klines"]:
        p = line.split(",")
        bars[p[0]] = (float(p[1]), float(p[3]), float(p[4]), float(p[2]),
                      float(p[5]), float(p[6]))   # o,h,l,c,vol,amt
    return d.get("name"), bars


def read_cached(secid, fqt):
    path = "cache/data/etf_raw/%s_%d.json" % (secid, fqt)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read()
    return None


def tencent_unadj(secid):
    """Unadjusted daily bars from Tencent (independent source). date -> (o,h,l,c,vol)."""
    mk = "sh" if secid.startswith("1.") else "sz"
    code = secid.split(".")[1]
    rows, end = {}, ""
    for _ in range(10):
        url = ("https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=%s%s,day,,%s,2000,"
               % (mk, code, end))
        text = get(url, tries=3)
        time.sleep(1)
        if not text:
            return None
        try:
            arr = json.loads(text)["data"][mk + code].get("day") or []
        except Exception:
            return None
        if not arr:
            break
        new = 0
        for r in arr:
            if r[0] not in rows:
                rows[r[0]] = (float(r[1]), float(r[3]), float(r[4]), float(r[2]), float(r[5]))
                new += 1
        if new == 0:
            break
        first = min(r[0] for r in arr)
        end = (dt.date.fromisoformat(first) - dt.timedelta(days=1)).isoformat()
    return rows


def sina_qfq(secid):
    """Forward-adjustment factor schedule from Sina: sorted [(date, s)]. s(t) = s of the
    record with the greatest d <= t (validated against Eastmoney qfq where available)."""
    mk = "sh" if secid.startswith("1.") else "sz"
    code = secid.split(".")[1]
    text = get("https://finance.sina.com.cn/realstock/company/%s%s/qfq.js" % (mk, code), tries=3)
    if not text:
        return None
    try:
        j = json.loads(text[text.index("{"):text.rindex("}") + 1])
        recs = sorted((r["d"], float(r["s"])) for r in j["data"])
        return recs
    except Exception as e:
        print("sina parse failed:", str(e)[:80], flush=True)
        return None


def jump_stats(rows, key):
    worst = (0.0, None)
    top = []
    for a, b in zip(rows, rows[1:]):
        if a[key] and b[key]:
            r = b[key] / a[key] - 1
            top.append((abs(r), b["date"].isoformat(), round(r, 4)))
    top.sort(reverse=True)
    return top[:3]


def load_etf(secid, now_utc):
    em0, em1 = read_cached(secid, 0), read_cached(secid, 1)
    tx = tencent_unadj(secid)
    info, name, raw0, adj = {}, None, None, None
    if em0:
        name, raw0 = parse_em(em0)
    if em1:
        _, adj = parse_em(em1)
    if raw0:
        unadj = raw0
        info["unadjusted_source"] = "eastmoney (cache)"
    elif tx:
        unadj = {d: (v[0], v[1], v[2], v[3], v[4], None) for d, v in tx.items()}
        info["unadjusted_source"] = "tencent"
    else:
        return None, None, {"error": "no unadjusted source available"}
    sina = sina_qfq(secid)
    sina_adj = None
    if sina:
        ds_ = [d for d, _ in sina]
        def fac(dstr):
            i = bisect.bisect_right(ds_, dstr) - 1
            return sina[max(i, 0)][1]
        sina_adj = {d: tuple(v * fac(d) for v in (u[0], u[1], u[2], u[3])) for d, u in unadj.items()}
        info["sina_factor_records"] = [[d, s_] for d, s_ in sina]
        if adj:
            common_ = sorted(set(adj) & set(sina_adj))
            diffs = [abs(sina_adj[d][3] / adj[d][3] - 1) for d in common_ if adj[d][3]]
            info["adj_xcheck_vs_eastmoney"] = {
                "common": len(common_),
                "max_rel_diff_close": round(max(diffs), 5) if diffs else None,
                "share_within_0.3pct": round(sum(1 for x in diffs if x <= 0.003) / len(diffs), 4) if diffs else None}
    if sina_adj:
        adj = {d: v for d, v in sina_adj.items()}
        info["adjusted_source"] = "sina qfq factors x unadjusted (derived)"
    else:
        info["adjusted_source"] = "eastmoney_qfq (cache)" if adj else "MISSING (structure uses unadjusted)"
    if raw0 and tx:
        common = sorted(set(raw0) & set(tx))
        match, ratios, bad = 0, [], []
        for d in common:
            e, t = raw0[d], tx[d]
            if all(abs(e[k] - t[k]) <= 0.0011 for k in range(4)):
                match += 1
            elif len(bad) < 3:
                bad.append([d, list(e[:4]), list(t[:4])])
            if e[5] and t[3]:
                ratios.append(t[4] * 100 * t[3] / e[5])
        info["xcheck"] = {"common": len(common), "match": match,
                          "match_rate": round(match / len(common), 4) if common else 0,
                          "coverage_vs_eastmoney": round(len(common) / len(raw0), 4),
                          "tencent_vol_to_amount_ratio_median":
                              round(statistics.median(ratios), 3) if ratios else None,
                          "first_mismatches": bad}
    now_cst = now_utc + dt.timedelta(hours=8)
    rows, dropped_incomplete, no_adj = [], 0, 0
    for ds in sorted(unadj):
        d = dt.date.fromisoformat(ds)
        if d > now_cst.date() or (d == now_cst.date() and now_cst.time() < dt.time(15, 30)):
            dropped_incomplete += 1
            continue
        o, h, l, c, v, amt = unadj[ds]
        if adj and ds in adj:
            ao, ah, al, ac = adj[ds][0], adj[ds][1], adj[ds][2], adj[ds][3]
        else:
            no_adj += 1
            ao, ah, al, ac = o, h, l, c
        rows.append({"date": d, "o": o, "h": h, "l": l, "c": c, "v": v, "amt": amt,
                     "ao": ao, "ah": ah, "al": al, "ac": ac})
    info["top_jumps_unadjusted"] = jump_stats(rows, "c")
    info["top_jumps_adjusted"] = jump_stats(rows, "ac")
    info["dropped_incomplete_bars"] = dropped_incomplete
    info["bars_without_adjusted_value"] = no_adj
    return name, rows, info


def gaps(dates, limit):
    out = []
    for a, b in zip(dates, dates[1:]):
        g = (b - a).days
        if g > limit:
            out.append([a.isoformat(), b.isoformat(), g])
    return out


def row_key(r):
    f = lambda x: "" if x is None else repr(x)
    return ",".join([r["date"].isoformat(), f(r["o"]), f(r["h"]), f(r["l"]), f(r["c"]),
                     f(r["v"]), f(r["amt"]), f(r["ao"]), f(r["ah"]), f(r["al"]), f(r["ac"])])


def main():
    now = dt.datetime.now(dt.timezone.utc)
    os.makedirs("cache/data", exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(DB):
        os.remove(DB)
    con = sqlite3.connect(DB)
    con.executescript("""
    CREATE TABLE instruments(id TEXT PRIMARY KEY, name TEXT, cls TEXT, tick REAL,
        source TEXT, price_basis TEXT, official_name TEXT);
    CREATE TABLE clean_bars(instrument TEXT, date TEXT, open REAL, high REAL, low REAL,
        close REAL, volume REAL, amount REAL, adj_open REAL, adj_high REAL, adj_low REAL,
        adj_close REAL, PRIMARY KEY(instrument, date));
    CREATE TABLE holdout_bars AS SELECT * FROM clean_bars WHERE 0;
    CREATE TABLE data_quality(instrument TEXT PRIMARY KEY, first_date TEXT, last_date TEXT,
        bars INTEGER, holdout_bars INTEGER, invalid_ohlc INTEGER, dup_dates INTEGER,
        gaps_over_4d INTEGER, grade TEXT, notes TEXT);
    CREATE TABLE snapshot(id TEXT, cutoff TEXT, built_at TEXT);
    CREATE TABLE snapshot_hash(instrument TEXT, sha256 TEXT, bars INTEGER);
    """)
    series = []
    for sym, name, cls, tick in FX:
        rows = load_fx(sym)
        if rows is None:
            series.append((sym, name, cls, tick, "Dukascopy BID D1 (UTC day)", "spot", None,
                           None, {"error": "clean csv missing"}))
            continue
        series.append((sym, name, cls, tick, "Dukascopy BID D1 (UTC day, flats dropped, "
                       "Sunday merged)", "spot", None, rows, {}))
    for code, secid in ETFS:
        nm, rows, info = load_etf(secid, now)
        series.append((code, nm or code, "ETF", 0.001, "Eastmoney D1 (unadjusted + qfq)",
                       "unadjusted for fills; qfq for structure", nm, rows, info))
    report, hashes = [], {}
    for (iid, name, cls, tick, src, basis, official, rows, info) in series:
        if rows is None:
            report.append({"id": iid, "error": info.get("error")})
            continue
        con.execute("INSERT INTO instruments VALUES (?,?,?,?,?,?,?)",
                    (iid, name, cls, tick, src, basis, official))
        rows.sort(key=lambda r: r["date"])
        res = [r for r in rows if r["date"] <= CUTOFF]
        hold = [r for r in rows if r["date"] > CUTOFF]
        for tbl, rs in (("clean_bars", res), ("holdout_bars", hold)):
            con.executemany("INSERT OR REPLACE INTO %s VALUES (?,?,?,?,?,?,?,?,?,?,?,?)" % tbl,
                            [(iid, r["date"].isoformat(), r["o"], r["h"], r["l"], r["c"],
                              r["v"], r["amt"], r["ao"], r["ah"], r["al"], r["ac"]) for r in rs])
        dates = [r["date"] for r in res]
        invalid = sum(1 for r in res if not env_ok(r["o"], r["h"], r["l"], r["c"]))
        dup = len(dates) - len(set(dates))
        g4 = gaps(dates, 4)
        big = gaps(dates, 10 if cls == "ETF" else 4)
        notes = []
        grade = "A"
        if invalid or dup:
            grade = "C"
            notes.append("invalid/dup present")
        if cls == "ETF" and any(x[2] > 20 for x in big):
            grade = "B"
            notes.append("gap >20 days present, check calendar")
        xc = info.get("xcheck") if isinstance(info, dict) else None
        if xc and xc.get("match_rate", 0) >= 0.99 and xc.get("coverage_vs_eastmoney", 0) >= 0.95 \
                and grade == "A":
            grade = "S"
            notes.append("independent cross-check passed (Tencent vs Eastmoney unadjusted)")
        else:
            notes.append("single source; S needs independent same-definition check (pending)")
        tj = info.get("top_jumps_adjusted") if isinstance(info, dict) else None
        if tj and tj[0][0] > 0.25:
            grade = "C"
            notes.append("adjusted series still has a >25%% daily jump on %s: possible unhandled split" % tj[0][1])
        if isinstance(info, dict) and str(info.get("adjusted_source", "")).startswith("MISSING"):
            grade = "B" if grade in ("A", "S") else grade
            notes.append("adjusted series missing: structure uses unadjusted prices")
        if iid == "EURUSD":
            notes.append("hourly->daily match verified on 2 months (same provider)")
        cov = None
        if cls != "ETF" and dates:
            wk = sum(1 for d in range((dates[-1] - dates[0]).days + 1)
                     if (dates[0] + dt.timedelta(days=d)).weekday() < 5)
            cov = round(len(dates) / wk, 4)
        avg_amt = None
        if cls == "ETF" and res:
            last20 = [r["amt"] for r in res[-20:] if r["amt"] is not None]
            avg_amt = round(sum(last20) / len(last20)) if last20 else None
        h = hashlib.sha256("\n".join(row_key(r) for r in res).encode()).hexdigest()
        hashes[iid] = {"sha256": h, "bars": len(res)}
        con.execute("INSERT INTO snapshot_hash VALUES (?,?,?)", (iid, h, len(res)))
        con.execute("INSERT INTO data_quality VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (iid, dates[0].isoformat() if dates else None,
                     dates[-1].isoformat() if dates else None, len(res), len(hold), invalid,
                     dup, len(g4), grade, "; ".join(notes)))
        report.append({"id": iid, "name": name, "official_name": official, "cls": cls,
                       "bars": len(res), "holdout_bars": len(hold),
                       "first": dates[0].isoformat() if dates else None,
                       "last": dates[-1].isoformat() if dates else None,
                       "invalid": invalid, "dup": dup, "gaps_over_4d": len(g4),
                       "gap_examples_over_10d": [x for x in gaps(dates, 10)][:6],
                       "coverage_vs_weekdays": cov, "avg_turnover_20d_cny": avg_amt,
                       "grade": grade, "info": info})
    snap_id = "snap-" + CUTOFF.isoformat()
    con.execute("INSERT INTO snapshot VALUES (?,?,?)", (snap_id, CUTOFF.isoformat(),
                                                         now.isoformat()))
    con.commit()
    con.close()
    manifest = {"snapshot_id": snap_id, "cutoff": CUTOFF.isoformat(),
                "built_at_utc": now.isoformat(), "hashes": hashes}
    with open(OUT + "/manifest.json", "w", encoding="utf-8") as f:
        json.dump({"manifest": manifest, "report": report}, f, ensure_ascii=False, indent=2)
    L = ["# Research dataset report", "", "Snapshot: %s (cutoff %s)" % (snap_id, CUTOFF),
         "Built at (UTC): " + now.isoformat(),
         "Bars after the cutoff are stored as HOLDOUT and must not be inspected "
         "until rules are frozen.", "",
         "| ID | Name | Class | Bars | Holdout | First | Last | Invalid | Dup | Gaps>4d | "
         "Coverage | Avg turnover 20d (CNY) | Grade |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in report:
        if "error" in r:
            L.append("| %s | ERROR: %s |" % (r["id"], r["error"]))
            continue
        L.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            r["id"], r["official_name"] or r["name"], r["cls"], r["bars"], r["holdout_bars"],
            r["first"], r["last"], r["invalid"], r["dup"], r["gaps_over_4d"],
            r["coverage_vs_weekdays"], r["avg_turnover_20d_cny"], r["grade"]))
    L += ["", "## ETF details", ""]
    for r in report:
        if r.get("cls") == "ETF":
            L.append("- %s: %s; gaps>10d: %s" % (r["id"], r["info"], r["gap_examples_over_10d"]))
    with open(OUT + "/dataset_report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("done", flush=True)


if __name__ == "__main__":
    main()
