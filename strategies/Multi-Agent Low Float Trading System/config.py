# region imports
from AlgorithmImports import *
# endregion
# Configuration and Documentation for Multi-Agent Trading System

"""
MULTI-AGENT LOW FLOAT TRADING SYSTEM
===================================

A sophisticated trading algorithm that uses multiple machine learning and 
reinforcement learning agents to generate buy/sell signals for low float, 
high volatility stocks based on scanner ranking data.

SYSTEM OVERVIEW:

Architecture Flow:
Scanner Data → Feature Engineering → Multi-Agent Signals → Signal Fusion → Risk Management → Execution

CORE COMPONENTS:
1. Scanner Data Processor (scanner_processor.py)
2. Trading Agents (agents.py) - 5 different ML/RL agents
3. Signal Fusion Engine (signal_fusion.py)
4. Risk Management (signal_fusion.py)

KEY FEATURES:
- Real-time processing of scanner ranking data
- 5 independent agents generating signals
- Dynamic weight adjustment based on performance
- Sophisticated risk management
- Confidence-based position sizing

USAGE:
1. Deploy to QuantConnect
2. Monitor real-time signals in logs
3. Adjust parameters below as needed
4. For live trading, integrate your scanner CSV files

To integrate your scanner files:
1. Upload CSV files to QuantConnect
2. Modify ProcessScannerData() to read actual files
3. Update scheduling frequency to match your data

For questions: Review code comments and QuantConnect documentation
"""

