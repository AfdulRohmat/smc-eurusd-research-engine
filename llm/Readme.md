# LLM Working Spec

Dokumen ini adalah ringkasan spesifikasi kerja untuk agen/code assistant saat mengembangkan sistem `SMC EURUSD`.

## Goal

Bangun research engine Python untuk EURUSD intraday dengan pendekatan SMC-lite yang:

- objektif
- backtestable
- modular
- mudah diiterasi

## Scope v1

- satu simbol: `EURUSD`
- bias timeframe: `H1`
- setup timeframe: `M15`
- entry timeframe: `M15`
- fokus pada backtest dan visual review

## Core Strategy Flow

1. Tentukan bias `H1` dari BOS terakhir.
2. Tunggu liquidity sweep di `M15`.
3. Konfirmasi reversal dengan BOS di `M15`.
4. Cari area entry pada `FVG` atau `Order Block`.
5. Tempatkan SL di luar sweep extreme.
6. Gunakan TP fixed RR sebagai baseline.

## Core Detectors

- `swings`: swing high/low dengan lookback terkonfigurasi
- `structure`: BOS dan CHoCH
- `liquidity`: sweep pada swing sebelumnya
- `fvg`: imbalance 3 candle
- `order_block`: versi sederhana

## Default Risk

- risk per trade: `0.5%`
- max open trades: `1`
- max trades per day: `1`
- take profit baseline: `1.5R`

## Build Order

1. data loader
2. swing detection
3. structure detection
4. liquidity sweep detection
5. FVG detection
6. order block detection
7. bias engine
8. strategy engine
9. backtest engine
10. metrics
