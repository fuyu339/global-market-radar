"""Automated engineering tests for the research code (synthetic data only)."""
import datetime as dt
import math
import os
import random
import sqlite3
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import bt_engine as E          # noqa: E402
import bt_run as R             # noqa: E402
import mtf as M                # noqa: E402
import p05_count as P          # noqa: E402


def series(n=900, seed=1, base=1.1, vol=0.004):
    rnd = random.Random(seed)
    p, O, H, L, C = base, [], [], [], []
    for k in range(n):
        mean = base * (1 + 0.05 * math.sin(k / 60.0))
        o = p
        c = o + rnd.gauss(0, vol) + 0.03 * (mean - o)
        O.append(o); C.append(c)
        H.append(max(o, c) + abs(rnd.gauss(0, vol * 0.6)))
        L.append(min(o, c) - abs(rnd.gauss(0, vol * 0.6)))
        p = c
    return O, H, L, C


def test_atr_matches_hand_calculation():
    H = [10, 11, 12] + [12] * 20
    L = [9, 9, 10] + [11] * 20
    C = [9.5, 10.5, 11.5] + [11.5] * 20
    atr = P.atr_series(H, L, C)
    tr = [1.0, 2.0, 2.0] + [1.0] * 20          # TR[0] = H-L; then max(H-L, |H-Cp|, |L-Cp|)
    assert atr[19] == pytest.approx(sum(tr[0:20]) / 20)
    assert atr[18] is None


def test_pinbar_boundary_is_strict():
    # range 3, lower shadow exactly 2/3 of the range, no upper shadow -> NOT a pinbar (strict >)
    O, H, L, C = [9.0], [10.0], [7.0], [10.0]
    assert not P.pin(O, H, L, C, 0, "L")
    assert P.pin(O, H, [6.9], C, 0, "L")          # lower 2.1 > 2/3 * 3.1


def test_zone_state_machine_and_no_lookahead():
    O, H, L, C = series()
    atr = P.atr_series(H, L, C)
    z_full, at_full = P.build_zones(H, L, C, atr, 1e-5)
    cut = 600
    atr_c = P.atr_series(H[:cut], L[:cut], C[:cut])
    z_cut, at_cut = P.build_zones(H[:cut], L[:cut], C[:cut], atr_c, 1e-5)

    def snapshot(zones, zones_at, t):
        return sorted((round(zones[zi]["lo"], 9), round(zones[zi]["up"], 9), zones[zi]["kind"],
                       zones[zi]["sb"][t]) for zi in zones_at.get(t, []))
    for t in range(P.WARM if hasattr(P, "WARM") else 250, cut - 1, 7):
        assert snapshot(z_full, at_full, t) == snapshot(z_cut, at_cut, t), "look-ahead at bar %d" % t
    # INVALID is absorbing
    for z in z_full:
        seen_invalid = False
        for t in sorted(z["sb"]):
            if seen_invalid:
                assert z["sb"][t] == "INVALID"
            seen_invalid = seen_invalid or z["sb"][t] == "INVALID"


def plan(d="L", mode="open", cls="FX", entry=100.0, stop=99.0, target=102.0, t_sig=0, t_entry=1, iid="EURUSD"):
    return {"iid": iid, "cls": cls, "dir": d, "mode": mode, "entry": entry, "stop": stop, "target": target,
            "t_sig": t_sig, "t_entry": t_entry, "valid": 3}


def test_same_bar_stop_and_target_conservative_vs_optimistic():
    O = [100, 100, 100, 100]; H = [100, 102.5, 100, 100]; L = [100, 98.5, 100, 100]; C = [100] * 4
    p = plan()
    cons = E.simulate(p, O, H, L, C, 4, 20, True)
    opt = E.simulate(p, O, H, L, C, 4, 20, False)
    assert cons["reason"] == "stop" and cons["amb"]
    assert opt["reason"] == "target"


