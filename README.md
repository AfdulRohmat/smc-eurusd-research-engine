# SMC EURUSD Trading System — Vibe Coding Pack

## 1. Project Overview

### Goal

Build a Python-based intraday trading research system for **EURUSD** using a **codifiable SMC-lite approach**.

### Main Objective

Produce a strategy that is:

* objective
* backtestable
* modular
* easy to iterate with Codex
* eventually usable for signal generation

### Non-Goals

For v1, this project does **not** aim to:

* trade live automatically
* support many symbols at once
* implement every advanced SMC concept
* optimize for maximum profit immediately
* overfit historical data

### Success Criteria for v1

The project is successful if it can:

1. load and normalize OHLCV data
2. detect structure components consistently
3. generate entries/exits from explicit rules
4. backtest and output metrics
5. visualize setups for manual review

---

## 2. Product Vision

### Product Statement

A research-first trading engine that translates SMC concepts into deterministic Python rules for EURUSD intraday trading.

### Why This Exists

Most SMC discussions are visually compelling but too subjective to test. This project converts the discretionary logic into engineering-friendly rules.

### Core Philosophy

* simple before smart
* measurable before impressive
* reproducible before optimized
* research-first, live-trading later

---

## 3. Scope

### In Scope for v1

* one market: EURUSD
* historical backtesting
* H1 bias
* M15 setup detection
* optional M5 confirmation later
* structure detection
* liquidity sweep detection
* fair value gap detection
* simple order block detection
* RR-based exits
* one-trade-at-a-time engine
* chart annotation for review

### Out of Scope for v1

* multi-symbol portfolio logic
* advanced execution simulation
* slippage model beyond simple assumption
* machine learning
* news filter
* broker integration
* mobile UI
* cloud deployment

---

## 4. Trading Style Assumptions

### Trading Style

Intraday, low-frequency, rule-based discretionary logic converted into code.

### Session Preference

Primary focus:

* London session
* London to early New York overlap

### Expected Frequency

* 0 to 2 trades per day
* preference for quality over quantity

### Timeframes

* bias timeframe: H1
* setup timeframe: M15
* entry timeframe: M15 for v1
* optional refinement timeframe later: M5

---

## 5. Strategy Design v1

### Strategy Name

SMC EURUSD Intraday v1

### Strategy Summary

Trade in the direction of the latest H1 structural bias. On M15, wait for a liquidity sweep and confirmation break, then enter on retracement to FVG or OB zone.

### High-Level Flow

1. determine H1 bias
2. wait for M15 liquidity event against local swing
3. confirm reversal with M15 structure break
4. identify entry zone using FVG or OB
5. place stop beyond sweep extreme
6. place target using fixed RR or prior liquidity

---

## 6. Formal Rule Definitions

### 6.1 Swing High / Swing Low

A swing high is a candle whose high is greater than the highs of `n` candles to the left and `n` candles to the right.

A swing low is a candle whose low is lower than the lows of `n` candles to the left and `n` candles to the right.

### Parameters

* `swingLookback`: integer, default `3`

### Notes

* smaller values create more noisy swings
* larger values create cleaner but slower swings

---

### 6.2 Break of Structure (BOS)

Bullish BOS occurs when candle close breaks above the most recent confirmed swing high.

Bearish BOS occurs when candle close breaks below the most recent confirmed swing low.

### Parameters

* use candle close, not wick
* optional minimum break distance in pips

---

### 6.3 Change of Character (CHoCH)

CHoCH occurs when the current directional structure is invalidated by a break in the opposite direction.

For v1, CHoCH can be treated as:

* bullish CHoCH: close above prior lower high / swing high in a bearish environment
* bearish CHoCH: close below prior higher low / swing low in a bullish environment

### Note

CHoCH is secondary in v1. Primary logic will rely more on bias + sweep + BOS.

---

### 6.4 Liquidity Sweep

A sweep happens when price briefly trades beyond a prior swing level but fails to continue and closes back within the prior range.

#### Bearish setup sweep

* current high exceeds previous swing high by threshold
* candle closes back below that swing high

#### Bullish setup sweep

* current low breaks below previous swing low by threshold
* candle closes back above that swing low

### Parameters

* `sweepThresholdPips`: default `1.0` to `3.0`
* `maxSweepLookbackSwings`: how far back swing references can be taken

---

### 6.5 Fair Value Gap (FVG)

Use the 3-candle imbalance definition.

#### Bullish FVG

`low[candle3] > high[candle1]`

#### Bearish FVG

