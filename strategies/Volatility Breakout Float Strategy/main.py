# region imports
from AlgorithmImports import *
from datetime import datetime, timedelta
import numpy as np
from typing import Dict, List, Optional
# endregion

class VolatilityBreakoutFloatStrategy(QCAlgorithm):
    """
    SIMPLIFIED Volatility Breakout Strategy for Debugging
    
    This version removes complex filters to identify the root cause
    """
    
    def initialize(self):
        """Initialize the strategy"""
        # Set start date and cash
        self.set_start_date(2024, 1, 1)
        self.set_cash(100000)
        
        # SIMPLIFIED Strategy parameters for debugging
        self.min_price = 1.0
        self.max_price = 50.0
        self.min_volume = 100000  # Lowered significantly
        
        # SIMPLIFIED Technical parameters
        self.lookback_period = 10  # Reduced
        self.min_volatility_ratio = 1.1  # Much lower threshold
        self.min_volume_ratio = 1.2  # Lower threshold
        self.breakout_threshold = 0.01  # Reduced to 1%
        
        # Risk management
        self.risk_per_trade = 0.02
        self.max_positions = 5
        
        # Data structures
        self.symbols_data = {}
        self.active_positions = {}
        
        # DIAGNOSTIC COUNTERS
        self.universe_count = 0
        self.coarse_count = 0
        self.fine_count = 0
        self.signals_checked = 0
        self.signals_generated = 0
        
        # SIMPLIFIED Universe selection - Start with manual symbols
        self.use_manual_universe = True
        
        if self.use_manual_universe:
            # Add some liquid stocks manually for testing
            symbols = ['SPY', 'QQQ', 'IWM', 'AAPL', 'MSFT', 'GOOGL', 'TSLA', 'AMZN', 'NVDA', 'META']
            for symbol in symbols:
                equity = self.add_equity(symbol, Resolution.DAILY)
                self.symbols_data[equity.symbol] = SymbolData(equity.symbol, self.lookback_period)
            
            self.debug(f"Manual universe initialized with {len(symbols)} symbols")
        else:
            # Use simplified coarse universe
            self.add_universe(self.coarse_selection_function)
        
        # Set warm-up period
        self.set_warm_up(timedelta(days=15))  # Reduced warm-up
        
        # Schedule daily tasks
        self.schedule.on(self.date_rules.every_day(), 
                        self.time_rules.at(15, 30), 
                        self.daily_summary)
        
        # Debug flag
        self.debug_mode = True
        
    def coarse_selection_function(self, coarse):
        """SIMPLIFIED Coarse universe selection"""
        # Much simpler filtering
        filtered = [x for x in coarse if 
                   self.min_price <= x.price <= self.max_price and
                   x.dollar_volume > self.min_volume * x.price]
        
        self.coarse_count = len(filtered)
        
        # Sort by dollar volume and take top 50 (much smaller universe)
        sorted_by_volume = sorted(filtered, key=lambda x: x.dollar_volume, reverse=True)
        selected = [x.symbol for x in sorted_by_volume[:50]]
        
        if self.debug_mode:
            self.debug(f"Coarse selection: {len(coarse)} total, {self.coarse_count} filtered, {len(selected)} selected")
            
        return selected
    
    def on_securities_changed(self, changes):
        """Handle universe changes"""
        # Add new securities
        for security in changes.added_securities:
            symbol = security.symbol
            
            # Initialize symbol data
            self.symbols_data[symbol] = SymbolData(symbol, self.lookback_period)
            
            # Request history for warm-up
            try:
                history = self.history(symbol, self.lookback_period + 5, Resolution.DAILY)
                if not history.empty:
                    for time, row in history.loc[symbol].iterrows():
                        self.symbols_data[symbol].update(time, row['close'], row['volume'], row['high'], row['low'])
            except Exception as e:
                self.debug(f"Error getting history for {symbol}: {str(e)}")
        
        # Remove old securities
        for security in changes.removed_securities:
            symbol = security.symbol
            if symbol in self.symbols_data:
                del self.symbols_data[symbol]
            if symbol in self.active_positions:
                self.liquidate(symbol)
                del self.active_positions[symbol]
        
        self.universe_count = len(self.symbols_data)
        if self.debug_mode:
            self.debug(f"Universe updated: {len(changes.added_securities)} added, {len(changes.removed_securities)} removed, {self.universe_count} total")
    
    def on_data(self, data):
        """Main data handler"""
        if self.is_warming_up:
            return
        
        # Update symbol data
        for symbol in self.symbols_data:
            if symbol in data and data[symbol] is not None:
                bar = data[symbol]
                self.symbols_data[symbol].update(
                    self.time, bar.close, bar.volume, bar.high, bar.low
                )
        
        # Check for new signals
        if len(self.active_positions) < self.max_positions:
            self.scan_for_signals(data)
        
        # Manage existing positions
        self.manage_positions(data)
    
    def scan_for_signals(self, data):
        """SIMPLIFIED signal scanning"""
        signals = []
        ready_symbols = 0
        
        for symbol, symbol_data in self.symbols_data.items():
            if not symbol_data.is_ready():
                continue
                
            ready_symbols += 1
                
            if symbol not in data:
                continue
                
            if symbol in self.active_positions:
                continue
            
            self.signals_checked += 1
                
            # SIMPLIFIED signal calculation
            signal = self.calculate_simple_breakout_signal(symbol, symbol_data, data[symbol])
            if signal:
                signals.append(signal)
                self.signals_generated += 1
                if self.debug_mode:
                    self.debug(f"*** SIGNAL GENERATED *** {symbol} - {signal['direction']} - Strength: {signal['strength']:.1f}")
        
        # Execute signals
        for signal in signals[:self.max_positions - len(self.active_positions)]:
            self.execute_signal(signal)
    
    def calculate_simple_breakout_signal(self, symbol, symbol_data, current_bar):
        """SIMPLIFIED breakout signal calculation"""
        try:
            current_price = current_bar.close
            current_volume = current_bar.volume
            
            # Get historical data
            prices = symbol_data.get_prices()
            volumes = symbol_data.get_volumes()
            
            if len(prices) < self.lookback_period:
                return None
            
            # SIMPLIFIED calculations
            resistance = max(prices[-self.lookback_period:])
            support = min(prices[-self.lookback_period:])
            avg_volume = np.mean(volumes[-self.lookback_period:])
            
            # SIMPLIFIED volatility check (just use recent price movement)
            recent_high = max(prices[-5:])
            recent_low = min(prices[-5:])
            recent_range = (recent_high - recent_low) / recent_low
            
            # SIMPLIFIED breakout conditions
            is_breakout = current_price > resistance * (1 + self.breakout_threshold)
            has_volume = current_volume > avg_volume * self.min_volume_ratio
            has_volatility = recent_range > 0.02  # 2% recent range
            
            if is_breakout and has_volume and has_volatility:
                # Calculate simple signal strength
                breakout_strength = (current_price - resistance) / resistance * 100
                volume_strength = (current_volume / avg_volume) * 10
                strength = min(100, max(30, breakout_strength + volume_strength))
                
                # Simple position parameters
                stop_loss = support * 0.98  # 2% below support
                target = current_price * 1.06  # 6% target
                
                return {
                    'symbol': symbol,
                    'direction': 'long',
                    'price': current_price,
                    'stop_loss': stop_loss,
                    'target': target,
                    'strength': strength,
                    'breakout_percent': breakout_strength,
                    'volume_ratio': current_volume / avg_volume
                }
            
            return None
            
        except Exception as e:
            if self.debug_mode:
                self.debug(f"Error calculating signal for {symbol}: {str(e)}")
            return None
    
    def execute_signal(self, signal):
        """Execute a trading signal"""
        try:
            symbol = signal['symbol']
            direction = signal['direction']
            
            # Calculate position size
            shares = self.calculate_position_size(signal)
            
            if shares <= 0:
                self.debug(f"Skipping {symbol}: calculated 0 shares")
                return
            
            # Place order
            if direction == 'long':
                order_ticket = self.market_order(symbol, shares)
            else:
                order_ticket = self.market_order(symbol, -shares)
            
            if order_ticket.order_id:
                # Store position information
                self.active_positions[symbol] = {
                    'direction': direction,
                    'entry_price': signal['price'],
                    'shares': shares,
                    'stop_loss': signal['stop_loss'],
                    'target': signal['target'],
                    'entry_time': self.time,
                    'signal_strength': signal['strength'],
                    'order_ticket': order_ticket
                }
                
                self.debug(f"*** TRADE EXECUTED *** {direction.upper()} {symbol}: {shares} shares at ${signal['price']:.2f}")
                self.debug(f"Stop: ${signal['stop_loss']:.2f}, Target: ${signal['target']:.2f}, Strength: {signal['strength']:.1f}")
            
        except Exception as e:
            self.debug(f"Error executing signal for {signal['symbol']}: {str(e)}")
    
    def calculate_position_size(self, signal):
        """Calculate position size based on risk management"""
        try:
            stop_distance = abs(signal['price'] - signal['stop_loss'])
            
            if stop_distance <= 0:
                return 0
            
            # Risk amount
            risk_amount = self.portfolio.total_portfolio_value * self.risk_per_trade
            
            # Position size based on stop distance
            shares = int(risk_amount / stop_distance)
            
            # Ensure minimum position size
            shares = max(shares, 10)  # Minimum 10 shares
            
            # Check buying power
            required_capital = shares * signal['price']
            available_capital = self.portfolio.cash * 0.95
            
            if required_capital > available_capital:
                shares = int(available_capital / signal['price'])
            
            return max(10, shares)  # Always return at least 10 shares
        except Exception as e:
            self.debug(f"Error calculating position size: {str(e)}")
            return 0
    
    def manage_positions(self, data):
        """Manage existing positions"""
        positions_to_close = []
        
        for symbol, position in self.active_positions.items():
            if symbol not in data:
                continue
                
            current_price = data[symbol].close
            direction = position['direction']
            entry_price = position['entry_price']
            stop_loss = position['stop_loss']
            target = position['target']
            
            # Calculate current P&L
            if direction == 'long':
                pnl_percent = (current_price - entry_price) / entry_price
                hit_stop = current_price <= stop_loss
                hit_target = current_price >= target
            else:
                pnl_percent = (entry_price - current_price) / entry_price
                hit_stop = current_price >= stop_loss
                hit_target = current_price <= target
            
            # Check exit conditions
            should_exit = False
            exit_reason = ""
            
            if hit_stop:
                should_exit = True
                exit_reason = "Stop Loss"
            elif hit_target:
                should_exit = True
                exit_reason = "Target Hit"
            elif (self.time - position['entry_time']).days >= 5:  # Time-based exit
                should_exit = True
                exit_reason = "Time Limit"
            
            if should_exit:
                positions_to_close.append((symbol, exit_reason))
        
        # Close positions
        for symbol, reason in positions_to_close:
            self.close_position(symbol, reason)
    
    def close_position(self, symbol, reason):
        """Close a position"""
        try:
            if symbol in self.active_positions:
                position = self.active_positions[symbol]
                self.liquidate(symbol)
                
                current_price = self.securities[symbol].price
                entry_price = position['entry_price']
                direction = position['direction']
                
                if direction == 'long':
                    pnl_percent = (current_price - entry_price) / entry_price
                else:
                    pnl_percent = (entry_price - current_price) / entry_price
                
                self.debug(f"*** TRADE CLOSED *** {symbol} ({reason}): {pnl_percent:.2%} P&L")
                
                del self.active_positions[symbol]
                
        except Exception as e:
            self.debug(f"Error closing position {symbol}: {str(e)}")
    
    def daily_summary(self):
        """Daily summary and diagnostics"""
        if self.debug_mode:
            total_positions = len(self.active_positions)
            portfolio_value = self.portfolio.total_portfolio_value
            ready_symbols = sum(1 for sd in self.symbols_data.values() if sd.is_ready())
            
            self.debug(f"*** DAILY SUMMARY *** Date: {self.time.date()}")
            self.debug(f"Portfolio: ${portfolio_value:,.0f} | Active Positions: {total_positions} | Universe: {self.universe_count} | Ready: {ready_symbols}")
            self.debug(f"Signals Checked: {self.signals_checked} | Generated: {self.signals_generated}")
            
            # List active positions
            if self.active_positions:
                for symbol, pos in self.active_positions.items():
                    current_price = self.securities[symbol].price if symbol in self.securities else 0
                    pnl = (current_price - pos['entry_price']) / pos['entry_price'] if pos['entry_price'] > 0 else 0
                    self.debug(f"  {symbol}: Entry ${pos['entry_price']:.2f} | Current ${current_price:.2f} | P&L {pnl:.2%}")


