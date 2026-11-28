"""Ambil data dari MetaTrader 5. Perlu Windows + terminal MT5 dibuka dan log masuk."""
import pandas as pd

import config as C

try:
    import MetaTrader5 as mt5
except ImportError:  # supaya modul lain boleh diuji tanpa MT5
    mt5 = None


def _tf_map():
    return {
        "M1": mt5.TIMEFRAME_M1, "M5": mt5.TIMEFRAME_M5, "M10": mt5.TIMEFRAME_M10,
        "M15": mt5.TIMEFRAME_M15, "M30": mt5.TIMEFRAME_M30, "H1": mt5.TIMEFRAME_H1,
        "H4": mt5.TIMEFRAME_H4, "D1": mt5.TIMEFRAME_D1,
    }


def connect() -> None:
    if mt5 is None:
        raise RuntimeError("Pakej MetaTrader5 tiada. Jalankan: pip install MetaTrader5 (Windows sahaja)")
    if not mt5.initialize():
        raise RuntimeError(f"Gagal sambung MT5: {mt5.last_error()}")


def get_frames(broker_symbol: str, tfs=None, bars: int = C.BARS) -> dict:
    """Pulang {tf: DataFrame candle TUTUP sahaja}. Candle semasa (belum tutup) dibuang."""
    tfs = tfs or C.ALL_TFS
    tmap = _tf_map()
    mt5.symbol_select(broker_symbol, True)
    out = {}
    for tf in tfs:
        rates = mt5.copy_rates_from_pos(broker_symbol, tmap[tf], 0, bars)
        if rates is None or len(rates) < 3:
            continue
        df = pd.DataFrame(rates)
        df["time"] = pd.to_datetime(df["time"], unit="s")
        df = df.set_index("time")[["open", "high", "low", "close"]]
        out[tf] = df.iloc[:-1]
    return out


def entry_price(broker_symbol: str, direction: int):
    """BUY ikut harga ask, SELL ikut harga bid. Pulang (harga, digit)."""
    tick = mt5.symbol_info_tick(broker_symbol)
    info = mt5.symbol_info(broker_symbol)
    if tick is None or info is None:
        return None, 2
    return (tick.ask if direction > 0 else tick.bid), info.digits
