# S.O.P Signal (XAUUSD & BTCUSD)

Dua bahagian:
- `python/`  enjin: baca MT5, semak S.O.P, hantar Telegram, sediakan data untuk app
- `android/` app Android: papar status dan isyarat, notifikasi bila ada isyarat

## Python (Windows + MetaTrader 5)
1. Pasang Python 3.10+. Buka MT5 desktop dan log masuk akaun.
2. Dalam folder `python`: `pip install -r requirements.txt`
3. Salin `.env.example` jadi `.env`. Isi:
   - `TELEGRAM_BOT_TOKEN`: dari @BotFather
   - `TELEGRAM_CHAT_ID`: hantar mesej ke bot, buka `https://api.telegram.org/bot<TOKEN>/getUpdates`, ambil `chat.id`
   - `API_KEY`: kata laluan rawak untuk app Android
4. Buka `config.py`:
   - semak nama simbol broker (`SYMBOLS`), contoh `XAUUSD`, `BTCUSD`
   - isi `SL_TP` (jarak harga). Kosong = mesej tulis "Tetapkan sendiri"
5. Jalankan: `python main.py`
6. Ujian logik (tanpa MT5): `python -m pytest tests`

## Android (APK)
Cara A, tanpa Android Studio: buat repo GitHub, muat naik semua fail dalam folder ini. Tab Actions > Build APK > Run workflow. Lepas siap, muat turun `sop-signal-apk` (zip, dalamnya `app-debug.apk`). Pasang di telefon (benarkan install dari sumber luar).

Cara B:
1. Buka folder `android` dalam Android Studio. Tunggu Gradle sync.
2. Run ke telefon (atau Build > Build APK).
3. Dalam app: isi alamat PC (`http://IP-PC:8765`) dan API Key yang sama. Tekan Mula.
4. PC dan telefon mesti rangkaian sama (Wi-Fi), atau guna VPN seperti Tailscale.
   App guna HTTP biasa, jangan dedahkan port 8765 ke internet.

Telegram sendiri sudah menolak notifikasi ke telefon walaupun app tidak dipasang.

## Peraturan S.O.P yang dikodkan (disemak berperingkat, berhenti di langkah gagal)
1. Arah besar D1, H4, H1, M30: pagar (EMA 7,8,9,10,11,14) lepasi EMA50 / MA200 / Mid BB. Arah dominan menang.
2. M15, M10, M5: arah pagar sama dengan arah dominan.
3. M15, M10, M5: MACD (16,30,13) cross MA. MACD atas = SELL, bawah = BUY.
4. Support/Resistance ikut Bollinger Bands sahaja: Buy di BB bawah, Sell di BB atas.
5. M1: pagar M1 baru cross ke arah dominan, baru entry.

## Andaian (S.O.P tidak tulis terperinci. Semak dalam config.py)
- `LINE_MAJORITY=2`: satu TF dikira BUY/SELL bila pagar lepasi sekurang-kurangnya 2 daripada 3 garisan.
- `BIG_MIN_VOTES=2`: arah dominan perlu paling kurang 2 TF besar dan lebih banyak dari arah lawan.
- `SR_TF=M1`, `SR_LOOKBACK=10`: harga sentuh BB dalam 10 candle M1 terakhir.
- `MACD_ON_M1=False`: MACD M1 tidak disemak.
- Semua semakan guna candle TUTUP (tiada repaint). Isyarat keluar selepas candle M1 tutup.
- RSI(8) dan syarat batal setup tiada dalam S.O.P, jadi tidak digunakan.

Bukan nasihat pelaburan. Uji di akaun demo dahulu.
