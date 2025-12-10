# Scanner Data Processor
# Processes the scanner CSV files and extracts ranking information

from AlgorithmImports import *
import numpy as np
import pandas as pd
from collections import defaultdict, deque
import re

class ScannerDataProcessor:
    """Processes scanner data files and extracts stock ranking information"""
    
    def __init__(self):
        self.historical_scans = deque(maxlen=1000)  # Keep last 1000 scans
        self.stock_histories = defaultdict(lambda: deque(maxlen=200))  # Per-stock history
        self.last_scan_time = None
        self.scan_frequency = 30  # seconds between scans
        
    def process_scanner_file(self, file_content):
        """Process a scanner CSV file and extract ranking data"""
        try:
            # Parse CSV content
            lines = file_content.strip().split('\n')
            if len(lines) < 2:
                return None
            
            # Extract header and data
            header = lines[0].split(',')
            data_rows = [line.split(',') for line in lines[1:]]
            
            # Process each scan (row)
            processed_scans = []
            for row in data_rows:
                if len(row) >= len(header):
                    scan_data = self.parse_scan_row(header, row)
                    if scan_data:
                        processed_scans.append(scan_data)
                        self.historical_scans.append(scan_data)
            
            return processed_scans
            
        except Exception as e:
            return None
    
    def parse_scan_row(self, header, row):
        """Parse a single scan row from the CSV"""
        try:
            # Extract timestamp (first column)
            timestamp_str = row[0] if row else None
            if not timestamp_str:
                return None
            
            scan_data = {
                'timestamp': timestamp_str,
                'rankings': {},
                'active_stocks': []
            }
            
            # Process ranking columns (columns 1-50 typically contain stock rankings)
            for i, column_name in enumerate(header[1:], 1):
                if i < len(row) and row[i]:
                    stock_info = self.parse_stock_column(column_name, row[i], i-1)
                    if stock_info:
                        ticker = stock_info['ticker']
                        scan_data['rankings'][ticker] = {
                            'position': stock_info['position'],
                            'ticker': ticker,
                            'column_index': i-1
                        }
                        scan_data['active_stocks'].append(ticker)
            
            return scan_data
            
        except Exception as e:
            return None
    
    def parse_stock_column(self, column_name, cell_value, position):
        """Parse individual stock column to extract ticker information"""
        try:
            # Column format is typically "position:TICKER_STK"
            # Cell value might be "position:TICKER_STK" or just "TICKER_STK"
            
            # Extract ticker from cell value
            ticker = None
            
            # Pattern 1: "0:NXTT_STK" format
            if ':' in cell_value and '_STK' in cell_value:
                parts = cell_value.split(':')
                if len(parts) >= 2:
                    ticker_part = parts[1].replace('_STK', '')
                    if ticker_part:
                        ticker = ticker_part
            
            # Pattern 2: Just "NXTT_STK" format
            elif '_STK' in cell_value:
                ticker = cell_value.replace('_STK', '')
            
            # Pattern 3: Extract from column name if cell_value doesn't contain ticker
            elif ':' in column_name and '_STK' in column_name:
                parts = column_name.split(':')
                if len(parts) >= 2:
                    ticker_part = parts[1].replace('_STK', '')
                    if ticker_part:
                        ticker = ticker_part
            
            if ticker and len(ticker) > 0 and ticker.isalpha():
                return {
                    'ticker': ticker.upper(),
                    'position': position,  # 0-based position in ranking
                    'raw_value': cell_value
                }
            
            return None
            
        except Exception as e:
            return None
    
    def get_stock_ranking_history(self, ticker, periods=20):
        """Get ranking history for a specific stock"""
        history = []
        
        # Look through recent scans for this ticker
        for scan in list(self.historical_scans)[-periods:]:
            if ticker in scan['rankings']:
                history.append({
                    'timestamp': scan['timestamp'],
                    'position': scan['rankings'][ticker]['position'],
                    'total_active': len(scan['active_stocks'])
                })
        
        return history
    
    def calculate_stock_features(self, ticker, current_scan):
        """Calculate features for a stock based on its ranking history"""
        try:
            # Get historical rankings
            history = self.get_stock_ranking_history(ticker, 30)
            
            if not history:
                return self.get_default_features()
            
            # Current state
            current_position = current_scan['rankings'].get(ticker, {}).get('position', 50)
            positions = [h['position'] for h in history]
            
            # Calculate features
            features = {
                'current_position': current_position,
                'historical_positions': positions,
                
                # Position changes
                'position_change_1': self.calculate_position_change(positions, 1),
                'position_change_5': self.calculate_position_change(positions, 5),
                'position_change_10': self.calculate_position_change(positions, 10),
                
                # Momentum and velocity
                'position_velocity': self.calculate_velocity(positions),
                'position_acceleration': self.calculate_acceleration(positions),
                'momentum_score': self.calculate_momentum_score(positions),
                
                # Volatility and stability
                'ranking_volatility': self.calculate_volatility(positions),
                'ranking_stability': self.calculate_stability(positions),
                'consistency_score': self.calculate_consistency(positions),
                
                # Performance metrics
                'time_in_top_10': self.calculate_time_in_top_n(positions, 10),
                'time_in_top_20': self.calculate_time_in_top_n(positions, 20),
                'best_position': min(positions) if positions else 50,
                'worst_position': max(positions) if positions else 50,
                
                # Trend analysis
                'trend_strength': self.calculate_trend_strength(positions),
                'trend_direction': self.calculate_trend_direction(positions),
                'breakout_potential': self.calculate_breakout_potential(positions),
                
                # Technical indicators adapted for rankings
                'ranking_rsi': self.calculate_ranking_rsi(positions, 14),
                'ranking_momentum_10': self.calculate_ranking_momentum(positions, 10),
                'mean_reversion_signal': self.calculate_mean_reversion(positions)
            }
            
            return features
            
        except Exception as e:
            return self.get_default_features()
    
    def calculate_position_change(self, positions, periods):
        """Calculate position change over specified periods"""
        if len(positions) >= periods + 1:
            return positions[-1] - positions[-(periods + 1)]
        return 0
    
    def calculate_velocity(self, positions):
        """Calculate velocity of position changes"""
        if len(positions) >= 3:
            changes = [positions[i] - positions[i-1] for i in range(1, min(6, len(positions)))]
            return np.mean(changes) if changes else 0
        return 0
    
    def calculate_acceleration(self, positions):
        """Calculate acceleration of position changes"""
        if len(positions) >= 4:
            velocities = []
            for i in range(2, min(6, len(positions))):
                v1 = positions[i] - positions[i-1]
                v2 = positions[i-1] - positions[i-2]
                velocities.append(v1 - v2)
            return np.mean(velocities) if velocities else 0
        return 0
    
    def calculate_momentum_score(self, positions):
        """Calculate overall momentum score"""
        if len(positions) >= 10:
            recent = np.mean(positions[-5:])
            earlier = np.mean(positions[-10:-5])
            if earlier != 0:
                return (earlier - recent) / earlier  # Positive = improving (lower position numbers)
        return 0
    
    def calculate_volatility(self, positions):
        """Calculate ranking volatility"""
        if len(positions) >= 5:
            return np.std(positions)
        return 0
    
    def calculate_stability(self, positions):
        """Calculate ranking stability (inverse of volatility)"""
        volatility = self.calculate_volatility(positions)
        return 1 / (1 + volatility) if volatility >= 0 else 0.5
    
    def calculate_consistency(self, positions):
        """Calculate consistency of rankings"""
        if len(positions) >= 5:
            # Coefficient of variation
            mean_pos = np.mean(positions)
            std_pos = np.std(positions)
            return 1 - (std_pos / mean_pos) if mean_pos > 0 else 0
        return 0.5
    
    def calculate_time_in_top_n(self, positions, n):
        """Calculate percentage of time spent in top N positions"""
        if positions:
            top_n_count = sum(1 for pos in positions if pos < n)
            return top_n_count / len(positions)
        return 0
    
    def calculate_trend_strength(self, positions):
        """Calculate trend strength using linear regression"""
        if len(positions) >= 10:
            x = np.arange(len(positions))
            y = np.array(positions)
            
            # Linear regression
            try:
                slope, intercept = np.polyfit(x, y, 1)
                r_squared = np.corrcoef(x, y)[0, 1] ** 2
                return abs(slope) * r_squared  # Strength weighted by fit quality
            except:
                return 0
        return 0
    
    def calculate_trend_direction(self, positions):
        """Calculate trend direction (-1 = worsening, +1 = improving)"""
        if len(positions) >= 5:
            x = np.arange(len(positions))
            y = np.array(positions)
            
            try:
                slope, _ = np.polyfit(x, y, 1)
                return -1 if slope > 0 else 1  # Negative slope = improving rankings
            except:
                return 0
        return 0
    
    def calculate_breakout_potential(self, positions):
        """Calculate potential for ranking breakout"""
        if len(positions) >= 10:
            current = positions[-1]
            recent_avg = np.mean(positions[-5:])
            historical_avg = np.mean(positions[:-5])
            
            # Check for compression followed by movement
            recent_volatility = np.std(positions[-5:])
            historical_volatility = np.std(positions[:-5])
            
            if recent_volatility < historical_volatility * 0.7:  # Compression
                if current < recent_avg:  # Starting to improve
                    return 1.0
        return 0
    
    def calculate_ranking_rsi(self, positions, periods=14):
        """Calculate RSI adapted for rankings (lower ranking = better)"""
        if len(positions) < periods + 1:
            return 50  # Neutral
        
        # Calculate changes (inverted for rankings)
        changes = [positions[i-1] - positions[i] for i in range(1, len(positions))]
        
        if len(changes) < periods:
            return 50
        
        gains = [max(0, change) for change in changes[-periods:]]
        losses = [max(0, -change) for change in changes[-periods:]]
        
        avg_gain = np.mean(gains) if gains else 0
        avg_loss = np.mean(losses) if losses else 0
        
        if avg_loss == 0:
            return 100
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def calculate_ranking_momentum(self, positions, periods=10):
        """Calculate momentum indicator for rankings"""
        if len(positions) >= periods:
            current = positions[-1]
            past = positions[-periods]
            return (past - current) / past if past != 0 else 0  # Positive = improving
        return 0
    
    def calculate_mean_reversion(self, positions):
        """Calculate mean reversion signal"""
        if len(positions) >= 10:
            current = positions[-1]
            mean = np.mean(positions)
            std = np.std(positions)
            
            if std > 0:
                z_score = (current - mean) / std
                return -z_score  # Negative z-score suggests reversion up (better ranking)
        return 0
    
    def get_default_features(self):
        """Return default features for new stocks"""
        return {
            'current_position': 25,
            'historical_positions': [25] * 10,
            'position_change_1': 0,
            'position_change_5': 0,
            'position_change_10': 0,
            'position_velocity': 0,
            'position_acceleration': 0,
            'momentum_score': 0,
            'ranking_volatility': 0,
            'ranking_stability': 0.5,
            'consistency_score': 0.5,
            'time_in_top_10': 0,
            'time_in_top_20': 0,
            'best_position': 25,
            'worst_position': 25,
            'trend_strength': 0,
            'trend_direction': 0,
            'breakout_potential': 0,
            'ranking_rsi': 50,
            'ranking_momentum_10': 0,
            'mean_reversion_signal': 0
        }
    
    def get_market_context_features(self, current_scan):
        """Calculate market-wide context features"""
        try:
            active_stocks = current_scan.get('active_stocks', [])
            rankings = current_scan.get('rankings', {})
            
            if not rankings:
                return self.get_default_market_features()
            
            # Position statistics
            positions = [r['position'] for r in rankings.values()]
            
            features = {
                'total_active_stocks': len(active_stocks),
                'avg_position': np.mean(positions) if positions else 25,
                'position_std': np.std(positions) if positions else 0,
                'min_position': min(positions) if positions else 1,
                'max_position': max(positions) if positions else 50,
                
                # Market concentration
                'top_10_concentration': len([p for p in positions if p < 10]) / len(positions) if positions else 0,
                'position_range': (max(positions) - min(positions)) if positions else 0,
                
                # Volatility regime
                'market_volatility_regime': self.classify_volatility_regime(positions),
                'dispersion_score': self.calculate_dispersion_score(positions)
            }
            
            return features
            
        except Exception as e:
            return self.get_default_market_features()
    
    def get_default_market_features(self):
        """Default market context features"""
        return {
            'total_active_stocks': 50,
            'avg_position': 25,
            'position_std': 10,
            'min_position': 1,
            'max_position': 50,
            'top_10_concentration': 0.2,
            'position_range': 49,
            'market_volatility_regime': 'medium',
            'dispersion_score': 0.5
        }
    
    def classify_volatility_regime(self, positions):
        """Classify market volatility regime"""
        if not positions:
            return 'medium'
        
        std_dev = np.std(positions)
        
        if std_dev < 5:
            return 'low'
        elif std_dev > 15:
            return 'high'
        else:
            return 'medium'
    
    def calculate_dispersion_score(self, positions):
        """Calculate position dispersion score"""
        if not positions:
            return 0.5
        
        range_val = max(positions) - min(positions)
        max_possible_range = 49  # Assuming positions 1-50
        
        return range_val / max_possible_range if max_possible_range > 0 else 0
    
    def simulate_real_scanner_data(self, algorithm, target_tickers):
        """Simulate scanner data based on current market conditions"""
        """This method simulates what a real scanner file would contain"""
        try:
            current_time = algorithm.Time
            
            scanner_data = {
                'timestamp': current_time.strftime('%Y%m%d %H:%M:%S.%f')[:-3],
                'rankings': {},
                'active_stocks': []
            }
            
            # Simulate rankings based on actual market data
            rankings = []
            
            for ticker in target_tickers:
                try:
                    if ticker in algorithm.ticker_agents:
                        symbol = algorithm.ticker_agents[ticker]['symbol']
                        
                        if algorithm.Securities[symbol].HasData:
                            # Calculate ranking factors
                            daily_return = algorithm.get_daily_return(symbol)
                            volume = algorithm.Securities[symbol].Volume
                            avg_volume = algorithm.get_average_volume(symbol, 10)
                            
                            volume_factor = volume / avg_volume if avg_volume > 0 else 1
                            
                            # Create ranking score (lower = better)
                            ranking_score = (
                                (1 - daily_return) * 30 +  # Price performance weight
                                (1 / max(volume_factor, 0.1)) * 10 +  # Volume factor weight  
                                np.random.normal(0, 2)  # Random noise
                            )
                            
                            rankings.append({
                                'ticker': ticker,
                                'score': ranking_score,
                                'daily_return': daily_return,
                                'volume_factor': volume_factor
                            })
                            
                except Exception as e:
                    continue
            
            # Sort by ranking score and assign positions
            rankings.sort(key=lambda x: x['score'])
            
            for i, ranking in enumerate(rankings[:50]):  # Top 50
                ticker = ranking['ticker']
                scanner_data['rankings'][ticker] = {
                    'position': i,
                    'ticker': ticker,
                    'daily_return': ranking['daily_return'],
                    'volume_factor': ranking['volume_factor']
                }
                scanner_data['active_stocks'].append(ticker)
            
            return scanner_data
            
        except Exception as e:
            algorithm.Debug(f"Error simulating scanner data: {e}")
            return None