class TradingConfig:
    """Configuration parameters for the multi-agent trading system"""
    
    # ===== ALGORITHM SETTINGS =====
    INITIAL_CAPITAL = 100000
    START_DATE = (2024, 1, 1)
    END_DATE = (2025, 1, 1)
    BENCHMARK = "SPY"
    
    # ===== TARGET STOCKS =====
    # Top performing low float stocks from scanner analysis
    TARGET_TICKERS = [
        "THAR", "NEGG", "MGNC", "CPOP", "UPLD", "SBEV", 
        "MBI", "AXTI", "MMA", "LNZA", "RADX", "ATGL", 
        "ZYBT", "IONZ", "PRLD", "NVAX", "SLDP", "WOLF",
        "MVIS", "IONQ", "FUBO", "GLXY", "AREC", "ASTS"
    ]
    
    # Additional tickers from your scanner data
    EXTENDED_TICKERS = [
        "NXTT", "XFOR", "PSQH", "RSKD", "BSLK", "SPAI",
        "EU", "TNYA", "UAVS", "CGTX", "AGL", "CRML",
        "RZLV", "ETHZ", "RR", "KYIV", "FFAI", "RIME",
        "SRFM", "SSYS", "AUR", "LIDR", "WIT", "CTM",
        "MBOT", "ENLV", "HIVE", "SNGX", "CRCL", "HIMZ",
        "W", "BBY", "SOLV", "HL", "INVZ", "NXE", "GRAB",
        "PONY", "CTRI", "UA", "CLDI", "STFS"
    ]
    
    # ===== SIGNAL FUSION SETTINGS =====
    AGENT_WEIGHTS = {
        'dqn': 0.25,                # Deep Q-Network reinforcement learning
        'random_forest': 0.20,      # Ensemble decision rules
        'anomaly': 0.15,           # Anomaly detection for breakouts
        'momentum': 0.20,          # Trend following
        'mean_reversion': 0.20     # Counter-trend signals
    }
    
    # Signal fusion methods: 'weighted_ensemble', 'voting', 'auction'
    FUSION_METHOD = 'weighted_ensemble'
    
    # Weight adjustment factor for dynamic reweighting
    WEIGHT_ADJUSTMENT_FACTOR = 0.1
    
    # ===== RISK MANAGEMENT SETTINGS =====
    MAX_POSITION_SIZE = 0.15        # 15% max per position
    MAX_PORTFOLIO_EXPOSURE = 0.8    # 80% max total exposure
    MAX_CORRELATION_EXPOSURE = 0.3  # 30% max in correlated positions
    MAX_DAILY_TRADES = 50          # Max trades per day
    DAILY_PNL_LIMIT = -0.05        # Stop trading if down 5% for day
    
    # Position sizing settings
    BASE_POSITION_SIZE = 0.05       # 5% base position size
    MIN_POSITION_SIZE = 0.01       # 1% minimum
    MAX_SINGLE_POSITION = 0.15     # 15% maximum
    
    # ===== SCANNER DATA SETTINGS =====
    # Frequency of scanner data processing
    SCANNER_UPDATE_FREQUENCY_MINUTES = 1  # Process every minute
    
    # Number of historical scans to keep
    MAX_SCANNER_HISTORY = 100
    
    # Number of stocks to process per scan (for performance)
    MAX_STOCKS_PER_SCAN = 15
    
    # Scanner file format settings
    SCANNER_COLUMNS = 50  # Number of ranking positions
    EXPECTED_FILE_FORMAT = "CSV with timestamp + 50 ranking columns"
    
    # ===== AGENT SPECIFIC SETTINGS =====
    
    # DQN Agent settings
    DQN_EPSILON = 0.1              # Exploration rate
    DQN_GAMMA = 0.95               # Discount factor
    DQN_LEARNING_RATE = 0.001      # Learning rate
    DQN_MEMORY_SIZE = 2000         # Experience replay buffer size
    
    # Random Forest Agent settings
    RF_MOMENTUM_THRESHOLD = 0.05   # Momentum signal threshold
    RF_CONFIDENCE_THRESHOLD = 0.6  # Minimum confidence to act
    
    # Anomaly Detection settings
    ANOMALY_THRESHOLD = 2.0        # Standard deviations for anomaly
    ANOMALY_NORMAL_RANGES = {
        'position': (5, 40),
        'volatility': (0, 8),
        'momentum': (-0.5, 0.5),
        'volume_factor': (0.5, 3.0)
    }
    
    # Momentum Agent settings
    MOMENTUM_THRESHOLD = 0.05      # Minimum momentum to signal
    
    # Mean Reversion Agent settings
    REVERSION_THRESHOLD = 1.5      # Z-score threshold for reversion
    
    # ===== FEATURE ENGINEERING SETTINGS =====
    
    # Technical indicator periods
    RSI_PERIOD = 14
    MOMENTUM_PERIOD = 10
    VOLATILITY_PERIOD = 20
    
    # Ranking analysis periods
    SHORT_TERM_PERIOD = 5
    MEDIUM_TERM_PERIOD = 10
    LONG_TERM_PERIOD = 20
    
    # Cross-sectional analysis
    ENABLE_RELATIVE_STRENGTH = True
    ENABLE_PERCENTILE_RANKING = True
    ENABLE_SECTOR_ANALYSIS = False  # Requires sector data
    
    # ===== PERFORMANCE TRACKING =====
    
    # Performance measurement periods
    PERFORMANCE_LOOKBACK_DAYS = 30
    SIGNAL_ACCURACY_PERIOD = 50
    
    # Logging and reporting
    ENABLE_DETAILED_LOGGING = True
    LOG_SIGNAL_DETAILS = True
    LOG_AGENT_PERFORMANCE = True
    
    # ===== MARKET CONDITIONS =====
    
    # Market hours settings
    TRADING_START_TIME = (9, 30)   # 9:30 AM
    TRADING_END_TIME = (16, 0)     # 4:00 PM
    
    # Volatility regime thresholds
    LOW_VOLATILITY_THRESHOLD = 0.15
    HIGH_VOLATILITY_THRESHOLD = 0.35
    
    # Market momentum thresholds
    STRONG_MOMENTUM_THRESHOLD = 0.02
    WEAK_MOMENTUM_THRESHOLD = -0.02
    
    # ===== ADVANCED SETTINGS =====
    
    # Enable/disable specific features
    ENABLE_DQN_LEARNING = True     # Allow Q-table updates
    ENABLE_DYNAMIC_WEIGHTS = True  # Adjust agent weights based on performance
    ENABLE_CORRELATION_LIMITS = True  # Check correlation exposure
    ENABLE_TIME_OF_DAY_FACTORS = True  # Adjust for market hours
    
    # Experimental features
    ENABLE_CROSS_TICKER_SIGNALS = False  # Signals based on other tickers
    ENABLE_PORTFOLIO_OPTIMIZATION = False  # Advanced portfolio construction
    ENABLE_REGIME_DETECTION = True  # Market regime classification
    
    # ===== SAFETY SETTINGS =====
    
    # Emergency stops
    EMERGENCY_STOP_LOSS = -0.10    # Emergency stop at -10%
    MAX_DRAWDOWN_LIMIT = -0.15     # Max portfolio drawdown
    
    # Connection and data safety
    MAX_SIGNAL_AGE_MINUTES = 5     # Ignore old signals
    REQUIRE_VOLUME_CONFIRMATION = True  # Require volume for signals
    MIN_PRICE_FOR_TRADING = 1.0    # Don't trade stocks below $1
    
    # ===== SCANNER FILE INTEGRATION =====
    
    # Instructions for integrating your scanner files:
    SCANNER_INTEGRATION_INSTRUCTIONS = """
    
    TO INTEGRATE YOUR SCANNER CSV FILES:
    
    1. Upload your scanner files to QuantConnect's data directory
    
    2. Modify the ProcessScannerData() method in main.py:
       Replace the simulated data with:
       
       scanner_file_content = self.Download("path/to/your/scanner_file.csv")
       processed_scans = self.scanner_processor.process_scanner_file(scanner_file_content)
    
    3. Update the scheduling frequency to match your data updates:
       
       self.Schedule.On(
           self.DateRules.EveryDay(),
           self.TimeRules.Every(TimeSpan.FromSeconds(30)),  # 30-second updates
           self.ProcessScannerData
       )
    
    4. Your CSV format should match:
       - First column: timestamp (YYYYMMDD HH:MM:SS.fff)
       - Columns 1-50: ranking positions with format "position:TICKER_STK"
       - Each row represents one scanner update
    
    5. The system will automatically:
       - Parse stock rankings from each scan
       - Calculate technical features
       - Generate signals from all agents
       - Apply risk management
       - Execute trades
    
    """
    
    # ===== EXAMPLE CUSTOMIZATIONS =====
    
    CUSTOMIZATION_EXAMPLES = """
    
    EXAMPLE CUSTOMIZATIONS:
    
    1. To add a new agent:
       - Create class inheriting from BaseTradingAgent in agents.py
       - Implement generate_signal(features) method
       - Add to agent initialization in main.py
       - Update AGENT_WEIGHTS above
    
    2. To modify risk settings:
       - Adjust MAX_POSITION_SIZE for larger/smaller positions
       - Change MAX_PORTFOLIO_EXPOSURE for more/less leverage
       - Modify DAILY_PNL_LIMIT for tighter/looser risk control
    
    3. To change target stocks:
       - Update TARGET_TICKERS list with your preferred stocks
       - Add to EXTENDED_TICKERS for additional options
       - The system will automatically create agents for each
    
    4. To adjust signal sensitivity:
       - Lower CONFIDENCE_THRESHOLD for more signals
       - Adjust individual agent thresholds (momentum, anomaly, etc.)
       - Modify FUSION_METHOD for different signal combination
    
    5. To optimize for different timeframes:
       - Change SCANNER_UPDATE_FREQUENCY_MINUTES
       - Adjust technical indicator periods
       - Modify position holding logic
    
    """

