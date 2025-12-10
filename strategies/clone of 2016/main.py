# VIX Contango Systematic Harvesting Strategy
# QuantConnect Implementation
# Based on PRD specifications

from AlgorithmImports import *
import numpy as np
from datetime import datetime, timedelta

class VIXContangoHarvestingAlgorithm(QCAlgorithm):
    """
    VIX Contango Systematic Harvesting Strategy
    Exploits contango structure in VIX futures markets
    """
    
    def Initialize(self):
        """Initialize algorithm settings and data"""
        # Set start and end dates for backtest
        self.SetStartDate(2010, 1, 1)
        self.SetEndDate(2025, 10, 1)
        self.SetCash(1000000)  # $1M starting capital
        
        # Set project name
        self.ProjectName = "VIX Contango Systematic Harvesting"
        
        # Add VIX index data
        self.vix_symbol = self.AddIndex("VIX", Resolution.Daily).Symbol
        
        # Note: VIX futures are not directly available in QuantConnect free tier
        # For demonstration, we'll use VXX (VIX ETF) as proxy
        self.vxx = self.AddEquity("VXX", Resolution.Daily).Symbol
        
        # Initialize strategy components
        self.analyzer = VIXContangoAnalyzer()
        self.signal_generator = None
        self.position_manager = None
        self.risk_manager = None
        
        # Strategy parameters
        self.config = {
            'min_contango_threshold': 0.05,  # 5% minimum contango
            'max_vix_level': 30,
            'min_roll_yield': 0.20,  # 20% annualized
            'base_allocation': 0.20,  # 20% of capital
            'max_position_size': 0.30  # 30% max position
        }
        
        # Tracking variables
        self.positions = []
        self.daily_pnl = []
        
        self.Log("VIX Contango Harvesting Strategy Initialized")
        self.Log(f"Capital: ${self.Portfolio.Cash:,.0f}")
        self.Log(f"Backtest Period: {self.StartDate} to {self.EndDate}")
    
    def OnData(self, data):
        """Main data handler - called on each data point"""
        # Check if we have data for both VIX and VXX
        if not data.ContainsKey(self.vix_symbol) or not data.ContainsKey(self.vxx):
            return
        
        vix_price = data[self.vix_symbol].Close
        vxx_price = data[self.vxx].Close
        
        # Log current state
        if self.Time.day == 1:  # Log monthly
            self.Log(f"Date: {self.Time.date()}, VIX: {vix_price:.2f}, VXX: {vxx_price:.2f}")
            self.Log(f"Portfolio Value: ${self.Portfolio.TotalPortfolioValue:,.0f}")


class VIXContangoAnalyzer:
    """
    Analyzes VIX futures term structure for contango opportunities
    """
    
    def __init__(self):
        self.historical_contango_pct = 0.78  # 78% historical frequency
        self.average_contango_yield = 0.45   # 45% annualized
    
    def analyze_term_structure(self, vix_price, vxx_price):
        """
        Analyze current VIX term structure
        Note: Simplified for demonstration without direct VIX futures access
        """
        # Simplified analysis using VXX as proxy
        # VXX typically trades at premium to VIX in contango
        front_contango = (vxx_price - vix_price) / vix_price
        
        structure = {
            'spot_vix': vix_price,
            'vxx_price': vxx_price,
            'front_contango_pct': front_contango * 100,
            'is_contango': vxx_price > vix_price,
        }
        
        return structure


class VIXContangoSignalGenerator:
    """
    Generate trading signals for VIX contango harvesting
    """
    
    def __init__(self, config):
        self.config = config
        self.min_contango = config['min_contango_threshold']
        self.max_vix_level = config['max_vix_level']
        self.min_roll_yield = config['min_roll_yield']
    
    def generate_signal(self, structure):
        """
        Generate trading signal based on contango conditions
        """
        # Check entry conditions
        entry_conditions = {
            'sufficient_contango': structure['front_contango_pct'] > self.min_contango * 100,
            'low_vix_regime': structure['spot_vix'] < self.max_vix_level,
        }
        
        # Check exit conditions
        exit_conditions = {
            'backwardation': not structure['is_contango'],
            'high_vix': structure['spot_vix'] > 35,
        }
        
        # Generate signal
        if all(entry_conditions.values()):
            signal = {'action': 'SHORT', 'strength': 0.5}
        elif any(exit_conditions.values()):
            signal = {'action': 'CLOSE', 'reason': list(exit_conditions.keys())}
        else:
            signal = {'action': 'HOLD'}
        
        signal['metrics'] = structure
        return signal


class VIXContangoPositionManager:
    """
    Manage positions in VIX proxies for contango harvesting
    """
    
    def __init__(self, algorithm, capital, config):
        self.algorithm = algorithm
        self.capital = capital
        self.config = config
        self.positions = []
    
    def calculate_position_size(self, signal, vix_level):
        """
        Calculate optimal position size using volatility targeting
        """
        base_allocation = self.capital * self.config['base_allocation']
        signal_adjusted = base_allocation * signal['strength']
        
        # Volatility adjustment - scale inversely with VIX level
        vol_scalar = 20 / max(vix_level, 15)  # Avoid division by very low VIX
        vol_adjusted = signal_adjusted * min(vol_scalar, 1.5)
        
        # Cap at maximum position size
        max_position = self.capital * self.config['max_position_size']
        return min(vol_adjusted, max_position)


class VIXContangoRiskManager:
    """
    Risk management for VIX contango strategy
    """
    
    def __init__(self, risk_limits):
        self.risk_limits = risk_limits
    
    def check_risk(self, vix_level, position_value, total_value):
        """
        Monitor and manage strategy risks
        """
        risks = {
            'volatility_spike': vix_level > 40,
            'position_concentration': position_value / total_value > 0.4,
            'high_vix_regime': vix_level > 35
        }
        
        return risks
