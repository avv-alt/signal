import json
import os
import threading


class SignalStore:
    """Simpan isyarat terkini (untuk app Android) dalam memori dan fail JSON."""

    def __init__(self, path: str, keep: int = 200):
        self.path, self.keep = path, keep
        self.lock = threading.Lock()
        self.items = []
        self.next_id = 1
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    self.items = json.load(f)
                if self.items:
                    self.next_id = self.items[-1]["id"] + 1
            except (OSError, ValueError, KeyError):
                self.items = []

    def add(self, sig: dict) -> dict:
        with self.lock:
            sig = dict(sig, id=self.next_id)
            self.next_id += 1
            self.items.append(sig)
            self.items = self.items[-self.keep:]
            try:
                with open(self.path, "w", encoding="utf-8") as f:
                    json.dump(self.items, f, ensure_ascii=False)
            except OSError as e:
                print("Gagal simpan signals.json:", e)
            return sig

    def since(self, last_id: int):
        with self.lock:
            return [s for s in self.items if s["id"] > last_id]
