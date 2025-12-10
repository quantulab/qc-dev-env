# 0DTE SPX Broken Wing Spread Strategy Research & Analysis
"""
This module provides analysis tools for the 0DTE SPX broken wing spread strategy.
Use this to optimize parameters, analyze performance, and understand risk characteristics.
"""

import numpy as np
import pandas as pd
from datetime import datetime, time

class StrategyAnalyzer:
    """Analysis tools for the broken wing spread strategy"""
    
    def __init__(self):
        self.performance_data = []
        self.trade_history = []
    
    def analyze_volatility_regimes(self, vix_data):
        """Analyze performance across different VIX regimes"""
        low_vol = vix_data[vix_data < 20]
        med_vol = vix_data[(vix_data >= 20) & (vix_data < 30)]
        high_vol = vix_data[vix_data >= 30]
        
        print(f"VIX Regime Distribution:")
        print(f"Low Vol (<20): {len(low_vol) / len(vix_data):.1%}")
        print(f"Med Vol (20-30): {len(med_vol) / len(vix_data):.1%}")
        print(f"High Vol (>30): {len(high_vol) / len(vix_data):.1%}")
        
        return {'low': low_vol, 'medium': med_vol, 'high': high_vol}
    
    def test_strike_offsets(self, current_price, offset_combinations):
        """Test different strike offset combinations"""
        results = []
        
        for put_long, put_short, call_short, call_long in offset_combinations:
            strikes = {
                'long_put': current_price * (1 - put_long / 100),
                'short_put': current_price * (1 - put_short / 100),
                'short_call': current_price * (1 + call_short / 100),
                'long_call': current_price * (1 + call_long / 100)
            }
            
            put_width = strikes['long_put'] - strikes['short_put']
            call_width = strikes['long_call'] - strikes['short_call']
            
            results.append({
                'put_offsets': (put_long, put_short),
                'call_offsets': (call_short, call_long),
                'put_width': put_width,
                'call_width': call_width,
                'asymmetry_ratio': put_width / call_width,
                'total_width': put_width + call_width
            })
        
        return pd.DataFrame(results)
    
    def calculate_kelly_position_size(self, returns_history, max_risk=0.02):
        """Calculate optimal position size using Kelly criterion"""
        if len(returns_history) == 0:
            return 0.01
        
        returns_array = np.array(returns_history)
        winners = returns_array[returns_array > 0]
        losers = returns_array[returns_array < 0]
        
        if len(winners) == 0 or len(losers) == 0:
            return 0.01
        
        win_rate = len(winners) / len(returns_array)
        avg_win = np.mean(winners)
        avg_loss = abs(np.mean(losers))
        
        # Kelly formula: f = (bp - q) / b
        b = avg_win / avg_loss
        kelly_f = (b * win_rate - (1 - win_rate)) / b
        
        # Conservative scaling (25% of Kelly)
        conservative_kelly = kelly_f * 0.25
        optimal_size = min(conservative_kelly, max_risk)
        optimal_size = max(optimal_size, 0.005)  # Minimum 0.5%
        
        return optimal_size
    
    def calculate_risk_metrics(self, returns):
        """Calculate comprehensive risk metrics"""
        if len(returns) == 0:
            return {}
        
        returns_array = np.array(returns)
        
        return {
            'total_return': np.sum(returns_array),
            'mean_return': np.mean(returns_array),
            'volatility': np.std(returns_array),
            'sharpe_ratio': np.mean(returns_array) / np.std(returns_array) if np.std(returns_array) > 0 else 0,
            'win_rate': np.sum(returns_array > 0) / len(returns_array),
            'avg_winner': np.mean(returns_array[returns_array > 0]) if np.sum(returns_array > 0) > 0 else 0,
            'avg_loser': np.mean(returns_array[returns_array < 0]) if np.sum(returns_array < 0) > 0 else 0,
            'profit_factor': (np.sum(returns_array[returns_array > 0]) / abs(np.sum(returns_array[returns_array < 0]))) if np.sum(returns_array < 0) != 0 else float('inf'),
            'max_drawdown': self.calculate_max_drawdown(returns_array)
        }
    
    def calculate_max_drawdown(self, returns):
        """Calculate maximum drawdown from returns series"""
        cumulative = np.cumsum(returns)
        running_max = np.maximum.accumulate(cumulative)
        drawdown = (cumulative - running_max) / running_max
        return np.min(drawdown)

# Example usage
def run_strategy_analysis():
    """Run comprehensive strategy analysis"""
    analyzer = StrategyAnalyzer()
    
    # Test strike offset combinations
    offset_tests = [
        (0.3, 0.6, 0.3, 0.5),  # Tighter spreads
        (0.4, 0.8, 0.4, 0.65), # Current strategy
        (0.5, 1.0, 0.5, 0.75), # Wider spreads
        (0.6, 1.2, 0.4, 0.7),  # More asymmetric
    ]
    
    print("=== STRIKE OFFSET ANALYSIS ===")
    strike_results = analyzer.test_strike_offsets(4500, offset_tests)
    print(strike_results)
    
    # Test position sizing
    print("\n=== POSITION SIZING ANALYSIS ===")
    sample_returns = [8, 12, -25, 10, -30, 15, 9, -35, 11, 7]
    optimal_size = analyzer.calculate_kelly_position_size(sample_returns)
    print(f"Optimal Position Size: {optimal_size:.1%}")
    
    # Calculate risk metrics
    print("\n=== RISK METRICS ===")
    risk_metrics = analyzer.calculate_risk_metrics(sample_returns)
    for metric, value in risk_metrics.items():
        print(f"{metric}: {value:.3f}")
