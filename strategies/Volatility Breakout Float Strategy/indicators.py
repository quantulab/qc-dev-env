# region imports
from AlgorithmImports import *
import numpy as np
from typing import List, Dict, Tuple
# endregion

class TechnicalIndicators:
    """
    Custom technical indicators for the Volatility Breakout strategy
    """
    
    @staticmethod
    def calculate_atr(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14) -> float:
        """
        Calculate Average True Range (ATR)
        
        Args:
            highs: Array of high prices
            lows: Array of low prices
            closes: Array of close prices
            period: Period for ATR calculation
            
        Returns:
            Current ATR value
        """
        if len(highs) < period + 1:
            return 0.0
        
        true_ranges = []
        for i in range(1, len(highs)):
            tr1 = highs[i] - lows[i]
            tr2 = abs(highs[i] - closes[i-1])
            tr3 = abs(lows[i] - closes[i-1])
            true_range = max(tr1, tr2, tr3)
            true_ranges.append(true_range)
        
        # Calculate ATR as moving average of true ranges
        if len(true_ranges) >= period:
            return np.mean(true_ranges[-period:])
        return 0.0
    
    @staticmethod
    def calculate_bollinger_bands(prices: np.ndarray, period: int = 20, std_dev: float = 2.0) -> Dict[str, float]:
        """
        Calculate Bollinger Bands
        
        Args:
            prices: Array of prices
            period: Period for moving average
            std_dev: Standard deviation multiplier
            
        Returns:
            Dictionary with upper, middle, and lower bands
        """
        if len(prices) < period:
            return {'upper': 0, 'middle': 0, 'lower': 0, 'squeeze': False}
        
        recent_prices = prices[-period:]
        middle = np.mean(recent_prices)
        std = np.std(recent_prices)
        
        upper = middle + (std_dev * std)
        lower = middle - (std_dev * std)
        
        # Check for squeeze (bands are narrow)
        band_width = (upper - lower) / middle
        squeeze = band_width < 0.1  # 10% width threshold
        
        return {
            'upper': upper,
            'middle': middle,
            'lower': lower,
            'width': band_width,
            'squeeze': squeeze
        }
    
    @staticmethod
    def calculate_rsi(prices: np.ndarray, period: int = 14) -> float:
        """
        Calculate Relative Strength Index (RSI)
        
        Args:
            prices: Array of prices
            period: Period for RSI calculation
            
        Returns:
            Current RSI value
        """
        if len(prices) < period + 1:
            return 50.0
        
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    @staticmethod
    def calculate_volatility_expansion(prices: np.ndarray, short_period: int = 5, long_period: int = 20) -> Dict:
        """
        Calculate volatility expansion indicators
        
        Args:
            prices: Array of prices
            short_period: Short period for volatility calculation
            long_period: Long period for volatility calculation
            
        Returns:
            Dictionary with volatility metrics
        """
        if len(prices) < long_period:
            return {'expansion': False, 'ratio': 1.0, 'short_vol': 0, 'long_vol': 0}
        
        # Calculate returns
        returns = np.diff(np.log(prices))
        
        # Short-term volatility
        short_returns = returns[-short_period:]
        short_vol = np.std(short_returns) * np.sqrt(252) if len(short_returns) > 1 else 0
        
        # Long-term volatility
        long_returns = returns[-long_period:]
        long_vol = np.std(long_returns) * np.sqrt(252) if len(long_returns) > 1 else 0
        
        # Volatility ratio
        vol_ratio = short_vol / long_vol if long_vol > 0 else 1.0
        
        # Expansion threshold
        expansion = vol_ratio > 1.5
        
        return {
            'expansion': expansion,
            'ratio': vol_ratio,
            'short_vol': short_vol,
            'long_vol': long_vol
        }


