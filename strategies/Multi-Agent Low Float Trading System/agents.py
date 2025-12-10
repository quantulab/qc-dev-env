# Trading Agents for Multi-Agent System
# Base classes and implementations for different signal generation approaches

from AlgorithmImports import *
import numpy as np
import pandas as pd
from collections import deque
import random
from abc import ABC, abstractmethod

class BaseTradingAgent(ABC):
    """Base class for all trading agents"""
    
    def __init__(self, ticker, algorithm):
        self.ticker = ticker
        self.algorithm = algorithm
        self.performance_history = deque(maxlen=1000)
        self.signal_history = deque(maxlen=100)
        self.confidence_threshold = 0.6
        
    @abstractmethod
    def generate_signal(self, features):
        """Generate trading signal based on features"""
        pass
    
    def update_performance(self, signal, actual_return):
        """Update agent performance metrics"""
        self.performance_history.append({
            'signal': signal,
            'actual_return': actual_return,
            'timestamp': self.algorithm.Time
        })
    
    def get_recent_accuracy(self, lookback=50):
        """Calculate recent signal accuracy"""
        if len(self.performance_history) < 10:
            return 0.5  # Default neutral accuracy
        
        recent_performance = list(self.performance_history)[-lookback:]
        correct_signals = 0
        total_signals = 0
        
        for perf in recent_performance:
            if perf['signal']['action'] != 'HOLD':
                expected_direction = 1 if perf['signal']['action'] == 'BUY' else -1
                actual_direction = 1 if perf['actual_return'] > 0 else -1
                
                if expected_direction == actual_direction:
                    correct_signals += 1
                total_signals += 1
        
        return correct_signals / total_signals if total_signals > 0 else 0.5

class DQNTradingAgent(BaseTradingAgent):
    """Deep Q-Network agent for learning optimal trading actions"""
    
    def __init__(self, ticker, algorithm):
        super().__init__(ticker, algorithm)
        self.state_size = 20
        self.action_size = 3  # BUY, HOLD, SELL
        self.epsilon = 0.1  # Exploration rate (reduced for production)
        self.gamma = 0.95   # Discount factor
        self.learning_rate = 0.001
        
        # Simple Q-table for demonstration (in production, use neural network)
        self.q_table = {}
        self.memory = deque(maxlen=2000)
        self.action_map = {0: 'SELL', 1: 'HOLD', 2: 'BUY'}
        
    def get_state_key(self, features):
        """Convert features to discrete state key for Q-table"""
        # Discretize continuous features
        position = min(int(features['current_position'] / 5), 10)  # 0-10 bins
        momentum = 1 if features.get('ranking_momentum', 0) > 0 else 0
        volatility = min(int(features.get('ranking_volatility', 0) * 2), 5)
        rsi = min(int(features.get('ranking_rsi', 50) / 20), 4)  # 0-4 bins
        
        return f"{position}_{momentum}_{volatility}_{rsi}"
    
    def generate_signal(self, features):
        """Generate signal using epsilon-greedy Q-learning"""
        try:
            state_key = self.get_state_key(features)
            
            # Initialize Q-values for new states
            if state_key not in self.q_table:
                self.q_table[state_key] = [0.0, 0.0, 0.0]  # [SELL, HOLD, BUY]
            
            # Epsilon-greedy action selection
            if random.random() < self.epsilon:
                action_idx = random.randint(0, 2)
            else:
                action_idx = np.argmax(self.q_table[state_key])
            
            action = self.action_map[action_idx]
            confidence = max(self.q_table[state_key]) / (sum(abs(q) for q in self.q_table[state_key]) + 1e-8)
            
            signal = {
                'action': action,
                'confidence': abs(confidence),
                'agent': 'DQN',
                'q_values': self.q_table[state_key].copy(),
                'state_key': state_key
            }
            
            self.signal_history.append(signal)
            return signal
            
        except Exception as e:
            self.algorithm.Debug(f"DQN Agent error for {self.ticker}: {e}")
            return {'action': 'HOLD', 'confidence': 0.0, 'agent': 'DQN'}
    
    def update_q_table(self, state_key, action_idx, reward, next_state_key):
        """Update Q-values based on experience"""
        if state_key not in self.q_table:
            self.q_table[state_key] = [0.0, 0.0, 0.0]
        if next_state_key not in self.q_table:
            self.q_table[next_state_key] = [0.0, 0.0, 0.0]
        
        # Q-learning update
        current_q = self.q_table[state_key][action_idx]
        max_next_q = max(self.q_table[next_state_key])
        new_q = current_q + self.learning_rate * (reward + self.gamma * max_next_q - current_q)
        
        self.q_table[state_key][action_idx] = new_q