class SymbolData:
    """Simplified class to store symbol-specific data"""
    
    def __init__(self, symbol, lookback_period):
        self.symbol = symbol
        self.lookback_period = lookback_period
        self.prices = []
        self.volumes = []
        self.highs = []
        self.lows = []
        self.times = []
    
    def update(self, time, price, volume, high, low):
        """Update the symbol data"""
        self.times.append(time)
        self.prices.append(price)
        self.volumes.append(volume)
        self.highs.append(high)
        self.lows.append(low)
        
        # Keep only required data
        max_length = self.lookback_period + 5
        if len(self.prices) > max_length:
            self.times = self.times[-max_length:]
            self.prices = self.prices[-max_length:]
            self.volumes = self.volumes[-max_length:]
            self.highs = self.highs[-max_length:]
            self.lows = self.lows[-max_length:]
    
    def is_ready(self):
        """Check if enough data is available"""
        return len(self.prices) >= self.lookback_period
    
    def get_prices(self):
        """Get price array"""
        return np.array(self.prices)
    
    def get_volumes(self):
        """Get volume array"""
        return np.array(self.volumes)
    
    def get_highs(self):
        """Get high array"""
        return np.array(self.highs)
    
    def get_lows(self):
        """Get low array"""
        return np.array(self.lows)
