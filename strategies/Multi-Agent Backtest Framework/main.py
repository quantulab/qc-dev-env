# Multi-Agent Low Float Trading System - Backtest Framework
# Optimized for backtesting with your scanner data concepts

from AlgorithmImports import *
import numpy as np
from collections import defaultdict, deque
import random

class MultiAgentBacktestFramework(QCAlgorithm):
    
    def Initialize(self):
        """Initialize the multi-agent trading framework"""
        self.SetStartDate(2024, 1, 1)
        self.SetEndDate(2024, 12, 31)  # Full year backtest
        self.SetCash(100000)
        
        self.SetBrokerageModel(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)
        self.SetBenchmark("SPY")
        
        # Core data structures - initialize first
        self.scanner_history = deque(maxlen=100)
        self.signals_history = defaultdict(list)
        self.position_tracker = {}
        self.daily_stats = defaultdict(int)
        self.agent_performance = defaultdict(lambda: {'signals': 0, 'wins': 0, 'total_return': 0})
        
        # Low float stocks from your scanner analysis
        self.target_tickers = [
            "NVAX", "MVIS", "SLDP", "WOLF", "IONQ", "FUBO", 
            "GLXY", "AREC", "ASTS", "AMC", "GME", "BBBY"
        ]
        
        # Agent weights for signal fusion
        self.agent_weights = {
            'momentum': 0.25,
            'mean_reversion': 0.20,
            'anomaly': 0.20,
            'technical': 0.20,
            'volume': 0.15
        }
        
        # Risk management parameters
        self.max_position_size = 0.08  # 8% max per position
        self.max_portfolio_exposure = 0.6  # 60% max total exposure
        self.confidence_threshold = 0.6  # Minimum confidence to trade
        
        # Initialize symbols and agents
        self.initialize_trading_universe()
        
        # Schedule signal processing
        self.Schedule.On(
            self.DateRules.EveryDay(),
            self.TimeRules.Every(TimeSpan.FromMinutes(30)),  # Every 30 minutes
            self.ProcessSignals
        )
        
        # Daily review
        self.Schedule.On(
            self.DateRules.EveryDay(),
            self.TimeRules.BeforeMarketClose("SPY", 30),
            self.DailyReview
        )
        
        self.Debug(f"Multi-Agent Framework initialized with {len(self.target_tickers)} stocks")
    
    def initialize_trading_universe(self):
        """Initialize trading universe and position tracking"""
        self.symbols = {}
        successful_adds = 0
        
        for ticker in self.target_tickers:
            try:
                symbol = self.AddEquity(ticker, Resolution.Minute).Symbol
                self.symbols[ticker] = symbol
                
                self.position_tracker[ticker] = {
                    'entry_price': 0,
                    'entry_time': None,
                    'signals_count': 0,
                    'last_action': 'HOLD'
                }
                
                successful_adds += 1
                
            except Exception as e:
                self.Debug(f"Could not add {ticker}: {str(e)}")
        
        self.Debug(f"Successfully added {successful_adds} symbols to universe")
    
    def ProcessSignals(self):
        """Main signal processing - simulates your scanner-based approach"""
        try:
            # Simulate scanner data with ranking-based features
            scanner_data = self.simulate_scanner_ranking_data()
            
            if not scanner_data:
                return
                
            self.scanner_history.append(scanner_data)
            signals_processed = 0
            
            # Process each stock in scanner rankings
            for ticker_data in scanner_data['rankings']:
                ticker = ticker_data['ticker']
                
                if ticker in self.symbols:
                    # Generate multi-agent signals
                    agent_signals = self.generate_multi_agent_signals(ticker, ticker_data, scanner_data)
                    
                    # Fuse signals
                    final_signal = self.fuse_agent_signals(agent_signals, ticker)
                    
                    # Apply risk management and execute
                    if self.validate_and_execute_signal(ticker, final_signal):
                        signals_processed += 1
            
            self.daily_stats['scans_processed'] += 1
            if signals_processed > 0:
                self.Debug(f"Processed {signals_processed} signals at {self.Time.strftime('%H:%M')}")
                
        except Exception as e:
            self.Debug(f"Error in ProcessSignals: {str(e)}")
    
    def simulate_scanner_ranking_data(self):
        """Simulate scanner data based on your ranking approach"""
        try:
            rankings = []
            
            for ticker in self.target_tickers:
                if ticker in self.symbols:
                    symbol = self.symbols[ticker]
                    
                    if self.Securities[symbol].HasData and self.Securities[symbol].Price > 0:
                        # Calculate performance metrics for ranking
                        daily_return = self.get_return(symbol, 1)
                        volume_ratio = self.get_volume_ratio(symbol)
                        volatility = self.get_volatility(symbol, 5)
                        
                        # Create ranking score (lower = better like your scanner)
                        ranking_score = (
                            (1 - daily_return) * 40 +  # Price performance weight
                            (1 / max(volume_ratio, 0.1)) * 20 +  # Volume factor
                            volatility * 10 +  # Volatility factor
                            random.gauss(0, 5)  # Market noise
                        )
                        
                        rankings.append({
                            'ticker': ticker,
                            'ranking_score': ranking_score,
                            'daily_return': daily_return,
                            'volume_ratio': volume_ratio,
                            'volatility': volatility,
                            'price': float(self.Securities[symbol].Price)
                        })
            
            # Sort by ranking (ascending = better performance)
            rankings.sort(key=lambda x: x['ranking_score'])
            
            # Assign positions (0 = best performer)
            for i, ranking in enumerate(rankings):
                ranking['position'] = i
            
            return {
                'timestamp': self.Time,
                'rankings': rankings[:20],  # Top 20 performers
                'market_volatility': self.get_market_volatility(),
                'market_trend': self.get_market_trend()
            }
            
        except Exception as e:
            self.Debug(f"Error simulating scanner data: {str(e)}")
            return None
    
    def generate_multi_agent_signals(self, ticker, ticker_data, scanner_data):
        """Generate signals from multiple agents based on ranking data"""
        signals = {}
        
        try:
            # Agent 1: Momentum Agent
            signals['momentum'] = self.momentum_agent(ticker, ticker_data, scanner_data)
            
            # Agent 2: Mean Reversion Agent
            signals['mean_reversion'] = self.mean_reversion_agent(ticker, ticker_data, scanner_data)
            
            # Agent 3: Anomaly Detection Agent
            signals['anomaly'] = self.anomaly_agent(ticker, ticker_data, scanner_data)
            
            # Agent 4: Technical Agent
            signals['technical'] = self.technical_agent(ticker, ticker_data, scanner_data)
            
            # Agent 5: Volume Agent
            signals['volume'] = self.volume_agent(ticker, ticker_data, scanner_data)
            
        except Exception as e:
            self.Debug(f"Error generating signals for {ticker}: {str(e)}")
            
        return signals
    
    def momentum_agent(self, ticker, ticker_data, scanner_data):
        """Momentum-based agent using ranking improvements"""
        try:
            position = ticker_data['position']
            daily_return = ticker_data['daily_return']
            
            # Get historical ranking data
            historical_positions = self.get_historical_positions(ticker)
            
            if len(historical_positions) >= 3:
                position_change = historical_positions[-1] - historical_positions[-3]
                momentum_strength = abs(position_change) / 10.0  # Normalize
            else:
                position_change = 0
                momentum_strength = 0
            
            # Signal logic
            if position <= 5 and daily_return > 0.02 and position_change < -3:  # Improving ranking
                return {'action': 'BUY', 'confidence': min(0.8, 0.5 + momentum_strength)}
            elif position >= 15 and daily_return < -0.02 and position_change > 5:  # Deteriorating
                return {'action': 'SELL', 'confidence': min(0.7, 0.4 + momentum_strength)}
            
            return {'action': 'HOLD', 'confidence': 0.2}
            
        except:
            return {'action': 'HOLD', 'confidence': 0.1}
    
    def mean_reversion_agent(self, ticker, ticker_data, scanner_data):
        """Mean reversion agent for ranking extremes"""
        try:
            position = ticker_data['position']
            volatility = ticker_data.get('volatility', 0)
            
            # Look for extreme positions with low volatility (likely to revert)
            if position <= 2 and volatility < 0.02:  # Top position, low vol
                return {'action': 'SELL', 'confidence': 0.6}  # Expect reversion
            elif position >= 18 and volatility < 0.03:  # Poor position, low vol
                return {'action': 'BUY', 'confidence': 0.5}  # Expect improvement
            
            return {'action': 'HOLD', 'confidence': 0.3}
            
        except:
            return {'action': 'HOLD', 'confidence': 0.1}
    
    def anomaly_agent(self, ticker, ticker_data, scanner_data):
        """Anomaly detection for unusual ranking patterns"""
        try:
            position = ticker_data['position']
            volume_ratio = ticker_data.get('volume_ratio', 1)
            daily_return = ticker_data.get('daily_return', 0)
            
            # Detect anomalies: high volume + good ranking
            if volume_ratio > 3 and position <= 8:  # High volume, good ranking
                return {'action': 'BUY', 'confidence': 0.75}
            
            # Detect negative anomalies: sudden poor performance
            historical_positions = self.get_historical_positions(ticker)
            if len(historical_positions) >= 2:
                position_jump = position - historical_positions[-1]
                if position_jump > 10 and daily_return < -0.05:  # Major ranking drop
                    return {'action': 'SELL', 'confidence': 0.7}
            
            return {'action': 'HOLD', 'confidence': 0.2}
            
        except:
            return {'action': 'HOLD', 'confidence': 0.1}
    
    def technical_agent(self, ticker, ticker_data, scanner_data):
        """Technical analysis agent"""
        try:
            symbol = self.symbols[ticker]
            
            # Simple technical indicators
            sma_short = self.get_sma(symbol, 5)
            sma_long = self.get_sma(symbol, 20)
            current_price = float(self.Securities[symbol].Price)
            
            if sma_short > sma_long and current_price > sma_short:  # Uptrend
                return {'action': 'BUY', 'confidence': 0.6}
            elif sma_short < sma_long and current_price < sma_short:  # Downtrend
                return {'action': 'SELL', 'confidence': 0.5}
            
            return {'action': 'HOLD', 'confidence': 0.3}
            
        except:
            return {'action': 'HOLD', 'confidence': 0.1}
    
    def volume_agent(self, ticker, ticker_data, scanner_data):
        """Volume-based agent"""
        try:
            volume_ratio = ticker_data.get('volume_ratio', 1)
            position = ticker_data['position']
            
            # Volume confirmation signals
            if volume_ratio > 2 and position <= 10:  # High volume, good ranking
                return {'action': 'BUY', 'confidence': 0.6}
            elif volume_ratio < 0.5 and position <= 5:  # Low volume, top ranking
                return {'action': 'SELL', 'confidence': 0.4}  # Weak conviction
            
            return {'action': 'HOLD', 'confidence': 0.2}
            
        except:
            return {'action': 'HOLD', 'confidence': 0.1}
    
    def fuse_agent_signals(self, agent_signals, ticker):
        """Fuse multiple agent signals using weighted voting"""
        try:
            if not agent_signals:
                return {'action': 'HOLD', 'confidence': 0.1, 'position_size': 0}
            
            # Calculate weighted scores
            buy_score = 0
            sell_score = 0
            total_weight = 0
            
            for agent_name, signal in agent_signals.items():
                if agent_name in self.agent_weights:
                    weight = self.agent_weights[agent_name]
                    confidence = signal.get('confidence', 0)
                    action = signal.get('action', 'HOLD')
                    
                    weighted_confidence = weight * confidence
                    
                    if action == 'BUY':
                        buy_score += weighted_confidence
                    elif action == 'SELL':
                        sell_score += weighted_confidence
                    
                    total_weight += weight
            
            # Determine final action
            if total_weight == 0:
                return {'action': 'HOLD', 'confidence': 0.1, 'position_size': 0}
            
            # Normalize scores
            buy_score /= total_weight
            sell_score /= total_weight
            
            # Final decision
            if buy_score > sell_score and buy_score > self.confidence_threshold:
                action = 'BUY'
                confidence = buy_score
            elif sell_score > buy_score and sell_score > self.confidence_threshold:
                action = 'SELL'
                confidence = sell_score
            else:
                action = 'HOLD'
                confidence = max(buy_score, sell_score)
            
            # Calculate position size based on confidence
            if action != 'HOLD':
                position_size = min(self.max_position_size, confidence * self.max_position_size)
            else:
                position_size = 0
            
            return {
                'action': action,
                'confidence': confidence,
                'position_size': position_size,
                'agent_signals': agent_signals
            }
            
        except Exception as e:
            self.Debug(f"Error fusing signals for {ticker}: {str(e)}")
            return {'action': 'HOLD', 'confidence': 0.1, 'position_size': 0}
    
    def validate_and_execute_signal(self, ticker, signal):
        """Validate signal against risk limits and execute"""
        try:
            if signal['action'] == 'HOLD' or signal['position_size'] <= 0:
                return False
            
            symbol = self.symbols[ticker]
            current_price = self.Securities[symbol].Price
            
            if current_price <= 0:
                return False
            
            # Check portfolio exposure
            current_exposure = self.calculate_portfolio_exposure()
            if current_exposure >= self.max_portfolio_exposure:
                return False
            
            # Calculate target position
            portfolio_value = self.Portfolio.TotalPortfolioValue
            target_value = portfolio_value * signal['position_size']
            target_shares = int(target_value / current_price)
            
            current_holdings = self.Portfolio[symbol].Quantity
            
            if signal['action'] == 'BUY' and target_shares > current_holdings:
                shares_to_buy = target_shares - current_holdings
                self.MarketOrder(symbol, shares_to_buy)
                
                # Update tracking
                self.position_tracker[ticker].update({
                    'entry_price': float(current_price),
                    'entry_time': self.Time,
                    'last_action': 'BUY',
                    'signals_count': self.position_tracker[ticker]['signals_count'] + 1
                })
                
                self.Debug(f"BUY {ticker}: {shares_to_buy} shares @ ${current_price:.2f} (Conf: {signal['confidence']:.2f})")
                self.track_agent_performance(signal, True)
                return True
                
            elif signal['action'] == 'SELL' and current_holdings > 0:
                self.MarketOrder(symbol, -current_holdings)
                
                # Update tracking
                self.position_tracker[ticker].update({
                    'last_action': 'SELL',
                    'signals_count': self.position_tracker[ticker]['signals_count'] + 1
                })
                
                self.Debug(f"SELL {ticker}: {current_holdings} shares @ ${current_price:.2f} (Conf: {signal['confidence']:.2f})")
                self.track_agent_performance(signal, True)
                return True
            
            return False
            
        except Exception as e:
            self.Debug(f"Error executing signal for {ticker}: {str(e)}")
            return False
    
    def track_agent_performance(self, signal, executed):
        """Track performance of individual agents"""
        try:
            agent_signals = signal.get('agent_signals', {})
            for agent_name, agent_signal in agent_signals.items():
                self.agent_performance[agent_name]['signals'] += 1
                if executed:
                    self.agent_performance[agent_name]['wins'] += 1
        except:
            pass
    
    def calculate_portfolio_exposure(self):
        """Calculate current portfolio exposure"""
        try:
            total_value = self.Portfolio.TotalPortfolioValue
            holdings_value = sum(abs(holding.HoldingsValue) for holding in self.Portfolio.Values if holding.Invested)
            return holdings_value / total_value if total_value > 0 else 0
        except:
            return 0
    
    def DailyReview(self):
        """Daily performance and risk review"""
        portfolio_value = self.Portfolio.TotalPortfolioValue
        unrealized_pnl = self.Portfolio.TotalUnrealizedProfit
        
        # Count positions
        active_positions = sum(1 for holding in self.Portfolio.Values if holding.Invested)
        exposure = self.calculate_portfolio_exposure()
        
        self.Debug(f"Daily Review: Portfolio ${portfolio_value:,.0f}, P&L ${unrealized_pnl:,.0f}, Positions: {active_positions}, Exposure: {exposure:.1%}")
        
        # Agent performance summary
        if self.agent_performance:
            self.Debug("Agent Performance:")
            for agent, stats in self.agent_performance.items():
                win_rate = stats['wins'] / stats['signals'] if stats['signals'] > 0 else 0
                self.Debug(f"  {agent}: {stats['signals']} signals, {win_rate:.1%} success")
    
    # Helper methods
    def get_return(self, symbol, days):
        """Calculate return over specified days"""
        try:
            history = self.History(symbol, days + 1, Resolution.Daily)
            if len(history) >= 2:
                return float((history['close'].iloc[-1] / history['close'].iloc[0]) - 1)
        except:
            pass
        return 0.0
    
    def get_volume_ratio(self, symbol):
        """Get volume ratio vs average"""
        try:
            current_volume = float(self.Securities[symbol].Volume)
            history = self.History(symbol, 10, Resolution.Daily)
            if len(history) > 0 and current_volume > 0:
                avg_volume = float(history['volume'].mean())
                return current_volume / avg_volume if avg_volume > 0 else 1.0
        except:
            pass
        return 1.0
    
    def get_volatility(self, symbol, days):
        """Calculate price volatility"""
        try:
            history = self.History(symbol, days, Resolution.Daily)
            if len(history) > 1:
                returns = history['close'].pct_change().dropna()
                return float(returns.std()) if len(returns) > 0 else 0
        except:
            pass
        return 0.0
    
    def get_market_volatility(self):
        """Get market volatility regime"""
        try:
            spy_history = self.History("SPY", 20, Resolution.Daily)
            if len(spy_history) > 1:
                returns = spy_history['close'].pct_change().dropna()
                return float(returns.std() * np.sqrt(252))
        except:
            pass
        return 0.2  # Default moderate volatility
    
    def get_market_trend(self):
        """Get market trend direction"""
        try:
            spy_history = self.History("SPY", 10, Resolution.Daily)
            if len(spy_history) >= 10:
                return float((spy_history['close'].iloc[-1] / spy_history['close'].iloc[0]) - 1)
        except:
            pass
        return 0.0
    
    def get_historical_positions(self, ticker):
        """Get historical ranking positions for a ticker"""
        positions = []
        for scan in list(self.scanner_history)[-10:]:
            for ranking in scan.get('rankings', []):
                if ranking['ticker'] == ticker:
                    positions.append(ranking['position'])
                    break
        return positions
    
    def get_sma(self, symbol, periods):
        """Calculate simple moving average"""
        try:
            history = self.History(symbol, periods, Resolution.Daily)
            if len(history) >= periods:
                return float(history['close'].mean())
        except:
            pass
        return 0.0
    
    def OnOrderEvent(self, orderEvent):
        """Track order events"""
        if orderEvent.Status == OrderStatus.Filled:
            self.Debug(f"Order: {orderEvent.Symbol} {orderEvent.Direction} {orderEvent.FillQuantity} @ ${orderEvent.FillPrice:.2f}")
