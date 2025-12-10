# region imports
from AlgorithmImports import *
import numpy as np
from collections import deque
from datetime import timedelta
import json
# endregion

class MultiLevelOFIBreakout(QCAlgorithm):
    """
    Multi-Level Order Flow Imbalance Detection for Low-Float Breakouts
    
    Strategy Logic:
    1. Screen for low-float stocks (< 10M shares)
    2. Track tick-by-tick order flow to calculate OFI at multiple price levels
    3. Detect absorption patterns where large orders fill without price movement
    4. Enter when OFI ratio exceeds 3:1 with volume confirmation
    5. Use LSTM predictions for directional confidence scoring
    """
    
    def initialize(self):
        self.set_start_date(2024, 1, 1)
        self.set_end_date(2024, 12, 1)
        self.set_cash(100000)
        
        # Strategy parameters
        self.max_float = 10e6  # 10M shares max float
        self.ofi_threshold = 2.0  # 2:1 buy/sell ratio
        self.volume_spike_multiplier = 1.5  # Volume must be 1.5x average
        self.absorption_threshold = 0.3  # Price move < 0.3% despite large volume
        self.lookback_ticks = 100  # Ticks for OFI calculation
        self.price_levels = 5  # Number of price levels for multi-level OFI
        
        # Position management
        self.max_positions = 5
        self.position_size = 0.15  # 15% per position
        self.stop_loss_pct = 0.03  # 3% stop loss
        self.take_profit_pct = 0.08  # 8% take profit
        
        # Data structures
        self.ofi_trackers = {}  # Per-symbol OFI tracking
        self.volume_profiles = {}  # Historical volume data
        self.lstm_model = None  # Will hold trained model
        self.feature_sequences = {}  # For LSTM input
        
        # Universe selection
        self.universe_settings.resolution = Resolution.MINUTE
        self.add_universe(self.coarse_filter, self.fine_filter)
        
        # Schedule rebalancing
        self.schedule.on(
            self.date_rules.every_day(),
            self.time_rules.after_market_open("SPY", 5),
            self.scan_for_setups
        )
        
        # Track active symbols for tick subscription
        self.active_symbols = set()
        self.watchlist = set()
        
        # Initialize LSTM model
        self.initialize_lstm_model()
        
    def coarse_filter(self, coarse):
        """First pass: filter by price, volume, and dollar volume"""
        filtered = [x for x in coarse 
                   if x.has_fundamental_data
                   and x.price > 0.5  # Avoid penny stocks
                   and x.price < 50  # Focus on actionable range
                   and x.dollar_volume > 500000]  # Minimum liquidity
        
        return [x.symbol for x in sorted(filtered, 
                key=lambda x: x.dollar_volume, reverse=True)[:200]]
    
    def fine_filter(self, fine):
        """Second pass: filter by float using BasicAverageShares"""
        low_float = []
        for f in fine:
            try:
                float_estimate = f.EarningReports.BasicAverageShares.ThreeMonths
                if float_estimate is not None and float_estimate < self.max_float:
                    low_float.append(f.Symbol)
            except:
                continue
        self.Debug(f"Fine filter selected {len(low_float)} symbols")
        return low_float[:50]
    
    def on_securities_changed(self, changes):
        """Handle universe changes - set up tick tracking for new symbols"""
        for security in changes.added_securities:
            symbol = security.symbol
            
            # Initialize OFI tracker
            self.ofi_trackers[symbol] = OFITracker(
                symbol, 
                self.lookback_ticks,
                self.price_levels
            )
            
            # Initialize volume profile
            self.volume_profiles[symbol] = VolumeProfile(symbol, 20)
            
            # Initialize feature sequence for LSTM
            self.feature_sequences[symbol] = deque(maxlen=60)  # 60 periods
            
            # Subscribe to tick data for active tracking
            self.active_symbols.add(symbol)
            
        for security in changes.removed_securities:
            symbol = security.symbol
            if symbol in self.active_symbols:
                self.active_symbols.discard(symbol)
            if symbol in self.ofi_trackers:
                del self.ofi_trackers[symbol]
    
    def on_data(self, data):
        """Process incoming data and update OFI calculations"""
        for symbol in self.active_symbols:
            if symbol not in data or not data[symbol]:
                continue
                
            bar = data[symbol]
            
            # Update volume profile
            if symbol in self.volume_profiles:
                self.volume_profiles[symbol].update(bar)
            
            # Update OFI tracker with trade data
            if symbol in self.ofi_trackers:
                self.ofi_trackers[symbol].update_from_bar(bar)
                
            # Build feature sequence for LSTM
            if symbol in self.feature_sequences:
                features = self.extract_features(symbol, bar)
                if features is not None:
                    self.feature_sequences[symbol].append(features)
    
    def extract_features(self, symbol, bar):
        """Extract features for LSTM prediction"""
        if symbol not in self.ofi_trackers:
            return None
            
        tracker = self.ofi_trackers[symbol]
        vol_profile = self.volume_profiles.get(symbol)
        
        if vol_profile is None or not vol_profile.is_ready:
            return None
        
        # Calculate features
        ofi_ratio = tracker.get_ofi_ratio()
        volume_ratio = bar.volume / vol_profile.average_volume if vol_profile.average_volume > 0 else 1
        price_change = (bar.close - bar.open) / bar.open if bar.open > 0 else 0
        absorption_score = tracker.get_absorption_score(price_change, volume_ratio)
        
        return np.array([
            ofi_ratio,
            volume_ratio,
            price_change,
            absorption_score,
            tracker.get_level_imbalance(0),  # Best bid/ask level
            tracker.get_level_imbalance(1),  # Second level
            tracker.get_level_imbalance(2),  # Third level
        ])
    
    def scan_for_setups(self):
        """Scan universe for breakout setups"""
        candidates = []
        
        for symbol in self.active_symbols:
            if symbol not in self.ofi_trackers:
                continue
                
            tracker = self.ofi_trackers[symbol]
            vol_profile = self.volume_profiles.get(symbol)
            
            if vol_profile is None or not vol_profile.is_ready:
                continue
            
            # Check OFI conditions
            ofi_ratio = tracker.get_ofi_ratio()
            if ofi_ratio < self.ofi_threshold:
                continue
            
            # Check volume spike
            current_volume = self.securities[symbol].volume if symbol in self.securities else 0
            avg_volume = vol_profile.average_volume
            
            if avg_volume > 0 and current_volume < avg_volume * self.volume_spike_multiplier:
                continue
            
            # Check for absorption pattern
            price = self.securities[symbol].price if symbol in self.securities else 0
            if price <= 0:
                continue
                
            absorption_detected = tracker.detect_absorption(
                self.absorption_threshold,
                self.volume_spike_multiplier
            )
            
            # Get LSTM prediction if available
            lstm_score = self.get_lstm_prediction(symbol)
            
            # Calculate composite score
            score = self.calculate_setup_score(
                ofi_ratio, 
                current_volume / avg_volume if avg_volume > 0 else 1,
                absorption_detected,
                lstm_score
            )
            
            candidates.append((symbol, score, ofi_ratio, lstm_score))
        
        # Rank by composite score
        candidates.sort(key=lambda x: x[1], reverse=True)
        
        # Enter positions for top candidates
        current_positions = len([s for s in self.portfolio.keys() if self.portfolio[s].invested])
        available_slots = self.max_positions - current_positions
        
        for symbol, score, ofi_ratio, lstm_score in candidates[:available_slots]:
            if score > 0.7:  # Minimum score threshold
                self.enter_position(symbol, score)
    
    def calculate_setup_score(self, ofi_ratio, volume_ratio, absorption, lstm_score):
        """Calculate composite score for setup quality"""
        # Normalize components to 0-1 range
        ofi_score = min((ofi_ratio - self.ofi_threshold) / 5, 1)  # Cap at 8:1 ratio
        vol_score = min((volume_ratio - self.volume_spike_multiplier) / 5, 1)
        absorption_score = 1 if absorption else 0
        
        # Weighted combination
        weights = {
            'ofi': 0.35,
            'volume': 0.20,
            'absorption': 0.25,
            'lstm': 0.20
        }
        
        score = (
            weights['ofi'] * ofi_score +
            weights['volume'] * vol_score +
            weights['absorption'] * absorption_score +
            weights['lstm'] * lstm_score
        )
        
        return score
    
    def enter_position(self, symbol, score):
        """Enter a position with proper risk management"""
        if self.portfolio[symbol].invested:
            return
            
        price = self.securities[symbol].price
        if price <= 0:
            return
        
        # Calculate position size based on score
        adjusted_size = self.position_size * (0.5 + 0.5 * score)  # Scale 50-100% based on score
        quantity = int((self.portfolio.cash * adjusted_size) / price)
        
        if quantity > 0:
            self.market_order(symbol, quantity)
            
            # Set stop loss and take profit
            stop_price = price * (1 - self.stop_loss_pct)
            take_profit_price = price * (1 + self.take_profit_pct)
            
            self.stop_market_order(symbol, -quantity, stop_price)
            self.limit_order(symbol, -quantity, take_profit_price)
            
            self.debug(f"Entered {symbol}: qty={quantity}, price={price:.2f}, score={score:.2f}")
    
    def initialize_lstm_model(self):
        """Initialize LSTM model for sequence prediction"""
        # Note: In production, you'd train this on historical data
        # Here we create the architecture - training happens in research notebook
        try:
            from tensorflow.keras.models import Sequential
            from tensorflow.keras.layers import LSTM, Dense, Dropout
            
            self.lstm_model = Sequential([
                LSTM(64, input_shape=(60, 7), return_sequences=True),
                Dropout(0.2),
                LSTM(32, return_sequences=False),
                Dropout(0.2),
                Dense(16, activation='relu'),
                Dense(1, activation='sigmoid')  # Probability of upward move
            ])
            
            self.lstm_model.compile(
                optimizer='adam',
                loss='binary_crossentropy',
                metrics=['accuracy']
            )
            
            self.debug("LSTM model initialized")
            
        except ImportError:
            self.debug("TensorFlow not available - using rule-based fallback")
            self.lstm_model = None
    
    def get_lstm_prediction(self, symbol):
        """Get LSTM prediction for symbol"""
        if self.lstm_model is None:
            return 0.5  # Neutral if no model
            
        if symbol not in self.feature_sequences:
            return 0.5
            
        sequence = self.feature_sequences[symbol]
        if len(sequence) < 60:
            return 0.5
        
        try:
            # Prepare input
            X = np.array(list(sequence)).reshape(1, 60, 7)
            
            # Predict
            prediction = self.lstm_model.predict(X, verbose=0)[0][0]
            return float(prediction)
            
        except Exception as e:
            self.debug(f"LSTM prediction error: {e}")
            return 0.5


