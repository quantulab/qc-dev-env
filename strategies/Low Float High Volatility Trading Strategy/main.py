# region imports
from AlgorithmImports import *
import numpy as np
from datetime import timedelta
# endregion

class LowFloatHighVolatilityAlgorithm(QCAlgorithm):
    
    def initialize(self):
        # Set algorithm parameters
        self.set_start_date(2023, 1, 1)
        self.set_end_date(2025, 8, 15)
        self.set_cash(100000)
        
        # Universe settings
        self.universe_settings.resolution = Resolution.MINUTE
        self.universe_settings.data_normalization_mode = DataNormalizationMode.RAW
        
        # Algorithm parameters
        self.max_positions = 5  # Maximum number of concurrent positions
        self.position_size = 0.15  # 15% of portfolio per position
        self.stop_loss_percent = 0.08  # 8% stop loss
        self.profit_target_percent = 0.20  # 20% profit target
        self.min_volume = 200000  # Minimum average daily volume
        self.max_float = 20000000  # Maximum float (20M shares)
        self.min_relative_volume = 2.0  # Minimum relative volume threshold
        self.min_price_change = 0.05  # Minimum 5% price change for momentum
        
        # Data containers
        self.selected_stocks = {}
        self.momentum_indicators = {}
        self.volume_indicators = {}
        self.position_entry_prices = {}
        
        # Universe selection
        self.add_universe(self.coarse_selection_function, self.fine_selection_function)
        
        # Schedule functions - Fixed TimeRules syntax
        self.schedule.on(self.date_rules.every_day(), 
                        self.time_rules.at(11, 0), 
                        self.momentum_scan)
        
        self.schedule.on(self.date_rules.every_day(), 
                        self.time_rules.at(15, 45), 
                        self.close_positions_eod)
    
    def coarse_selection_function(self, coarse):
        """Initial coarse universe filtering"""
        # Filter by basic criteria
        filtered = [x for x in coarse if 
                   x.has_fundamental_data and
                   x.dollar_volume > 1000000 and  # Minimum liquidity
                   x.price > 1.0 and x.price < 50.0 and  # Price range
                   x.volume > self.min_volume]
        
        # Sort by dollar volume and take top candidates
        sorted_by_volume = sorted(filtered, key=lambda x: x.dollar_volume, reverse=True)
        return [x.symbol for x in sorted_by_volume[:500]]
    
    def fine_selection_function(self, fine):
        """Fine universe filtering for low float stocks"""
        low_float_stocks = []
        
        for stock in fine:
            # Check if we have fundamental data
            if not stock.market_cap or not stock.shares_outstanding:
                continue
                
            # Estimate float (approximation since exact float data isn't always available)
            estimated_float = stock.shares_outstanding * 0.8  # Rough estimate
            
            # Filter criteria
            if (estimated_float < self.max_float and
                stock.market_cap > 10000000 and  # Minimum $10M market cap
                stock.market_cap < 2000000000):  # Maximum $2B market cap (small-mid cap)
                
                low_float_stocks.append(stock.symbol)
        
        return low_float_stocks[:100]  # Return top 100 candidates
    
    def on_securities_changed(self, changes):
        """Handle universe changes"""
        for security in changes.added_securities:
            symbol = security.symbol
            
            # Initialize indicators
            self.momentum_indicators[symbol] = {
                'rsi': RelativeStrengthIndex(14),
                'sma_20': SimpleMovingAverage(20),
                'sma_50': SimpleMovingAverage(50),
                'ema_9': ExponentialMovingAverage(9)
            }
            
            self.volume_indicators[symbol] = {
                'volume_sma': SimpleMovingAverage(20)
            }
            
            # Register indicators
            for indicator in self.momentum_indicators[symbol].values():
                self.register_indicator(symbol, indicator, Resolution.MINUTE)
            
            self.register_indicator(symbol, self.volume_indicators[symbol]['volume_sma'], 
                                  Resolution.DAILY, Field.VOLUME)
            
            # Warm up indicators
            history = self.history(symbol, 60, Resolution.MINUTE)
            if not history.empty:
                for time, row in history.iterrows():
                    for indicator in self.momentum_indicators[symbol].values():
                        indicator.update(time[1], row['close'])
        
        for security in changes.removed_securities:
            symbol = security.symbol
            if symbol in self.momentum_indicators:
                del self.momentum_indicators[symbol]
            if symbol in self.volume_indicators:
                del self.volume_indicators[symbol]
            if symbol in self.selected_stocks:
                del self.selected_stocks[symbol]
    
    def momentum_scan(self):
        """Main momentum scanning function"""
        candidates = []
        
        # First check for gap-up candidates
        for symbol in self.momentum_indicators.keys():
            if self.securities[symbol].holdings.quantity != 0:
                continue
                
            # Get overnight gap
            current_price = self.securities[symbol].price
            if current_price == 0:
                continue
                
            # Get previous close
            history = self.history(symbol, 2, Resolution.DAILY)
            if history.empty or len(history) < 2:
                continue
                
            previous_close = history['close'].iloc[-2]
            gap_percent = (current_price - previous_close) / previous_close
            
            # Check for significant gap up
            if gap_percent > 0.03:  # 3% gap up
                self.selected_stocks[symbol] = {
                    'gap_percent': gap_percent,
                    'entry_signal': 'gap_up',
                    'timestamp': self.time
                }
        
        # Now scan for momentum
        for symbol in self.momentum_indicators.keys():
            if symbol not in self.securities:
                continue
                
            security = self.securities[symbol]
            current_price = security.price
            
            if current_price == 0 or not self.momentum_indicators[symbol]['rsi'].is_ready:
                continue
            
            # Check volume condition
            current_volume = security.volume
            if symbol in self.volume_indicators and self.volume_indicators[symbol]['volume_sma'].is_ready:
                avg_volume = self.volume_indicators[symbol]['volume_sma'].current.value
                relative_volume = current_volume / avg_volume if avg_volume > 0 else 0
            else:
                relative_volume = 1
            
            # Get price change from market open
            history = self.history(symbol, 2, Resolution.DAILY)
            if not history.empty:
                yesterday_close = history['close'].iloc[-1]
                price_change_percent = (current_price - yesterday_close) / yesterday_close
            else:
                price_change_percent = 0
            
            # Momentum criteria
            rsi = self.momentum_indicators[symbol]['rsi'].current.value
            sma_20 = self.momentum_indicators[symbol]['sma_20'].current.value
            sma_50 = self.momentum_indicators[symbol]['sma_50'].current.value
            ema_9 = self.momentum_indicators[symbol]['ema_9'].current.value
            
            # Scoring system for momentum
            momentum_score = 0
            
            # Price above moving averages
            if current_price > sma_20 > sma_50:
                momentum_score += 3
            elif current_price > sma_20:
                momentum_score += 1
                
            # RSI in momentum range
            if 50 < rsi < 80:
                momentum_score += 2
            elif rsi > 80:
                momentum_score += 1  # Overbought but still momentum
                
            # Volume surge
            if relative_volume > self.min_relative_volume:
                momentum_score += 3
            elif relative_volume > 1.5:
                momentum_score += 1
                
            # Price change momentum
            if price_change_percent > self.min_price_change:
                momentum_score += 2
            elif price_change_percent > 0.02:
                momentum_score += 1
                
            # EMA trend
            if current_price > ema_9:
                momentum_score += 1
            
            # Check if already in selected stocks from pre-market
            if symbol in self.selected_stocks:
                momentum_score += 2  # Bonus for gap-up stocks
            
            if momentum_score >= 6:  # Threshold for entry
                candidates.append({
                    'symbol': symbol,
                    'score': momentum_score,
                    'price': current_price,
                    'relative_volume': relative_volume,
                    'price_change': price_change_percent
                })
        
        # Sort by momentum score and process top candidates
        candidates.sort(key=lambda x: x['score'], reverse=True)
        
        for candidate in candidates[:self.max_positions]:
            symbol = candidate['symbol']
            if len(self.portfolio) < self.max_positions and not self.portfolio[symbol].invested:
                self.enter_long_position(symbol, candidate)
    
    def enter_long_position(self, symbol, candidate_data):
        """Enter a long position with risk management"""
        if self.portfolio[symbol].invested:
            return
            
        # Calculate position size
        current_price = self.securities[symbol].price
        portfolio_value = self.portfolio.total_portfolio_value
        position_value = portfolio_value * self.position_size
        shares_to_buy = int(position_value / current_price)
        
        if shares_to_buy <= 0:
            return
        
        # Place market order
        self.market_order(symbol, shares_to_buy)
        
        # Record entry price for risk management
        self.position_entry_prices[symbol] = {
            'entry_price': current_price,
            'entry_time': self.time,
            'stop_loss': current_price * (1 - self.stop_loss_percent),
            'profit_target': current_price * (1 + self.profit_target_percent),
            'momentum_data': candidate_data
        }
        
        self.log(f"LONG {symbol} @ {current_price:,.2f} | Score: {candidate_data['score']} | "
                f"RelVol: {candidate_data['relative_volume']:.1f}x | "
                f"Change: {candidate_data['price_change']:.1%}")
    
    def on_data(self, data):
        """Main data handling function"""
        # Check for risk management on existing positions
        positions_to_close = []
        
        for symbol in list(self.position_entry_prices.keys()):
            if not self.portfolio[symbol].invested:
                if symbol in self.position_entry_prices:
                    del self.position_entry_prices[symbol]
                continue
                
            if symbol not in data or data[symbol] is None:
                continue
                
            current_price = data[symbol].close
            entry_data = self.position_entry_prices[symbol]
            
            # Check stop loss
            if current_price <= entry_data['stop_loss']:
                positions_to_close.append((symbol, 'stop_loss', current_price))
                continue
                
            # Check profit target
            if current_price >= entry_data['profit_target']:
                positions_to_close.append((symbol, 'profit_target', current_price))
                continue
                
            # Check for momentum breakdown
            if symbol in self.momentum_indicators:
                rsi = self.momentum_indicators[symbol]['rsi'].current.value
                sma_20 = self.momentum_indicators[symbol]['sma_20'].current.value
                
                # Exit if momentum breaks down
                if rsi < 30 or current_price < sma_20 * 0.95:
                    positions_to_close.append((symbol, 'momentum_breakdown', current_price))
        
        # Close flagged positions
        for symbol, reason, price in positions_to_close:
            self.close_position(symbol, reason, price)
    
    def close_position(self, symbol, reason, current_price):
        """Close a position and log the trade"""
        if not self.portfolio[symbol].invested:
            return
            
        # Close the position
        self.liquidate(symbol)
        
        # Calculate P&L
        if symbol in self.position_entry_prices:
            entry_price = self.position_entry_prices[symbol]['entry_price']
            pnl_percent = (current_price - entry_price) / entry_price
            
            self.log(f"CLOSE {symbol} @ {current_price:,.2f} | Reason: {reason} | "
                    f"P&L: {pnl_percent:.1%} | Entry: {entry_price:,.2f}")
            
            del self.position_entry_prices[symbol]
    
    def close_positions_eod(self):
        """Close all positions before market close"""
        for symbol in list(self.position_entry_prices.keys()):
            if self.portfolio[symbol].invested:
                current_price = self.securities[symbol].price
                self.close_position(symbol, 'end_of_day', current_price)
    
    def on_order_event(self, order_event):
        """Handle order events"""
        if order_event.status == OrderStatus.FILLED:
            symbol = order_event.symbol
            if order_event.direction == OrderDirection.BUY:
                self.log(f"FILLED BUY {symbol}: {order_event.quantity} shares @ {order_event.fill_price:,.2f}")
            else:
                self.log(f"FILLED SELL {symbol}: {order_event.quantity} shares @ {order_event.fill_price:,.2f}")