# Global configuration instance
config = TradingConfig()

# Validation function
def validate_config():
    """Validate configuration settings"""
    errors = []
    
    if config.MAX_POSITION_SIZE > config.MAX_PORTFOLIO_EXPOSURE:
        errors.append("MAX_POSITION_SIZE cannot exceed MAX_PORTFOLIO_EXPOSURE")
    
    if sum(config.AGENT_WEIGHTS.values()) != 1.0:
        errors.append("Agent weights must sum to 1.0")
    
    if config.BASE_POSITION_SIZE > config.MAX_POSITION_SIZE:
        errors.append("BASE_POSITION_SIZE cannot exceed MAX_POSITION_SIZE")
    
    if config.DAILY_PNL_LIMIT > 0:
        errors.append("DAILY_PNL_LIMIT should be negative")
    
    return errors

# Run validation
validation_errors = validate_config()
if validation_errors:
    print("Configuration validation errors:")
    for error in validation_errors:
        print(f"  - {error}")
else:
    print("Configuration validation passed")

# Helper functions for configuration
def get_agent_config(agent_name):
    """Get configuration for specific agent"""
    agent_configs = {
        'dqn': {
            'epsilon': config.DQN_EPSILON,
            'gamma': config.DQN_GAMMA,
            'learning_rate': config.DQN_LEARNING_RATE,
            'memory_size': config.DQN_MEMORY_SIZE
        },
        'random_forest': {
            'momentum_threshold': config.RF_MOMENTUM_THRESHOLD,
            'confidence_threshold': config.RF_CONFIDENCE_THRESHOLD
        },
        'anomaly': {
            'threshold': config.ANOMALY_THRESHOLD,
            'normal_ranges': config.ANOMALY_NORMAL_RANGES
        },
        'momentum': {
            'threshold': config.MOMENTUM_THRESHOLD
        },
        'mean_reversion': {
            'threshold': config.REVERSION_THRESHOLD
        }
    }
    
    return agent_configs.get(agent_name, {})

def get_risk_config():
    """Get risk management configuration"""
    return {
        'max_position_size': config.MAX_POSITION_SIZE,
        'max_portfolio_exposure': config.MAX_PORTFOLIO_EXPOSURE,
        'max_correlation_exposure': config.MAX_CORRELATION_EXPOSURE,
        'max_daily_trades': config.MAX_DAILY_TRADES,
        'daily_pnl_limit': config.DAILY_PNL_LIMIT,
        'base_position_size': config.BASE_POSITION_SIZE,
        'min_position_size': config.MIN_POSITION_SIZE
    }

def get_feature_config():
    """Get feature engineering configuration"""
    return {
        'rsi_period': config.RSI_PERIOD,
        'momentum_period': config.MOMENTUM_PERIOD,
        'volatility_period': config.VOLATILITY_PERIOD,
        'short_term_period': config.SHORT_TERM_PERIOD,
        'medium_term_period': config.MEDIUM_TERM_PERIOD,
        'long_term_period': config.LONG_TERM_PERIOD
    }
