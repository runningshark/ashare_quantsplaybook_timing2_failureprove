# -*- coding: utf-8 -*-
"""A股第九轮：QuantsPlaybook（hugo2046，提交 3f83a77）复现的券商研报择时策略。py r9.py（写 results/results9.json）。
规则见《事先登记_A股第九轮.md》。指数统计沿用第一轮（engine1.idx_stats）。"""
import json, os
import numpy as np
import pandas as pd
import engine1 as E1
from engine1 import P, D, T, idx_stats
from common import ETF_SIDE, H, _read

E1.THR = 3.1
CAL = pd.DatetimeIndex(P["cal_all"]); IX = np.searchsorted(CAL, D)


def ohlc(code):
    return {k: pd.Series(_read(code, k, CAL)[IX]).ffill() for k in ("open", "high", "low", "close")}


def rsrs_parts(code, n):
    o = ohlc(code); h, l = o["high"], o["low"]
    cov = h.rolling(n).cov(l); var = l.rolling(n).var()
    beta = cov / var; r2 = h.rolling(n).corr(l) ** 2
    return beta, r2, o["close"]


def band(x, up, dn, filt=None):
    """x > up 买入，x < dn 卖出，中间保持。filt 是买入时还要满足的条件。"""
    pos = np.zeros(T); cur = 0.0
    xv = np.asarray(x, float)
    for t in range(T):
        v = xv[t]
        if not np.isnan(v):
            if v > up and (filt is None or filt[t]): cur = 1.0
            elif v < dn: cur = 0.0
        pos[t] = cur
    return pos


def zscore(beta, m):
    return (beta - beta.rolling(m, min_periods=m).mean()) / beta.rolling(m, min_periods=m).std()


def rsrs_slope(code="sh000300", n=18):
    beta, _, _ = rsrs_parts(code, n); return band(beta, 1.0, 0.8)


def rsrs_z(code="sh000300", n=18, m=600, s=0.7, price_filter=False):
    beta, _, c = rsrs_parts(code, n); z = zscore(beta, m)
    filt = None
    if price_filter:
        ma = c.rolling(20).mean(); filt = (ma.shift(1) > ma.shift(3)).values
    return band(z, s, -s, filt)


def rsrs_right(code="sh000300", n=16, m=300, s=0.7):
    beta, r2, _ = rsrs_parts(code, n); x = zscore(beta, m) * r2 * beta
    return band(x, s, -s)


def llt(code="sh000300", d=60):
    p = ohlc(code)["close"].values; a = 2 / (d + 1); L = np.zeros(T)
    L[0], L[1] = p[0], p[1]
    for i in range(2, T):
        L[i] = (a - a * a / 4) * p[i] + (a * a / 2) * p[i - 1] - (a - 3 * a * a / 4) * p[i - 2] + 2 * (1 - a) * L[i - 1] - (1 - a) ** 2 * L[i - 2]
    pos = np.zeros(T); pos[1:] = (L[1:] > L[:-1]).astype(float); return pos


def moment(code="sh000300", fixed=None):
    c = ohlc(code)["close"]; r = c.pct_change().fillna(0.0)
    m5 = (r ** 5).rolling(20).mean()
    grid = [round(0.05 * k, 2) for k in range(1, 11)]
    sig = {a: (m5.ewm(alpha=a, adjust=False).mean().diff() > 0).astype(float).values for a in grid}
    if fixed is not None: return sig[fixed]
    rv = r.values; pos = np.zeros(T); best = 0.2
    for t in range(T):
        if t >= 110 and (t - 110) % 90 == 0:      # 每 90 天，用之前 90 天选 α
            sc = {a: float(np.sum(sig[a][t - 91:t - 1] * rv[t - 90:t])) for a in grid}
            best = max(sc, key=sc.get)
        pos[t] = sig[best][t] if t >= 110 else 0.0
    return pos


def alligator(code="sh000300"):
    o = ohlc(code); med = (o["high"] + o["low"]) / 2
    sm = lambda n: med.ewm(alpha=1 / n, adjust=False).mean()
    jaw, teeth, lips = sm(13).shift(8), sm(8).shift(5), sm(5).shift(3)
    return ((lips > teeth) & (teeth > jaw)).astype(float).values


def main():
    R = {}
    hs, z5 = "sh000300", "sh000905"

    def ix(key, pos, variants):
        st = idx_stats(pos, hs); st["t_cost2"] = idx_stats(pos, hs, side=2 * ETF_SIDE, shift=False)["t"]
        z = idx_stats(pos, hs, side=0.0, shift=False); st["mean_cost0"], st["t_cost0"] = z["mean"], z["t"]
        st["ann_cost0"] = z["ann"]
        st["variants"] = {k: {kk: idx_stats(*f(), shift=False)[kk] for kk in ("mean", "t")} for k, f in variants.items()}
        st["trades"] = int(np.sum(np.abs(np.diff(pos[E1.T0:])) > 0))
        st["verdict"], st["criteria"] = E1.verdict(st, st["variants"], True); st["kind"] = "index"; st["code"] = hs; R[key] = st
        print(key, st["verdict"], "择时超额 %+.2f%%/年 t %.2f p %s 年化 %+.2f%% 指数 %+.2f%%" % (100 * st["mean"], st["t"], st.get("shift_p"), 100 * st["ann"], 100 * st["idx_ann"]), flush=True)

    ix("I01", rsrs_slope(), {"N=16": lambda: (rsrs_slope(n=16), hs), "N=20": lambda: (rsrs_slope(n=20), hs),
                             "中证500": lambda: (rsrs_slope(z5), z5), "晚一天": lambda: (rsrs_slope(), hs, 1)})
    ix("I02", rsrs_z(), {"M=300": lambda: (rsrs_z(m=300), hs), "阈值 0.5": lambda: (rsrs_z(s=0.5), hs),
                         "中证500": lambda: (rsrs_z(z5), z5), "晚一天": lambda: (rsrs_z(), hs, 1)})
    ix("I03", rsrs_right(), {"N=18、M=600": lambda: (rsrs_right(n=18, m=600), hs), "中证500": lambda: (rsrs_right(z5), z5),
                             "晚一天": lambda: (rsrs_right(), hs, 1)})
    ix("I04", rsrs_z(price_filter=True), {"中证500": lambda: (rsrs_z(z5, price_filter=True), z5), "晚一天": lambda: (rsrs_z(price_filter=True), hs, 1)})
    ix("I05", llt(), {"d=30": lambda: (llt(d=30), hs), "d=90": lambda: (llt(d=90), hs), "中证500": lambda: (llt(z5), z5),
                      "晚一天": lambda: (llt(), hs, 1)})
    ix("I06", moment(), {"固定 α=0.2": lambda: (moment(fixed=0.2), hs), "中证500": lambda: (moment(z5), z5), "晚一天": lambda: (moment(), hs, 1)})
    ix("I07", alligator(), {"中证500": lambda: (alligator(z5), z5), "晚一天": lambda: (alligator(), hs, 1)})
    os.makedirs(os.path.join(H, "results"), exist_ok=True)
    json.dump(R, open(os.path.join(H, "results", "results9.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1,
              default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))


if __name__ == "__main__":
    main()
