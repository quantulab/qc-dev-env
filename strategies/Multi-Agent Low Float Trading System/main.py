# Multi-Agent Low Float Trading System
# Processes scanner data and generates buy/sell signals using multiple ML/RL agents

from AlgorithmImports import *
import numpy as np
import pandas as pd
from collections import defaultdict, deque
from datetime import datetime, timedelta
import json

# Import our custom modules
from agents import *
from signal_fusion import *
from scanner_processor import *

class MultiAgentLowFloatTradingAlgorithm(QCAlgorithm):
    
    def Initialize(self):
        """Initialize the algorithm with multi-agent framework"""
        self.SetStartDate(2024, 1, 1)
        self.SetEndDate(2025, 8, 1)  # Shorter period for demo
        self.SetCash(100000)
        
        # Algorithm settings
        self.SetBrokerageModel(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)
        self.SetBenchmark("SPY")
        
        # Multi-agent system components
        self.scanner_processor = ScannerDataProcessor()
        self.ticker_agents = {}
        self.signal_fusion = SignalFusionEngine()
        self.risk_manager = RiskManagementAgent()
        self.performance_tracker = PerformanceTracker()
        
        # Key low float stocks from your scanner data
        self.target_tickers = [
            "THAR", "NEGG", "MGNC", "CPOP", "UPLD", "SBEV", 
            "MBI", "AXTI", "MMA", "LNZA", "RADX", "ATGL", 
            "ZYBT", "IONZ", "PRLD", "NVAX", "SLDP", "WOLF",
            "MVIS", "IONQ", "FUBO", "GLXY", "AREC", "ASTS"
        ]
        
        # Add equities and create agents
        self.initialize_symbols_and_agents()
        
        # Schedule scanner processing (simulating 30-second updates)
        self.Schedule.On(
            self.DateRules.EveryDay(),
            self.TimeRules.Every(TimeSpan.FromMinutes(1)),  # Every minute during market hours
            self.ProcessScannerData
        )
        
        # Daily risk and performance review
        self.Schedule.On(
            self.DateRules.EveryDay(),
            self.TimeRules.BeforeMarketClose("SPY", 30),
            self.DailyRiskReview
        )
        
        # Market open preparation
        self.Schedule.On(
            self.DateRules.EveryDay(),
            self.TimeRules.AfterMarketOpen("SPY", 30),
            self.MarketOpenPreparation
        )
        
        # Algorithm state
        self.scanner_history = deque(maxlen=100)  # Keep last 100 scanner updates
        self.signals_history = defaultdict(list)
        self.position_tracker = {}
        self.daily_stats = defaultdict(int)
        
        self.Debug(f"MultiAgent Trading System initialized with {len(self.target_tickers)} target stocks")
    
    def initialize_symbols_and_agents(self):
        """Initialize symbols and create specialized agents for each ticker"""
        for ticker in self.target_tickers:
            try:
                symbol = self.AddEquity(ticker, Resolution.Minute, dataNormalizationMode=DataNormalizationMode.Adjusted).Symbol
                
                # Create multi-agent system for this ticker
                self.ticker_agents[ticker] = {
                    'symbol': symbol,
                    'dqn_agent': DQNTradingAgent(ticker, self),
                    'random_forest_agent': RandomForestAgent(ticker, self),
                    'anomaly_agent': AnomalyDetectionAgent(ticker, self),
                    'momentum_agent': MomentumAgent(ticker, self),
                    'mean_reversion_agent': MeanReversionAgent(ticker, self)
                }
                
                self.position_tracker[ticker] = {
                    'current_position': 0,
                    'entry_price': 0,
                    'entry_time': None,
                    'signals_received': 0,
                    'last_signal': None,
                    'total_pnl': 0
                }
                
            except Exception as e:
                self.Debug(f"Failed to add {ticker}: {e}")
                
    def ProcessScannerData(self):
        """Main scanner data processing - simulates real scanner input"""
        try:
            # In production, this would read from your actual scanner CSV file
            # For now, we simulate scanner data based on current market conditions
            scanner_data = self.scanner_processor.simulate_real_scanner_data(self, self.target_tickers)
            
            if scanner_data and scanner_data['active_stocks']:
                self.scanner_history.append(scanner_data)
                
                # Add market context features
                market_features = self.scanner_processor.get_market_context_features(scanner_data)
                scanner_data['market_features'] = market_features
                
                # Process signals for each active ticker
                for ticker in scanner_data['active_stocks'][:15]:  # Process top 15 for performance
                    if ticker in self.ticker_agents:
                        self.process_ticker_signals(ticker, scanner_data)
                
                # Update daily stats
                self.daily_stats['scans_processed'] += 1
                
        except Exception as e:
            self.Debug(f"Error in ProcessScannerData: {e}")
    
    def process_ticker_signals(self, ticker, scanner_data):
        """Process signals from all agents for a specific ticker"""
        try:
            agents = self.ticker_agents[ticker]
            ticker_data = scanner_data['rankings'].get(ticker, {})
            
            if not ticker_data:
                return
            
            # Prepare comprehensive features for agents
            features = self.prepare_comprehensive_features(ticker, scanner_data)
            
            # Generate signals from all agents
            agent_signals = {}
            
            # DQN Agent Signal
            agent_signals['dqn'] = agents['dqn_agent'].generate_signal(features)
            
            # Random Forest Agent Signal  
            agent_signals['random_forest'] = agents['random_forest_agent'].generate_signal(features)
            
            # Anomaly Detection Agent Signal
            agent_signals['anomaly'] = agents['anomaly_agent'].generate_signal(features)
            
            # Momentum Agent Signal
            agent_signals['momentum'] = agents['momentum_agent'].generate_signal(features)
            
            # Mean Reversion Agent Signal
            agent_signals['mean_reversion'] = agents['mean_reversion_agent'].generate_signal(features)
            
            # Fuse signals using ensemble method
            final_signal = self.signal_fusion.fuse_signals(agent_signals, ticker, features)
            
            # Apply risk management
            risk_adjusted_signal = self.risk_manager.validate_signal(final_signal, ticker, self)
            
            # Execute if signal passes all checks
            if risk_adjusted_signal['action'] != 'HOLD' and risk_adjusted_signal.get('position_size', 0) > 0:
                self.execute_signal(ticker, risk_adjusted_signal)
                
            # Track signal for performance analysis
            self.signals_history[ticker].append({
                'timestamp': self.Time,
                'agent_signals': agent_signals,
                'final_signal': final_signal,
                'risk_adjusted_signal': risk_adjusted_signal,
                'executed': risk_adjusted_signal['action'] != 'HOLD',
                'features': features
            })
            
            # Update daily stats
            self.daily_stats['signals_generated'] += 1
            if risk_adjusted_signal['action'] != 'HOLD':
                self.daily_stats['signals_executed'] += 1
            
        except Exception as e:
            self.Debug(f"Error processing signals for {ticker}: {e}")
    
    def prepare_comprehensive_features(self, ticker, scanner_data):
        """Prepare comprehensive feature set for agent signal generation"""
        ticker_data = scanner_data['rankings'][ticker]
        symbol = self.ticker_agents[ticker]['symbol']
        
        # Get scanner-based features from processor
        current_scan = {
            'timestamp': scanner_data['timestamp'],
            'rankings': {ticker: ticker_data},
            'active_stocks': [ticker]
        }
        
        scanner_features = self.scanner_processor.calculate_stock_features(ticker, current_scan)
        market_features = scanner_data.get('market_features', {})
        
        # Get price and volume data
        try:
            current_price = self.Securities[symbol].Price
            current_volume = self.Securities[symbol].Volume
            daily_return = self.get_daily_return(symbol)
            avg_volume = self.get_average_volume(symbol, 20)
        except:
            current_price = 100
            current_volume = 1000
            daily_return = 0
            avg_volume = 1000
        
        # Combine all features
        features = {
            # Current market data
            'current_price': current_price,
            'current_volume': current_volume,
            'daily_return': daily_return,
            'volume_factor': current_volume / avg_volume if avg_volume > 0 else 1,
            
            # Scanner-based features
            **scanner_features,
            
            # Market context
            'market_volatility': self.get_market_volatility_regime(),
            'market_momentum': self.get_market_momentum(),
            'time_of_day': self.Time.hour + self.Time.minute / 60.0,
            
            # Market-wide features
            **market_features,
            
            # Cross-sectional features
            'relative_strength': self.calculate_relative_strength(ticker, scanner_data),
            'percentile_rank': self.calculate_percentile_rank(ticker, scanner_data),
            
            # Position tracking features
            'current_holdings': self.Portfolio[symbol].Quantity if symbol in self.Portfolio else 0,
            'unrealized_pnl': self.Portfolio[symbol].UnrealizedProfit if symbol in self.Portfolio else 0,
            
            # Historical context
            'scanner_history_length': len(self.scanner_history),
            'signals_today': self.position_tracker[ticker]['signals_received']
        }
        
        return features
    
    def execute_signal(self, ticker, signal):
        """Execute trading signal with proper position sizing"""
        try:
            symbol = self.ticker_agents[ticker]['symbol']
            current_holdings = self.Portfolio[symbol].Quantity
            current_price = self.Securities[symbol].Price
            
            if current_price <= 0:
                return
            
            # Calculate target position value
            portfolio_value = self.Portfolio.TotalPortfolioValue
            target_position_value = portfolio_value * signal['position_size']
            
            # Determine target shares
            if signal['action'] == 'BUY':
                target_shares = int(target_position_value / current_price)
            elif signal['action'] == 'SELL':
                target_shares = -int(target_position_value / current_price)
            else:
                target_shares = 0
            
            shares_to_trade = target_shares - current_holdings
            
            # Execute trade if meaningful position change
            if abs(shares_to_trade) > 0:
                order_ticket = self.MarketOrder(symbol, shares_to_trade)
                
                if order_ticket:
                    # Update position tracking
                    self.position_tracker[ticker].update({
                        'last_signal': signal,
                        'signals_received': self.position_tracker[ticker]['signals_received'] + 1,
                        'entry_time': self.Time,
                        'entry_price': current_price
                    })
                    
                    self.Debug(f"[{self.Time}] {signal['action']} {ticker}: {shares_to_trade} shares @ ${current_price:.2f}, Confidence: {signal['confidence']:.2f}, Size: {signal['position_size']:.1%}")
                    
                    # Update agent performance tracking
                    self.update_agent_performance(ticker, signal)
                    
        except Exception as e:
            self.Debug(f"Error executing signal for {ticker}: {e}")
    
    def update_agent_performance(self, ticker, signal):
        """Update performance tracking for agents"""
        try:
            # This would be called after trade results are known
            # For now, we'll update it in the next signal processing
            symbol = self.ticker_agents[ticker]['symbol']
            
            if symbol in self.Portfolio and self.Portfolio[symbol].Invested:
                unrealized_return = self.Portfolio[symbol].UnrealizedProfitPercent
                
                # Update signal fusion engine with agent performance
                for agent_name in ['dqn', 'random_forest', 'anomaly', 'momentum', 'mean_reversion']:
                    # Simplified performance score based on unrealized P&L
                    performance_score = 0.5 + (unrealized_return * 0.5)  # Scale -1 to +1 around 0.5
                    performance_score = max(0, min(1, performance_score))  # Clamp to [0,1]
                    
                    self.signal_fusion.update_agent_performance(agent_name, ticker, performance_score)
                    
        except Exception as e:
            pass  # Silent fail for performance tracking
    
    def MarketOpenPreparation(self):
        """Prepare for market open - reset daily trackers"""
        self.Debug(f"Market open preparation at {self.Time}")
        
        # Reset daily performance trackers
        for ticker in self.ticker_agents:
            if ticker in self.position_tracker:
                self.position_tracker[ticker]['signals_received'] = 0
        
        # Reset daily stats
        self.daily_stats = defaultdict(int)
        
        # Reset risk manager daily counters
        self.risk_manager.daily_trade_count = 0
    
    def DailyRiskReview(self):
        """Daily risk and performance review"""
        portfolio_value = self.Portfolio.TotalPortfolioValue
        total_unrealized = self.Portfolio.TotalUnrealizedProfit
        
        # Calculate daily metrics
        invested_count = sum(1 for holding in self.Portfolio.Values if holding.Invested)
        total_holdings_value = sum(abs(holding.HoldingsValue) for holding in self.Portfolio.Values if holding.Invested)
        exposure = total_holdings_value / portfolio_value if portfolio_value > 0 else 0
        
        # Log daily performance
        self.Debug(f"Daily Review - Portfolio: ${portfolio_value:,.0f}, Unrealized P&L: ${total_unrealized:,.0f}")
        self.Debug(f"Positions: {invested_count}, Exposure: {exposure:.1%}, Scans: {self.daily_stats['scans_processed']}, Signals: {self.daily_stats['signals_generated']}/{self.daily_stats['signals_executed']}")
        
        # Check position limits and risk metrics
        self.risk_manager.daily_review(self)
        
        # Update agent performance metrics
        self.performance_tracker.update_daily_metrics(self.signals_history, self.Portfolio)
        
        # Log top performing agents
        self.log_agent_performance()
    
    def log_agent_performance(self):
        """Log agent performance summary"""
        try:
            agent_stats = defaultdict(lambda: {'signals': 0, 'executed': 0})
            
            for ticker_signals in self.signals_history.values():
                for signal_data in ticker_signals[-10:]:  # Last 10 signals per ticker
                    for agent_name, agent_signal in signal_data.get('agent_signals', {}).items():
                        agent_stats[agent_name]['signals'] += 1
                        if signal_data.get('executed', False):
                            agent_stats[agent_name]['executed'] += 1
            
            self.Debug("Agent Performance Summary:")
            for agent_name, stats in agent_stats.items():
                execution_rate = stats['executed'] / stats['signals'] if stats['signals'] > 0 else 0
                self.Debug(f"  {agent_name}: {stats['signals']} signals, {execution_rate:.1%} executed")
                
        except Exception as e:
            self.Debug(f"Error logging agent performance: {e}")
    
    # Helper methods
    def get_daily_return(self, symbol):
        """Calculate daily return for a symbol"""
        try:
            history = self.History(symbol, 2, Resolution.Daily)
            if len(history) >= 2:
                return (history['close'].iloc[-1] / history['close'].iloc[-2]) - 1
        except:
            pass
        return 0.0
    
    def get_average_volume(self, symbol, periods):
        """Calculate average volume over specified periods"""
        try:
            history = self.History(symbol, periods, Resolution.Daily)
            return history['volume'].mean() if len(history) > 0 else 1
        except:
            return 1
    
    def get_market_volatility_regime(self):
        """Determine current market volatility regime"""
        try:
            spy_history = self.History("SPY", 20, Resolution.Daily)
            if len(spy_history) > 0:
                returns = spy_history['close'].pct_change().dropna()
                volatility = returns.std() * np.sqrt(252)
                return min(volatility * 10, 5.0)  # Normalized 0-5 scale
        except:
            pass
        return 2.5  # Default moderate volatility
    
    def get_market_momentum(self):
        """Calculate market momentum factor"""
        try:
            spy_history = self.History("SPY", 10, Resolution.Daily)
            if len(spy_history) >= 10:
                return (spy_history['close'].iloc[-1] / spy_history['close'].iloc[-10]) - 1
        except:
            pass
        return 0.0
    
    def calculate_relative_strength(self, ticker, scanner_data):
        """Calculate relative strength vs other active stocks"""
        positions = [data['position'] for data in scanner_data['rankings'].values()]
        if positions and ticker in scanner_data['rankings']:
            ticker_position = scanner_data['rankings'][ticker]['position']
            percentile = sum(1 for p in positions if p > ticker_position) / len(positions)
            return percentile
        return 0.5
    
    def calculate_percentile_rank(self, ticker, scanner_data):
        """Calculate percentile rank among active stocks"""
        return self.calculate_relative_strength(ticker, scanner_data)
    
    def OnOrderEvent(self, orderEvent):
        """Handle order events for tracking"""
        if orderEvent.Status == OrderStatus.Filled:
            self.Debug(f"Order filled: {orderEvent.Symbol} {orderEvent.Direction} {orderEvent.FillQuantity} @ ${orderEvent.FillPrice:.2f}")
    
    def OnEndOfDay(self, symbol):
        """End of day processing"""
        # Update position tracking with end-of-day P&L
        for ticker, agents in self.ticker_agents.items():
            try:
                ticker_symbol = agents['symbol']
                if ticker_symbol == symbol and ticker_symbol in self.Portfolio:
                    holding = self.Portfolio[ticker_symbol]
                    self.position_tracker[ticker]['total_pnl'] = holding.TotalCloseProfit
            except:
                continue
