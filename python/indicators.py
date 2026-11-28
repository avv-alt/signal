import pandas as pd


def ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False).mean()


def sma(s: pd.Series, n: int) -> pd.Series:
    return s.rolling(n).mean()


def bollinger(close: pd.Series, n: int = 20, dev: float = 2.0):
    mid = sma(close, n)
    sd = close.rolling(n).std(ddof=0)  # MT5 guna sisihan piawai populasi
    return mid, mid + dev * sd, mid - dev * sd


def macd(close: pd.Series, fast: int, slow: int, signal: int):
    main = ema(close, fast) - ema(close, slow)
    return main, sma(main, signal)  # signal MT5 = SMA