`high[candle3] < low[candle1]`

### Zone Definition

* bullish FVG zone: from `high[candle1]` to `low[candle3]`
* bearish FVG zone: from `high[candle3]` to `low[candle1]`

### Entry Preference

For v1, entry can be placed at:

* midpoint of FVG
* or first retest into zone

---

### 6.6 Order Block (OB)

For v1, define a simple order block.

#### Bearish OB

Last bullish candle before a strong bearish displacement candle sequence that causes bearish BOS.

#### Bullish OB

Last bearish candle before a strong bullish displacement candle sequence that causes bullish BOS.

### Notes

This rule is intentionally simplified.

### Parameters

* minimum displacement body size
* BOS must happen within `x` candles after OB candle

---

## 7. Entry Rules

### 7.1 Sell Setup

#### Preconditions

* H1 bias is bearish
* current session is allowed

#### Trigger Sequence

1. M15 sweeps prior swing high
2. M15 prints bearish BOS
3. nearest bearish FVG or bearish OB is identified
4. price retraces into entry zone
5. short entry is placed

#### Stop Loss

* above sweep high
* plus optional buffer

#### Take Profit Options

* fixed RR, default `1.5R`
* or previous significant M15 low

### 7.2 Buy Setup

#### Preconditions

* H1 bias is bullish
* current session is allowed

#### Trigger Sequence

1. M15 sweeps prior swing low
2. M15 prints bullish BOS
3. nearest bullish FVG or bullish OB is identified
4. price retraces into entry zone
5. long entry is placed

#### Stop Loss

* below sweep low
* plus optional buffer

#### Take Profit Options

* fixed RR, default `1.5R`
* or previous significant M15 high

---

## 8. Bias Logic

### H1 Bias Determination v1

Use the latest confirmed BOS on H1.

* latest bullish BOS => bullish bias
* latest bearish BOS => bearish bias
* no clear BOS => no trade

### Optional Enhancement Later

Add EMA or dealing-range filter only after baseline testing.

---

## 9. Risk Management

### Capital Protection Rules

* risk per trade: `0.5%`
* max open trades: `1`
* max trades per day: `1` or `2`
* stop after `1` full loss per session optional

### Position Sizing

Lot size or position size should be calculated from:

* account balance
* risk percent
* stop distance in pips
* pip value

### Default Risk Rules for Research

* fixed fractional risk
* no martingale
* no averaging down

---

## 10. Backtest Assumptions

### Execution Assumptions

* entry occurs when candle touches zone and rule is valid
* stop and target are checked using OHLC candle logic
* conservative handling when both SL and TP are inside the same candle

### Research Assumptions

* spread can be modeled as fixed
* slippage initially ignored or simplified
* one-symbol simulation only

### Conservative Rule

If both TP and SL appear hit in same candle, assume worst-case unless lower timeframe replay is available.

---

## 11. Metrics to Report

### Core Metrics

* total trades
* win rate
* average RR achieved
* gross profit
* gross loss
* net profit
* profit factor
* max drawdown
* expectancy
* average trade duration
* trades per month

### Strategy Quality Metrics

* long vs short performance
* performance by session
* performance by day of week
* performance by year-month

---

## 12. Required Outputs

### Backtest Outputs

* trades.csv
* equity_curve.csv
* summary.json
* annotated chart snapshots optional

### Research Outputs

* detected swings dataset
* detected BOS events
* detected sweeps
* detected FVG zones
* detected OB zones

---

## 13. Data Requirements

### Minimum Required Data Fields

* timestamp
* open
* high
* low
* close
* volume optional

### Preferred Data Granularity

* M15 for setup and execution
* H1 for bias

### Data Quality Requirements

* timezone normalized
* duplicates removed
* gaps identified
* weekend candles handled consistently

### Suggested Historical Range

* start with 3 to 6 months
* expand after logic stabilizes

---

## 14. Technical Architecture

### Recommended Folder Structure

