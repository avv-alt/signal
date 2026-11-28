"""Semua tetapan di sini. Token rahsia diletak dalam fail .env, bukan di sini."""
import os
from dotenv import load_dotenv

load_dotenv()

# --- Rahsia (dari .env) ---
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
API_KEY = os.getenv("API_KEY", "")            # kunci untuk app Android
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8765"))

# --- Aset: nama dalam S.O.P -> nama simbol di broker (semak di Market Watch MT5) ---
SYMBOLS = {
    "XAUUSD": "XAUUSD",
    "BTCUSD": "BTCUSD",
}

# --- SL / TP: S.O.P tidak menetapkan. Isi sendiri jarak harga (bukan pip).
# Contoh: {"sl": 3.0, "tp": 6.0}. None = mesej tulis "Tetapkan sendiri".
SL_TP = {
    "XAUUSD": {"sl": None, "tp": None},
    "BTCUSD": {"sl": None, "tp": None},
}

# --- Timeframe (S.O.P + jawapan anda) ---
BIG_TFS = ["D1", "H4", "H1", "M30"]    # trend besar
CONFIRM_TFS = ["M15", "M10", "M5"]     # pengesahan
ENTRY_TF = "M1"                        # entry
ALL_TFS = BIG_TFS + CONFIRM_TFS + [ENTRY_TF]

# --- Indikator (ikut skrin Properties anda) ---
PAGAR_EMAS = [7, 8, 9, 10, 11, 14]     # pagar = EMA, Close
EMA_LINE = 50                          # EMA 50, Close
MA_LINE = 200                          # MA 200, Simple, Close
BB_PERIOD = 20                         # Mid BB = SMA 20
BB_DEV = 2.0
MACD_FAST, MACD_SLOW, MACD_SIGNAL = 16, 30, 13

# --- ANDAIAN: S.O.P tidak tulis terperinci. Semak, ubah ikut kehendak ---
LINE_MAJORITY = 2     # satu TF: pagar lepasi >=2 daripada 3 garisan (EMA50, MA200, Mid BB) dalam arah sama
BIG_MIN_VOTES = 2     # trend besar: arah dominan mesti ada >=2 TF dan lebih banyak dari arah lawan
SR_TF = "M1"          # TF Bollinger Bands untuk Support/Resistance
SR_LOOKBACK = 10      # Buy: low menyentuh BB bawah dalam N candle tutup terakhir. Sell: high menyentuh BB atas
MACD_ON_M1 = False    # True = MACD M1 juga mesti sah

# --- Teknikal ---
BARS = 600
POLL_SECONDS = 5
SIGNAL_FILE = "signals.json"
