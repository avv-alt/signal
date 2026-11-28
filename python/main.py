"""Enjin utama: baca MT5, semak S.O.P, hantar Telegram, sediakan data untuk app Android."""
import time
import traceback
from datetime import datetime

import api
import config as C
import mt5_feed
from notifier import build_signal, format_message, send_telegram
from sop import evaluate, NAME
from store import SignalStore


def main() -> None:
    mt5_feed.connect()
    store = SignalStore(C.SIGNAL_FILE)
    api.start(store)
    last_sent = {}
    print("Enjin S.O.P berjalan. Ctrl+C untuk henti.")

    while True:
        for name, broker_symbol in C.SYMBOLS.items():
            try:
                frames = mt5_feed.get_frames(broker_symbol)
                res = evaluate(name, frames)

                failed = next((c for c in res.checks if not c.ok), None)
                api.STATE["symbols"][name] = {
                    "arah": NAME[res.direction],
                    "langkah_lulus": sum(c.ok for c in res.checks),
                    "berhenti_di": None if failed is None else f"{failed.name}: {failed.detail}",
                    "isyarat": res.signal,
                }

                if res.signal:
                    key = (res.direction, str(res.bar_time))
                    if last_sent.get(name) != key:
                        entry, digits = mt5_feed.entry_price(broker_symbol, res.direction)
                        sig = store.add(build_signal(res, entry, digits))
                        send_telegram(format_message(sig))
                        last_sent[name] = key
                        print(datetime.now().strftime("%H:%M:%S"), "ISYARAT", name, sig["direction"])
            except Exception:
                print(f"Ralat semasa semak {name}:")
                traceback.print_exc()
        api.STATE["last_check"] = datetime.now().isoformat(timespec="seconds")
        time.sleep(C.POLL_SECONDS)


if __name__ == "__main__":
    main()