```text
smc-eurusd-bot/
├── README.md
├── requirements.txt
├── .env.example
├── config/
│   └── strategy.yaml
├── data/
│   ├── raw/
│   ├── interim/
│   └── processed/
├── notebooks/
│   └── research.ipynb
├── src/
│   ├── main.py
│   ├── config.py
│   ├── data/
│   │   ├── loader.py
│   │   ├── cleaner.py
│   │   ├── resampler.py
│   │   └── schema.py
│   ├── smc/
│   │   ├── swings.py
│   │   ├── structure.py
│   │   ├── liquidity.py
│   │   ├── fvg.py
│   │   └── order_block.py
│   ├── strategy/
│   │   ├── bias.py
│   │   ├── entry_rules.py
│   │   ├── exit_rules.py
│   │   ├── position_sizing.py
│   │   └── smc_strategy.py
│   ├── backtest/
│   │   ├── engine.py
│   │   ├── broker.py
│   │   ├── metrics.py
│   │   └── reporter.py
│   ├── visualization/
│   │   ├── charts.py
│   │   └── annotations.py
│   └── utils/
│       ├── time_utils.py
│       └── logging_utils.py
├── tests/
│   ├── test_swings.py
│   ├── test_structure.py
│   ├── test_liquidity.py
│   ├── test_fvg.py
│   ├── test_order_block.py
│   └── test_strategy.py
└── outputs/
    ├── reports/
    ├── charts/
    └── trades/
```

---

## 15. Core Modules and Responsibilities

### `data.loader`

Loads CSV, MT5 export, or future provider data.

### `data.cleaner`

Normalizes columns, timezone, missing rows, and duplicates.

### `smc.swings`

Detects swing highs and lows.

### `smc.structure`

Computes BOS and CHoCH events.

### `smc.liquidity`

Detects sweep conditions around prior swings.

### `smc.fvg`

Detects fair value gaps and tracks mitigation.

### `smc.order_block`

Finds simplified bullish and bearish order blocks.

### `strategy.smc_strategy`

Orchestrates bias, setup validation, entry, SL, TP, and output trade signals.

### `backtest.engine`

Simulates trades over candles.

### `backtest.metrics`

Calculates statistics and performance metrics.

### `visualization.charts`

Draws candles and overlays SMC components for validation.

---

## 16. Config Design

### Example Strategy Config

```yaml
symbol: EURUSD
bias_timeframe: H1
execution_timeframe: M15
session_filter:
  enabled: true
  timezone: Asia/Jakarta
  start_hour: 13
  end_hour: 20
risk:
  risk_per_trade_pct: 0.5
  max_trades_per_day: 1
  max_open_trades: 1
swings:
  lookback: 3
structure:
  min_break_pips: 1.5
liquidity:
  sweep_threshold_pips: 1.0
  reference_swings: 5
fvg:
  min_gap_pips: 1.0
  entry_mode: midpoint
order_block:
  enabled: true
  min_displacement_pips: 4.0
entry:
  require_bos_confirmation: true
  prefer_fvg_over_ob: true
exit:
  take_profit_rr: 1.5
  stop_buffer_pips: 0.5
backtest:
  spread_pips: 0.8
  conservative_same_candle_handling: true
```

---

## 17. Decision Log

### Architectural Decisions

1. Start with EURUSD only
2. Use H1 for bias and M15 for execution
3. Use deterministic SMC-lite rules
4. Prefer fixed RR before dynamic targets
5. Build custom backtest engine before overusing external frameworks
6. Keep live trading out of scope for v1

---

## 18. Codex Prompting Guide

### Prompt Style Principles

When asking Codex to generate code:

* ask for one module at a time
* provide exact function names
* specify input and output schema
* require docstrings and type hints
* request unit tests together with logic
* avoid asking for the full system in one shot

### Example Prompt Template

```text
Create a Python module `src/smc/swings.py`.

Requirements:
- use pandas
- implement functions to detect swing highs and swing lows
- input: DataFrame with columns timestamp, open, high, low, close
- parameter: lookback integer
- output: original DataFrame with boolean columns `is_swing_high` and `is_swing_low`
- avoid inplace mutation where possible
- include docstrings and type hints
- include pytest tests in `tests/test_swings.py`
```

### Another Example Prompt

```text
Create `src/smc/fvg.py` for bullish and bearish fair value gap detection.

Requirements:
- use 3-candle FVG logic
- return structured zone objects or a DataFrame
- include helper to compute midpoint entry price
- include tests for bullish, bearish, and no-gap scenarios
```

---

## 19. Engineering Standards

### Code Standards

* Python 3.11+
* use type hints
* use dataclasses where useful
* keep functions pure when possible
* avoid hidden global state
* prefer explicit config injection

### Testing Standards

* pytest
* test each SMC detector independently
* test edge cases for same-candle ambiguity
* test with tiny synthetic datasets first

### Logging Standards

* structured logs
* no noisy print debugging in production modules

---

## 20. Validation Plan

### Validation Layers