def test_gap_through_stop_exits_at_open():
    O = [100, 100, 100, 97.0, 97.0]; H = [100, 100.5, 100.2, 97.5, 97.5]
    L = [100, 99.5, 99.8, 96.5, 96.5]; C = [100, 100, 100, 97, 97]
    r = E.simulate(plan(), O, H, L, C, 5, 20, True)
    assert r["reason"] == "stop_gap" and r["xp"] == 97.0 and r["R"] < -1.0


def test_etf_t1_ignores_same_day_stop():
    n = 30
    O = [100.0] * n; H = [100.3] * n; L = [99.6] * n; C = [100.0] * n
    L[1] = 98.0                                    # entry-bar low breaches the stop (99.0)
    fx = E.simulate(plan(), O, H, L, C, n, 20, True)
    etf = E.simulate(plan(cls="ETF", iid="510300"), O, H, L, C, n, 20, True)
    assert fx["reason"] == "stop"
    assert etf["status"] == "ok" and etf["reason"] == "time"


def test_costs_reduce_results_monotonically():
    O = [100, 100, 100, 102.2, 100]; H = [100, 100.5, 100.4, 102.5, 100]; L = [100, 99.8, 99.9, 102.0, 100]; C = [100] * 5
    r = E.simulate(plan(), O, H, L, C, 5, 20, True)
    nets = [(r["gross"] - m * r["cost1"]) / r["risk"] for m in (0, 1, 2, 3)]
    assert all(a > b for a, b in zip(nets, nets[1:]))


def test_sealed_run_never_loads_data_after_valid_end(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    os.makedirs("cache/data")
    con = sqlite3.connect("cache/data/radar.db")
    con.executescript("""CREATE TABLE instruments(id TEXT PRIMARY KEY, name TEXT, cls TEXT, tick REAL, source TEXT, price_basis TEXT, official_name TEXT);
    CREATE TABLE clean_bars(instrument TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL, amount REAL, adj_open REAL, adj_high REAL, adj_low REAL, adj_close REAL, PRIMARY KEY(instrument,date));""")
    con.execute("INSERT INTO instruments VALUES ('EURUSD','x','FX',1e-5,'x','x',NULL)")
    O, H, L, C = series(4000)
    d = dt.date(2010, 1, 4)
    for i in range(4000):
        while d.weekday() >= 5:
            d += dt.timedelta(days=1)
        con.execute("INSERT INTO clean_bars VALUES ('EURUSD',?,?,?,?,?,1,NULL,NULL,NULL,NULL,NULL)",
                    (d.isoformat(), O[i], H[i], L[i], C[i]))
        d += dt.timedelta(days=1)
    con.commit(); con.close()
    R.NSIM = 5
    R.main("sealed")
    import csv
    rows = list(csv.DictReader(open("results/bt/trades_sealed.csv")))
    import json
    split = json.load(open("results/bt/bt_sealed.json"))["split"]
    assert rows, "expected some trades on synthetic data"
    assert max(r["exit_date"] for r in rows) <= split["valid_end"]


def test_oos_mode_refuses_without_frozen_rules(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit):
        R.main("oos")


def test_weekly_monthly_aggregation_drops_incomplete_final_period():
    d = dt.date(2024, 1, 1)                  # Monday
    dates = [d + dt.timedelta(days=i) for i in range(0, 10) if (d + dt.timedelta(days=i)).weekday() < 5]
    n = len(dates)
    O = list(range(n)); H = [x + 1 for x in O]; L = [x - 1 for x in O]; C = [x + 0.5 for x in O]
    W, widx = M.weekly(dates[:-1], O[:-1], H[:-1], L[:-1], C[:-1])   # ends on Thursday of week 2
    assert len(W["C"]) == 1                                         # only the full first week
    assert widx[-1] == 1                                            # partial week points past the last bar
    assert W["H"][0] == max(H[:5]) and W["L"][0] == min(L[:5])
