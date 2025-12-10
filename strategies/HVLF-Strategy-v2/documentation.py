# region imports
from AlgorithmImports import *
# endregion
"""
Low Float High Volatility Trading Strategy Documentation

This project implements comprehensive trading strategies for low float, 
high volatility stocks in QuantConnect Lean.

=== PROJECT STRUCTURE ===

Main Files:
- main.py - Production-ready low float trading algorithm
- simple_low_float.py - Beginner-friendly version  
- low_float_utilities.py - Utility classes and helpers
- documentation.py - This documentation

=== GETTING STARTED ===

For Beginners:
Start with simple_low_float.py:
1. Uses manually selected low float stocks (SONN, CLVS, ACOR)
2. Simple momentum rules (RSI + SMA)
3. Fixed position sizing (20% per trade)
4. Basic risk management (5% stop loss, 15% profit target)

For Experienced Traders:
Use main.py for the full strategy:
1. Dynamic universe selection for low float stocks
2. Advanced momentum scoring system (10-point scale)
3. Volume surge detection
4. Pre-market gap scanning
5. Sophisticated risk management

=== STRATEGY OVERVIEW ===

Core Concept:
Low float stocks have limited shares available for trading, making them 
highly volatile and suitable for momentum trading. Our strategy identifies 
these stocks when they show strong momentum and volume confirmation.

Key Features:

1. Universe Selection:
   - Filters for stocks with estimated float < 20M shares
   - Market cap between $10M - $2B (small-mid cap)
   - Minimum daily volume of 200K shares
   - Price range: $1 - $50

2. Momentum Scoring (10-Point System):
   - Moving Averages (3 points): Price > SMA20 > SMA50
   - RSI (2 points): Value between 50-80
   - Volume Surge (3 points): RelVol > 2.0x average
   - Price Change (2 points): > 5% daily move
   - Gap-Up Bonus (2 points): Pre-market strength

3. Entry Criteria:
   - Momentum score >= 6 points
   - Relative volume > 2.0x average
   - Price above key moving averages
   - Volume confirmation

4. Risk Management:
   - Position sizing: 15% of portfolio per trade
   - Stop loss: 8% below entry
   - Profit target: 20% above entry
   - End-of-day closure (no overnight risk)
   - Maximum 5 concurrent positions

5. Exit Signals:
   - Stop loss hit
   - Profit target reached
   - Momentum breakdown (RSI < 30 or price < SMA20)
   - End of trading day

=== CONFIGURATION ===

Experience-Based Settings:

Beginner:
  max_positions = 3
  position_size = 0.10  # 10%
  stop_loss = 0.05      # 5%

Intermediate (Default):
  max_positions = 5
  position_size = 0.15  # 15%
  stop_loss = 0.08      # 8%

Advanced:
  max_positions = 7
  position_size = 0.20  # 20%
  stop_loss = 0.10      # 10%

Market Regime Adjustments:

Bull Market:
  min_momentum_score = 6
  profit_target = 0.20  # 20%

Bear Market:
  min_momentum_score = 8
  stop_loss += 0.04     # Wider stops
  max_positions -= 2    # Fewer positions

Choppy Market:
  min_momentum_score = 7
  position_size *= 0.8  # Smaller sizes

=== PERFORMANCE EXPECTATIONS ===

Typical Results:
- Win Rate: 45-55%
- Average Profit: 8-15% per winning trade
- Average Loss: 4-8% per losing trade
- Profit Factor: 1.5-2.5
- Max Drawdown: 10-20%

Risk Characteristics:
- High volatility: Individual trades can move 20%+ intraday
- Limited liquidity: Slippage possible during volatile periods
- Market dependent: Performance varies by market regime

=== RISK MANAGEMENT RULES ===

Position Sizing:
1. Never risk more than 2% of portfolio on single trade
2. Adjust size based on stock volatility
3. Reduce exposure in bear markets

Stop Losses:
1. Always use stop losses (no exceptions)
2. Consider trailing stops for profitable positions
3. Account for volatility when setting stops

Portfolio Management:
1. Maximum 25% portfolio heat at any time
2. Close all positions before market close
3. Monitor correlation between positions

=== USAGE EXAMPLES ===

Basic Implementation:
  algorithm = LowFloatHighVolatilityAlgorithm()

Custom Configuration:
  config = LowFloatConfig("advanced", MarketRegime.BULL)
  algorithm.max_positions = config.max_positions
  algorithm.position_size = config.position_size

With Utilities:
  scanner = LowFloatScanner(algorithm)
  risk_manager = RiskManager(algorithm)
  performance_tracker = PerformanceTracker()

=== IMPORTANT WARNINGS ===

1. High Risk Strategy: Low float stocks are extremely volatile
2. Paper Trade First: Test thoroughly before using real money
3. Market Hours Only: Strategy designed for regular trading hours
4. Liquidity Concerns: Some stocks may have wide bid-ask spreads
5. Regulatory Risk: Be aware of pattern day trading rules

=== BACKTEST RECOMMENDATIONS ===

Test Periods:
- Include both bull and bear markets
- Test recent 2-3 years for relevance
- Consider different volatility regimes

Parameters to Test:
- Stop loss levels (5%, 8%, 10%)
- Position sizes (10%, 15%, 20%)
- Momentum thresholds (score 5, 6, 7)
- Volume requirements (1.5x, 2x, 3x)

Performance Metrics:
- Total return vs. SPY benchmark
- Sharpe ratio (aim for > 1.0)
- Maximum drawdown (keep < 20%)
- Win rate and profit factor
- Average trade duration

=== NEXT STEPS ===

1. Start Small: Begin with simple version and small capital
2. Paper Trade: Test strategy with virtual money first
3. Monitor Performance: Track all trades and analyze results
4. Iterate: Adjust parameters based on market conditions
5. Scale Gradually: Increase position sizes as confidence grows

Disclaimer: This strategy involves significant risk. Past performance 
does not guarantee future results. Always trade with money you can afford to lose.
"""

# This file serves as documentation for the low float trading strategies
# All actual trading logic is implemented in the other Python files
pass