1. unit test detector logic
2. visual chart review of annotated examples
3. small-sample backtest sanity check
4. multi-month backtest
5. parameter sensitivity review

### Manual Validation Checklist

* do swings match human expectation most of the time
* do BOS labels make sense visually
* are sweeps detected only where meaningful
* are FVG zones drawn correctly
* are entries triggered too frequently or too rarely

---

## 21. Risks and Pitfalls

### Main Risks

* SMC definitions too subjective
* over-detection of swings
* false sweep signals in ranging market
* unrealistic backtest fills
* overfitting through repeated parameter tuning

### Mitigations

* keep first version simple
* use conservative assumptions
* validate visually before optimizing
* separate strategy logic from backtest logic

---

## 22. Initial Build Order

### Recommended Implementation Sequence

1. data schema and loader
2. swing detection
3. structure detection
4. liquidity sweep detection
5. FVG detection
6. simplified OB detection
7. bias engine
8. strategy orchestration
9. backtest engine
10. metrics and charts

---

## 23. MVP Definition

### MVP is done when

* strategy can run on EURUSD historical data
* at least one backtest report is generated
* a trades list can be exported
* charts can show detected setup components
* codebase is testable and modular

---

## 24. Open Questions

1. Will entry use only FVG, only OB, or FVG-first fallback-to-OB?
2. Will TP use fixed RR only for v1?
3. Will same-candle entry-and-exit use worst-case always?
4. What exact session hours should be used in WIB?
5. Should spread differ by session or remain fixed?
6. Is M5 confirmation needed in v1 or postponed to v2?

---

## 25. Immediate Next Deliverables

### Documents to prepare next

1. README project brief
2. technical specification
3. strategy rule sheet
4. task breakdown for Codex
5. prompt pack per module
6. test case checklist

### Recommended next step

Use this document as the master spec, then derive:

* concise README for repo
* implementation checklist
* module-by-module Codex prompts

---

# 26. Repository README (Draft)

## SMC EURUSD Intraday Research Engine

### Description

A research-oriented Python trading system designed to translate **Smart Money Concepts (SMC)** into deterministic and testable rules for EURUSD intraday trading.

This project focuses on converting discretionary chart-reading logic into engineering-grade modules that can be backtested and validated.

### Core Features

* deterministic SMC detection
* liquidity sweep detection
* fair value gap detection
* simplified order block detection
* H1 structural bias
* M15 execution logic
* configurable risk model
* modular backtest engine
* annotated chart visualization

### Strategy Concept

Trade retracements after liquidity sweeps in the direction of higher timeframe structure.

1. determine H1 market bias
2. detect liquidity sweep on M15
3. confirm with break of structure
4. enter on retracement into FVG or OB
5. manage trade using fixed RR

### Tech Stack

* Python 3.11
* pandas
* numpy
* matplotlib / plotly
* pytest

### Project Status

Version: Research MVP

Current phase:

* strategy specification
* module scaffolding
* detector implementation

### Getting Started

```bash
pip install -r requirements.txt
python src/main.py
```

---

# 27. Implementation Checklist

This checklist is designed for iterative development with Codex.

## Phase 1 — Data Layer

* [ ] define canonical OHLC schema
* [ ] implement CSV loader
* [ ] implement MT5 export loader (optional)
* [ ] normalize timestamps
* [ ] remove duplicates
* [ ] validate OHLC ordering
* [ ] add resampler (M1 → M15/H1)

Deliverable:
clean DataFrame ready for analysis

---

## Phase 2 — Swing Detection

Module:

```
src/smc/swings.py
```

Tasks:

* [ ] detect swing highs
* [ ] detect swing lows
* [ ] configurable lookback
* [ ] return labeled dataframe

Tests:

```
tests/test_swings.py
```

Edge cases:

* flat highs
* equal highs
* dataset edges

---

## Phase 3 — Structure Detection

Module:

```
src/smc/structure.py
```

Tasks:

* [ ] detect bullish BOS
* [ ] detect bearish BOS
* [ ] detect CHoCH
* [ ] label structure shifts

Tests:

```
tests/test_structure.py
```

---

## Phase 4 — Liquidity Sweep Detection

Module:

```
src/smc/liquidity.py
```

Tasks:

* [ ] detect sweep above swing highs
* [ ] detect sweep below swing lows
* [ ] threshold pip filter

Tests:

```
tests/test_liquidity.py
```

---

## Phase 5 — Fair Value Gap Detection

Module:

```
src/smc/fvg.py
```

Tasks:

