"""
Semakan S.O.P berperingkat. Setiap langkah disemak satu per satu, berhenti
pada langkah pertama yang gagal. Tiada indikator atau syarat di luar S.O.P.

Langkah:
  1. Arah besar   D1,H4,H1,M30 : pagar vs EMA50/MA200/MidBB -> arah dominan
  2. Pagar        M15,M10,M5   : arah pagar sama dengan arah dominan
  3. MACD         M15,M10,M5   : MACD cross MA. Atas = SELL, bawah = BUY
  4. S/R          Bollinger    : Buy di BB bawah, Sell di BB atas
  5. Entry M1                  : pagar M1 baru cross ke arah dominan
"""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

import config as C
from indicators import ema, sma, bollinger, macd

BUY, SELL = 1, -1
NAME = {BUY: "BUY", SELL: "SELL", 0: "-"}
TOTAL_STEPS = 5


def pagar_direction(df: pd.DataFrame, cfg=C) -> pd.Series:
    """Setiap candle: +1 (BUY), -1 (SELL), 0 (tiada).
    Satu garisan mengundi BUY jika SEMUA EMA pagar di atasnya, SELL jika semua di bawahnya."""
    close = df["close"]
    pagar = pd.concat([ema(close, p) for p in cfg.PAGAR_EMAS], axis=1)
    lines = [ema(close, cfg.EMA_LINE), sma(close, cfg.MA_LINE), sma(close, cfg.BB_PERIOD)]
    vote = pd.Series(0, index=close.index)
    for line in lines:
        above = pagar.gt(line, axis=0).all(axis=1)
        below = pagar.lt(line, axis=0).all(axis=1)
        vote = vote + above.astype(int) - below.astype(int)
    d = np.where(vote >= cfg.LINE_MAJORITY, BUY, np.where(vote <= -cfg.LINE_MAJORITY, SELL, 0))
    return pd.Series(d, index=close.index)


def macd_direction(df: pd.DataFrame, cfg=C) -> pd.Series:
    """Ikut S.O.P: MACD di atas MA (signal) = SELL, di bawah = BUY."""
    m, s = macd(df["close"], cfg.MACD_FAST, cfg.MACD_SLOW, cfg.MACD_SIGNAL)
    d = np.where(m > s, SELL, np.where(m < s, BUY, 0))
    return pd.Series(d, index=df.index)


@dataclass
class Check:
    name: str
    ok: bool
    detail: str


@dataclass
class Result:
    symbol: str
    direction: int = 0
    checks: list = field(default_factory=list)
    bar_time: object = None

    @property
    def signal(self) -> bool:
        return (self.direction != 0
                and len(self.checks) == TOTAL_STEPS
                and all(c.ok for c in self.checks))


def _tags(d: dict) -> str:
    return " ".join(f"{tf}:{NAME[v]}" for tf, v in d.items())


def evaluate(symbol: str, frames: dict, cfg=C) -> Result:
    res = Result(symbol)
    need = cfg.MA_LINE + 5
    short = [tf for tf in cfg.ALL_TFS if tf not in frames or len(frames[tf]) < need]
    if short:
        res.checks.append(Check("Data", False, "Data tidak cukup: " + ", ".join(short)))
        return res
    res.bar_time = frames[cfg.ENTRY_TF].index[-1]

    # 1. Arah besar
    big = {tf: int(pagar_direction(frames[tf], cfg).iloc[-1]) for tf in cfg.BIG_TFS}
    buys = sum(v == BUY for v in big.values())
    sells = sum(v == SELL for v in big.values())
    if buys > sells and buys >= cfg.BIG_MIN_VOTES:
        dom = BUY
    elif sells > buys and sells >= cfg.BIG_MIN_VOTES:
        dom = SELL
    else:
        dom = 0
    res.checks.append(Check("Arah besar D1-M30", dom != 0, _tags(big)))
    if dom == 0:
        return res
    res.direction = dom

    # 2. Pagar pengesahan
    conf = {tf: int(pagar_direction(frames[tf], cfg).iloc[-1]) for tf in cfg.CONFIRM_TFS}
    ok = all(v == dom for v in conf.values())
    res.checks.append(Check("Pagar pengesahan M15/M10/M5", ok, _tags(conf)))
    if not ok:
        return res

    # 3. MACD
    mtfs = list(cfg.CONFIRM_TFS) + ([cfg.ENTRY_TF] if cfg.MACD_ON_M1 else [])
    mac = {tf: int(macd_direction(frames[tf], cfg).iloc[-1]) for tf in mtfs}
    ok = all(v == dom for v in mac.values())
    res.checks.append(Check("MACD " + "/".join(mtfs), ok, _tags(mac)))
    if not ok:
        return res

    # 4. Support / Resistance (Bollinger Bands sahaja)
    sr = frames[cfg.SR_TF]
    _, up, lo = bollinger(sr["close"], cfg.BB_PERIOD, cfg.BB_DEV)
    n = cfg.SR_LOOKBACK
    if dom == BUY:
        ok = bool((sr["low"].iloc[-n:] <= lo.iloc[-n:]).any())
        detail = f"Low sentuh BB bawah dalam {n} candle {cfg.SR_TF}" if ok else \
                 f"Low belum sentuh BB bawah dalam {n} candle {cfg.SR_TF}"
        res.checks.append(Check("Buy di Support (BB bawah)", ok, detail))
    else:
        ok = bool((sr["high"].iloc[-n:] >= up.iloc[-n:]).any())
        detail = f"High sentuh BB atas dalam {n} candle {cfg.SR_TF}" if ok else \
                 f"High belum sentuh BB atas dalam {n} candle {cfg.SR_TF}"
        res.checks.append(Check("Sell di Resistance (BB atas)", ok, detail))
    if not ok:
        return res

    # 5. Entry M1: pagar M1 baru cross ke arah dominan
    d1 = pagar_direction(frames[cfg.ENTRY_TF], cfg)
    now, prev = int(d1.iloc[-1]), int(d1.iloc[-2])
    ok = now == dom and prev != dom
    res.checks.append(Check(f"M1 {NAME[dom]} baru (pagar cross)", ok,
                            f"M1 sebelum:{NAME[prev]} sekarang:{NAME[now]}"))
    return res
