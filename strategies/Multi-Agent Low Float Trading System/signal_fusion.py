# Signal Fusion and Risk Management Components
# Combines multiple agent signals and applies risk management

from AlgorithmImports import *
import numpy as np
import pandas as pd
from collections import defaultdict, deque

class SignalFusionEngine:
    """Fuses signals from multiple agents using various ensemble methods"""
    
    def __init__(self):
        self.fusion_method = 'weighted_ensemble'
        self.agent_weights = {
            'dqn': 0.25,
            'random_forest': 0.20,
            'anomaly': 0.15,
            'momentum': 0.20,
            'mean_reversion': 0.20
        }
        self.performance_tracker = defaultdict(list)
        self.weight_adjustment_factor = 0.1
        
    def fuse_signals(self, agent_signals, ticker, features):
        """Fuse signals from multiple agents"""
        try:
            if self.fusion_method == 'weighted_ensemble':
                return self.weighted_ensemble_fusion(agent_signals, ticker, features)
            elif self.fusion_method == 'voting':
                return self.voting_fusion(agent_signals, ticker, features)
            elif self.fusion_method == 'auction':
                return self.auction_fusion(agent_signals, ticker, features)
            else:
                return self.weighted_ensemble_fusion(agent_signals, ticker, features)
                
        except Exception as e:
            # Fallback to simple voting if fusion fails
            return self.simple_fallback_fusion(agent_signals, ticker)
    
    def weighted_ensemble_fusion(self, agent_signals, ticker, features):
        """Weighted ensemble of agent signals"""
        # Calculate dynamic weights based on recent performance
        dynamic_weights = self.calculate_dynamic_weights(ticker)
        
        # Calculate weighted scores for each action
        action_scores = {'BUY': 0, 'SELL': 0, 'HOLD': 0}
        total_weight = 0
        
        for agent_name, signal in agent_signals.items():
            if agent_name in dynamic_weights:
                weight = dynamic_weights[agent_name]
                confidence = signal.get('confidence', 0)
                action = signal.get('action', 'HOLD')
                
                # Weight the signal by both agent weight and confidence
                weighted_score = weight * confidence
                action_scores[action] += weighted_score
                total_weight += weight
        
        # Determine final action
        if total_weight == 0:
            return {'action': 'HOLD', 'confidence': 0.1, 'fusion_method': 'weighted_ensemble'}
        
        # Normalize scores
        for action in action_scores:
            action_scores[action] /= total_weight
        
        # Select action with highest score
        final_action = max(action_scores, key=action_scores.get)
        final_confidence = action_scores[final_action]
        
        # Apply confidence threshold
        confidence_threshold = self.get_dynamic_confidence_threshold(features)
        if final_confidence < confidence_threshold:
            final_action = 'HOLD'
            final_confidence = 0.3
        
        # Calculate position size based on confidence
        position_size = self.calculate_position_size(final_action, final_confidence, features)
        
        return {
            'action': final_action,
            'confidence': final_confidence,
            'position_size': position_size,
            'fusion_method': 'weighted_ensemble',
            'action_scores': action_scores,
            'agent_weights': dynamic_weights,
            'contributing_agents': list(agent_signals.keys()),
            'confidence_threshold': confidence_threshold
        }
    
    def voting_fusion(self, agent_signals, ticker, features):
        """Democratic voting fusion method"""
        votes = {'BUY': [], 'SELL': [], 'HOLD': []}
        
        # Collect votes weighted by confidence
        for agent_name, signal in agent_signals.items():
            action = signal.get('action', 'HOLD')
            confidence = signal.get('confidence', 0)
            votes[action].append(confidence)
        
        # Calculate vote strength
        vote_strength = {
            action: sum(confidences) / len(confidences) if confidences else 0
            for action, confidences in votes.items()
        }
        
        # Determine winner
        final_action = max(vote_strength, key=vote_strength.get)
        final_confidence = vote_strength[final_action]
        
        # Require minimum vote threshold
        if final_confidence < 0.4 or len(votes[final_action]) < 2:
            final_action = 'HOLD'
            final_confidence = 0.2
        
        position_size = self.calculate_position_size(final_action, final_confidence, features)
        
        return {
            'action': final_action,
            'confidence': final_confidence,
            'position_size': position_size,
            'fusion_method': 'voting',
            'vote_strength': vote_strength,
            'vote_counts': {action: len(confidences) for action, confidences in votes.items()}
        }
    
    def auction_fusion(self, agent_signals, ticker, features):
        """Auction-based fusion where agents bid for signal selection"""
        bids = []
        
        for agent_name, signal in agent_signals.items():
            confidence = signal.get('confidence', 0)
            recent_performance = self.get_agent_recent_performance(agent_name, ticker)
            
            # Calculate bid based on confidence and recent performance
            bid_amount = confidence * recent_performance * self.agent_weights.get(agent_name, 0.2)
            
            bids.append({
                'agent': agent_name,
                'signal': signal,
                'bid': bid_amount,
                'confidence': confidence,
                'performance': recent_performance
            })
        
        # Select winning bid
        if not bids:
            return {'action': 'HOLD', 'confidence': 0.1, 'fusion_method': 'auction'}
        
        winning_bid = max(bids, key=lambda x: x['bid'])
        
        # Use winning signal but adjust confidence based on bid strength
        final_signal = winning_bid['signal'].copy()
        bid_confidence_factor = winning_bid['bid'] / (sum(b['bid'] for b in bids) + 1e-8)
        
        final_confidence = final_signal['confidence'] * bid_confidence_factor
        position_size = self.calculate_position_size(final_signal['action'], final_confidence, features)
        
        return {
            'action': final_signal['action'],
            'confidence': final_confidence,
            'position_size': position_size,
            'fusion_method': 'auction',
            'winning_agent': winning_bid['agent'],
            'winning_bid': winning_bid['bid'],
            'all_bids': bids
        }
    
    def simple_fallback_fusion(self, agent_signals, ticker):
        """Simple fallback fusion method"""
        if not agent_signals:
            return {'action': 'HOLD', 'confidence': 0.1, 'fusion_method': 'fallback'}
        
        # Simple majority vote
        actions = [signal.get('action', 'HOLD') for signal in agent_signals.values()]
        confidences = [signal.get('confidence', 0) for signal in agent_signals.values()]
        
        # Most common action
        from collections import Counter
        action_counts = Counter(actions)
        final_action = action_counts.most_common(1)[0][0]
        
        # Average confidence
        final_confidence = np.mean(confidences) if confidences else 0.1
        
        return {
            'action': final_action,
            'confidence': final_confidence,
            'position_size': 0.02,  # Conservative default
            'fusion_method': 'fallback'
        }
    
    def calculate_dynamic_weights(self, ticker):
        """Calculate dynamic weights based on recent agent performance"""
        dynamic_weights = self.agent_weights.copy()
        
        # Adjust weights based on recent performance
        for agent_name in dynamic_weights:
            recent_performance = self.get_agent_recent_performance(agent_name, ticker)
            
            # Adjust weight based on performance (0.5 = neutral)
            performance_factor = 1 + (recent_performance - 0.5) * self.weight_adjustment_factor
            dynamic_weights[agent_name] *= performance_factor
        
        # Normalize weights
        total_weight = sum(dynamic_weights.values())
        if total_weight > 0:
            for agent_name in dynamic_weights:
                dynamic_weights[agent_name] /= total_weight
        
        return dynamic_weights
    
    def get_agent_recent_performance(self, agent_name, ticker):
        """Get recent performance for an agent"""
        key = f"{ticker}_{agent_name}"
        if key in self.performance_tracker and self.performance_tracker[key]:
            # Return recent average performance (last 20 signals)
            recent_performance = self.performance_tracker[key][-20:]
            return np.mean(recent_performance) if recent_performance else 0.5
        return 0.5  # Neutral performance for new agents
    
    def get_dynamic_confidence_threshold(self, features):
        """Calculate dynamic confidence threshold based on market conditions"""
        base_threshold = 0.4
        
        # Adjust threshold based on market volatility
        market_volatility = features.get('market_volatility', 2.5)
        volatility_adjustment = (market_volatility - 2.5) * 0.05
        
        # Adjust threshold based on time of day
        time_of_day = features.get('time_of_day', 12)
        if 9.5 <= time_of_day <= 10.5 or 15.5 <= time_of_day <= 16:  # Opening/closing hours
            time_adjustment = 0.1  # Higher threshold during volatile periods
        else:
            time_adjustment = 0
        
        return max(0.2, min(0.8, base_threshold + volatility_adjustment + time_adjustment))
    
    def calculate_position_size(self, action, confidence, features):
        """Calculate position size based on action, confidence, and market conditions"""
        if action == 'HOLD':
            return 0
        
        # Base position size
        base_size = 0.05  # 5% of portfolio per position
        
        # Adjust based on confidence
        confidence_multiplier = confidence * 2  # 0-2x multiplier
        
        # Adjust based on market conditions
        market_volatility = features.get('market_volatility', 2.5)
        volatility_adjustment = max(0.5, 1 - (market_volatility - 2.5) * 0.1)
        
        # Adjust based on ranking position (better rankings get larger size)
        current_position = features.get('current_position', 25)
        position_adjustment = max(0.5, 1 - (current_position - 1) * 0.02)
        
        final_size = base_size * confidence_multiplier * volatility_adjustment * position_adjustment
        
        # Cap at reasonable limits
        return max(0.01, min(0.15, final_size))
    
    def update_agent_performance(self, agent_name, ticker, performance_score):
        """Update agent performance tracking"""
        key = f"{ticker}_{agent_name}"
        self.performance_tracker[key].append(performance_score)
        
        # Keep only recent performance (last 100 signals)
        if len(self.performance_tracker[key]) > 100:
            self.performance_tracker[key] = self.performance_tracker[key][-100:]