class RandomForestAgent(BaseTradingAgent):
    """Random Forest agent using ensemble of decision rules"""
    
    def __init__(self, ticker, algorithm):
        super().__init__(ticker, algorithm)
        self.feature_weights = {
            'momentum': 0.3,
            'mean_reversion': 0.25,
            'volatility': 0.2,
            'volume': 0.15,
            'technical': 0.1
        }
        
    def generate_signal(self, features):
        """Generate signal using ensemble of decision rules"""
        try:
            # Extract key features
            position = features.get('current_position', 25)
            momentum = features.get('ranking_momentum', 0)
            volatility = features.get('ranking_volatility', 0)
            rsi = features.get('ranking_rsi', 50)
            volume_factor = features.get('volume_factor', 1)
            
            # Decision tree rules
            signals = []
            
            # Momentum rules
            if momentum > 0.1 and position <= 10:
                signals.append({'action': 'BUY', 'confidence': 0.7, 'rule': 'momentum_breakout'})
            elif momentum < -0.1 and position >= 20:
                signals.append({'action': 'SELL', 'confidence': 0.6, 'rule': 'momentum_exhaustion'})
            
            # Mean reversion rules
            if rsi > 80 and position <= 5:
                signals.append({'action': 'SELL', 'confidence': 0.6, 'rule': 'overbought_reversion'})
            elif rsi < 20 and position >= 30:
                signals.append({'action': 'BUY', 'confidence': 0.6, 'rule': 'oversold_reversion'})
            
            # Volatility rules
            if volatility > 10 and position <= 5:
                signals.append({'action': 'SELL', 'confidence': 0.5, 'rule': 'high_volatility_fade'})
            elif volatility < 2 and momentum > 0:
                signals.append({'action': 'BUY', 'confidence': 0.5, 'rule': 'low_volatility_trend'})
            
            # Volume confirmation
            if volume_factor > 3 and position <= 15:
                signals.append({'action': 'BUY', 'confidence': 0.6, 'rule': 'volume_breakout'})
            
            # Ensemble the signals
            if not signals:
                return {'action': 'HOLD', 'confidence': 0.3, 'agent': 'RandomForest'}
            
            # Weight and combine signals
            buy_weight = sum(s['confidence'] for s in signals if s['action'] == 'BUY')
            sell_weight = sum(s['confidence'] for s in signals if s['action'] == 'SELL')
            
            if buy_weight > sell_weight and buy_weight > 0.5:
                action = 'BUY'
                confidence = min(buy_weight / len(signals), 1.0)
            elif sell_weight > buy_weight and sell_weight > 0.5:
                action = 'SELL'
                confidence = min(sell_weight / len(signals), 1.0)
            else:
                action = 'HOLD'
                confidence = 0.3
            
            return {
                'action': action,
                'confidence': confidence,
                'agent': 'RandomForest',
                'contributing_rules': [s['rule'] for s in signals],
                'rule_count': len(signals)
            }
            
        except Exception as e:
            self.algorithm.Debug(f"RandomForest Agent error for {self.ticker}: {e}")
            return {'action': 'HOLD', 'confidence': 0.0, 'agent': 'RandomForest'}

class AnomalyDetectionAgent(BaseTradingAgent):
    """Anomaly detection agent for identifying unusual patterns"""
    
    def __init__(self, ticker, algorithm):
        super().__init__(ticker, algorithm)
        self.normal_ranges = {
            'position': (5, 40),
            'volatility': (0, 8),
            'momentum': (-0.5, 0.5),
            'volume_factor': (0.5, 3.0)
        }
        self.anomaly_threshold = 2.0
        
    def generate_signal(self, features):
        """Generate signals based on anomaly detection"""
        try:
            anomaly_score = self.calculate_anomaly_score(features)
            
            # Detect specific anomaly types
            anomalies = self.detect_specific_anomalies(features)
            
            if anomaly_score > self.anomaly_threshold:
                # High anomaly detected
                if anomalies['sudden_ranking_jump']:
                    action = 'BUY'
                    confidence = min(anomaly_score / 5.0, 0.9)
                    signal_type = 'breakout_anomaly'
                elif anomalies['volatility_spike']:
                    action = 'SELL'
                    confidence = min(anomaly_score / 4.0, 0.8)
                    signal_type = 'exhaustion_anomaly'
                elif anomalies['volume_anomaly']:
                    action = 'BUY'
                    confidence = min(anomaly_score / 4.0, 0.7)
                    signal_type = 'volume_anomaly'
                else:
                    action = 'HOLD'
                    confidence = 0.4
                    signal_type = 'unknown_anomaly'
            else:
                action = 'HOLD'
                confidence = 0.2
                signal_type = 'normal'
            
            return {
                'action': action,
                'confidence': confidence,
                'agent': 'Anomaly',
                'anomaly_score': anomaly_score,
                'anomaly_type': signal_type,
                'detected_anomalies': anomalies
            }
            
        except Exception as e:
            self.algorithm.Debug(f"Anomaly Agent error for {self.ticker}: {e}")
            return {'action': 'HOLD', 'confidence': 0.0, 'agent': 'Anomaly'}
    
    def calculate_anomaly_score(self, features):
        """Calculate composite anomaly score"""
        scores = []
        
        # Position anomaly
        position = features.get('current_position', 25)
        pos_min, pos_max = self.normal_ranges['position']
        if position < pos_min:
            scores.append((pos_min - position) / pos_min)
        elif position > pos_max:
            scores.append((position - pos_max) / pos_max)
        
        # Volatility anomaly
        volatility = features.get('ranking_volatility', 0)
        vol_min, vol_max = self.normal_ranges['volatility']
        if volatility > vol_max:
            scores.append((volatility - vol_max) / vol_max)
        
        # Momentum anomaly
        momentum = abs(features.get('ranking_momentum', 0))
        mom_min, mom_max = self.normal_ranges['momentum']
        if momentum > mom_max:
            scores.append((momentum - mom_max) / mom_max)
        
        # Volume anomaly
        volume_factor = features.get('volume_factor', 1)
        vol_f_min, vol_f_max = self.normal_ranges['volume_factor']
        if volume_factor > vol_f_max:
            scores.append((volume_factor - vol_f_max) / vol_f_max)
        
        return sum(scores) if scores else 0
    
    def detect_specific_anomalies(self, features):
        """Detect specific types of anomalies"""
        position_change = abs(features.get('position_change_1', 0))
        volatility = features.get('ranking_volatility', 0)
        volume_factor = features.get('volume_factor', 1)
        
        return {
            'sudden_ranking_jump': position_change > 15,
            'volatility_spike': volatility > 10,
            'volume_anomaly': volume_factor > 5,
            'extreme_position': features.get('current_position', 25) <= 3
        }