* [ ] detect bullish FVG
* [ ] detect bearish FVG
* [ ] store zone bounds
* [ ] compute midpoint

Tests:

```
tests/test_fvg.py
```

---

## Phase 6 — Order Block Detection

Module:

```
src/smc/order_block.py
```

Tasks:

* [ ] identify last opposite candle
* [ ] confirm displacement
* [ ] confirm BOS after candle

Tests:

```
tests/test_order_block.py
```

---

## Phase 7 — Bias Engine

Module:

```
src/strategy/bias.py
```

Tasks:

* [ ] determine H1 bias
* [ ] track last BOS direction

---

## Phase 8 — Strategy Engine

Module:

```
src/strategy/smc_strategy.py
```

Tasks:

* [ ] validate session
* [ ] validate bias
* [ ] detect setup sequence
* [ ] produce trade signals

---

## Phase 9 — Backtest Engine

Module:

```
src/backtest/engine.py
```

Tasks:

* [ ] simulate order entry
* [ ] simulate stop loss
* [ ] simulate take profit
* [ ] handle same candle events

---

## Phase 10 — Metrics

Module:

```
src/backtest/metrics.py
```

Tasks:

* [ ] compute winrate
* [ ] compute profit factor
* [ ] compute drawdown
* [ ] compute expectancy

---

# 28. Codex Prompt Pack

These prompts are designed for **vibe coding sessions**.

Use them one module at a time.

---

## Prompt 1 — Swing Detection

```text
Create a Python module `src/smc/swings.py`.

Requirements:

Use pandas.

Input:
DataFrame with columns

- timestamp
- open
- high
- low
- close

Implement:

Function detect_swings(df: pd.DataFrame, lookback: int) -> pd.DataFrame

Behavior:

Add columns

is_swing_high
is_swing_low

Definition:

A swing high is a high greater than highs of `lookback` candles on both sides.

A swing low is a low lower than lows of `lookback` candles on both sides.

Constraints:

Do not mutate input dataframe.
Return a copy.

Add docstrings and type hints.

Also generate pytest tests in

`tests/test_swings.py`
```

---

## Prompt 2 — Structure Detection

```text
Create module `src/smc/structure.py`.

Goal:
Detect Break Of Structure (BOS).

Inputs:
DataFrame containing swing_high and swing_low columns.

Implement:

- detect_bullish_bos
- detect_bearish_bos

Rules:

Bullish BOS occurs when close breaks above previous swing high.

Bearish BOS occurs when close breaks below previous swing low.

Return DataFrame with columns:

bullish_bos
bearish_bos

Include pytest tests.
```

---

## Prompt 3 — Liquidity Sweeps

```text
Create module `src/smc/liquidity.py`.

Goal:
Detect liquidity sweeps of prior swing levels.

Rules:

Bearish sweep:

current high > prior swing high
AND candle close < swing high

Bullish sweep:

current low < prior swing low
AND candle close > swing low

Return labeled DataFrame.

Include configurable pip threshold.
```

---

## Prompt 4 — Fair Value Gap

```text
Create module `src/smc/fvg.py`.

Detect 3-candle fair value gaps.

Bullish FVG:
low[3] > high[1]

Bearish FVG:
high[3] < low[1]

Return structure containing:

- start price
- end price
- midpoint
- direction
```

---

## Prompt 5 — Backtest Engine

```text
Create module `src/backtest/engine.py`.

Goal:
Simulate trades from strategy signals.

Inputs:

price dataframe
trade signals
risk parameters

Features:

- enter trade
- monitor SL
- monitor TP
- record result

Output:

list of trades
```

---

# 29. Test Case Checklist

Before trusting results verify:

## Structure

* BOS appears only after real break
* no BOS in sideways noise

## Liquidity

* sweep only when wick exceeds swing

## FVG

* gap correctly detected
* midpoint correct

## Strategy

* no trade when bias missing
* no trade outside session

## Backtest

* TP triggered correctly
* SL triggered correctly
* same candle logic conservative

---

# 30. Development Workflow

Recommended cycle:

1. generate module with Codex
2. run unit tests
3. visualize results
4. inspect charts
5. adjust logic

Do not proceed to next module until current one passes tests.

---

# 31. Future Roadmap (v2+)

Potential improvements:

* M5 entry refinement
* dynamic liquidity targets
* ATR volatility filters
* session volatility filters
* portfolio multi-pair engine
* live signal mode

---

# 32. Final Principle

The objective is not to perfectly replicate discretionary SMC.

The objective is to build a **testable trading hypothesis engine**.