class RiskManagementAgent:
    """Risk management and position validation"""
    
    def __init__(self):
        self.max_position_size = 0.15  # 15% max per position
        self.max_portfolio_exposure = 0.8  # 80% max total exposure
        self.max_correlation_exposure = 0.3  # 30% max in correlated positions
        self.max_daily_trades = 50  # Max trades per day
        self.daily_trade_count = 0
        self.daily_pnl_limit = -0.05  # Stop trading if down 5% for the day
        
    def validate_signal(self, signal, ticker, algorithm):
        """Validate and potentially modify signal based on risk constraints"""
        try:
            # Check if trading should be stopped
            if self.should_stop_trading(algorithm):
                return self.create_hold_signal("trading_stopped", signal)
            
            # Check daily trade limit
            if self.daily_trade_count >= self.max_daily_trades:
                return self.create_hold_signal("daily_trade_limit", signal)
            
            # Check position size limits
            adjusted_signal = self.check_position_size_limits(signal, ticker, algorithm)
            
            # Check portfolio exposure limits
            adjusted_signal = self.check_portfolio_exposure(adjusted_signal, algorithm)
            
            # Check correlation limits
            adjusted_signal = self.check_correlation_limits(adjusted_signal, ticker, algorithm)
            
            # Final validation
            if adjusted_signal['action'] != 'HOLD':
                self.daily_trade_count += 1
            
            return adjusted_signal
            
        except Exception as e:
            algorithm.Debug(f"Risk management error for {ticker}: {e}")
            return self.create_hold_signal("risk_error", signal)
    
    def should_stop_trading(self, algorithm):
        """Check if trading should be stopped due to losses"""
        # Check daily P&L
        portfolio_value = algorithm.Portfolio.TotalPortfolioValue
        starting_value = algorithm.Settings.InitialCapital
        
        # Calculate daily return (simplified)
        daily_return = (portfolio_value / starting_value) - 1
        
        return daily_return <= self.daily_pnl_limit
    
    def check_position_size_limits(self, signal, ticker, algorithm):
        """Check and adjust position size limits"""
        if signal['action'] == 'HOLD':
            return signal
        
        max_allowed_size = min(signal['position_size'], self.max_position_size)
        
        adjusted_signal = signal.copy()
        adjusted_signal['position_size'] = max_allowed_size
        
        if max_allowed_size < signal['position_size']:
            adjusted_signal['risk_adjustments'] = adjusted_signal.get('risk_adjustments', []) + ['position_size_limited']
        
        return adjusted_signal
    
    def check_portfolio_exposure(self, signal, algorithm):
        """Check total portfolio exposure"""
        if signal['action'] == 'HOLD':
            return signal
        
        # Calculate current exposure
        current_exposure = self.calculate_current_exposure(algorithm)
        proposed_exposure = current_exposure + signal['position_size']
        
        if proposed_exposure > self.max_portfolio_exposure:
            # Reduce position size or block trade
            available_exposure = max(0, self.max_portfolio_exposure - current_exposure)
            
            adjusted_signal = signal.copy()
            if available_exposure > 0.01:  # Minimum meaningful position
                adjusted_signal['position_size'] = available_exposure
                adjusted_signal['risk_adjustments'] = adjusted_signal.get('risk_adjustments', []) + ['exposure_limited']
            else:
                adjusted_signal['action'] = 'HOLD'
                adjusted_signal['position_size'] = 0
                adjusted_signal['risk_adjustments'] = ['exposure_blocked']
        
        return adjusted_signal
    
    def check_correlation_limits(self, signal, ticker, algorithm):
        """Check correlation exposure limits"""
        # Simplified correlation check based on sector/industry
        # In production, would use actual correlation calculations
        
        if signal['action'] == 'HOLD':
            return signal
        
        # Get similar positions (placeholder logic)
        similar_exposure = self.calculate_similar_exposure(ticker, algorithm)
        total_similar_exposure = similar_exposure + signal['position_size']
        
        if total_similar_exposure > self.max_correlation_exposure:
            available_exposure = max(0, self.max_correlation_exposure - similar_exposure)
            
            adjusted_signal = signal.copy()
            if available_exposure > 0.01:
                adjusted_signal['position_size'] = available_exposure
                adjusted_signal['risk_adjustments'] = adjusted_signal.get('risk_adjustments', []) + ['correlation_limited']
            else:
                adjusted_signal['action'] = 'HOLD'
                adjusted_signal['position_size'] = 0
                adjusted_signal['risk_adjustments'] = ['correlation_blocked']
        
        return adjusted_signal
    
    def calculate_current_exposure(self, algorithm):
        """Calculate current portfolio exposure"""
        total_portfolio_value = algorithm.Portfolio.TotalPortfolioValue
        total_holdings_value = sum(
            abs(holding.HoldingsValue) 
            for holding in algorithm.Portfolio.Values 
            if holding.Invested
        )
        
        return total_holdings_value / total_portfolio_value if total_portfolio_value > 0 else 0
    
    def calculate_similar_exposure(self, ticker, algorithm):
        """Calculate exposure to similar/correlated stocks"""
        # Simplified: assume low float stocks are correlated
        # In production, would use proper correlation analysis
        
        similar_tickers = [
            "THAR", "NEGG", "MGNC", "CPOP", "UPLD", "SBEV",
            "MBI", "AXTI", "MMA", "LNZA", "RADX", "ATGL"
        ]
        
        total_similar_value = 0
        total_portfolio_value = algorithm.Portfolio.TotalPortfolioValue
        
        for similar_ticker in similar_tickers:
            if similar_ticker != ticker:
                try:
                    symbol = algorithm.Symbol(similar_ticker)
                    if symbol in algorithm.Portfolio:
                        holding_value = abs(algorithm.Portfolio[symbol].HoldingsValue)
                        total_similar_value += holding_value
                except:
                    continue
        
        return total_similar_value / total_portfolio_value if total_portfolio_value > 0 else 0
    
    def create_hold_signal(self, reason, original_signal):
        """Create a HOLD signal with risk management reason"""
        return {
            'action': 'HOLD',
            'confidence': 0.1,
            'position_size': 0,
            'risk_management_reason': reason,
            'original_signal': original_signal
        }
    
    def daily_review(self, algorithm):
        """Daily risk review and reset"""
        # Reset daily counters
        self.daily_trade_count = 0
        
        # Log risk metrics
        current_exposure = self.calculate_current_exposure(algorithm)
        algorithm.Debug(f"Daily Risk Review - Current Exposure: {current_exposure:.2%}")
        
        # Check for any risk limit violations
        if current_exposure > self.max_portfolio_exposure:
            algorithm.Debug(f"WARNING: Portfolio exposure {current_exposure:.2%} exceeds limit {self.max_portfolio_exposure:.2%}")

class PerformanceTracker:
    """Track and analyze performance of agents and strategies"""
    
    def __init__(self):
        self.daily_metrics = defaultdict(dict)
        self.signal_performance = defaultdict(list)
        
    def update_daily_metrics(self, signals_history, portfolio):
        """Update daily performance metrics"""
        # Calculate daily metrics for each ticker
        for ticker, signal_list in signals_history.items():
            if signal_list:
                daily_signals = len(signal_list)
                successful_signals = sum(1 for s in signal_list if s.get('executed', False))
                
                self.daily_metrics[ticker] = {
                    'daily_signals': daily_signals,
                    'successful_signals': successful_signals,
                    'success_rate': successful_signals / daily_signals if daily_signals > 0 else 0
                }
    
    def get_performance_summary(self):
        """Get performance summary"""
        return dict(self.daily_metrics)