class MomentumAgent(BaseTradingAgent):
    """Momentum-based trading agent"""
    
    def __init__(self, ticker, algorithm):
        super().__init__(ticker, algorithm)
        self.momentum_threshold = 0.05
        
    def generate_signal(self, features):
        """Generate momentum-based signals"""
        try:
            position = features.get('current_position', 25)
            momentum = features.get('ranking_momentum', 0)
            velocity = features.get('position_velocity', 0)
            persistence = features.get('time_in_top_10', 0)
            
            # Momentum strength calculation
            momentum_strength = abs(momentum) + abs(velocity) * 0.5
            
            # Signal generation logic
            if momentum > self.momentum_threshold and position <= 15:
                # Strong positive momentum + good ranking
                confidence = min(momentum_strength * 2, 0.8)
                action = 'BUY'
                signal_type = 'momentum_continuation'
            elif momentum < -self.momentum_threshold and persistence < 0.2:
                # Negative momentum with low persistence
                confidence = min(momentum_strength * 1.5, 0.7)
                action = 'SELL'
                signal_type = 'momentum_reversal'
            elif abs(momentum) < 0.02 and position <= 10:
                # Low momentum but good position - potential acceleration
                confidence = 0.4
                action = 'BUY'
                signal_type = 'momentum_buildup'
            else:
                action = 'HOLD'
                confidence = 0.3
                signal_type = 'momentum_neutral'
            
            return {
                'action': action,
                'confidence': confidence,
                'agent': 'Momentum',
                'momentum_strength': momentum_strength,
                'signal_type': signal_type
            }
            
        except Exception as e:
            self.algorithm.Debug(f"Momentum Agent error for {self.ticker}: {e}")
            return {'action': 'HOLD', 'confidence': 0.0, 'agent': 'Momentum'}

class MeanReversionAgent(BaseTradingAgent):
    """Mean reversion trading agent"""
    
    def __init__(self, ticker, algorithm):
        super().__init__(ticker, algorithm)
        self.reversion_threshold = 1.5
        
    def generate_signal(self, features):
        """Generate mean reversion signals"""
        try:
            position = features.get('current_position', 25)
            mean_reversion_signal = features.get('ranking_mean_reversion', 0)
            rsi = features.get('ranking_rsi', 50)
            volatility = features.get('ranking_volatility', 0)
            
            # Mean reversion strength
            reversion_strength = abs(mean_reversion_signal)
            
            # Signal generation
            if mean_reversion_signal > self.reversion_threshold and rsi > 70:
                # Expect ranking to improve (position number to decrease)
                confidence = min(reversion_strength * 0.4, 0.7)
                action = 'BUY'
                signal_type = 'mean_reversion_buy'
            elif mean_reversion_signal < -self.reversion_threshold and rsi < 30:
                # Expect ranking to worsen (position number to increase)
                confidence = min(reversion_strength * 0.4, 0.7)
                action = 'SELL'
                signal_type = 'mean_reversion_sell'
            elif position <= 5 and volatility > 8:
                # Extreme good position with high volatility - expect reversion
                confidence = 0.6
                action = 'SELL'
                signal_type = 'extreme_position_reversion'
            elif position >= 35 and volatility < 3:
                # Poor position with low volatility - expect improvement
                confidence = 0.5
                action = 'BUY'
                signal_type = 'poor_position_recovery'
            else:
                action = 'HOLD'
                confidence = 0.2
                signal_type = 'no_reversion'
            
            return {
                'action': action,
                'confidence': confidence,
                'agent': 'MeanReversion',
                'reversion_strength': reversion_strength,
                'signal_type': signal_type
            }
            
        except Exception as e:
            self.algorithm.Debug(f"MeanReversion Agent error for {self.ticker}: {e}")
            return {'action': 'HOLD', 'confidence': 0.0, 'agent': 'MeanReversion'}
