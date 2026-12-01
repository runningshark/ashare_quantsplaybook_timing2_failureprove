# -*- coding: utf-8 -*-
"""A股第十轮：QuantsPlaybook（提交 3f83a77）剩下的择时策略。py r10.py（写 results/results10.json）。
规则见《事先登记_A股第十轮.md》。指数统计沿用第一轮（engine1.idx_stats），RSRS 部件沿用第九轮（r9.py）。"""
import json, os
import numpy as np
import pandas as pd
import engine1 as E1
from engine1 import P, D, T, N, VALID, CLOSE, idx_stats
from r9 import ohlc, rsrs_parts, band, zscore, CAL, IX
from common import ETF_SIDE, H, Q, _read

E1.THR = 3.2
CODE_IX = {c: j for j, c in enumerate(P["codes"])}


def members(ix):
    m = pd.read_csv(os.path.join(Q, "instruments", ix + ".txt"), sep="\t", header=None, names=["c", "s", "e"])
    M = np.zeros((T, N), bool)
    for c, s, e in m.itertuples(index=False):
        j = CODE_IX.get(c.lower())
        if j is None: continue
        a, b = np.searchsorted(D, pd.Timestamp(s)), np.searchsorted(D, pd.Timestamp(e), side="right")
        M[a:b, j] = True
    return M & VALID


MEM = {"sh000300": members("csi300"), "sh000905": members("csi500")}


def diffusion(code="sh000300", n=160, n1=150, n2=25):
    C = pd.DataFrame(CLOSE); above = (C > C.rolling(n, min_periods=int(n * 0.8)).mean()).values
    m = MEM[code]; share = pd.Series((above & m).sum(1) / np.maximum(m.sum(1), 1))
    fast = share.rolling(n1).mean(); slow = fast.rolling(n2).mean()
    return (fast > slow).astype(float).values


def nhnl(code="sh000300", th=-0.20, hold=30):
    C = pd.DataFrame(CLOSE)
    hi = (C >= C.rolling(250, min_periods=200).max()).values; lo = (C <= C.rolling(250, min_periods=200).min()).values
    m = MEM[code]; x = ((hi & m).sum(1) - (lo & m).sum(1)) / np.maximum(m.sum(1), 1)
    c = ohlc(code)["close"].values
    pos = np.zeros(T); t = 1
    while t < T - 1:
        if x[t - 1] < th <= x[t]:                      # 信号日 t，t+1 收盘买
            b = t + 1; stop = np.min(c[max(0, b - 5):b]); entry = c[b]; d = b
            while d < T - 1:
                pos[d] = 1.0; d += 1
                if d - b >= 5: stop = max(stop, entry)
                if c[d] < stop or d - b >= hold: break
            t = d + 1
        else:
            t += 1
    return pos


def icu(code="sh000300", w=5):
    c = ohlc(code)["close"].values; fit = np.full(T, np.nan); x = np.arange(w, dtype=float)
    for t in range(w - 1, T):
        y = c[t - w + 1:t + 1]
        sl = [np.median([(y[j] - y[i]) / (j - i) for j in range(w) if j != i]) for i in range(w)]
        s = np.median(sl); a = np.median(y - s * x); fit[t] = a + s * (w - 1)
    above = c > fit; pos = np.zeros(T); cur = 0.0
    for t in range(1, T):
        if above[t] and not above[t - 1]: cur = 1.0
        elif (not above[t]) and above[t - 1]: cur = 0.0
        pos[t] = cur
    return pos


def qrs(code="sh000300", n=18, m=600, s=0.7):
    beta, r2, _ = rsrs_parts(code, n)
    x = zscore(beta, m) * r2 / r2.rolling(m, min_periods=m).mean()
    return band(x, s, -s)


def pv(code="sh000300", split=True):
    c = ohlc(code)["close"]; v = pd.Series(_read(code, "volume", CAL)[IX]).ffill()
    bma = c.rolling(50).mean(); price = bma / bma.shift(3)
    vol = v.rolling(5).mean() / v.rolling(100).mean(); ind = (price * vol).values
    if not split: th = np.full(T, 1.125)
    else: th = np.where((c.rolling(5).mean() > c.rolling(90).mean()).values, 1.125, 1.275)
    return np.where(np.isnan(ind), 0.0, (ind > th).astype(float))


def main():
    R = {}
    hs, z5 = "sh000300", "sh000905"

    def ix(key, pos, variants):
        st = idx_stats(pos, hs); st["t_cost2"] = idx_stats(pos, hs, side=2 * ETF_SIDE, shift=False)["t"]
        z = idx_stats(pos, hs, side=0.0, shift=False); st["mean_cost0"], st["t_cost0"] = z["mean"], z["t"]
        st["variants"] = {k: {kk: idx_stats(*f(), shift=False)[kk] for kk in ("mean", "t")} for k, f in variants.items()}
        st["trades"] = int(np.sum(np.abs(np.diff(pos[E1.T0:])) > 0))
        st["verdict"], st["criteria"] = E1.verdict(st, st["variants"], True); st["kind"] = "index"; st["code"] = hs; R[key] = st
        print(key, st["verdict"], "择时超额 %+.2f%%/年 t %.2f p %s 训练 %+.2f%% 验证 %+.2f%%" % (100 * st["mean"], st["t"], st.get("shift_p"), 100 * st["mean_train"], 100 * st["mean_val"]), flush=True)

    ix("J01", diffusion(), {"N=120": lambda: (diffusion(n=120), hs), "中证500": lambda: (diffusion(z5), z5), "晚一天": lambda: (diffusion(), hs, 1)})
    ix("J02", nhnl(), {"阈值 −30%": lambda: (nhnl(th=-0.30), hs), "持有 20 天": lambda: (nhnl(hold=20), hs), "中证500": lambda: (nhnl(z5), z5)})
    ix("J03", icu(), {"10 天": lambda: (icu(w=10), hs), "中证500": lambda: (icu(z5), z5), "晚一天": lambda: (icu(), hs, 1)})
    ix("J04", qrs(), {"M=300": lambda: (qrs(m=300), hs), "中证500": lambda: (qrs(z5), z5), "晚一天": lambda: (qrs(), hs, 1)})
    ix("J05", pv(), {"单一阈值": lambda: (pv(split=False), hs), "中证500": lambda: (pv(z5), z5), "晚一天": lambda: (pv(), hs, 1)})
    os.makedirs(os.path.join(H, "results"), exist_ok=True)
    json.dump(R, open(os.path.join(H, "results", "results10.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1,
              default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))


if __name__ == "__main__":
    main()
