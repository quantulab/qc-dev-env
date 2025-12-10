# region imports
from AlgorithmImports import *
import json
import pandas as pd
from datetime import datetime, timedelta
# endregion

class UniverseDataManager:
    """Manages stock universe data from external sources"""
    
    def __init__(self, algorithm):
        self.algorithm = algorithm
        self.low_float_stocks = {}
        self.last_update = None
        self.update_frequency = timedelta(days=7)  # Update weekly
        
    def load_universe_from_object_store(self, file_key="low_float_universe.json"):
        """Load universe from QuantConnect Object Store"""
        try:
            # Read from Object Store
            content = self.algorithm.object_store.read(file_key)
            if content:
                data = json.loads(content)
                self.low_float_stocks = data.get('stocks', {})
                self.last_update = datetime.fromisoformat(data.get('last_update', str(datetime.now())))
                self.algorithm.log(f"Loaded {len(self.low_float_stocks)} stocks from Object Store")
                return True
            else:
                self.algorithm.log("No universe data found in Object Store")
                return False
        except Exception as e:
            self.algorithm.log(f"Error loading from Object Store: {e}")
            return False
    
    def save_universe_to_object_store(self, file_key="low_float_universe.json"):
        """Save current universe to Object Store"""
        try:
            data = {
                'stocks': self.low_float_stocks,
                'last_update': datetime.now().isoformat(),
                'metadata': {
                    'total_stocks': len(self.low_float_stocks),
                    'criteria': 'float < 20M shares, market_cap 10M-2B'
                }
            }
            content = json.dumps(data, indent=2)
            self.algorithm.object_store.save(file_key, content)
            self.algorithm.log(f"Saved {len(self.low_float_stocks)} stocks to Object Store")
            return True
        except Exception as e:
            self.algorithm.log(f"Error saving to Object Store: {e}")
            return False
    
    def create_sample_universe_data(self):
        """Create sample low float universe data for demonstration"""
        # This would typically come from external data sources
        sample_stocks = {
            'SONN': {
                'float_shares': 15000000,
                'market_cap': 50000000,
                'sector': 'Healthcare',
                'last_updated': '2024-12-01'
            },
            'CLVS': {
                'float_shares': 12000000,
                'market_cap': 75000000,
                'sector': 'Healthcare',
                'last_updated': '2024-12-01'
            },
            'ACOR': {
                'float_shares': 18000000,
                'market_cap': 85000000,
                'sector': 'Healthcare',
                'last_updated': '2024-12-01'
            },
            'XERS': {
                'float_shares': 16000000,
                'market_cap': 95000000,
                'sector': 'Healthcare',
                'last_updated': '2024-12-01'
            },
            'CDXS': {
                'float_shares': 19000000,
                'market_cap': 120000000,
                'sector': 'Healthcare',
                'last_updated': '2024-12-01'
            }
        }
        
        self.low_float_stocks = sample_stocks
        self.last_update = datetime.now()
        return sample_stocks
    
    def get_filtered_universe(self, max_float=20000000, min_market_cap=10000000, max_market_cap=2000000000):
        """Get filtered universe based on criteria"""
        filtered_stocks = []
        
        for symbol, data in self.low_float_stocks.items():
            if (data.get('float_shares', 0) <= max_float and
                min_market_cap <= data.get('market_cap', 0) <= max_market_cap):
                filtered_stocks.append(symbol)
        
        return filtered_stocks
    
    def should_update_universe(self):
        """Check if universe data needs updating"""
        if self.last_update is None:
            return True
        return datetime.now() - self.last_update > self.update_frequency
    
    def get_stock_metadata(self, symbol):
        """Get metadata for a specific stock"""
        return self.low_float_stocks.get(symbol, {})

class CustomUniverseData(PythonData):
    """Custom data class for external universe data"""
    
    def get_source(self, config, date, is_live_mode):
        """Return the source URL for the data"""
        # You can point this to your own API or data feed
        # For example: return "https://your-api.com/low-float-stocks?date=" + date.strftime("%Y%m%d")
        return SubscriptionDataSource(
            "https://raw.githubusercontent.com/example/low-float-data/main/universe.json",
            SubscriptionTransportMedium.REST
        )
    
    def reader(self, config, line, date, is_live_mode):
        """Parse the data from the source"""
        if not line:
            return None
        
        try:
            # Parse JSON data
            data = json.loads(line)
            universe_data = CustomUniverseData()
            universe_data.symbol = config.symbol
            universe_data.time = date
            universe_data.value = len(data.get('stocks', []))
            universe_data['stocks'] = data.get('stocks', {})
            return universe_data
        except:
            return None