class FloatAnalyzer:
    """
    Analyze float-related metrics for stocks
    """
    
    @staticmethod
    def calculate_float_turnover(volume: float, float_shares: float) -> float:
        """
        Calculate float turnover rate
        
        Args:
            volume: Trading volume
            float_shares: Float shares outstanding
            
        Returns:
            Float turnover rate as percentage
        """
        if float_shares <= 0:
            return 0.0
        return (volume / float_shares) * 100
    
    @staticmethod
    def estimate_liquidity_impact(order_size: int, float_shares: float, avg_volume: float) -> Dict:
        """
        Estimate potential liquidity impact of an order
        
        Args:
            order_size: Size of the order in shares
            float_shares: Float shares outstanding
            avg_volume: Average daily volume
            
        Returns:
            Dictionary with liquidity metrics
        """
        float_percentage = (order_size / float_shares) * 100 if float_shares > 0 else 0
        volume_percentage = (order_size / avg_volume) * 100 if avg_volume > 0 else 0
        
        # Estimate impact severity
        if float_percentage > 5 or volume_percentage > 20:
            impact = 'high'
        elif float_percentage > 2 or volume_percentage > 10:
            impact = 'medium'
        else:
            impact = 'low'
        
        return {
            'float_percentage': float_percentage,
            'volume_percentage': volume_percentage,
            'impact_severity': impact
        }
    
    @staticmethod
    def calculate_float_metrics(market_cap: float, shares_outstanding: float, float_shares: float) -> Dict:
        """
        Calculate comprehensive float metrics
        
        Args:
            market_cap: Market capitalization
            shares_outstanding: Total shares outstanding
            float_shares: Float shares
            
        Returns:
            Dictionary with float metrics
        """
        if shares_outstanding <= 0:
            return {'float_ratio': 0, 'float_cap': 0, 'category': 'unknown'}
        
        float_ratio = float_shares / shares_outstanding
        float_cap = market_cap * float_ratio
        
        # Categorize by float size
        if float_shares < 10_000_000:  # < 10M
            category = 'micro_float'
        elif float_shares < 25_000_000:  # < 25M
            category = 'small_float'
        elif float_shares < 50_000_000:  # < 50M
            category = 'medium_float'
        else:
            category = 'large_float'
        
        return {
            'float_ratio': float_ratio,
            'float_cap': float_cap,
            'category': category,
            'float_shares': float_shares
        }


