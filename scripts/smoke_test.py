import json
import os
import time
import datetime
import urllib.request
import urllib.error

UA = {"User-Agent": "Mozilla/5.0 (research smoke test)"}


def parse_yahoo(text):
    d = json.loads(text)
    return len(d["chart"]["result"][0]["timestamp"])


def parse_eastmoney(text):
    d = json.loads(text)
    return len(d["data"]["klines"])


TESTS = [
    ("Yahoo EURUSD D1",
     "https://query1.finance.yahoo.com/v8/finance/chart/EURUSD%3DX?range=1mo&interval=1d",
     parse_yahoo),
    ("Yahoo XAUUSD D1",
     "https://query1.finance.yahoo.com/v8/finance/chart/XAUUSD%3DX?range=1mo&interval=1d",
     parse_yahoo),
    ("Dukascopy EURUSD day candles (reachability only)",
     "https://datafeed.dukascopy.com/datafeed/EURUSD/2024/BID_candles_day_1.bi5",
     None),
    ("Eastmoney 510300 D1",
     "https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=1.510300"
     "&klt=101&fqt=0&beg=20240101&end=20500101"
     "&fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57",
     parse_eastmoney),
    ("Tencent 510300 D1",
     "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=sh510300,day,,,100,qfq",
     None),
    ("Stooq EURUSD D1",
     "https://stooq.com/q/d/l/?s=eurusd&i=d",
     None),
]


def run_one(name, url, parser):
    result = {"name": name, "url": url, "ok": False}
    for attempt in range(2):
        t0 = time.time()
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=15) as r:
                body = r.read()
                result["status"] = r.status
                result["bytes"] = len(body)
                result["seconds"] = round(time.time() - t0, 2)
                text = body.decode("utf-8", errors="replace")
                result["preview"] = text[:150].replace("\n", " ")
                result["ok"] = r.status == 200 and len(body) > 0
                if parser and result["ok"]:
                    try:
                        result["rows"] = parser(text)
                    except Exception as e:
                        result["parse_error"] = str(e)[:150]
                break
        except urllib.error.HTTPError as e:
            result["status"] = e.code
            result["error"] = "HTTPError"
        except Exception as e:
            result["error"] = str(e)[:150]
        time.sleep(2)
    return result


def main():
    results = [run_one(*t) for t in TESTS]
    os.makedirs("results/smoke", exist_ok=True)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with open("results/smoke/smoke_report.json", "w", encoding="utf-8") as f:
        json.dump({"run_at_utc": now, "results": results}, f,
                  ensure_ascii=False, indent=2)
    lines = ["# Smoke test report", "", "Run at (UTC): " + now, "",
             "| Source | OK | Status | Bytes | Rows | Note |",
             "|---|---|---|---|---|---|"]
    for r in results:
        note = r.get("error") or r.get("parse_error") or ""
        lines.append("| {} | {} | {} | {} | {} | {} |".format(
            r["name"], r["ok"], r.get("status", ""), r.get("bytes", ""),
            r.get("rows", ""), note))
    with open("results/smoke/smoke_report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
