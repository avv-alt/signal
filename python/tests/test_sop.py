import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config as C
from indicators import bollinger
from notifier import build_signal, format_message
from sop import evaluate, pagar_direction, macd_direction, BUY, SELL


def make(n=600, slope=-1.0, amp=3.0, period=40, seed=0, start=4000.0):
    rng = np.random.default_rng(seed)
    t = np.arange(n)
    close = start + slope * t + amp * np.sin(2 * np.pi * t / period) + rng.normal(0, 0.15, n)
    open_ = np.r_[close[0], close[:-1]]
    high = np.maximum(open_, close) + 0.3
    low = np.minimum(open_, close) - 0.3
    idx = pd.date_range("2026-01-01", periods=n, freq="min")
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close}, index=idx)


def test_downtrend_is_sell_and_uptrend_is_buy():
    assert pagar_direction(make(slope=-2.0, amp=1.0)).iloc[-1] == SELL
    assert pagar_direction(make(slope=2.0, amp=1.0)).iloc[-1] == BUY


def test_macd_is_inverted_per_sop():
    df = make(slope=0.0, amp=5.0, period=60)
    d = macd_direction(df)
    # cari candle MACD jelas di atas signal -> mesti SELL
    from indicators import macd
    m, s = macd(df["close"], C.MACD_FAST, C.MACD_SLOW, C.MACD_SIGNAL)
    i_up = int(np.argmax((m - s).fillna(-1e9).values))
    i_dn = int(np.argmin((m - s).fillna(1e9).values))
    assert d.iloc[i_up] == SELL
    assert d.iloc[i_dn] == BUY


def test_insufficient_data_fails_safely():
    frames = {tf: make(n=50) for tf in C.ALL_TFS}
    r = evaluate("XAUUSD", frames)
    assert not r.signal and not r.checks[0].ok


def test_no_dominant_stops_at_step_1():
    frames = {tf: make(slope=-2.0, amp=1.0) for tf in C.BIG_TFS[:2]}
    frames.update({tf: make(slope=2.0, amp=1.0) for tf in C.BIG_TFS[2:]})
    frames.update({tf: make() for tf in C.CONFIRM_TFS + [C.ENTRY_TF]})
    r = evaluate("XAUUSD", frames)
    assert not r.signal and len(r.checks) == 1


def make_spiky(n=900, slope=-0.3, spike=14, every=60, tau=4.0, seed=3):
    """Turun perlahan + lonjakan naik berkala (supaya harga sentuh BB atas)."""
    rng = np.random.default_rng(seed)
    t = np.arange(n)
    close = 4000 + slope * t + rng.normal(0, 0.2, n)
    for s0 in range(100, n, every):
        k = np.arange(n - s0)
        close[s0:] += spike * np.exp(-k / tau)
    open_ = np.r_[close[0], close[:-1]]
    high = np.maximum(open_, close) + 0.3
    low = np.minimum(open_, close) - 0.3
    idx = pd.date_range("2026-01-01", periods=n, freq="min")
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close}, index=idx)


def _confirm_frames():
    frames = {tf: make(slope=-2.0, amp=1.0, seed=1) for tf in C.BIG_TFS}
    for k, tf in enumerate(C.CONFIRM_TFS):
        full = make(slope=-1.0, amp=6.0, period=50 + k * 7, seed=2 + k, n=700)
        good = np.where((pagar_direction(full) == SELL) & (macd_direction(full) == SELL))[0]
        good = good[good > 650]
        assert len(good), f"tiada hujung sesuai untuk {tf}"
        frames[tf] = full.iloc[: good[0] + 1]
    return frames


def test_full_sell_signal_found_by_scanning():
    frames = _confirm_frames()
    m1_full = make_spiky()
    hits = []
    for end in range(300, 900):
        frames[C.ENTRY_TF] = m1_full.iloc[:end]
        r = evaluate("XAUUSD", frames)
        if r.signal:
            hits.append((end, r))
    assert hits, "tiada saat entry ditemui dalam data tiruan"
    for end, r in hits:
        assert r.direction == SELL and len(r.checks) == 5
        d = pagar_direction(m1_full.iloc[:end])
        assert d.iloc[-1] == SELL and d.iloc[-2] != SELL   # betul-betul "baru"
    msg = format_message(build_signal(hits[0][1], 3645.82, 2))
    assert "Arah: SELL" in msg and "Tetapkan sendiri" in msg
    print(msg)


def test_steps_are_sequential_and_stop_at_first_failure():
    frames = _confirm_frames()
    frames[C.ENTRY_TF] = make_spiky().iloc[:330]          # S/R belum cukup
    r = evaluate("XAUUSD", frames)
    names = [c.name for c in r.checks]
    assert not r.signal
    assert r.checks[-1].ok is False and all(c.ok for c in r.checks[:-1])
    assert len(names) < 5


def test_buy_side_mirrors_sell():
    frames = {tf: make(slope=2.0, amp=1.0, seed=1) for tf in C.BIG_TFS}
    r = evaluate("XAUUSD", dict(frames, **{tf: make() for tf in C.CONFIRM_TFS + [C.ENTRY_TF]}))
    assert r.direction == BUY and not r.signal


def test_bollinger_matches_manual():
    df = make()
    mid, up, lo = bollinger(df["close"], 20, 2.0)
    w = df["close"].iloc[-20:]
    assert abs(mid.iloc[-1] - w.mean()) < 1e-9
    assert abs(up.iloc[-1] - (w.mean() + 2 * w.std(ddof=0))) < 1e-9
