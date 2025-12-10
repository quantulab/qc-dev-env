---
noteId: "ba759780d60311f097bfcfa8dbe3447f"
tags: []

---

# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Overview

This is a QuantConnect algorithmic trading repository containing multiple trading strategies implemented in Python. QuantConnect is a cloud-based algorithmic trading platform that provides backtesting and live trading capabilities across multiple asset classes (equities, options, futures, crypto, forex, CFD).

## Project Structure

```
├── <Strategy Name>/           # Each strategy in its own directory
│   ├── main.py               # Primary algorithm (QCAlgorithm class)
│   ├── config.json           # Strategy config (cloud-id, parameters)
│   ├── research.ipynb        # Jupyter notebook for research/analysis
│   ├── .vscode/launch.json   # VS Code debug configuration
│   └── [supporting modules]  # agents.py, signal_fusion.py, etc.
├── data/                     # Local LEAN data folder
│   ├── equity/, option/, future/, crypto/, forex/, cfd/
│   ├── alternative/          # AlphaStreams, Estimize, SEC, etc.
│   └── market-hours/         # Market hours configuration
└── lean.json                 # Root LEAN engine configuration
```

## Development Commands

### LEAN CLI (Local Backtesting)

```bash
# Navigate to a strategy directory
cd "intraday momentum/"

# Run backtest
lean backtest main.py

# Run backtest with specific config
lean backtest main.py --config config.json

# Run live paper trading
lean live main.py --brokerage "Paper Trading"

# Download data
lean data download --dataset "US Equities" --resolution minute

# Push to QuantConnect cloud
lean cloud push
```

### Configuration

- **lean.json** (root): LEAN engine settings, data-folder path, brokerage credentials, environment selection
- **config.json** (per strategy): algorithm-language, parameters, cloud-id, python-venv setting

## Core Architecture Patterns

### Algorithm Structure

All strategies inherit from `QCAlgorithm`:

```python
from AlgorithmImports import *

class MyStrategy(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2024, 1, 1)
        self.set_cash(100000)
        # Add securities, indicators, schedules

    def on_data(self, data):
        # Process incoming data
```

Key lifecycle methods:
- `Initialize()` / `initialize()` - Setup algorithm
- `OnData()` / `on_data()` - Process market data
- `OnOrderEvent()` / `on_order_event()` - Handle order fills
- `OnEndOfDay()` / `on_end_of_day()` - Daily processing

### Multi-Agent System Architecture

Several strategies (e.g., `Multi-Agent Low Float Trading System/`) implement ensemble trading:

- **agents.py**: Base class `BaseTradingAgent` with `generate_signal(features)` method
  - Implementations: `DQNTradingAgent`, `RandomForestAgent`, `AnomalyDetectionAgent`, `MomentumAgent`, `MeanReversionAgent`
- **signal_fusion.py**: `SignalFusionEngine` combines agent signals via weighted ensemble, voting, or auction methods
- **scanner_processor.py**: `ScannerDataProcessor` for real-time market scanner data
- **main.py**: Orchestrates agents, executes risk-validated signals

### Common Patterns

- **Indicators on securities**: `ticker._vwap = self.vwap(ticker.symbol)`
- **Custom indicators**: Inherit from `PythonIndicator` (see `AbsoluteDeviation` in intraday momentum)
- **Data consolidation**: `self.consolidate(symbol, timedelta(minutes=30), handler)`
- **Per-security state**: Attach attributes to security objects or use dictionaries
- **Scheduled events**: `self.schedule.on(date_rules, time_rules, handler)`
- **Warmup period**: `self.set_warm_up(timedelta(days=100))`

## QuantConnect API Conventions

```python
# Imports
from AlgorithmImports import *

# Time (never use datetime.now())
current_time = self.Time

# Add securities
equity = self.add_equity("SPY", Resolution.MINUTE,
    data_normalization_mode=DataNormalizationMode.TOTAL_RETURN)
equity.margin_model = PatternDayTradingMarginModel()

# Portfolio access
self.Portfolio[symbol].is_long
self.Portfolio[symbol].Quantity
self.Securities[symbol].Price

# Orders
self.market_order(symbol, quantity)
self.set_holdings(symbol, 0.5)  # 50% of portfolio
self.liquidate(symbol)

# Historical data
history = self.History(symbol, 20, Resolution.Daily)

# Logging
self.Debug(f"Message at {self.Time}")
self.Log("Important event")
```

## Key Considerations

- **Warmup check**: Always check `self.is_warming_up` before trading
- **State management**: Algorithms can stop/resume; avoid volatile in-memory state
- **Position sizing**: Use margin models for leverage, volatility targeting for risk
- **Data normalization**: Use `ADJUSTED` or `TOTAL_RETURN` for backtesting equity splits/dividends
- **Performance**: Use consolidators to reduce OnData frequency with many symbols
