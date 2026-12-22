"""Probe Yahoo (raw OHLC + dividend/split events) and Sina factor files for ETF adjustment."""
import datetime as dt, json, os, time, urllib.error, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
ETFS = [("510300", "SS", "sh"), ("159915", "SZ", "sz"), ("512480", "SS", "sh"), ("513100", "SS", "sh")]
def get(url, tries=2):
    last = None
    for i in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30)
            return r.status, r.read().decode("utf-8", errors="replace"), None
        except urllib.error.HTTPError as e:
            last = "HTTP %s" % e.code
        except Exception as e:
            last = str(e)[:80]
        time.sleep(3)
    return None, None, last
def tencent(code, mk):
    rows, end = {}, ""
    for _ in range(10):
        st, body, err = get("https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=%s%s,day,,%s,2000," % (mk, code, end))
        if not body: return None
        try: arr = json.loads(body)["data"][mk + code].get("day") or []
        except Exception: return None
        if not arr: break
        new = 0
        for r in arr:
            if r[0] not in rows: rows[r[0]] = (float(r[1]), float(r[3]), float(r[4]), float(r[2])); new += 1
        if new == 0: break
        end = (dt.date.fromisoformat(min(r[0] for r in arr)) - dt.timedelta(days=1)).isoformat()
        time.sleep(1)
    return rows
out = {"run_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "yahoo": [], "sina": []}
for code, suf, mk in ETFS:
    sym = "%s.%s" % (code, suf)
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/%s?range=max&interval=1d"
           "&events=div%%7Csplit&includeAdjustedClose=true" % sym)
    st, body, err = get(url)
    item = {"code": code, "status": st, "err": err}
    if body:
        try:
            res = json.loads(body)["chart"]["result"][0]
            ts = res["timestamp"]; q = res["indicators"]["quote"][0]
            adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose")
            ev = res.get("events", {})
            divs = ev.get("dividends", {}); spl = ev.get("splits", {})
            tz = dt.timedelta(hours=8)
            ydates = [(dt.datetime.fromtimestamp(t, dt.timezone.utc) + tz).date().isoformat() for t in ts]
            ymap = {d: (q["open"][i], q["high"][i], q["low"][i], q["close"][i]) for i, d in enumerate(ydates)
                    if q["close"][i] is not None}
            item.update({"rows": len(ymap), "first": ydates[0], "last": ydates[-1], "has_adjclose": adj is not None,
                         "dividends": len(divs), "div_sum": round(sum(v["amount"] for v in divs.values()), 4),
                         "dividend_sample": [(dt.datetime.fromtimestamp(int(k), dt.timezone.utc).date().isoformat(), v["amount"]) for k, v in list(divs.items())[:5]],
                         "splits": [(dt.datetime.fromtimestamp(int(k), dt.timezone.utc).date().isoformat(), v.get("numerator"), v.get("denominator")) for k, v in spl.items()]})
            tx = tencent(code, mk)
            if tx:
                common = sorted(set(tx) & set(ymap)); ok = 0; bad = []
                for d in common:
                    if all(abs(tx[d][k] - ymap[d][k]) <= 0.0015 for k in range(4)): ok += 1
                    elif len(bad) < 3: bad.append([d, tx[d], ymap[d]])
                item["vs_tencent"] = {"common": len(common), "match": ok, "rate": round(ok / len(common), 4) if common else None, "bad": bad}
        except Exception as e:
            item["parse_err"] = str(e)[:100]
    out["yahoo"].append(item); print("YAHOO", item, flush=True); time.sleep(3)
    for kind in ("hfq", "qfq"):
        st, body, err = get("https://finance.sina.com.cn/realstock/company/%s%s/%s.js" % (mk, code, kind))
        out["sina"].append({"code": code, "kind": kind, "status": st, "err": err, "len": len(body) if body else None,
                            "head": body[:160] if body else None})
        print("SINA", code, kind, st, err, (body or "")[:80], flush=True); time.sleep(2)
os.makedirs("results/probe", exist_ok=True)
json.dump(out, open("results/probe/etf_sources2.json", "w"), ensure_ascii=False, indent=2)
