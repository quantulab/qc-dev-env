# region imports
from AlgorithmImports import *
import numpy as np
from enum import Enum
# endregion

class MarketRegime(Enum):
    BULL = "bull"
    BEAR = "bear"
    CHOPPY = "choppy"

class LowFloatConfig:
    """Configuration class for low float trading parameters"""
    
    def __init__(self, experience_level="intermediate", market_regime=MarketRegime.BULL):
        self.experience_level = experience_level
        self.market_regime = market_regime
        self._set_parameters()
    
    def _set_parameters(self):
        """Set parameters based on experience level and market regime"""
        
        # Base parameters by experience level
        if self.experience_level == "beginner":
            self.max_positions = 3
            self.position_size = 0.10
            self.stop_loss_percent = 0.05
            self.profit_target_percent = 0.15
        elif self.experience_level == "intermediate":
            self.max_positions = 5
            self.position_size = 0.15
            self.stop_loss_percent = 0.08
            self.profit_target_percent = 0.20
        else:  # advanced
            self.max_positions = 7
            self.position_size = 0.20
            self.stop_loss_percent = 0.10
            self.profit_target_percent = 0.25
        
        # Market regime adjustments
        if self.market_regime == MarketRegime.BEAR:
            self.max_positions = max(2, self.max_positions - 2)
            self.stop_loss_percent += 0.04
            self.profit_target_percent -= 0.05
            self.min_momentum_score = 8  # Require higher conviction
        elif self.market_regime == MarketRegime.CHOPPY:
            self.max_positions = max(2, self.max_positions - 1)
            self.position_size *= 0.8
            self.min_momentum_score = 7
        else:  # BULL
            self.min_momentum_score = 6
        
        # Common parameters
        self.max_float = 20000000
        self.min_volume = 200000
        self.min_relative_volume = 2.0
        self.min_price_change = 0.05

class LowFloatUtilities:
    """Utility functions for low float trading"""
    
    @staticmethod
    def calculate_float_category(shares_outstanding, market_cap):
        """Categorize stocks by float size"""
        estimated_float = shares_outstanding * 0.8  # Rough estimate
        
        if estimated_float < 5000000:
            return "micro_float"
        elif estimated_float < 15000000:
            return "small_float"
        elif estimated_float < 50000000:
            return "medium_float"
        else:
            return "large_float"
    
    @staticmethod
    def calculate_volatility_adjusted_position_size(base_size, atr, price, max_risk_per_trade=0.02):
        """Calculate position size based on volatility"""
        daily_volatility = atr / price
        
        # Reduce position size for higher volatility
        if daily_volatility > 0.08:  # Very high volatility
            return base_size * 0.5
        elif daily_volatility > 0.05:  # High volatility
            return base_size * 0.7
        elif daily_volatility > 0.03:  # Medium volatility
            return base_size * 0.85
        else:  # Low volatility
            return base_size

class LowFloatScanner:
    """Advanced scanning utilities for low float stocks"""
    
    def __init__(self, algorithm):
        self.algorithm = algorithm
        self.scan_results = {}
    
    def scan_gap_ups(self, min_gap=0.03, min_volume=100000):
        """Scan for gap-up candidates"""
        candidates = []
        
        for symbol in self.algorithm.universe:
            current_price = self.algorithm.securities[symbol].price
            if current_price == 0:
                continue
            
            # Get previous close
            history = self.algorithm.history(symbol, 2, Resolution.DAILY)
            if history.empty or len(history) < 2:
                continue
            
            previous_close = history['close'].iloc[-2]
            gap_percent = (current_price - previous_close) / previous_close
            current_volume = self.algorithm.securities[symbol].volume
            
            if gap_percent >= min_gap and current_volume >= min_volume:
                candidates.append({
                    'symbol': symbol,
                    'gap_percent': gap_percent,
                    'volume': current_volume,
                    'price': current_price
                })
        
        return sorted(candidates, key=lambda x: x['gap_percent'], reverse=True)
    
    def scan_volume_breakouts(self, min_relative_volume=3.0):
        """Scan for unusual volume breakouts"""
        candidates = []
        
        for symbol in self.algorithm.universe:
            if symbol not in self.algorithm.volume_indicators:
                continue
            
            current_volume = self.algorithm.securities[symbol].volume
            volume_sma = self.algorithm.volume_indicators[symbol]['volume_sma']
            
            if not volume_sma.is_ready:
                continue
            
            avg_volume = volume_sma.current.value
            relative_volume = current_volume / avg_volume if avg_volume > 0 else 0
            
            if relative_volume >= min_relative_volume:
                candidates.append({
                    'symbol': symbol,
                    'relative_volume': relative_volume,
                    'current_volume': current_volume,
                    'price': self.algorithm.securities[symbol].price
                })
        
        return sorted(candidates, key=lambda x: x['relative_volume'], reverse=True)

