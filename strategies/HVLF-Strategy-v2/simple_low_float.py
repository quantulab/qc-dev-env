# region imports
from AlgorithmImports import *
# endregion

class SimpleLowFloatAlgorithm(QCAlgorithm):
    """Beginner-friendly version of the low float trading strategy"""
    
    def initialize(self):
        # Basic setup
        self.set_start_date(2023, 1, 1)
        self.set_cash(50000)  # Start with smaller capital
        
        # Simple parameters
        self.max_positions = 3  # Keep it simple with fewer positions
        self.position_size = 0.2  # 20% per position
        self.stop_loss = 0.05  # 5% stop loss
        self.profit_target = 0.15  # 15% profit target
        
        # Manually add some known low float stocks for simplicity
        # In practice, you'd use universe selection
        self.symbols = [
            self.add_equity("SONN", Resolution.MINUTE).symbol,
            self.add_equity("CLVS", Resolution.MINUTE).symbol,
            self.add_equity("ACOR", Resolution.MINUTE).symbol,
        ]
        
        # Simple indicators - Fixed initialization
        self.rsi_indicators = {}
        self.sma_indicators = {}
        self.entry_prices = {}
        
        for symbol in self.symbols:
            # Create and register indicators properly
            self.rsi_indicators[symbol] = RelativeStrengthIndex(14)
            self.sma_indicators[symbol] = SimpleMovingAverage(20)
            
            # Register indicators with the algorithm
            self.register_indicator(symbol, self.rsi_indicators[symbol], Resolution.MINUTE)
            self.register_indicator(symbol, self.sma_indicators[symbol], Resolution.MINUTE)
        
        # Schedule daily scan - Simplified scheduling
        self.schedule.on(self.date_rules.every_day(), 
                        self.time_rules.before_market_close(minutes=60), 
                        self.daily_scan)
        
        # Schedule end of day close
        self.schedule.on(self.date_rules.every_day(), 
                        self.time_rules.before_market_close(minutes=15), 
                        self.close_all_positions)
    
    def daily_scan(self):
        """Simple daily momentum scan"""
        for symbol in self.symbols:
            # Skip if already invested
            if self.portfolio[symbol].invested:
                continue
                
            # Skip if we're at max positions
            if len([s for s in self.symbols if self.portfolio[s].invested]) >= self.max_positions:
                continue
            
            # Get current data
            current_price = self.securities[symbol].price
            current_volume = self.securities[symbol].volume
            
            if current_price == 0 or not self.rsi_indicators[symbol].is_ready:
                continue
            
            # Simple momentum check
            rsi_value = self.rsi_indicators[symbol].current.value
            sma_value = self.sma_indicators[symbol].current.value
            
            # Get price change from yesterday
            history = self.history(symbol, 2, Resolution.DAILY)
            if not history.empty and len(history) >= 2:
                yesterday_close = history['close'].iloc[-2]
                price_change = (current_price - yesterday_close) / yesterday_close
            else:
                price_change = 0
            
            # Simple entry conditions:
            # 1. Price is above 20-day SMA
            # 2. RSI is between 50-80 (momentum but not overbought)
            # 3. Price is up at least 3% from yesterday
            # 4. Volume is above average (simple check)
            
            if (current_price > sma_value and 
                50 < rsi_value < 80 and
                price_change > 0.03 and
                current_volume > 100000):  # Basic volume filter
                
                self.enter_position(symbol, current_price)
    
    def enter_position(self, symbol, current_price):
        """Enter a simple long position"""
        # Calculate position size
        portfolio_value = self.portfolio.total_portfolio_value
        position_value = portfolio_value * self.position_size
        shares = int(position_value / current_price)
        
        if shares > 0:
            # Buy the stock
            self.market_order(symbol, shares)
            
            # Record entry for risk management
            self.entry_prices[symbol] = {
                'price': current_price,
                'stop_loss': current_price * (1 - self.stop_loss),
                'profit_target': current_price * (1 + self.profit_target)
            }
            
            self.log(f"BUY {symbol} @ ${current_price:.2f}")
    
    def on_data(self, data):
        """Check for exit conditions"""
        for symbol in list(self.entry_prices.keys()):
            if not self.portfolio[symbol].invested:
                # Position was closed, remove from tracking
                del self.entry_prices[symbol]
                continue
            
            if symbol not in data:
                continue
                
            current_price = data[symbol].close
            entry_data = self.entry_prices[symbol]
            
            # Check stop loss
            if current_price <= entry_data['stop_loss']:
                self.liquidate(symbol)
                self.log(f"STOP LOSS {symbol} @ ${current_price:.2f}")
                del self.entry_prices[symbol]
                
            # Check profit target
            elif current_price >= entry_data['profit_target']:
                self.liquidate(symbol)
                self.log(f"PROFIT TARGET {symbol} @ ${current_price:.2f}")
                del self.entry_prices[symbol]
    
    def close_all_positions(self):
        """Close all positions at end of day"""
        for symbol in self.symbols:
            if self.portfolio[symbol].invested:
                self.liquidate(symbol)
                if symbol in self.entry_prices:
                    del self.entry_prices[symbol]
                self.log(f"EOD CLOSE {symbol}")