class DatabaseUniverseProvider:
    """Example class for database connectivity (requires external setup)"""
    
    def __init__(self, algorithm, connection_string=None):
        self.algorithm = algorithm
        self.connection_string = connection_string
        
    def fetch_low_float_stocks(self):
        """Fetch low float stocks from database"""
        # Note: Direct database connections are limited in QuantConnect cloud
        # This is more suitable for local development or custom data feeds
        
        # Example SQL query structure:
        query = """
        SELECT symbol, float_shares, market_cap, sector, last_updated
        FROM stock_fundamentals 
        WHERE float_shares < 20000000 
        AND market_cap BETWEEN 10000000 AND 2000000000
        AND is_active = 1
        ORDER BY market_cap DESC
        """
        
        # In a real implementation, you would:
        # 1. Connect to your database
        # 2. Execute the query
        # 3. Return the results as a dictionary
        
        self.algorithm.log("Database connection not implemented in cloud environment")
        return {}

class CSVUniverseProvider:
    """Load universe from CSV files"""
    
    def __init__(self, algorithm):
        self.algorithm = algorithm
    
    def load_from_csv_string(self, csv_content):
        """Load universe from CSV string content"""
        try:
            from io import StringIO
            df = pd.read_csv(StringIO(csv_content))
            
            universe_dict = {}
            for _, row in df.iterrows():
                universe_dict[row['symbol']] = {
                    'float_shares': row.get('float_shares', 0),
                    'market_cap': row.get('market_cap', 0),
                    'sector': row.get('sector', 'Unknown'),
                    'last_updated': row.get('last_updated', '2024-01-01')
                }
            
            self.algorithm.log(f"Loaded {len(universe_dict)} stocks from CSV")
            return universe_dict
        except Exception as e:
            self.algorithm.log(f"Error loading CSV: {e}")
            return {}
    
    def create_sample_csv(self):
        """Create sample CSV content for testing"""
        csv_content = """
symbol,float_shares,market_cap,sector,last_updated
SONN,15000000,50000000,Healthcare,2024-12-01
CLVS,12000000,75000000,Healthcare,2024-12-01
ACOR,18000000,85000000,Healthcare,2024-12-01
XERS,16000000,95000000,Healthcare,2024-12-01
CDXS,19000000,120000000,Healthcare,2024-12-01
RXRX,14000000,180000000,Healthcare,2024-12-01
MNOV,17000000,200000000,Healthcare,2024-12-01
CGEM,13000000,155000000,Healthcare,2024-12-01
TXMD,19500000,220000000,Healthcare,2024-12-01
KOSA,15500000,190000000,Healthcare,2024-12-01
"""
        return csv_content

class APIUniverseProvider:
    """Fetch universe from external APIs"""
    
    def __init__(self, algorithm):
        self.algorithm = algorithm
        self.api_cache = {}
        self.cache_expiry = timedelta(hours=6)
    
    def fetch_from_api(self, api_url, api_key=None):
        """Fetch data from external API"""
        # Note: External API calls are limited in QuantConnect
        # This pattern is more suitable for research environment
        
        try:
            # Check cache first
            cache_key = f"{api_url}_{datetime.now().strftime('%Y%m%d%H')}"
            if cache_key in self.api_cache:
                cached_data, cached_time = self.api_cache[cache_key]
                if datetime.now() - cached_time < self.cache_expiry:
                    return cached_data
            
            # In a real implementation, you would make HTTP request here
            # For example using requests library (if available)
            # response = requests.get(api_url, headers={'Authorization': f'Bearer {api_key}'})
            # data = response.json()
            
            # For demonstration, return sample data
            sample_data = {
                'SONN': {'float_shares': 15000000, 'market_cap': 50000000},
                'CLVS': {'float_shares': 12000000, 'market_cap': 75000000}
            }
            
            # Cache the result
            self.api_cache[cache_key] = (sample_data, datetime.now())
            
            self.algorithm.log(f"Fetched universe data from API: {len(sample_data)} stocks")
            return sample_data
            
        except Exception as e:
            self.algorithm.log(f"Error fetching from API: {e}")
            return {}

class UniverseScheduler:
    """Manages scheduled universe updates"""
    
    def __init__(self, algorithm, data_manager):
        self.algorithm = algorithm
        self.data_manager = data_manager
        self.setup_scheduled_updates()
    
    def setup_scheduled_updates(self):
        """Schedule regular universe updates"""
        # Update universe weekly on Sundays
        self.algorithm.schedule.on(
            self.algorithm.date_rules.week_start(),
            self.algorithm.time_rules.at(8, 0),  # 8 AM
            self.update_universe
        )
        
        # Also update at algorithm start
        self.algorithm.schedule.on(
            self.algorithm.date_rules.on(self.algorithm.start_date),
            self.algorithm.time_rules.at(8, 0),
            self.update_universe
        )
    
    def update_universe(self):
        """Scheduled universe update function"""
        self.algorithm.log("Updating universe from external data source...")
        
        # Try to load from Object Store first
        if not self.data_manager.load_universe_from_object_store():
            # If Object Store fails, create sample data and save it
            self.data_manager.create_sample_universe_data()
            self.data_manager.save_universe_to_object_store()
        
        # Get filtered universe
        universe_symbols = self.data_manager.get_filtered_universe()
        self.algorithm.log(f"Updated universe: {len(universe_symbols)} stocks")
        
        return universe_symbols