class OFITracker:
    """Tracks Order Flow Imbalance across multiple price levels"""
    
    def __init__(self, symbol, lookback, price_levels):
        self.symbol = symbol
        self.lookback = lookback
        self.price_levels = price_levels
        
        # Track buy/sell volume at each level
        self.buy_volume = [deque(maxlen=lookback) for _ in range(price_levels)]
        self.sell_volume = [deque(maxlen=lookback) for _ in range(price_levels)]
        
        # Price tracking for level assignment
        self.price_history = deque(maxlen=lookback)
        self.last_price = None
        
        # Absorption detection
        self.large_trades = deque(maxlen=20)
        self.price_moves = deque(maxlen=20)
        
    def update_from_bar(self, bar):
        """Update OFI from OHLCV bar using price direction inference"""
        if self.last_price is None:
            self.last_price = bar.close
            return
        
        # Infer trade direction using tick rule
        # If close > previous close, classify as buy pressure
        # If close < previous close, classify as sell pressure
        price_change = bar.close - self.last_price
        
        # Estimate buy/sell volume split based on bar characteristics
        # Using the close-open relationship and high-low range
        bar_range = bar.high - bar.low if bar.high > bar.low else 0.01
        close_position = (bar.close - bar.low) / bar_range  # 0-1, higher = more buying
        
        buy_pct = 0.5 + (close_position - 0.5) * 0.8  # Scale between 0.1 and 0.9
        buy_vol = bar.volume * buy_pct
        sell_vol = bar.volume * (1 - buy_pct)
        
        # Assign to price levels based on price movement
        level = self.get_price_level(bar.close)
        self.buy_volume[level].append(buy_vol)
        self.sell_volume[level].append(sell_vol)
        
        # Track for absorption detection
        self.large_trades.append(bar.volume)
        self.price_moves.append(abs(price_change) / self.last_price if self.last_price > 0 else 0)
        
        self.last_price = bar.close
        self.price_history.append(bar.close)
    
    def get_price_level(self, price):
        """Determine which price level a trade belongs to"""
        if len(self.price_history) < 10:
            return 0
        
        prices = list(self.price_history)
        avg_price = np.mean(prices)
        std_price = np.std(prices) if len(prices) > 1 else avg_price * 0.01
        
        if std_price == 0:
            return 0
        
        # Calculate z-score and map to level
        z_score = (price - avg_price) / std_price
        level = int(np.clip(z_score + self.price_levels // 2, 0, self.price_levels - 1))
        
        return level
    
    def get_ofi_ratio(self):
        """Calculate aggregate OFI ratio across all levels"""
        total_buy = sum(sum(level) for level in self.buy_volume)
        total_sell = sum(sum(level) for level in self.sell_volume)
        
        if total_sell == 0:
            return 10.0 if total_buy > 0 else 1.0
        
        return total_buy / total_sell
    
    def get_level_imbalance(self, level):
        """Get OFI at specific price level, normalized to -1 to 1"""
        if level >= self.price_levels:
            return 0
        
        buy = sum(self.buy_volume[level])
        sell = sum(self.sell_volume[level])
        total = buy + sell
        
        if total == 0:
            return 0
        
        return (buy - sell) / total
    
    def get_absorption_score(self, price_change, volume_ratio):
        """Calculate absorption score - high volume with low price impact"""
        if volume_ratio <= 1:
            return 0
        
        # High score when volume is high but price change is low
        price_impact = abs(price_change)
        
        if price_impact == 0:
            return min(volume_ratio / 5, 1)  # Cap at 1
        
        # Inverse relationship: more volume per unit price change = more absorption
        absorption = volume_ratio / (price_impact * 100 + 1)
        return min(absorption / 10, 1)
    
    def detect_absorption(self, price_threshold, volume_threshold):
        """Detect absorption pattern in recent trades"""
        if len(self.large_trades) < 10 or len(self.price_moves) < 10:
            return False
        
        # Check if we have high volume with low price impact
        avg_volume = np.mean(list(self.large_trades))
        recent_volume = np.mean(list(self.large_trades)[-5:])
        
        avg_move = np.mean(list(self.price_moves))
        recent_move = np.mean(list(self.price_moves)[-5:])
        
        # Absorption: volume increasing but price impact decreasing
        volume_increasing = recent_volume > avg_volume * volume_threshold
        price_contained = recent_move < price_threshold
        
        return volume_increasing and price_contained


class VolumeProfile:
    """Tracks volume profile and statistics"""
    
    def __init__(self, symbol, lookback_days):
        self.symbol = symbol
        self.lookback_days = lookback_days
        self.daily_volumes = deque(maxlen=lookback_days)
        self.intraday_volumes = deque(maxlen=390)  # Minutes in trading day
        self.current_day_volume = 0
        self.last_date = None
        
    @property
    def is_ready(self):
        return len(self.daily_volumes) >= 5
    
    @property
    def average_volume(self):
        if len(self.daily_volumes) == 0:
            return 0
        return np.mean(list(self.daily_volumes))
    
    def update(self, bar):
        """Update volume profile with new bar"""
        current_date = bar.end_time.date() if hasattr(bar, 'end_time') else None
        
        if self.last_date is not None and current_date != self.last_date:
            # New day - store previous day's volume
            self.daily_volumes.append(self.current_day_volume)
            self.current_day_volume = 0
        
        self.current_day_volume += bar.volume
        self.intraday_volumes.append(bar.volume)
        self.last_date = current_date
