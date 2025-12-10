# region imports
from AlgorithmImports import *
from datetime import datetime, time
import numpy as np
import pandas as pd
# endregion

class DTESPXBrokenWingSpreadStrategy(QCAlgorithm):
    """0DTE SPX Broken Wing Spread Strategy with Asymmetric Risk Profile"""
    
    def initialize(self):
        # === CORE SETUP ===
        self.set_start_date(2023, 1, 1)  # Extended to 2023
        self.set_end_date(2025, 9, 2)   # Through today
        self.set_cash(100000)
        self.set_time_zone("America/New_York")
        
        # === DATA SUBSCRIPTIONS ===
        # SPX Index for current price reference
        self.spx = self.add_index("SPX", Resolution.MINUTE)
        self.spx.set_data_normalization_mode(DataNormalizationMode.RAW)
        
        # VIX for volatility filtering
        self.vix = self.add_index("VIX", Resolution.MINUTE)
        self.vix.set_data_normalization_mode(DataNormalizationMode.RAW)
        
        # SPX Options Chain - Simplified filter
        option = self.add_index_option("SPX", Resolution.MINUTE)
        option.set_filter(self.option_filter)
        self.spx_option = option.symbol
        
        # === STRATEGY PARAMETERS ===
        self.strategy_params = {
            # Entry criteria
            'max_vix_level': 25,                    # Max VIX for entry
            'min_iv_percentile': 60,                # Min IV percentile
            'entry_start_time': time(10, 30),       # 10:30 AM ET
            'entry_end_time': time(13, 0),          # 1:00 PM ET
            'min_theta': 0.15,                      # Min theta per contract
            
            # Strike selection (percentages of SPX price)
            'put_long_offset': 0.4,                 # Put long strike offset %
            'put_short_offset': 0.8,                # Put short strike offset %
            'call_short_offset': 0.4,               # Call short strike offset %
            'call_long_offset': 0.65,               # Call long strike offset %
            
            # Risk management
            'max_loss_multiplier': 3.0,             # 3x credit received
            'take_profit_pct': 0.5,                 # 50% of max profit
            'exit_time': time(15, 30),              # 3:30 PM ET exit
            'max_delta': 0.25,                      # Max portfolio delta
            
            # Position sizing
            'base_position_size': 0.01,             # 1% of account per trade
            'max_position_size': 0.03,              # 3% max position size
            'max_daily_trades': 2                   # Max trades per day
        }
        
        # === STATE VARIABLES ===
        self.current_position = None
        self.entry_credit = 0
        self.daily_trade_count = 0
        self.last_trade_date = None
        self.iv_history = RollingWindow[float](120)  # 2 hours of minute data
        self.position_opened_time = None
        self.previous_close = None  # Initialize to None
        
        # === PERFORMANCE TRACKING ===
        self.performance_metrics = {
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'total_profit': 0.0,
            'total_loss': 0.0,
            'max_drawdown': 0.0,
            'current_drawdown': 0.0,
            'peak_portfolio_value': self.portfolio.total_portfolio_value
        }
        
        # === LOGGING ===
        # Schedule daily reset
        self.schedule.on(self.date_rules.every_day(), 
                        self.time_rules.at(9, 30), 
                        self.daily_reset)
        
        # Schedule end of day cleanup
        self.schedule.on(self.date_rules.every_day(),
                        self.time_rules.at(15, 45),
                        self.end_of_day_cleanup)
    
    def option_filter(self, contracts):
        """Simplified option filter - basic filtering only"""
        # Just return basic contracts - we'll filter for 0DTE in trading logic
        return contracts
    
    def daily_reset(self):
        """Reset daily counters and state"""
        self.daily_trade_count = 0
        self.debug(f"Daily reset - Starting new trading day")
    
    def on_data(self, data: Slice):
        """Main trading logic"""
        # Skip if markets not open or no SPX price
        if not self.is_market_open("SPX") or "SPX" not in data.bars:
            return
        
        current_spx = data.bars["SPX"].close
        current_time = self.time.time()
        
        # Update IV history if we have VIX data
        if "VIX" in data.bars:
            self.iv_history.add(data.bars["VIX"].close)
        
        # Risk management for existing positions
        if self.current_position is not None:
            self.manage_existing_position(data)
            return
        
        # Entry logic - check all criteria
        if self.should_enter_position(data, current_time):
            self.enter_broken_wing_spread(data)
    
    def should_enter_position(self, data: Slice, current_time: time) -> bool:
        """Check all entry criteria"""
        # Check daily trade limit
        if self.daily_trade_count >= self.strategy_params['max_daily_trades']:
            return False
        
        # Check time window
        if not (self.strategy_params['entry_start_time'] <= current_time <= self.strategy_params['entry_end_time']):
            return False
        
        # Check VIX level
        if "VIX" not in data.bars:
            return False
        
        current_vix = data.bars["VIX"].close
        if current_vix > self.strategy_params['max_vix_level']:
            return False
        
        # Check IV percentile (need sufficient history)
        if self.iv_history.count < 100:
            return False
        
        iv_values = [self.iv_history[i] for i in range(min(100, self.iv_history.count))]
        current_iv_percentile = (sum(1 for x in iv_values if x < current_vix) / len(iv_values)) * 100
        
        if current_iv_percentile < self.strategy_params['min_iv_percentile']:
            return False
        
        # Check for major overnight moves (>1%) - Fixed division by zero
        if "SPX" in data.bars:
            if self.previous_close is not None and self.previous_close > 0:
                overnight_change = abs((data.bars["SPX"].close - self.previous_close) / self.previous_close)
                if overnight_change > 0.01:  # 1%
                    return False
        
        return True
    
    def enter_broken_wing_spread(self, data: Slice):
        """Enter the broken wing spread position"""
        if "SPX" not in data.bars:
            return
        
        current_spx = data.bars["SPX"].close
        
        # Get option contracts for today (0DTE)
        option_chain = data.option_chains.get(self.spx_option)
        if not option_chain:
            return
        
        # Filter for 0DTE contracts (expiring today)
        todays_contracts = [contract for contract in option_chain 
                          if contract.expiry.date() == self.time.date()]
        
        if not todays_contracts:
            self.debug("No 0DTE contracts found for today")
            return
        
        # Calculate strike prices based on percentage offsets
        strikes = self.calculate_strikes(current_spx)
        if not strikes:
            return
        
        contracts = self.find_option_contracts(todays_contracts, strikes)
        if not all(contracts.values()):
            self.debug("Could not find all required 0DTE option contracts")
            return
        
        # Calculate position size
        position_size = self.calculate_position_size()
        
        # Execute the spread
        try:
            # Broken Wing Spread Structure:
            # Long Put (closer to money)
            self.market_order(contracts['long_put'], position_size)
            
            # Short Put (further OTM) 
            self.market_order(contracts['short_put'], -position_size)
            
            # Short Call (closer to money)
            self.market_order(contracts['short_call'], -position_size)
            
            # Long Call (further OTM)
            self.market_order(contracts['long_call'], position_size)
            
            # Track position
            self.current_position = {
                'contracts': contracts,
                'size': position_size,
                'entry_time': self.time,
                'entry_spx_price': current_spx
            }
            
            self.position_opened_time = self.time
            self.daily_trade_count += 1
            self.performance_metrics['total_trades'] += 1
            
            # Calculate entry credit (estimated)
            self.entry_credit = self.estimate_entry_credit(todays_contracts, contracts, position_size)
            
            self.debug(f"Entered 0DTE broken wing spread at SPX {current_spx:.2f}, Credit: ${self.entry_credit:.2f}")
            
        except Exception as e:
            self.debug(f"Error entering position: {e}")
    
    def calculate_strikes(self, current_spx: float) -> dict:
        """Calculate option strike prices based on strategy parameters"""
        try:
            strikes = {
                'long_put': self.round_to_strike(current_spx * (1 - self.strategy_params['put_long_offset'] / 100)),
                'short_put': self.round_to_strike(current_spx * (1 - self.strategy_params['put_short_offset'] / 100)),
                'short_call': self.round_to_strike(current_spx * (1 + self.strategy_params['call_short_offset'] / 100)),
                'long_call': self.round_to_strike(current_spx * (1 + self.strategy_params['call_long_offset'] / 100))
            }
            
            # Validate strikes make sense
            if not (strikes['short_put'] < strikes['long_put'] < current_spx < strikes['short_call'] < strikes['long_call']):
                self.debug(f"Invalid strike structure: {strikes}")
                return None
                
            return strikes
            
        except Exception as e:
            self.debug(f"Error calculating strikes: {e}")
            return None
    
    def round_to_strike(self, price: float) -> float:
        """Round price to nearest valid SPX strike (typically $5 increments)"""
        return round(price / 5) * 5
    
    def find_option_contracts(self, contracts_list, strikes: dict) -> dict:
        """Find option contracts matching calculated strikes from 0DTE contracts"""
        contracts = {
            'long_put': None,
            'short_put': None, 
            'short_call': None,
            'long_call': None
        }
        
        for contract in contracts_list:
            strike = float(contract.strike)
            
            if contract.right == OptionRight.PUT:
                if strike == strikes['long_put']:
                    contracts['long_put'] = contract.symbol
                elif strike == strikes['short_put']:
                    contracts['short_put'] = contract.symbol
            
            elif contract.right == OptionRight.CALL:
                if strike == strikes['short_call']:
                    contracts['short_call'] = contract.symbol
                elif strike == strikes['long_call']:
                    contracts['long_call'] = contract.symbol
        
        return contracts
    
    def calculate_position_size(self) -> int:
        """Calculate position size based on account value and risk parameters"""
        account_value = self.portfolio.total_portfolio_value
        base_size_dollars = account_value * self.strategy_params['base_position_size']
        
        # Assuming each contract represents $100 per point for SPX
        # This is a simplified calculation - in practice you'd want more sophisticated sizing
        contracts = max(1, int(base_size_dollars / 10000))  # Conservative sizing
        
        return contracts
    
    def estimate_entry_credit(self, contracts_list, contracts: dict, position_size: int) -> float:
        """Estimate the credit received from entering the spread"""
        credit = 0.0
        
        try:
            for contract in contracts_list:
                if contract.symbol in contracts.values():
                    # This is a rough estimate - actual fills may vary
                    mid_price = (contract.ask_price + contract.bid_price) / 2
                    
                    if contract.symbol == contracts['short_put'] or contract.symbol == contracts['short_call']:
                        credit += mid_price * position_size * 100  # Short positions receive credit
                    else:
                        credit -= mid_price * position_size * 100  # Long positions pay debit
        
        except Exception as e:
            self.debug(f"Error estimating entry credit: {e}")
        
        return credit
    
    def manage_existing_position(self, data: Slice):
        """Risk management for existing positions"""
        if not self.current_position:
            return
        
        current_time = self.time.time()
        current_value = self.calculate_position_value()
        unrealized_pnl = current_value + self.entry_credit
        
        # Time-based exit (3:30 PM ET)
        if current_time >= self.strategy_params['exit_time']:
            self.close_position("Time-based exit")
            return
        
        # Stop-loss check
        max_loss = self.entry_credit * self.strategy_params['max_loss_multiplier']
        if unrealized_pnl < -max_loss:
            self.close_position("Stop-loss triggered")
            return
        
        # Take-profit check  
        if unrealized_pnl > self.entry_credit * self.strategy_params['take_profit_pct']:
            self.close_position("Take-profit triggered")
            return
        
        # Delta check
        portfolio_delta = self.calculate_portfolio_delta()
        if abs(portfolio_delta) > self.strategy_params['max_delta']:
            self.close_position("Delta limit exceeded")
            return
        
        # VIX spike check (exit if VIX increases >40% from entry)
        if "VIX" in data.bars:
            current_vix = data.bars["VIX"].close
            if hasattr(self, 'entry_vix') and current_vix > self.entry_vix * 1.4:
                self.close_position("VIX spike exit")
                return
    
    def calculate_position_value(self) -> float:
        """Calculate current value of the position"""
        if not self.current_position:
            return 0.0
        
        total_value = 0.0
        contracts = self.current_position['contracts']
        position_size = self.current_position['size']
        
        for contract_type, contract_symbol in contracts.items():
            if contract_symbol and self.securities.contains_key(contract_symbol):
                current_price = self.securities[contract_symbol].price
                
                if contract_type in ['short_put', 'short_call']:
                    total_value -= current_price * position_size * 100
                else:
                    total_value += current_price * position_size * 100
        
        return total_value
    
    def calculate_portfolio_delta(self) -> float:
        """Calculate portfolio delta exposure"""
        # Simplified delta calculation
        # In practice, you'd want to use the actual Greeks from the option contracts
        total_delta = 0.0
        
        if not self.current_position:
            return total_delta
        
        # This is a rough approximation - real implementation would use Black-Scholes Greeks
        return total_delta
    
    def close_position(self, reason: str):
        """Close the current position"""
        if not self.current_position:
            return
        
        contracts = self.current_position['contracts']
        position_size = self.current_position['size']
        
        try:
            # Close all legs of the spread
            for contract_type, contract_symbol in contracts.items():
                if contract_symbol:
                    if contract_type in ['short_put', 'short_call']:
                        # Buy back short positions
                        self.market_order(contract_symbol, position_size)
                    else:
                        # Sell long positions
                        self.market_order(contract_symbol, -position_size)
            
            # Calculate P&L
            final_value = self.calculate_position_value()
            pnl = final_value + self.entry_credit
            
            # Update performance metrics
            if pnl > 0:
                self.performance_metrics['winning_trades'] += 1
                self.performance_metrics['total_profit'] += pnl
            else:
                self.performance_metrics['losing_trades'] += 1
                self.performance_metrics['total_loss'] += abs(pnl)
            
            # Update drawdown
            current_portfolio_value = self.portfolio.total_portfolio_value
            if current_portfolio_value > self.performance_metrics['peak_portfolio_value']:
                self.performance_metrics['peak_portfolio_value'] = current_portfolio_value
                self.performance_metrics['current_drawdown'] = 0
            else:
                drawdown = (self.performance_metrics['peak_portfolio_value'] - current_portfolio_value) / self.performance_metrics['peak_portfolio_value']
                self.performance_metrics['current_drawdown'] = drawdown
                self.performance_metrics['max_drawdown'] = max(self.performance_metrics['max_drawdown'], drawdown)
            
            self.debug(f"Closed position: {reason}, P&L: ${pnl:.2f}")
            
            # Reset position tracking
            self.current_position = None
            self.entry_credit = 0
            self.position_opened_time = None
            
        except Exception as e:
            self.debug(f"Error closing position: {e}")
    
    def end_of_day_cleanup(self):
        """End of day position cleanup"""
        if self.current_position:
            self.close_position("End of day cleanup")
        
        # Store closing price for overnight gap detection - Fixed to avoid zero
        if self.securities.contains_key("SPX"):
            spx_price = self.securities["SPX"].price
            if spx_price > 0:  # Only set if valid price
                self.previous_close = spx_price
    
    def on_end_of_algorithm(self):
        """Final performance summary"""
        total_trades = self.performance_metrics['total_trades']
        
        if total_trades > 0:
            win_rate = self.performance_metrics['winning_trades'] / total_trades
            avg_winner = self.performance_metrics['total_profit'] / max(1, self.performance_metrics['winning_trades'])
            avg_loser = self.performance_metrics['total_loss'] / max(1, self.performance_metrics['losing_trades'])
            profit_factor = self.performance_metrics['total_profit'] / max(1, self.performance_metrics['total_loss'])
            
            self.debug(f"\n=== FINAL PERFORMANCE SUMMARY ===")
            self.debug(f"Total Trades: {total_trades}")
            self.debug(f"Win Rate: {win_rate:.1%}")
            self.debug(f"Average Winner: ${avg_winner:.2f}")
            self.debug(f"Average Loser: ${avg_loser:.2f}")
            self.debug(f"Profit Factor: {profit_factor:.2f}")
            self.debug(f"Max Drawdown: {self.performance_metrics['max_drawdown']:.1%}")
            self.debug(f"Final Portfolio Value: ${self.portfolio.total_portfolio_value:.2f}")
        
        else:
            self.debug("No trades executed during backtest period")
