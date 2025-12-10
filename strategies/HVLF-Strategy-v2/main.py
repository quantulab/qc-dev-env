# region imports
from AlgorithmImports import *
import numpy as np
from datetime import timedelta
from universe_data_manager import UniverseDataManager, UniverseScheduler, CSVUniverseProvider
# endregion

class LowFloatHighVolatilityAlgorithm(QCAlgorithm):
    
    def initialize(self):
        # Set algorithm parameters
        self.set_start_date(2023, 1, 1)
        self.set_end_date(2025, 8, 17)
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
        
        # Initialize universe data manager
        self.universe_manager = UniverseDataManager(self)
        self.universe_scheduler = UniverseScheduler(self, self.universe_manager)
        
        # Current universe symbols (will be populated from external data)
        self.current_universe = []
        
        # Initialize universe data
        self.initialize_universe_data()
        
        # Add dynamic universe selection
        self.add_universe(self.coarse_selection_function, self.fine_selection_function)
        
        # Schedule functions
        self.schedule.on(self.date_rules.every_day(), 
                        self.time_rules.at(11, 0), 
                        self.momentum_scan)
        
        self.schedule.on(self.date_rules.every_day(), 
                        self.time_rules.at(15, 45), 
                        self.close_positions_eod)
    
    def initialize_universe_data(self):
        """Initialize universe data from external sources"""
        try:
            # Method 1: Try to load from Object Store
            if not self.universe_manager.load_universe_from_object_store():
                self.log("Object Store empty, initializing with sample data...")
                
                # Method 2: Create from CSV data (you can upload your own CSV)
                csv_provider = CSVUniverseProvider(self)
                csv_content = csv_provider.create_sample_csv()
                universe_dict = csv_provider.load_from_csv_string(csv_content)
                
                if universe_dict:
                    self.universe_manager.low_float_stocks = universe_dict
                    # Save to Object Store for future use
                    self.universe_manager.save_universe_to_object_store()
                else:
                    # Method 3: Fallback to sample data
                    self.log("CSV loading failed, using sample data...")
                    self.universe_manager.create_sample_universe_data()
                    self.universe_manager.save_universe_to_object_store()
            
            # Get the current filtered universe
            self.current_universe = self.universe_manager.get_filtered_universe()
            self.log(f"Initialized universe with {len(self.current_universe)} stocks: {self.current_universe}")
            
        except Exception as e:
            self.log(f"Error initializing universe data: {e}")
            # Fallback to minimal hardcoded universe
            self.current_universe = ['SONN', 'CLVS', 'ACOR']
            self.log(f"Using fallback universe: {self.current_universe}")
    
    def coarse_selection_function(self, coarse):
        """Coarse universe filtering - now uses external data"""
        # If we have a predefined universe from external data, filter by it first
        if self.current_universe:
            universe_symbols = [Symbol.create(symbol, SecurityType.EQUITY, Market.USA) for symbol in self.current_universe]
            
            # Filter coarse data to only include our universe stocks
            filtered_coarse = [x for x in coarse if x.symbol in universe_symbols]
            
            # Apply additional basic filters
            final_filtered = [x for x in filtered_coarse if 
                            x.has_fundamental_data and
                            x.dollar_volume > 500000 and  # Minimum liquidity (reduced for small caps)
                            x.price > 1.0 and x.price < 100.0 and  # Reasonable price range
                            x.volume > 50000]  # Minimum volume (reduced for small caps)
            
            self.log(f"Coarse filter: {len(filtered_coarse)} universe stocks, {len(final_filtered)} passed filters")
            return [x.symbol for x in final_filtered]
        else:
            # Fallback to broad filtering if no external universe available
            filtered = [x for x in coarse if 
                       x.has_fundamental_data and
                       x.dollar_volume > 1000000 and
                       x.price > 1.0 and x.price < 50.0 and
                       x.volume > self.min_volume]
            
            sorted_by_volume = sorted(filtered, key=lambda x: x.dollar_volume, reverse=True)
            return [x.symbol for x in sorted_by_volume[:100]]
    
    def fine_selection_function(self, fine):
        """Fine universe filtering - enhanced with external data validation"""
        validated_stocks = []
        
        for stock in fine:
            symbol_str = str(stock.symbol).replace(' ', '')
            
            # If we have external universe data, use it for validation
            if symbol_str in self.universe_manager.low_float_stocks:
                stock_data = self.universe_manager.get_stock_metadata(symbol_str)
                
                # Use external data for float and market cap if available
                external_float = stock_data.get('float_shares', 0)
                external_market_cap = stock_data.get('market_cap', 0)
                
                if (external_float > 0 and external_float <= self.max_float and
                    external_market_cap >= 10000000 and external_market_cap <= 2000000000):
                    validated_stocks.append(stock.symbol)
                    self.log(f"Validated {symbol_str}: Float={external_float:,}, MCap=${external_market_cap:,}")
            else:
                # Fallback to fundamental data estimation for stocks not in external data
                if not stock.market_cap:
                    continue
                    
                # Try to get shares outstanding with multiple fallbacks
                shares_outstanding = self.estimate_shares_outstanding(stock)
                if not shares_outstanding or shares_outstanding <= 0:
                    continue
                    
                estimated_float = shares_outstanding * 0.8  # Rough estimate
                
                if (estimated_float < self.max_float and
                    stock.market_cap > 10000000 and
                    stock.market_cap < 2000000000):
                    validated_stocks.append(stock.symbol)
        
        self.log(f"Fine filter: {len(validated_stocks)} stocks validated")
        return validated_stocks[:50]  # Limit to prevent too large universe
    
    def estimate_shares_outstanding(self, stock):
        """Estimate shares outstanding from fundamental data"""
        try:
            if hasattr(stock, 'shares_outstanding'):
                return stock.shares_outstanding
            elif hasattr(stock, 'equity_share_class_profile') and hasattr(stock.equity_share_class_profile, 'common_shares_outstanding'):
                return stock.equity_share_class_profile.common_shares_outstanding
            elif hasattr(stock, 'financial_statements') and hasattr(stock.financial_statements, 'balance_sheet') and hasattr(stock.financial_statements.balance_sheet, 'common_shares_outstanding'):
                return stock.financial_statements.balance_sheet.common_shares_outstanding
            elif stock.price > 0 and stock.market_cap > 0:
                return stock.market_cap / stock.price
            else:
                return None
        except:
            return None
    
    def update_universe_from_external_data(self):
        """Manually trigger universe update from external sources"""
        try:
            # Check if universe needs updating
            if self.universe_manager.should_update_universe():
                self.log("Updating universe from external sources...")
                
                # Try to reload from Object Store
                if self.universe_manager.load_universe_from_object_store():
                    new_universe = self.universe_manager.get_filtered_universe()
                    
                    if new_universe != self.current_universe:
                        self.log(f"Universe updated: {len(new_universe)} stocks")
                        self.current_universe = new_universe
                        
                        # Log new stocks
                        for symbol in new_universe:
                            metadata = self.universe_manager.get_stock_metadata(symbol)
                            self.log(f"Universe stock {symbol}: Float={metadata.get('float_shares', 'N/A'):,}, "
                                   f"MCap=${metadata.get('market_cap', 'N/A'):,}, "
                                   f"Sector={metadata.get('sector', 'N/A')}")
                    else:
                        self.log("Universe unchanged after update check")
                else:
                    self.log("Failed to update universe from external sources")
        except Exception as e:
            self.log(f"Error updating universe: {e}")
    
    def on_securities_changed(self, changes):
        """Handle universe changes with enhanced logging"""
        for security in changes.added_securities:
            symbol = security.symbol
            symbol_str = str(symbol).replace(' ', '')
            
            # Log universe addition with metadata if available
            metadata = self.universe_manager.get_stock_metadata(symbol_str)
            if metadata:
                self.log(f"Added to universe: {symbol_str} | Float: {metadata.get('float_shares', 'N/A'):,} | "
                        f"MCap: ${metadata.get('market_cap', 'N/A'):,} | Sector: {metadata.get('sector', 'N/A')}")
            else:
                self.log(f"Added to universe: {symbol_str} (no external metadata)")
            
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
            self.log(f"Removed from universe: {symbol}")
            
            if symbol in self.momentum_indicators:
                del self.momentum_indicators[symbol]
            if symbol in self.volume_indicators:
                del self.volume_indicators[symbol]
            if symbol in self.selected_stocks:
                del self.selected_stocks[symbol]
    
    def momentum_scan(self):
        """Main momentum scanning function with external data integration"""
        # Check for universe updates periodically
        if self.time.weekday() == 0 and self.time.hour == 9:  # Monday at 9 AM
            self.update_universe_from_external_data()
        
        candidates = []
        
        # Gap-up scanning
        for symbol in self.momentum_indicators.keys():
            if self.securities[symbol].holdings.quantity != 0:
                continue
                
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
        
        # Momentum scanning with enhanced logging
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
            
            # Get price change from previous day
            history = self.history(symbol, 2, Resolution.DAILY)
            if not history.empty:
                yesterday_close = history['close'].iloc[-1]
                price_change_percent = (current_price - yesterday_close) / yesterday_close
            else:
                price_change_percent = 0
            
            # Momentum scoring
            rsi = self.momentum_indicators[symbol]['rsi'].current.value
            sma_20 = self.momentum_indicators[symbol]['sma_20'].current.value
            sma_50 = self.momentum_indicators[symbol]['sma_50'].current.value
            ema_9 = self.momentum_indicators[symbol]['ema_9'].current.value
            
            momentum_score = 0
            
            # Scoring system
            if current_price > sma_20 > sma_50:
                momentum_score += 3
            elif current_price > sma_20:
                momentum_score += 1
                
            if 50 < rsi < 80:
                momentum_score += 2
            elif rsi > 80:
                momentum_score += 1
                
            if relative_volume > self.min_relative_volume:
                momentum_score += 3
            elif relative_volume > 1.5:
                momentum_score += 1
                
            if price_change_percent > self.min_price_change:
                momentum_score += 2
            elif price_change_percent > 0.02:
                momentum_score += 1
                
            if current_price > ema_9:
                momentum_score += 1
            
            if symbol in self.selected_stocks:
                momentum_score += 2  # Gap-up bonus
            
            if momentum_score >= 6:
                candidates.append({
                    'symbol': symbol,
                    'score': momentum_score,
                    'price': current_price,
                    'relative_volume': relative_volume,
                    'price_change': price_change_percent
                })
        
        # Sort and process candidates
        candidates.sort(key=lambda x: x['score'], reverse=True)
        
        for candidate in candidates[:self.max_positions]:
            symbol = candidate['symbol']
            if len(self.portfolio) < self.max_positions and not self.portfolio[symbol].invested:
                self.enter_long_position(symbol, candidate)
    
    def enter_long_position(self, symbol, candidate_data):
        """Enter a long position with enhanced logging"""
        if self.portfolio[symbol].invested:
            return
            
        current_price = self.securities[symbol].price
        portfolio_value = self.portfolio.total_portfolio_value
        position_value = portfolio_value * self.position_size
        shares_to_buy = int(position_value / current_price)
        
        if shares_to_buy <= 0:
            return
        
        # Get stock metadata for logging
        symbol_str = str(symbol).replace(' ', '')
        metadata = self.universe_manager.get_stock_metadata(symbol_str)
        
        self.market_order(symbol, shares_to_buy)
        
        self.position_entry_prices[symbol] = {
            'entry_price': current_price,
            'entry_time': self.time,
            'stop_loss': current_price * (1 - self.stop_loss_percent),
            'profit_target': current_price * (1 + self.profit_target_percent),
            'momentum_data': candidate_data
        }
        
        float_info = f"Float: {metadata.get('float_shares', 'N/A'):,}" if metadata else "Float: N/A"
        self.log(f"LONG {symbol} @ ${current_price:.2f} | Score: {candidate_data['score']} | "
                f"RelVol: {candidate_data['relative_volume']:.1f}x | "
                f"Change: {candidate_data['price_change']:.1%} | {float_info}")
    
    def on_data(self, data):
        """Main data handling function"""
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
            
            # Risk management checks
            if current_price <= entry_data['stop_loss']:
                positions_to_close.append((symbol, 'stop_loss', current_price))
                continue
                
            if current_price >= entry_data['profit_target']:
                positions_to_close.append((symbol, 'profit_target', current_price))
                continue
                
            # Momentum breakdown check
            if symbol in self.momentum_indicators:
                rsi = self.momentum_indicators[symbol]['rsi'].current.value
                sma_20 = self.momentum_indicators[symbol]['sma_20'].current.value
                
                if rsi < 30 or current_price < sma_20 * 0.95:
                    positions_to_close.append((symbol, 'momentum_breakdown', current_price))
        
        # Close flagged positions
        for symbol, reason, price in positions_to_close:
            self.close_position(symbol, reason, price)
    
    def close_position(self, symbol, reason, current_price):
        """Close a position and log the trade"""
        if not self.portfolio[symbol].invested:
            return
            
        self.liquidate(symbol)
        
        if symbol in self.position_entry_prices:
            entry_price = self.position_entry_prices[symbol]['entry_price']
            pnl_percent = (current_price - entry_price) / entry_price
            
            self.log(f"CLOSE {symbol} @ ${current_price:.2f} | Reason: {reason} | "
                    f"P&L: {pnl_percent:.1%} | Entry: ${entry_price:.2f}")
            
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
                self.log(f"FILLED BUY {symbol}: {order_event.quantity} shares @ ${order_event.fill_price:.2f}")
            else:
                self.log(f"FILLED SELL {symbol}: {order_event.quantity} shares @ ${order_event.fill_price:.2f}")
