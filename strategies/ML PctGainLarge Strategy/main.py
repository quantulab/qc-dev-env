from AlgorithmImports import *
from alpha_model import PctGainLargeAlphaModel

class PctGainLargeMachineLearningAlgorithm(QCAlgorithm):
    """
    Machine Learning Algorithm to predict and trade large daily percentage gains
    Uses ensemble ML methods with volatility, momentum, and sentiment factors
    """
    
    def initialize(self):
        # Set start date, end date, and initial cash
        self.set_start_date(2022, 1, 1)
        self.set_end_date(2024, 1, 1)
        self.set_cash(100000)
        
        # Set benchmark
        self.set_benchmark("SPY")
        
        # Set brokerage model for realistic trading
        self.set_brokerage_model(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)
        
        # Universe Selection: Liquid US Equities
        self.set_universe_selection(
            FineFundamentalUniverseSelectionModel(self.select_coarse, self.select_fine)
        )
        
        # Alpha Model: Our ML-based PctGainLarge predictor
        self.set_alpha(PctGainLargeAlphaModel(
            lookback_period=30,
            prediction_threshold=0.02,  # 2% threshold for large gains
            rebalance_frequency=1
        ))
        
        # Portfolio Construction: Equal weighting with risk controls
        self.set_portfolio_construction(
            EqualWeightingPortfolioConstructionModel(
                rebalance=Resolution.DAILY,
                portfolio_bias=PortfolioBias.LONG
            )
        )
        
        # Execution: Immediate execution with market orders
        self.set_execution(ImmediateExecutionModel())
        
        # Track performance metrics
        self.prediction_accuracy = {}
        self.large_gain_predictions = []
        self.actual_large_gains = []
        
        # Schedule functions
        self.schedule.on(
            self.date_rules.every_day("SPY"),
            self.time_rules.at(9, 45),  # 15 minutes after market open
            self.log_performance
        )
        
        # Warm up period for indicators
        self.set_warm_up(50)
    
    def select_coarse(self, coarse):
        """Coarse universe selection - filter by liquidity and price"""
        # Filter stocks with price > $5 and volume > $1M daily
        filtered = [x for x in coarse if x.price > 5 and x.dollar_volume > 1000000]
        
        # Sort by dollar volume and take top 500
        sorted_by_volume = sorted(filtered, key=lambda x: x.dollar_volume, reverse=True)
        return [x.symbol for x in sorted_by_volume[:500]]
    
    def select_fine(self, fine):
        """Fine universe selection - filter by fundamental criteria"""
        # Filter by market cap and exclude financials/utilities (sectors that behave differently)
        filtered = [
            x for x in fine 
            if x.market_cap > 1000000000  # $1B+ market cap
            and x.asset_classification.morningstar_sector_code not in [
                MorningstarSectorCode.FINANCIAL_SERVICES,
                MorningstarSectorCode.UTILITIES
            ]
            and x.valuation_ratios.pe_ratio > 0  # Profitable companies
        ]
        
        # Sort by market cap and take top 100 for computational efficiency
        sorted_by_market_cap = sorted(filtered, key=lambda x: x.market_cap, reverse=True)
        return [x.symbol for x in sorted_by_market_cap[:100]]
    
    def on_data(self, data):
        """Called every time we receive data"""
        # Track actual large gains for performance measurement
        if not self.is_warming_up:
            self.track_actual_large_gains(data)
    
    def track_actual_large_gains(self, data):
        """Track which stocks actually had large gains for accuracy measurement"""
        for symbol in data.keys():
            if symbol in self.securities and self.securities[symbol].has_data:
                # Get yesterday's close
                history = self.history(symbol, 2, Resolution.DAILY)
                if len(history) >= 2:
                    yesterday_close = history.iloc[-2]['close']
                    today_close = data[symbol].close
                    daily_return = (today_close / yesterday_close - 1)
                    
                    # Record if this was actually a large gain
                    if daily_return > 0.02:  # 2% threshold
                        self.actual_large_gains.append({
                            'symbol': symbol,
                            'date': self.time,
                            'return': daily_return
                        })
    
    def log_performance(self):
        """Log performance metrics daily"""
        if len(self.actual_large_gains) > 0:
            # Calculate hit rate for predictions
            recent_predictions = [p for p in self.large_gain_predictions if (self.time - p['date']).days <= 5]
            recent_actuals = [a for a in self.actual_large_gains if (self.time - a['date']).days <= 5]
            
            if len(recent_predictions) > 0:
                hit_rate = len([p for p in recent_predictions if any(
                    a['symbol'] == p['symbol'] and abs((a['date'] - p['date']).days) <= 1 
                    for a in recent_actuals
                )]) / len(recent_predictions)
                
                self.debug(f"Recent prediction hit rate: {hit_rate:.2%}")
                self.debug(f"Predictions last 5 days: {len(recent_predictions)}")
                self.debug(f"Actual large gains last 5 days: {len(recent_actuals)}")
    
    def on_insights_generated(self, algorithm, insights):
        """Called when new insights are generated"""
        # Track predictions for performance measurement
        for insight in insights:
            if insight.direction == InsightDirection.UP:
                self.large_gain_predictions.append({
                    'symbol': insight.symbol,
                    'date': self.time,
                    'confidence': insight.confidence,
                    'magnitude': insight.magnitude
                })
                
                self.debug(f"Large gain prediction: {insight.symbol} with confidence {insight.confidence:.2%}")
