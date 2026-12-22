"""Slow, resumable Eastmoney ETF downloader (raw responses -> cache/data/etf_raw).
Eastmoney rate-limits hard, so requests are spaced 2 minutes apart; failures wait 4 minutes."""
import json
import os
import time
import urllib.error
import urllib.request

T0 = time.time()
BUDGET = 5000
OUT = "cache/data/etf_raw"
ETFS = {"510300": "1.510300", "159915": "0.159915", "512480": "1.512480", "513100": "1.513100"}
ORDER = [("159915", 1), ("512480", 1), ("513100", 1), ("510300", 1),
         ("510300", 0), ("159915", 0), ("512480", 0), ("513100", 0)]
URL = ("https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=%s&klt=101&fqt=%d"
       "&beg=19900101&end=20500101&fields1=f1,f2,f3,f4,f5,f6"
       "&fields2=f51,f52,f53,f54,f55,f56,f57")


def log(m):
    print("[%6.0fs] %s" % (time.time() - T0, m), flush=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    status = {}
    for code, fqt in ORDER:
        path = "%s/%s_%d.json" % (OUT, ETFS[code], fqt)
        key = "%s_fqt%d" % (code, fqt)
        if os.path.exists(path):
            status[key] = "cached"
            continue
        status[key] = "failed"
        for attempt in range(6):
            if time.time() - T0 > BUDGET:
                status[key] = "deadline"
                break
            try:
                req = urllib.request.Request(URL % (ETFS[code], fqt), headers={"User-Agent": "Mozilla/5.0"})
                text = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", errors="replace")
                n = len(json.loads(text)["data"]["klines"])
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
                status[key] = "ok:%d" % n
                log("%s ok, %d rows" % (key, n))
                time.sleep(120)
                break
            except Exception as e:
                log("%s attempt %d failed: %s" % (key, attempt + 1, str(e)[:80]))
                time.sleep(240)
    os.makedirs("results/probe", exist_ok=True)
    with open("results/probe/etf_fetch_status.json", "w") as f:
        json.dump(status, f, indent=2)
    log(str(status))


if __name__ == "__main__":
    main()
