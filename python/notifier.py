import requests

import config as C
from sop import NAME


def _sl_tp(symbol, direction, entry, digits):
    cfg = C.SL_TP.get(symbol, {})
    sl, tp = cfg.get("sl"), cfg.get("tp")
    if entry is None:
        return "Tetapkan sendiri", "Tetapkan sendiri"
    sl_txt = "Tetapkan sendiri" if sl is None else f"{entry - direction * sl:.{digits}f}"
    tp_txt = "Tetapkan sendiri" if tp is None else f"{entry + direction * tp:.{digits}f}"
    return sl_txt, tp_txt


def build_signal(res, entry, digits):
    sl_txt, tp_txt = _sl_tp(res.symbol, res.direction, entry, digits)
    return {
        "time": str(res.bar_time),
        "symbol": res.symbol,
        "direction": NAME[res.direction],
        "entry": "-" if entry is None else f"{entry:.{digits}f}",
        "sl": sl_txt,
        "tp": tp_txt,
        "checks": [f"{c.name}: {c.detail}" for c in res.checks if c.ok],
    }


def format_message(sig: dict) -> str:
    lines = [
        f"Pasangan/Aset: {sig['symbol']}",
        f"Arah: {sig['direction']}",
        f"Harga Entry: {sig['entry']}",
        f"Stop Loss (SL): {sig['sl']}",
        f"Take Profit (TP): {sig['tp']}",
        "Syarat S.O.P Dipenuhi:",
    ]
    lines += [f"{i}. {c}" for i, c in enumerate(sig["checks"], 1)]
    return "\n".join(lines)


def send_telegram(text: str) -> bool:
    if not C.TELEGRAM_BOT_TOKEN or not C.TELEGRAM_CHAT_ID:
        print("Telegram: token atau chat id kosong (.env)")
        return False
    url = f"https://api.telegram.org/bot{C.TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        r = requests.post(url, data={"chat_id": C.TELEGRAM_CHAT_ID, "text": text}, timeout=10)
        if r.status_code != 200:
            print("Telegram ralat:", r.status_code, r.text[:200])
        return r.status_code == 200
    except requests.RequestException as e:
        print("Telegram gagal:", e)
        return False
