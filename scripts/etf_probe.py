"""Probe alternative ETF daily-data routes from GitHub Actions (summary only)."""
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.request

UA_B = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
ETFS = [("510300", "sh", "1.510300"), ("159915", "sz", "0.159915"),
        ("512480", "sh", "1.512480"), ("513100", "sh", "1.513100")]


def get(url, headers, timeout=25):
    t = time.time()
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout)
        body = r.read().decode("utf-8", errors="replace")
        return r.status, body, round(time.time() - t, 1), None
    except urllib.error.HTTPError as e:
        return e.code, None, round(time.time() - t, 1), "HTTPError"
    except Exception as e:
        return None, None, round(time.time() - t, 1), str(e)[:90]


def em_url(host, secid, fqt):
    return ("https://%s/api/qt/stock/kline/get?secid=%s&klt=101&fqt=%d&beg=19900101&end=20500101"
            "&fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57" % (host, secid, fqt))


def main():
    out = {"run_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "eastmoney": [], "tencent": []}
    h_plain = {"User-Agent": "Mozilla/5.0"}
    h_browser = {"User-Agent": UA_B, "Referer": "https://quote.eastmoney.com/", "Accept": "*/*",
                 "Accept-Language": "zh-CN,zh;q=0.9", "Connection": "close"}
    variants = [("plain", "push2his.eastmoney.com", h_plain),
                ("browser_headers", "push2his.eastmoney.com", h_browser),
                ("host_67", "67.push2his.eastmoney.com", h_browser),
                ("host_19", "19.push2his.eastmoney.com", h_browser)]
    for name, host, hd in variants:
        st, body, sec, err = get(em_url(host, "0.159915", 0), hd)
        rows = None
        if body:
            try:
                rows = len(json.loads(body)["data"]["klines"])
            except Exception as e:
                err = "parse " + str(e)[:60]
        out["eastmoney"].append({"variant": name, "status": st, "rows": rows, "sec": sec, "err": err})
        print("EM", name, st, rows, err, flush=True)
        time.sleep(4)
    for code, ex, secid in ETFS:
        for fq in ("", "qfq"):
            rows_all, pages, err = {}, 0, None
            end = ""
            for _ in range(6):
                url = ("https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=%s%s,day,,%s,2000,%s"
                       % (ex, code, end, fq))
                st, body, sec, e = get(url, h_plain)
                pages += 1
                if not body:
                    err = e or ("status %s" % st)
                    break
                try:
                    j = json.loads(body)["data"][ex + code]
                    arr = j.get("qfqday" if fq == "qfq" else "day") or j.get("day") or []
                except Exception as ex_:
                    err = "parse " + str(ex_)[:60]
                    break
                if not arr:
                    break
                new = 0
                for r in arr:
                    if r[0] not in rows_all:
                        rows_all[r[0]] = r[:6]
                        new += 1
                first = min(r[0] for r in arr)
                if new == 0 or len(arr) < 2000:
                    break
                end = (dt.date.fromisoformat(first) - dt.timedelta(days=1)).isoformat()
                time.sleep(2)
            ds = sorted(rows_all)
            out["tencent"].append({"code": code, "fq": fq or "none", "pages": pages, "rows": len(ds),
                                   "first": ds[0] if ds else None, "last": ds[-1] if ds else None,
                                   "sample_first": rows_all[ds[0]] if ds else None,
                                   "sample_last": rows_all[ds[-1]] if ds else None, "err": err})
            print("TX", code, fq, len(ds), ds[:1], ds[-1:], err, flush=True)
            time.sleep(2)
    os.makedirs("results/probe", exist_ok=True)
    with open("results/probe/etf_sources.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