class PatternRecognition:
    """
    Pattern recognition utilities for breakout detection
    """
    
    @staticmethod
    def identify_consolidation_patterns(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, 
                                      lookback: int = 20) -> Dict:
        """
        Identify consolidation patterns that may lead to breakouts
        
        Args:
            highs: Array of high prices
            lows: Array of low prices
            closes: Array of close prices
            lookback: Lookback period for pattern detection
            
        Returns:
            Dictionary with pattern information
        """
        if len(highs) < lookback:
            return {'pattern': 'none', 'strength': 0}
        
        recent_highs = highs[-lookback:]
        recent_lows = lows[-lookback:]
        recent_closes = closes[-lookback:]
        
        # Calculate range metrics
        range_high = np.max(recent_highs)
        range_low = np.min(recent_lows)
        range_size = range_high - range_low
        
        # Check for tight consolidation
        avg_price = np.mean(recent_closes)
        range_percentage = range_size / avg_price
        
        # Identify pattern type
        if range_percentage < 0.05:  # Very tight range
            pattern = 'tight_consolidation'
            strength = 90
        elif range_percentage < 0.10:  # Moderate consolidation
            pattern = 'consolidation'
            strength = 70
        elif range_percentage < 0.20:  # Loose consolidation
            pattern = 'loose_consolidation'
            strength = 50
        else:
            pattern = 'trending'
            strength = 20
        
        # Check for narrowing ranges (triangle pattern)
        first_half_range = np.max(recent_highs[:lookback//2]) - np.min(recent_lows[:lookback//2])
        second_half_range = np.max(recent_highs[lookback//2:]) - np.min(recent_lows[lookback//2:])
        
        if second_half_range < first_half_range * 0.7:
            pattern = 'triangle'
            strength = min(95, strength + 20)
        
        return {
            'pattern': pattern,
            'strength': strength,
            'range_high': range_high,
            'range_low': range_low,
            'range_size': range_size,
            'range_percentage': range_percentage
        }
    
    @staticmethod
    def detect_breakout_momentum(prices: np.ndarray, volumes: np.ndarray, breakout_level: float,
                               direction: str = 'up') -> Dict:
        """
        Detect momentum characteristics of a breakout
        
        Args:
            prices: Array of prices
            volumes: Array of volumes
            breakout_level: Price level that was broken
            direction: Direction of breakout ('up' or 'down')
            
        Returns:
            Dictionary with momentum metrics
        """
        if len(prices) < 5:
            return {'momentum_score': 0, 'volume_acceleration': 0}
        
        current_price = prices[-1]
        
        # Calculate price momentum
        if direction == 'up':
            momentum = (current_price - breakout_level) / breakout_level
        else:
            momentum = (breakout_level - current_price) / breakout_level
        
        # Calculate volume acceleration
        recent_volume = np.mean(volumes[-3:])
        historical_volume = np.mean(volumes[-10:-3]) if len(volumes) >= 10 else np.mean(volumes[:-3])
        volume_acceleration = recent_volume / historical_volume if historical_volume > 0 else 1.0
        
        # Calculate momentum score (0-100)
        momentum_score = min(100, max(0, (momentum * 100) + (volume_acceleration - 1) * 50))
        
        return {
            'momentum_score': momentum_score,
            'price_momentum': momentum,
            'volume_acceleration': volume_acceleration,
            'breakout_strength': momentum_score
        }


class RiskCalculator:
    """
    Risk calculation utilities for position sizing and management
    """
    
    @staticmethod
    def calculate_position_risk(entry_price: float, stop_loss: float, position_size: int,
                              portfolio_value: float) -> Dict:
        """
        Calculate comprehensive position risk metrics
        
        Args:
            entry_price: Entry price of the position
            stop_loss: Stop loss price
            position_size: Number of shares
            portfolio_value: Total portfolio value
            
        Returns:
            Dictionary with risk metrics
        """
        position_value = entry_price * position_size
        max_loss = abs(entry_price - stop_loss) * position_size
        
        risk_percentage = max_loss / portfolio_value if portfolio_value > 0 else 0
        position_percentage = position_value / portfolio_value if portfolio_value > 0 else 0
        
        return {
            'position_value': position_value,
            'max_loss': max_loss,
            'risk_percentage': risk_percentage,
            'position_percentage': position_percentage,
            'risk_reward_setup': abs(entry_price - stop_loss)
        }
    
    @staticmethod
    def calculate_optimal_position_size(portfolio_value: float, risk_percentage: float,
                                      entry_price: float, stop_loss: float) -> int:
        """
        Calculate optimal position size based on risk parameters
        
        Args:
            portfolio_value: Total portfolio value
            risk_percentage: Risk percentage per trade (e.g., 0.02 for 2%)
            entry_price: Entry price
            stop_loss: Stop loss price
            
        Returns:
            Optimal number of shares
        """
        risk_amount = portfolio_value * risk_percentage
        stop_distance = abs(entry_price - stop_loss)
        
        if stop_distance <= 0:
            return 0
        
        shares = int(risk_amount / stop_distance)
        return max(1, shares)  # Minimum 1 share
    
    @staticmethod
    def calculate_kelly_criterion(win_rate: float, avg_win: float, avg_loss: float) -> float:
        """
        Calculate Kelly Criterion for optimal position sizing
        
        Args:
            win_rate: Historical win rate (0-1)
            avg_win: Average winning trade percentage
            avg_loss: Average losing trade percentage (positive number)
            
        Returns:
            Kelly percentage (fraction of capital to risk)
        """
        if avg_loss <= 0 or win_rate <= 0 or win_rate >= 1:
            return 0.0
        
        win_loss_ratio = avg_win / avg_loss
        kelly_fraction = win_rate - ((1 - win_rate) / win_loss_ratio)
        
        # Cap at reasonable levels
        return max(0, min(0.25, kelly_fraction))  # Max 25% of capital
