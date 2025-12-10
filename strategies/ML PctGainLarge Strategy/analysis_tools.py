from AlgorithmImports import *
import numpy as np
import pandas as pd

class PerformanceAnalyzer:
    """
    Comprehensive performance analysis for ML PctGainLarge strategy
    """
    
    def __init__(self, algorithm):
        self.algorithm = algorithm
        self.trades = []
        self.predictions = []
        self.actual_moves = []
        self.daily_returns = []
        
    def log_prediction(self, symbol, confidence, magnitude, actual_return=None):
        """Log ML predictions for later analysis"""
        prediction = {
            'date': self.algorithm.time,
            'symbol': symbol,
            'confidence': confidence,
            'predicted_magnitude': magnitude,
            'actual_return': actual_return
        }
        self.predictions.append(prediction)
        
    def log_trade(self, symbol, entry_price, exit_price, quantity, holding_period):
        """Log completed trades for analysis"""
        trade = {
            'date': self.algorithm.time,
            'symbol': symbol,
            'entry_price': entry_price,
            'exit_price': exit_price,
            'quantity': quantity,
            'return': (exit_price / entry_price - 1),
            'holding_period': holding_period
        }
        self.trades.append(trade)
        
    def calculate_hit_rate(self, threshold=0.015):
        """Calculate ML prediction hit rate"""
        if len(self.predictions) == 0:
            return 0
            
        hits = sum(1 for p in self.predictions 
                  if p['actual_return'] and p['actual_return'] > threshold)
        return hits / len(self.predictions)
        
    def calculate_precision_recall(self, threshold=0.015):
        """Calculate precision and recall metrics"""
        if len(self.predictions) == 0:
            return 0, 0
            
        true_positives = sum(1 for p in self.predictions 
                           if p['actual_return'] and p['actual_return'] > threshold)
        false_positives = sum(1 for p in self.predictions 
                            if p['actual_return'] and p['actual_return'] <= threshold)
        total_actual_large_moves = sum(1 for a in self.actual_moves if a > threshold)
        
        precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0
        recall = true_positives / total_actual_large_moves if total_actual_large_moves > 0 else 0
        
        return precision, recall
        
    def calculate_sharpe_ratio(self):
        """Calculate strategy Sharpe ratio"""
        if len(self.daily_returns) < 30:
            return 0
            
        returns = np.array(self.daily_returns)
        excess_returns = returns - 0.02/252  # Assume 2% risk-free rate
        
        if np.std(excess_returns) == 0:
            return 0
            
        return np.mean(excess_returns) / np.std(excess_returns) * np.sqrt(252)
        
    def generate_performance_report(self):
        """Generate comprehensive performance report"""
        hit_rate = self.calculate_hit_rate()
        precision, recall = self.calculate_precision_recall()
        sharpe = self.calculate_sharpe_ratio()
        
        report = {
            'total_predictions': len(self.predictions),
            'total_trades': len(self.trades),
            'hit_rate': hit_rate,
            'precision': precision,
            'recall': recall,
            'sharpe_ratio': sharpe,
            'avg_trade_return': np.mean([t['return'] for t in self.trades]) if self.trades else 0,
            'win_rate': sum(1 for t in self.trades if t['return'] > 0) / len(self.trades) if self.trades else 0
        }
        
        return report
        
    def log_daily_performance(self, portfolio_value, benchmark_value):
        """Log daily portfolio performance"""
        if hasattr(self, 'previous_portfolio_value'):
            daily_return = (portfolio_value / self.previous_portfolio_value - 1)
            self.daily_returns.append(daily_return)
            
        self.previous_portfolio_value = portfolio_value


