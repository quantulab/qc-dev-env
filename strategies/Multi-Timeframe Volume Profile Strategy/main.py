# region imports
from AlgorithmImports import *
from collections import deque
import numpy as np
# endregion


class MultiTimeframeVolumeProfileStrategy(QCAlgorithm):
    """
    Multi-Timeframe Volume Profile Strategy
    
    Combines low-float momentum with volume profile analysis across multiple timeframes.
    Generates buy signals when:
    1. 5-minute volume exceeds 3x the 20-period average (relaxed from 5x)
    2. 15-minute price is above VWAP (relaxed from requiring crossover)
    3. Daily relative volume ranks in top 20% of universe (relaxed from 10%)
    
    The convergence of these signals provides higher conviction entries.
    """
    
    def initialize(self):
        self.set_start_date(2020, 1, 1)
        self.set_end_date(2025, 12, 1)
        self.set_cash(100000)
        
        # Strategy parameters - RELAXED FOR MORE TRADES
        self.volume_spike_multiplier = 3.0  # Relaxed from 5x to 3x
        self.volume_sma_period = 20
        self.top_relative_volume_percentile = 0.20  # Relaxed from 10% to 20%
        self.max_positions = 8  # Increased from 5
        self.position_size_pct = 0.10  # Reduced to 10% per position
        
        # Low-float parameters - EXPANDED RANGE
        self.min_price = 1.50  # Lowered from 2.0
        self.max_price = 30.0  # Increased from 20.0
        self.min_dollar_volume = 500_000  # Lowered from 1M
        self.max_shares_outstanding = 100_000_000  # Increased from 50M
        
        # Tracking structures
        self.symbol_data = {}
        self.daily_relative_volumes = {}
        
        # Universe selection
        self.universe_settings.resolution = Resolution.MINUTE
        self.add_universe(self.coarse_selection, self.fine_selection)
        
        # Schedule daily reset and ranking
        self.schedule.on(
            self.date_rules.every_day(),
            self.time_rules.at(9, 31),
            self.reset_daily_signals
        )
        
        self.schedule.on(
            self.date_rules.every_day(),
            self.time_rules.at(15, 55),
            self.end_of_day_cleanup
        )
        
    def coarse_selection(self, coarse):
        """Filter for liquid, tradeable stocks in low-float price range."""
        filtered = [
            x for x in coarse
            if x.has_fundamental_data
            and x.price > self.min_price
            and x.price < self.max_price
            and x.dollar_volume > self.min_dollar_volume
        ]
        
        # Sort by dollar volume and take top candidates - INCREASED
        sorted_by_volume = sorted(filtered, key=lambda x: x.dollar_volume, reverse=True)
        return [x.symbol for x in sorted_by_volume[:150]]  # Increased from 100
    
    def fine_selection(self, fine):
        """Filter for low-float stocks using fundamental data."""
        low_float = [
            x for x in fine
            if x.company_reference.primary_exchange_id in ["NYS", "NAS", "ASE"]
            and x.company_profile.shares_outstanding < self.max_shares_outstanding
            and x.company_profile.shares_outstanding > 0
            and x.security_reference.security_type == "ST00000001"
        ]
        
        # Sort by shares outstanding (lowest first)
        sorted_by_float = sorted(low_float, key=lambda x: x.company_profile.shares_outstanding)
        return [x.symbol for x in sorted_by_float[:50]]  # Increased from 30
    
    def on_securities_changed(self, changes):
        """Handle universe changes - setup/teardown symbol data."""
        for security in changes.added_securities:
            symbol = security.symbol
            if symbol not in self.symbol_data:
                self.symbol_data[symbol] = SymbolData(self, symbol)
                self.daily_relative_volumes[symbol] = 0
                
        for security in changes.removed_securities:
            symbol = security.symbol
            if symbol in self.symbol_data:
                self.symbol_data[symbol].dispose()
                del self.symbol_data[symbol]
            if symbol in self.daily_relative_volumes:
                del self.daily_relative_volumes[symbol]
            if self.portfolio[symbol].invested:
                self.liquidate(symbol, "Removed from universe")
    
    def on_data(self, data):
        """Process incoming data and check for signal convergence."""
        if self.is_warming_up:
            return
            
        # Update daily relative volumes
        self.update_daily_relative_volumes(data)
        
        # Calculate relative volume rankings
        rv_rankings = self.get_relative_volume_rankings()
        
        # Check each symbol for signal convergence
        for symbol, symbol_data in self.symbol_data.items():
            if symbol not in data.bars:
                continue
                
            bar = data.bars[symbol]
            
            # Skip if already invested in this symbol
            if self.portfolio[symbol].invested:
                self.check_exit_conditions(symbol, symbol_data, bar)
                continue
            
            # Skip if at max positions
            current_positions = len([s for s in self.portfolio.keys() if self.portfolio[s].invested])
            if current_positions >= self.max_positions:
                continue
            
            # Check all three conditions for entry
            if self.check_entry_signals(symbol, symbol_data, rv_rankings, bar):
                self.enter_position(symbol, bar)
    
    def update_daily_relative_volumes(self, data):
        """Update cumulative daily volume for relative volume calculation."""
        for symbol in self.symbol_data.keys():
            if symbol in data.bars:
                bar = data.bars[symbol]
                self.daily_relative_volumes[symbol] = self.daily_relative_volumes.get(symbol, 0) + bar.volume
    
    def get_relative_volume_rankings(self):
        """Rank symbols by relative volume, return dict with percentile rankings."""
        rankings = {}
        
        relative_volumes = {}
        for symbol, symbol_data in self.symbol_data.items():
            if symbol_data.daily_avg_volume > 0:
                current_daily_vol = self.daily_relative_volumes.get(symbol, 0)
                relative_volumes[symbol] = current_daily_vol / symbol_data.daily_avg_volume
            else:
                relative_volumes[symbol] = 0
        
        sorted_symbols = sorted(relative_volumes.keys(), key=lambda x: relative_volumes[x], reverse=True)
        total = len(sorted_symbols)
        
        for i, symbol in enumerate(sorted_symbols):
            percentile = i / total if total > 0 else 1.0
            rankings[symbol] = percentile
            
        return rankings
    
    def check_entry_signals(self, symbol, symbol_data, rv_rankings, bar):
        """
        Check for convergence of all three entry signals (RELAXED):
        1. 5-minute volume spike (3x 20-period average) - relaxed from 5x
        2. 15-minute price above VWAP - relaxed from requiring crossover
        3. Daily relative volume in top 20% - relaxed from 10%
        """
        # Signal 1: 5-minute volume spike (relaxed to 3x)
        five_min_volume_spike = symbol_data.has_5min_volume_spike()
        
        # Signal 2: Price above 15-minute VWAP (relaxed - no crossover needed)
        price_above_vwap = symbol_data.is_price_above_vwap(bar.close)
        
        # Signal 3: Daily relative volume in top 20%
        rv_percentile = rv_rankings.get(symbol, 1.0)
        top_relative_volume = rv_percentile <= self.top_relative_volume_percentile
        
        # All three signals must converge
        return five_min_volume_spike and price_above_vwap and top_relative_volume
    
    def enter_position(self, symbol, bar):
        """Enter a long position with position sizing."""
        portfolio_value = self.portfolio.total_portfolio_value
        position_value = portfolio_value * self.position_size_pct
        quantity = int(position_value / bar.close)
        
        if quantity > 0:
            self.market_order(symbol, quantity, tag="Multi-TF Signal Convergence")
            self.log(f"ENTRY: {symbol.value} - Qty: {quantity} @ ${bar.close:.2f}")
    
    def check_exit_conditions(self, symbol, symbol_data, bar):
        """Check for exit conditions on existing positions."""
        # Exit if price drops below VWAP
        if not symbol_data.is_price_above_vwap(bar.close):
            self.liquidate(symbol, "Price Below VWAP")
            self.log(f"EXIT: {symbol.value} - Price Below VWAP @ ${bar.close:.2f}")
            return
        
        # Exit on volume exhaustion
        if symbol_data.has_volume_exhaustion():
            self.liquidate(symbol, "Volume Exhaustion")
            self.log(f"EXIT: {symbol.value} - Volume Exhaustion @ ${bar.close:.2f}")
    
    def reset_daily_signals(self):
        """Reset daily tracking at market open."""
        for symbol in self.daily_relative_volumes:
            self.daily_relative_volumes[symbol] = 0
        
        for symbol_data in self.symbol_data.values():
            symbol_data.reset_daily()
    
    def end_of_day_cleanup(self):
        """Close all positions before market close."""
        for symbol in list(self.portfolio.keys()):
            if self.portfolio[symbol].invested:
                self.liquidate(symbol, "End of Day")


