from AlgorithmImports import *
import numpy as np
from datetime import timedelta

class CandlestickStrategyAlgorithm(QCAlgorithm):
    
    def Initialize(self):
        # Backtest period
        self.SetStartDate(2010, 1, 1)
        self.SetEndDate(2025, 10, 1)
        self.SetCash(100000)
        
        # Add SPY with daily resolution
        self.spy = self.AddEquity("SPY", Resolution.Daily).Symbol
        
        # Initialize indicators (no Resolution parameter needed)
        self.atr = self.ATR(self.spy, 14)
        self.sma50 = self.SMA(self.spy, 50)
        self.sma200 = self.SMA(self.spy, 200)
        
        # Volume tracking
        self.volume_window = RollingWindow[float](20)
        
        # Pattern detection variables
        self.prev_bar = None
        self.prev2_bar = None
        
        # Trade tracking
        self.entry_price = 0
        self.stop_loss = 0
        self.take_profit = 0
        self.pattern_type = None
        self.trade_log = []
        
        # Performance tracking
        self.winning_trades = 0
        self.losing_trades = 0
        self.total_profit = 0
        self.total_loss = 0
        
        self.SetWarmUp(timedelta(days=250))
        
    def OnData(self, data):
        if self.IsWarmingUp:
            return
            
        if not data.Bars.ContainsKey(self.spy):
            return
            
        bar = data.Bars[self.spy]
        
        # Update volume window
        self.volume_window.Add(bar.Volume)
        
        # Update bar history
        if self.prev_bar is not None:
            self.prev2_bar = self.prev_bar
        self.prev_bar = bar
        
        if self.prev2_bar is None or not self.atr.IsReady:
            return
        
        # Check for exit conditions first
        if self.Portfolio[self.spy].Invested:
            self.CheckExit(bar)
            return
        
        # Detect candlestick patterns
        pattern = self.DetectPattern(bar)
        
        if pattern is not None:
            direction, pattern_name, confidence = pattern
            
            # Check trend filter
            if not self.sma50.IsReady or not self.sma200.IsReady:
                return
                
            uptrend = self.sma50.Current.Value > self.sma200.Current.Value
            downtrend = self.sma50.Current.Value < self.sma200.Current.Value
            
            # Volume confirmation
            volume_confirmed = True
            if self.volume_window.IsReady:
                avg_volume = sum([self.volume_window[i] for i in range(self.volume_window.Count)]) / self.volume_window.Count
                volume_confirmed = bar.Volume > avg_volume * 1.2
            
            # Long entry
            if direction == 1 and uptrend and volume_confirmed:
                size = self.CalculatePositionSize(confidence)
                if size > 0:
                    self.SetHoldings(self.spy, size)
                    self.entry_price = bar.Close
                    self.pattern_type = pattern_name
                    self.SetStopLoss(pattern_name, bar, direction)
                    self.Log(f"LONG {pattern_name}: Entry={self.entry_price:.2f}, Size={size:.2%}, SL={self.stop_loss:.2f}, TP={self.take_profit:.2f}")
            
            # Short entry
            elif direction == -1 and downtrend:
                size = self.CalculatePositionSize(confidence)
                if size > 0:
                    self.SetHoldings(self.spy, -size)
                    self.entry_price = bar.Close
                    self.pattern_type = pattern_name
                    self.SetStopLoss(pattern_name, bar, direction)
                    self.Log(f"SHORT {pattern_name}: Entry={self.entry_price:.2f}, Size={size:.2%}, SL={self.stop_loss:.2f}, TP={self.take_profit:.2f}")
    
    def DetectPattern(self, bar):
        """Detect candlestick patterns. Returns (direction, name, confidence) or None"""
        
        # Get previous bars
        curr = bar
        prev = self.prev_bar
        prev2 = self.prev2_bar
        
        # Calculate body sizes
        curr_body = abs(curr.Close - curr.Open)
        prev_body = abs(prev.Close - prev.Open)
        
        # Avoid division by zero
        if curr_body == 0:
            curr_body = 0.0001
        if prev_body == 0:
            prev_body = 0.0001
        
        # Bullish Engulfing
        if (prev.Close < prev.Open and  # prev bearish
            curr.Close > curr.Open and  # curr bullish
            curr.Open < prev.Close and  # curr opens below prev close
            curr.Close > prev.Open and  # curr closes above prev open
            curr_body > prev_body * 1.2):  # engulfing
            confidence = min(curr_body / prev_body, 2.0) / 2.0
            return (1, "bullish_engulfing", confidence)
        
        # Hammer
        lower_shadow = curr.Open - curr.Low if curr.Close > curr.Open else curr.Close - curr.Low
        upper_shadow = curr.High - curr.Close if curr.Close > curr.Open else curr.High - curr.Open
        if (lower_shadow > curr_body * 2 and  # long lower shadow
            upper_shadow < curr_body * 0.3 and  # small upper shadow
            curr_body > 0):  # has a body
            confidence = min(lower_shadow / curr_body, 3.0) / 3.0
            return (1, "hammer", confidence)
        
        # Morning Star (3-candle pattern)
        if prev2 is not None:
            prev2_body = abs(prev2.Close - prev2.Open)
            if prev2_body == 0:
                prev2_body = 0.0001
            if (prev2.Close < prev2.Open and  # first candle bearish
                prev_body < prev2_body * 0.3 and  # small middle candle
                curr.Close > curr.Open and  # third candle bullish
                curr.Close > (prev2.Open + prev2.Close) / 2):  # closes above midpoint
                confidence = 0.7
                return (1, "morning_star", confidence)
        
        # Bearish Engulfing
        if (prev.Close > prev.Open and  # prev bullish
            curr.Close < curr.Open and  # curr bearish
            curr.Open > prev.Close and  # curr opens above prev close
            curr.Close < prev.Open and  # curr closes below prev open
            curr_body > prev_body * 1.2):  # engulfing
            confidence = min(curr_body / prev_body, 2.0) / 2.0
            return (-1, "bearish_engulfing", confidence)
        
        # Shooting Star
        upper_shadow = curr.High - curr.Open if curr.Close < curr.Open else curr.High - curr.Close
        lower_shadow = curr.Close - curr.Low if curr.Close < curr.Open else curr.Open - curr.Low
        if (upper_shadow > curr_body * 2 and  # long upper shadow
            lower_shadow < curr_body * 0.3 and  # small lower shadow
            curr_body > 0):  # has a body
            confidence = min(upper_shadow / curr_body, 3.0) / 3.0
            return (-1, "shooting_star", confidence)
        
        # Evening Star (3-candle pattern)
        if prev2 is not None:
            prev2_body = abs(prev2.Close - prev2.Open)
            if prev2_body == 0:
                prev2_body = 0.0001
            if (prev2.Close > prev2.Open and  # first candle bullish
                prev_body < prev2_body * 0.3 and  # small middle candle
                curr.Close < curr.Open and  # third candle bearish
                curr.Close < (prev2.Open + prev2.Close) / 2):  # closes below midpoint
                confidence = 0.7
                return (-1, "evening_star", confidence)
        
        return None
    
    def CalculatePositionSize(self, confidence):
        """Calculate position size: 10% base scaled by confidence"""
        base_size = 0.10
        return base_size * confidence
    
    def SetStopLoss(self, pattern, bar, direction):
        """Set pattern-specific stop loss and take profit"""
        atr_value = self.atr.Current.Value
        
        # Pattern-specific risk/reward ratios
        if pattern in ["bullish_engulfing", "bearish_engulfing"]:
            sl_mult = 2.0
            tp_mult = 3.0
        elif pattern in ["hammer", "shooting_star"]:
            sl_mult = 1.5
            tp_mult = 2.5
        elif pattern in ["morning_star", "evening_star"]:
            sl_mult = 2.5
            tp_mult = 4.0
        else:
            sl_mult = 2.0
            tp_mult = 3.0
        
        if direction == 1:  # Long
            self.stop_loss = bar.Close - sl_mult * atr_value
            self.take_profit = bar.Close + tp_mult * atr_value
        else:  # Short
            self.stop_loss = bar.Close + sl_mult * atr_value
            self.take_profit = bar.Close - tp_mult * atr_value
    
    def CheckExit(self, bar):
        """Check exit conditions (stop loss or take profit)"""
        position = self.Portfolio[self.spy]
        
        if position.IsLong:
            if bar.Low <= self.stop_loss:
                pnl = (self.stop_loss - self.entry_price) / self.entry_price
                self.RecordTrade("STOP_LOSS", pnl)
                self.Liquidate(self.spy)
                self.Log(f"EXIT LONG @ SL: {self.stop_loss:.2f}, PnL: {pnl:.2%}")
            elif bar.High >= self.take_profit:
                pnl = (self.take_profit - self.entry_price) / self.entry_price
                self.RecordTrade("TAKE_PROFIT", pnl)
                self.Liquidate(self.spy)
                self.Log(f"EXIT LONG @ TP: {self.take_profit:.2f}, PnL: {pnl:.2%}")
        
        elif position.IsShort:
            if bar.High >= self.stop_loss:
                pnl = (self.entry_price - self.stop_loss) / self.entry_price
                self.RecordTrade("STOP_LOSS", pnl)
                self.Liquidate(self.spy)
                self.Log(f"EXIT SHORT @ SL: {self.stop_loss:.2f}, PnL: {pnl:.2%}")
            elif bar.Low <= self.take_profit:
                pnl = (self.entry_price - self.take_profit) / self.entry_price
                self.RecordTrade("TAKE_PROFIT", pnl)
                self.Liquidate(self.spy)
                self.Log(f"EXIT SHORT @ TP: {self.take_profit:.2f}, PnL: {pnl:.2%}")
    
    def RecordTrade(self, exit_type, pnl):
        """Record trade for statistics"""
        trade = {
            'time': self.Time,
            'pattern': self.pattern_type,
            'entry': self.entry_price,
            'exit_type': exit_type,
            'pnl': pnl
        }
        self.trade_log.append(trade)
        
        if pnl > 0:
            self.winning_trades += 1
            self.total_profit += pnl
        else:
            self.losing_trades += 1
            self.total_loss += abs(pnl)
    
    def OnEndOfAlgorithm(self):
        """Log final statistics"""
        total_trades = self.winning_trades + self.losing_trades
        win_rate = self.winning_trades / total_trades if total_trades > 0 else 0
        profit_factor = self.total_profit / self.total_loss if self.total_loss > 0 else 0
        
        self.Log(f"\n{'='*50}")
        self.Log(f"BACKTEST RESULTS")
        self.Log(f"{'='*50}")
        self.Log(f"Total Trades: {total_trades}")
        self.Log(f"Winning Trades: {self.winning_trades}")
        self.Log(f"Losing Trades: {self.losing_trades}")
        self.Log(f"Win Rate: {win_rate:.2%}")
        self.Log(f"Profit Factor: {profit_factor:.2f}")
        self.Log(f"\nLast 10 Trades:")
        for trade in self.trade_log[-10:]:
            self.Log(f"{trade['time']}: {trade['pattern']} | Entry: {trade['entry']:.2f} | Exit: {trade['exit_type']} | PnL: {trade['pnl']:.2%}")
        self.Log(f"{'='*50}\n")