class AdvancedFeatureEngineering:
    """
    Enhanced feature engineering for ML models
    """
    
    def __init__(self):
        self.vix_history = []
        self.sector_performance = {}
        
    def calculate_market_regime_features(self, spy_price, vix_level):
        """Calculate market regime indicators"""
        features = {}
        
        # Market regime based on SPY moving averages
        if len(self.vix_history) >= 20:
            spy_ma20 = np.mean(self.vix_history[-20:])
            spy_ma50 = np.mean(self.vix_history[-50:]) if len(self.vix_history) >= 50 else spy_ma20
            
            features['bull_market'] = 1 if spy_price > spy_ma20 > spy_ma50 else 0
            features['bear_market'] = 1 if spy_price < spy_ma20 < spy_ma50 else 0
            features['sideways_market'] = 1 if abs(spy_price - spy_ma20) / spy_ma20 < 0.02 else 0
        
        # Volatility regime
        features['high_vol_regime'] = 1 if vix_level > 25 else 0
        features['low_vol_regime'] = 1 if vix_level < 15 else 0
        features['vol_spike'] = 1 if len(self.vix_history) > 5 and vix_level > np.mean(self.vix_history[-5:]) * 1.5 else 0
        
        return features
        
    def calculate_cross_asset_features(self, bond_yield, dollar_index, gold_price):
        """Calculate cross-asset momentum features"""
        features = {}
        
        # Risk-on/risk-off indicators
        features['risk_on'] = 1 if bond_yield > 0 and dollar_index < 0 else 0  # Rising yields, falling dollar
        features['risk_off'] = 1 if bond_yield < 0 and gold_price > 0 else 0  # Falling yields, rising gold
        features['flight_to_quality'] = 1 if bond_yield < -0.02 and dollar_index > 0.01 else 0
        
        return features
        
    def calculate_earnings_proximity_features(self, symbol, earnings_date):
        """Calculate earnings-related features"""
        features = {}
        
        if earnings_date:
            days_to_earnings = (earnings_date - self.algorithm.time).days
            features['pre_earnings'] = 1 if 0 <= days_to_earnings <= 7 else 0
            features['post_earnings'] = 1 if -7 <= days_to_earnings <= 0 else 0
            features['earnings_season'] = 1 if days_to_earnings % 90 <= 30 else 0  # Rough earnings season
        else:
            features['pre_earnings'] = 0
            features['post_earnings'] = 0
            features['earnings_season'] = 0
            
        return features


class RiskManagementModule:
    """
    Advanced risk management for ML strategy
    """
    
    def __init__(self, max_portfolio_risk=0.02, max_single_position=0.05):
        self.max_portfolio_risk = max_portfolio_risk
        self.max_single_position = max_single_position
        self.sector_limits = {}
        self.current_positions = {}
        
    def calculate_position_size(self, symbol, confidence, volatility, portfolio_value):
        """Calculate optimal position size based on risk metrics"""
        
        # Base position size from confidence
        base_size = min(confidence * 0.1, self.max_single_position)  # Max 5% per position
        
        # Adjust for volatility (lower volatility = larger size)
        vol_adjustment = min(0.02 / volatility, 2.0) if volatility > 0 else 1.0
        
        # Adjust for sector concentration
        sector_adjustment = self._get_sector_adjustment(symbol)
        
        final_size = base_size * vol_adjustment * sector_adjustment
        
        return min(final_size, self.max_single_position)
        
    def _get_sector_adjustment(self, symbol):
        """Reduce position size if sector is overweight"""
        # Simplified sector adjustment - in practice, you'd get actual sector data
        sector = self._get_sector(symbol)
        current_sector_weight = self.sector_limits.get(sector, 0)
        
        if current_sector_weight > 0.3:  # Max 30% in any sector
            return 0.5  # Reduce position size
        elif current_sector_weight > 0.2:  # 20% sector limit
            return 0.8
        else:
            return 1.0
            
    def _get_sector(self, symbol):
        """Get sector for symbol - simplified mapping"""
        # In practice, you'd use fundamental data
        tech_stocks = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'META']
        if str(symbol) in tech_stocks:
            return 'Technology'
        else:
            return 'Other'
            
    def should_reduce_exposure(self, portfolio_drawdown, vix_level):
        """Determine if exposure should be reduced based on risk metrics"""
        # Reduce exposure during high stress periods
        if portfolio_drawdown > 0.10:  # 10% drawdown
            return True
        if vix_level > 35:  # Very high volatility
            return True
        return False
        
    def calculate_portfolio_heat(self, positions, correlations):
        """Calculate portfolio concentration risk"""
        if len(positions) <= 1:
            return len(positions) * 0.1  # Simple heuristic
            
        # Simplified portfolio heat calculation
        total_weight = sum(positions.values())
        max_weight = max(positions.values())
        
        # High heat if concentrated or over-leveraged
        concentration_heat = max_weight / total_weight if total_weight > 0 else 0
        leverage_heat = max(0, total_weight - 1.0)  # Above 100% exposure
        
        return concentration_heat + leverage_heat
