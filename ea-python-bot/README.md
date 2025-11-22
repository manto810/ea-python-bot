# EA Python Bot - Sistem Trading Profesional

Sistem trading otomatis berbasis Python yang dirancang untuk kestabilan jangka panjang dengan fokus pada manajemen risiko yang ketat. Bot ini siap untuk backtest, paper trading, dan eksekusi live di berbagai pasar (Forex, Crypto, Indeks, Komoditas).

## 🎯 Fitur Utama

- **Manajemen Risiko Ketat:** Drawdown maksimum 20% dengan aturan equity stop dan pengurangan risiko otomatis.
- **Strategi Ganda:** Kombinasi strategi mengikuti tren (EMA crossover + ADX) dan pembalikan rata-rata (RSI + Bollinger Bands) sebagai opsional.
- **Modular & Fleksibel:** Arsitektur modular dengan adaptor broker yang dapat dipertukarkan (CCXT, MetaTrader 5, Mock).
- **Backtesting Komprehensif:** Vektorisasi, simulasi slippage/komisi, dan analisis mendalam (CAGR, Sharpe, Profit Factor).
- **Optimasi & Ketahanan:** Dukungan untuk optimasi parameter (Optuna) dan pengujian ketahanan (Monte Carlo, Walk-Forward).
- **Pemantauan & Notifikasi:** Logging lengkap dan notifikasi opsional via Telegram.
- **Siap Produksi:** Dikemas dalam Docker untuk kemudahan deployment dan maintenance.

## 📁 Struktur Proyek