class RiskManager:
    """Advanced risk management for low float trading"""
    
    def __init__(self, algorithm, max_portfolio_heat=0.25):
        self.algorithm = algorithm
        self.max_portfolio_heat = max_portfolio_heat
        self.position_risks = {}
    
    def calculate_position_risk(self, symbol):
        """Calculate the risk amount for a position"""
        if symbol not in self.algorithm.position_entry_prices:
            return 0
        
        position = self.algorithm.portfolio[symbol]
        entry_data = self.algorithm.position_entry_prices[symbol]
        
        if position.quantity == 0:
            return 0
        
        entry_price = entry_data['entry_price']
        stop_loss = entry_data['stop_loss']
        
        risk_per_share = entry_price - stop_loss
        total_risk = risk_per_share * abs(position.quantity)
        
        return total_risk
    
    def get_portfolio_heat(self):
        """Calculate total portfolio risk exposure"""
        total_risk = sum(self.calculate_position_risk(symbol) 
                        for symbol in self.algorithm.position_entry_prices.keys())
        
        portfolio_value = self.algorithm.portfolio.total_portfolio_value
        return total_risk / portfolio_value if portfolio_value > 0 else 0
    
    def can_add_position(self, symbol, proposed_quantity, entry_price, stop_loss):
        """Check if we can add a new position without exceeding risk limits"""
        # Calculate risk for proposed position
        risk_per_share = entry_price - stop_loss
        proposed_risk = risk_per_share * proposed_quantity
        
        current_heat = self.get_portfolio_heat()
        portfolio_value = self.algorithm.portfolio.total_portfolio_value
        proposed_heat = proposed_risk / portfolio_value
        
        return (current_heat + proposed_heat) <= self.max_portfolio_heat
    
    def update_trailing_stops(self):
        """Update trailing stops for profitable positions"""
        for symbol in list(self.algorithm.position_entry_prices.keys()):
            if not self.algorithm.portfolio[symbol].invested:
                continue
            
            current_price = self.algorithm.securities[symbol].price
            entry_data = self.algorithm.position_entry_prices[symbol]
            entry_price = entry_data['entry_price']
            
            # Only trail if position is profitable by at least 10%
            if current_price > entry_price * 1.10:
                # Set trailing stop at 5% below current price
                new_stop = current_price * 0.95
                
                # Only update if new stop is higher than current stop
                if new_stop > entry_data['stop_loss']:
                    entry_data['stop_loss'] = new_stop
                    self.algorithm.log(f"Updated trailing stop for {symbol}: ${new_stop:.2f}")

class PerformanceTracker:
    """Track and analyze trading performance"""
    
    def __init__(self):
        self.trades = []
        self.daily_pnl = {}
        self.win_count = 0
        self.loss_count = 0
        self.total_pnl = 0
    
    def record_trade(self, symbol, entry_price, exit_price, quantity, entry_time, exit_time, reason):
        """Record a completed trade"""
        pnl = (exit_price - entry_price) * quantity
        pnl_percent = (exit_price - entry_price) / entry_price
        
        trade_record = {
            'symbol': symbol,
            'entry_price': entry_price,
            'exit_price': exit_price,
            'quantity': quantity,
            'pnl': pnl,
            'pnl_percent': pnl_percent,
            'entry_time': entry_time,
            'exit_time': exit_time,
            'reason': reason,
            'hold_time': exit_time - entry_time
        }
        
        self.trades.append(trade_record)
        self.total_pnl += pnl
        
        if pnl > 0:
            self.win_count += 1
        else:
            self.loss_count += 1
    
    def get_statistics(self):
        """Calculate performance statistics"""
        if not self.trades:
            return {}
        
        wins = [t for t in self.trades if t['pnl'] > 0]
        losses = [t for t in self.trades if t['pnl'] <= 0]
        
        stats = {
            'total_trades': len(self.trades),
            'win_rate': len(wins) / len(self.trades),
            'avg_win': np.mean([t['pnl_percent'] for t in wins]) if wins else 0,
            'avg_loss': np.mean([t['pnl_percent'] for t in losses]) if losses else 0,
            'profit_factor': sum([t['pnl'] for t in wins]) / abs(sum([t['pnl'] for t in losses])) if losses else float('inf'),
            'max_win': max([t['pnl_percent'] for t in self.trades]),
            'max_loss': min([t['pnl_percent'] for t in self.trades]),
            'total_pnl': self.total_pnl
        }
        
        return stats
