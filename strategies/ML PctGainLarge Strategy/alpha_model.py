from AlgorithmImports import *
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import warnings
warnings.filterwarnings('ignore')

class PctGainLargeAlphaModel(AlphaModel):
    """
    ML-based Alpha Model to predict large daily percentage gains (PctGainLarge)
    Uses ensemble ML methods with volatility, momentum, and sentiment factors
    """
    
    def __init__(self, lookback_period=30, prediction_threshold=0.015, rebalance_frequency=1):
        self.lookback_period = lookback_period
        self.prediction_threshold = prediction_threshold  # 1.5% threshold for "large" moves (lowered from 2%)
        self.rebalance_frequency = rebalance_frequency
        self.day_count = 0
        
        # ML Models
        self.rf_model = RandomForestClassifier(n_estimators=100, random_state=42, max_depth=10)
        self.gb_model = GradientBoostingClassifier(n_estimators=100, random_state=42, max_depth=5)
        self.scaler = StandardScaler()
        
        # Data storage
        self.symbol_data = {}
        self.model_trained = False
        self.last_train_time = None
        self.min_training_samples = 100  # Minimum samples needed for training
        
        # Feature names for tracking
        self.feature_names = [
            'returns_1d', 'returns_5d', 'returns_10d',
            'volatility_5d', 'volatility_20d', 'volatility_ratio',
            'rsi', 'macd', 'macd_signal', 'momentum_score',
            'volume_ratio', 'price_to_sma20', 'price_to_sma50',
            'bollinger_position', 'atr_ratio'
        ]
    
    def update(self, algorithm, data):
        insights = []
        
        self.day_count += 1
        
        # Update symbol data
        for symbol in data.keys():
            if symbol not in self.symbol_data:
                self.symbol_data[symbol] = SymbolData(symbol, self.lookback_period)
            self.symbol_data[symbol].update(data[symbol])
        
        # Train model weekly or if not trained (but wait for enough data)
        if self.day_count > 60 and (not self.model_trained or self.day_count % 10 == 0):
            self._train_models(algorithm)
        
        # Generate predictions daily
        if self.model_trained and self.day_count % self.rebalance_frequency == 0:
            insights = self._generate_insights(algorithm)
        
        return insights
    
    def _calculate_features(self, symbol_data):
        """Calculate ML features for prediction"""
        if len(symbol_data.price_history) < self.lookback_period:
            return None
        
        prices = np.array(symbol_data.price_history)
        volumes = np.array(symbol_data.volume_history)
        
        # Returns features
        returns_1d = (prices[-1] / prices[-2] - 1) if len(prices) > 1 else 0
        returns_5d = (prices[-1] / prices[-6] - 1) if len(prices) > 5 else 0
        returns_10d = (prices[-1] / prices[-11] - 1) if len(prices) > 10 else 0
        
        # Volatility features
        returns = np.diff(prices) / prices[:-1]
        volatility_5d = np.std(returns[-5:]) if len(returns) >= 5 else 0
        volatility_20d = np.std(returns[-20:]) if len(returns) >= 20 else 0
        volatility_ratio = volatility_5d / volatility_20d if volatility_20d > 0 else 1
        
        # Technical indicators
        rsi = self._calculate_rsi(prices)
        macd, macd_signal = self._calculate_macd(prices)
        
        # Momentum score (risk-adjusted)
        momentum_score = returns_10d / volatility_20d if volatility_20d > 0 else 0
        
        # Volume features
        volume_ratio = volumes[-1] / np.mean(volumes[-5:]) if len(volumes) >= 5 else 1
        
        # Price position features
        sma20 = np.mean(prices[-20:]) if len(prices) >= 20 else prices[-1]
        sma50 = np.mean(prices[-50:]) if len(prices) >= 50 else prices[-1]
        price_to_sma20 = prices[-1] / sma20 - 1
        price_to_sma50 = prices[-1] / sma50 - 1
        
        # Bollinger Bands position
        bollinger_position = self._calculate_bollinger_position(prices)
        
        # ATR ratio
        atr_ratio = self._calculate_atr_ratio(prices)
        
        features = [
            returns_1d, returns_5d, returns_10d,
            volatility_5d, volatility_20d, volatility_ratio,
            rsi, macd, macd_signal, momentum_score,
            volume_ratio, price_to_sma20, price_to_sma50,
            bollinger_position, atr_ratio
        ]
        
        return np.array(features)
    
    def _calculate_rsi(self, prices, period=14):
        """Calculate RSI indicator"""
        if len(prices) < period + 1:
            return 50  # Neutral RSI
        
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        
        if avg_loss == 0:
            return 100
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def _calculate_macd(self, prices):
        """Calculate MACD indicator"""
        if len(prices) < 26:
            return 0, 0
        
        ema12 = self._ema(prices, 12)
        ema26 = self._ema(prices, 26)
        macd = ema12 - ema26
        
        # Signal line (9-period EMA of MACD)
        if len(prices) >= 35:  # Need enough data for signal
            macd_history = []
            for i in range(26, len(prices)):
                ema12_i = self._ema(prices[:i+1], 12)
                ema26_i = self._ema(prices[:i+1], 26)
                macd_history.append(ema12_i - ema26_i)
            macd_signal = self._ema(np.array(macd_history), 9)
        else:
            macd_signal = macd
        
        return macd, macd_signal
    
    def _ema(self, prices, period):
        """Calculate Exponential Moving Average"""
        if len(prices) < period:
            return np.mean(prices)
        
        alpha = 2.0 / (period + 1)
        ema = prices[0]
        for price in prices[1:]:
            ema = alpha * price + (1 - alpha) * ema
        return ema
    
    def _calculate_bollinger_position(self, prices, period=20):
        """Calculate position within Bollinger Bands"""
        if len(prices) < period:
            return 0.5
        
        sma = np.mean(prices[-period:])
        std = np.std(prices[-period:])
        upper_band = sma + 2 * std
        lower_band = sma - 2 * std
        
        if upper_band == lower_band:
            return 0.5
        
        position = (prices[-1] - lower_band) / (upper_band - lower_band)
        return np.clip(position, 0, 1)
    
    def _calculate_atr_ratio(self, prices, period=14):
        """Calculate ATR ratio (current ATR / average ATR)"""
        if len(prices) < period + 1:
            return 1
        
        # Simplified ATR calculation using price ranges
        ranges = []
        for i in range(1, len(prices)):
            high_low = abs(prices[i] - prices[i-1])
            ranges.append(high_low)
        
        if len(ranges) < period:
            return 1
        
        current_atr = np.mean(ranges[-period:])
        avg_atr = np.mean(ranges)
        
        return current_atr / avg_atr if avg_atr > 0 else 1
    
    def _prepare_training_data(self, algorithm):
        """Prepare training dataset from historical data"""
        features_list = []
        targets_list = []
        
        for symbol, symbol_data in self.symbol_data.items():
            if len(symbol_data.price_history) < self.lookback_period + 5:
                continue
            
            # Create training samples
            for i in range(self.lookback_period, len(symbol_data.price_history) - 1):
                # Features at time i
                historical_prices = symbol_data.price_history[:i+1]
                historical_volumes = symbol_data.volume_history[:i+1]
                
                # Calculate features for this time point
                temp_data = type('obj', (object,), {
                    'price_history': historical_prices,
                    'volume_history': historical_volumes
                })()
                
                features = self._calculate_features(temp_data)
                
                # Target: next day's return
                next_return = (symbol_data.price_history[i+1] / symbol_data.price_history[i] - 1)
                target = 1 if next_return > self.prediction_threshold else 0
                
                if features is not None and not np.any(np.isnan(features)):
                    features_list.append(features)
                    targets_list.append(target)
        
        if len(features_list) == 0:
            return None, None
        
        X = np.array(features_list)
        y = np.array(targets_list)
        
        return X, y
    
    def _train_models(self, algorithm):
        """Train the ML models with robust error handling"""
        try:
            X, y = self._prepare_training_data(algorithm)
            
            if X is None or len(X) < self.min_training_samples:
                algorithm.debug(f"Insufficient training data: {len(X) if X is not None else 0} samples (need {self.min_training_samples})")
                return
            
            # Check if we have both classes
            unique_classes = np.unique(y)
            class_ratio = np.mean(y)
            
            algorithm.debug(f"Training data: {len(X)} samples, positive ratio: {class_ratio:.3f}, unique classes: {len(unique_classes)}")
            
            if len(unique_classes) < 2:
                algorithm.debug(f"Only one class found: {unique_classes}. Temporarily using simpler threshold.")
                # Skip training for now - wait for more diverse data
                return
            
            # Check class balance - ensure we have at least 5% of each class
            if class_ratio < 0.05 or class_ratio > 0.95:
                algorithm.debug(f"Highly imbalanced dataset: {class_ratio:.3f} positive ratio. Waiting for more balanced data.")
                return
            
            # Scale features
            X_scaled = self.scaler.fit_transform(X)
            
            # Train models
            self.rf_model.fit(X_scaled, y)
            self.gb_model.fit(X_scaled, y)
            
            self.model_trained = True
            self.last_train_time = algorithm.time
            
            algorithm.debug(f"Models trained successfully with {len(X)} samples. Positive class ratio: {np.mean(y):.3f}")
            
        except Exception as e:
            algorithm.debug(f"Training error: {str(e)}")
            self.model_trained = False
    
    def _generate_insights(self, algorithm):
        """Generate trading insights using trained models"""
        insights = []
        
        for symbol, symbol_data in self.symbol_data.items():
            if symbol not in algorithm.securities or not algorithm.securities[symbol].is_tradable:
                continue
            
            features = self._calculate_features(symbol_data)
            
            if features is None or np.any(np.isnan(features)):
                continue
            
            try:
                # Scale features
                features_scaled = self.scaler.transform(features.reshape(1, -1))
                
                # Get ensemble predictions
                rf_pred = self.rf_model.predict_proba(features_scaled)[0]
                gb_pred = self.gb_model.predict_proba(features_scaled)[0]
                
                # Ensemble probability (average)
                ensemble_prob = (rf_pred + gb_pred) / 2
                prob_large_gain = ensemble_prob[1] if len(ensemble_prob) > 1 else 0
                
                # Generate insight if probability is high enough
                if prob_large_gain > 0.65:  # 65% confidence threshold
                    direction = InsightDirection.UP
                    confidence = prob_large_gain
                    magnitude = self.prediction_threshold
                    
                    insight = Insight.price(
                        symbol, 
                        timedelta(days=1), 
                        direction, 
                        magnitude, 
                        confidence
                    )
                    insights.append(insight)
                    
                    algorithm.debug(f"Large gain prediction for {symbol}: {prob_large_gain:.3f}")
            
            except Exception as e:
                algorithm.debug(f"Prediction error for {symbol}: {str(e)}")
        
        return insights
    
    def on_securities_changed(self, algorithm, changes):
        """Handle security changes"""
        for added in changes.added_securities:
            self.symbol_data[added.symbol] = SymbolData(added.symbol, self.lookback_period)
        
        for removed in changes.removed_securities:
            if removed.symbol in self.symbol_data:
                del self.symbol_data[removed.symbol]


class SymbolData:
    """Store historical data for each symbol"""
    
    def __init__(self, symbol, lookback_period):
        self.symbol = symbol
        self.lookback_period = lookback_period
        self.price_history = []
        self.volume_history = []
    
    def update(self, bar):
        """Update with new bar data"""
        if hasattr(bar, 'close') and hasattr(bar, 'volume'):
            self.price_history.append(float(bar.close))
            self.volume_history.append(float(bar.volume))
            
            # Keep only required history
            max_length = self.lookback_period + 100  # Extra buffer for training
            if len(self.price_history) > max_length:
                self.price_history = self.price_history[-max_length:]
                self.volume_history = self.volume_history[-max_length:]
