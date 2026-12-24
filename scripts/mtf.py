"""Weekly / monthly aggregation, zones with a star proxy, and multi-timeframe lookups."""
import collections
import datetime as dt

import p05_count as P


def group_bars(dates, O, H, L, C, keyfn, complete_fn):
    groups, cur, curk = [], [], None
    for i, d in enumerate(dates):
        k = keyfn(d)
        if k != curk:
            if cur:
                groups.append(cur)
            cur, curk = [], k
        cur.append(i)
    if cur:
        groups.append(cur)
    # drop an incomplete final group
    if groups and not complete_fn(dates[groups[-1][-1]]):
        partial = groups[-1]
        groups = groups[:-1]
    else:
        partial = None
    A = {"O": [], "H": [], "L": [], "C": [], "date": []}
    idx_of = [None] * len(dates)
    for g, members in enumerate(groups):
        A["O"].append(O[members[0]])
        A["H"].append(max(H[i] for i in members))
        A["L"].append(min(L[i] for i in members))
        A["C"].append(C[members[-1]])
        A["date"].append(dates[members[-1]])
        for i in members:
            idx_of[i] = g
    if partial:
        for i in partial:
            idx_of[i] = len(groups)          # points past the last complete bar
    return A, idx_of


def weekly(dates, O, H, L, C):
    return group_bars(dates, O, H, L, C, lambda d: d.isocalendar()[:2],
                      lambda d: d.weekday() == 4)


def monthly(dates, O, H, L, C):
    return group_bars(dates, O, H, L, C, lambda d: (d.year, d.month),
                      lambda d: (d + dt.timedelta(days=3)).month != d.month)


def build_zones_n(H, L, C, atr, tick, n, window=120, min_gap=5):
    """Generalised zone builder (swing confirmation n, window bars)."""
    N = len(C)
    hp = [i for i in range(n, N - n)
          if all(H[i] > H[i - j] for j in range(2, n + 1)) and H[i] >= H[i - 1]
          and all(H[i] > H[i + j] for j in range(1, n + 1))]
    lp = [i for i in range(n, N - n)
          if all(L[i] < L[i - j] for j in range(2, n + 1)) and L[i] <= L[i - 1]
          and all(L[i] < L[i + j] for j in range(1, n + 1))]
    zones = []
    for kind, piv, price in (("R", hp, H), ("S", lp, L)):
        for bi, b in enumerate(piv):
            k = b + n
            if k >= N or atr[k] is None:
                continue
            ac = atr[k]
            for a in reversed(piv[:bi]):
                if b - a > window - 1:
                    break
                if b - a < min_gap or abs(price[a] - price[b]) > 0.5 * ac:
                    continue
                lo = min(price[a], price[b]) - 0.1 * ac
                up = max(price[a], price[b]) + 0.1 * ac
                if up - lo > ac:
                    continue
                tests = sum(1 for p_ in piv if p_ <= b and b - p_ <= window - 1 and lo <= price[p_] <= up)
                zones.append({"kind": kind, "lo": lo, "up": up, "ac": ac, "a": a, "b": b,
                              "start": b + n + 1, "end": min(a + window - 1, N - 1), "tests": max(tests, 2)})
    zones_at = collections.defaultdict(list)
    for zi, z in enumerate(zones):
        Bb, Ib = max(tick, 0.1 * z["ac"]), 0.5 * z["ac"]
        st, sb = "INTACT", {}
        for t in range(z["b"] + 1, z["end"] + 1):
            if t >= z["start"]:
                sb[t] = st
                zones_at[t].append(zi)
            if st == "INVALID":
                continue
            c = C[t]
            if z["kind"] == "R":
                st = "INVALID" if c >= z["up"] + Ib else ("BROKEN" if c >= z["up"] + Bb else "INTACT")
            else:
                st = "INVALID" if c <= z["lo"] - Ib else ("BROKEN" if c <= z["lo"] - Bb else "INTACT")
        z["sb"], z["Bb"] = sb, Bb
    return zones, zones_at


def overlap_frac(a, b):
    lo, up = max(a["lo"], b["lo"]), min(a["up"], b["up"])
    if up <= lo:
        return 0.0
    return (up - lo) / max(min(a["up"] - a["lo"], b["up"] - b["lo"]), 1e-12)


class MTF:
    def __init__(self, dates, O, H, L, C, tick):
        self.W, self.widx = weekly(dates, O, H, L, C)
        self.M, self.midx = monthly(dates, O, H, L, C)
        self.wz, self.wz_at = ([], {}) if len(self.W["C"]) < 60 else self._zones(self.W, tick, 2)
        self.mz, self.mz_at = ([], {}) if len(self.M["C"]) < 30 else self._zones(self.M, tick, 1)

    @staticmethod
    def _zones(A, tick, n):
        atr = P.atr_series(A["H"], A["L"], A["C"])
        return build_zones_n(A["H"], A["L"], A["C"], atr, tick, n)

    def active(self, t):
        """Active INTACT weekly and monthly zones usable for D1 bar t, each with a star value."""
        w, m = self.widx[t], self.midx[t]
        wl = [(zi, self.wz[zi]) for zi in self.wz_at.get(w, []) if self.wz[zi]["sb"].get(w) == "INTACT"] if w is not None else []
        ml = [(zi, self.mz[zi]) for zi in self.mz_at.get(m, []) if self.mz[zi]["sb"].get(m) == "INTACT"] if m is not None else []
        out = []
        for tf, lst, other in (("W1", wl, ml), ("MN", ml, wl)):
            for zi, z in lst:
                stars = 4.0 if z["tests"] >= 3 else 3.5
                for _, o in other:
                    if o["kind"] == z["kind"] and overlap_frac(z, o) >= 0.5:
                        stars = 5.0 if (z["tests"] + o["tests"]) >= 3 and (z["tests"] >= 3 or o["tests"] >= 3) else 4.5
                        break
                out.append({"tf": tf, "zi": zi, "z": z, "stars": stars, "key": (tf, zi)})
        return out