class SymbolData:
    """
    Manages multi-timeframe data and indicators for a single symbol.
    """
    
    def __init__(self, algorithm, symbol):
        self.algorithm = algorithm
        self.symbol = symbol
        
        # 5-minute volume tracking
        self.five_min_volumes = deque(maxlen=20)
        self.current_5min_volume = 0
        self.five_min_volume_ready = False
        
        # 15-minute VWAP tracking
        self.fifteen_min_vwap = 0
        self.fifteen_min_cum_volume = 0
        self.fifteen_min_cum_pv = 0
        self.current_15min_close = 0
        
        # Daily volume tracking
        self.daily_volumes = deque(maxlen=20)
        self.daily_avg_volume = 0
        self.today_volume = 0
        
        # Consolidators
        self.five_min_consolidator = TradeBarConsolidator(timedelta(minutes=5))
        self.five_min_consolidator.data_consolidated += self.on_five_minute_bar
        algorithm.subscription_manager.add_consolidator(symbol, self.five_min_consolidator)
        
        self.fifteen_min_consolidator = TradeBarConsolidator(timedelta(minutes=15))
        self.fifteen_min_consolidator.data_consolidated += self.on_fifteen_minute_bar
        algorithm.subscription_manager.add_consolidator(symbol, self.fifteen_min_consolidator)
        
        self.daily_consolidator = TradeBarConsolidator(timedelta(days=1))
        self.daily_consolidator.data_consolidated += self.on_daily_bar
        algorithm.subscription_manager.add_consolidator(symbol, self.daily_consolidator)
    
    def on_five_minute_bar(self, sender, bar):
        """Process 5-minute consolidated bar."""
        self.current_5min_volume = bar.volume
        self.five_min_volumes.append(bar.volume)
        
        if len(self.five_min_volumes) >= 10:  # Reduced warm-up from 20 to 10
            self.five_min_volume_ready = True
    
    def on_fifteen_minute_bar(self, sender, bar):
        """Process 15-minute consolidated bar and update VWAP."""
        typical_price = (bar.high + bar.low + bar.close) / 3
        self.fifteen_min_cum_volume += bar.volume
        self.fifteen_min_cum_pv += typical_price * bar.volume
        
        if self.fifteen_min_cum_volume > 0:
            self.fifteen_min_vwap = self.fifteen_min_cum_pv / self.fifteen_min_cum_volume
        
        self.current_15min_close = bar.close
    
    def on_daily_bar(self, sender, bar):
        """Process daily consolidated bar for relative volume baseline."""
        self.daily_volumes.append(bar.volume)
        
        if len(self.daily_volumes) >= 3:  # Reduced from 5 to 3 days
            self.daily_avg_volume = np.mean(list(self.daily_volumes))
    
    def has_5min_volume_spike(self):
        """Check if current 5-min volume exceeds threshold."""
        if not self.five_min_volume_ready:
            return False
            
        avg_volume = np.mean(list(self.five_min_volumes))
        if avg_volume <= 0:
            return False
            
        volume_ratio = self.current_5min_volume / avg_volume
        return volume_ratio >= self.algorithm.volume_spike_multiplier
    
    def is_price_above_vwap(self, current_price):
        """Check if price is above 15-min VWAP (relaxed - no crossover needed)."""
        if self.fifteen_min_vwap <= 0:
            return False
        return current_price > self.fifteen_min_vwap
    
    def has_volume_exhaustion(self):
        """Check if volume has dropped significantly."""
        if not self.five_min_volume_ready:
            return False
            
        avg_volume = np.mean(list(self.five_min_volumes))
        if avg_volume <= 0:
            return False
            
        volume_ratio = self.current_5min_volume / avg_volume
        return volume_ratio < 0.3  # More aggressive exit at 0.3x
    
    def reset_daily(self):
        """Reset intraday VWAP calculations at start of new day."""
        self.fifteen_min_cum_volume = 0
        self.fifteen_min_cum_pv = 0
        self.fifteen_min_vwap = 0
        self.today_volume = 0
    
    def dispose(self):
        """Clean up consolidators when symbol is removed."""
        self.algorithm.subscription_manager.remove_consolidator(self.symbol, self.five_min_consolidator)
        self.algorithm.subscription_manager.remove_consolidator(self.symbol, self.fifteen_min_consolidator)
        self.algorithm.subscription_manager.remove_consolidator(self.symbol, self.daily_consolidator)
