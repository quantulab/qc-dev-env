"""
Data-Driven Universe Selection Guide
Low Float High Volatility Trading Strategy

This guide explains how to use external data sources instead of hardcoded 
stock lists for universe selection.

==================================================================================
OVERVIEW
==================================================================================

The strategy now supports DYNAMIC UNIVERSE SELECTION from external data sources.
This makes the strategy:
- More maintainable
- More scalable  
- More accurate
- Easier to update

==================================================================================
SUPPORTED DATA SOURCES
==================================================================================

1. QUANTCONNECT OBJECT STORE (Recommended)
   - Cloud-based storage within QuantConnect
   - JSON and CSV format support
   - Automatic backup and versioning
   - Easy to update via API or manual upload

2. CSV FILES
   - Simple spreadsheet format
   - Easy to maintain and update
   - Can be generated from any financial data provider
   - Supports comprehensive stock metadata

3. EXTERNAL APIs
   - Real-time data from financial providers
   - Custom data feeds
   - Automatic updates
   - Professional data sources

4. DATABASE INTEGRATION
   - SQL databases (local development)
   - Custom data warehouses
   - Enterprise data sources

==================================================================================
QUICK START GUIDE
==================================================================================
"""

from AlgorithmImports import *
from universe_data_manager import UniverseDataManager, ObjectStoreManager
from universe_data_examples import UniverseDataExamples, ExternalDataIntegration

def quick_start_example_1_sample_data(algorithm):
    """
    OPTION 1: Use Sample Data (Immediate Start)
    
    The algorithm will automatically create sample data if no external data is found.
    Perfect for testing and getting started immediately.
    """
    # No additional setup needed - algorithm handles this automatically
    algorithm.log("Using automatic sample data - perfect for testing!")
    pass

def quick_start_example_2_upload_data(algorithm):
    """
    OPTION 2: Upload Your Own Data
    
    1. Prepare your universe data using the examples
    2. Upload to Object Store using ObjectStoreManager
    3. Run the algorithm
    """
    # Initialize managers
    examples = UniverseDataExamples()
    object_store_manager = ObjectStoreManager(algorithm)
    
    # Create comprehensive data
    universe_data = examples.create_comprehensive_universe_data()
    
    # Validate the data
    validated_stocks, errors = examples.validate_universe_data(universe_data["stocks"])
    if errors:
        algorithm.log(f"Validation errors: {errors}")
    
    # Upload to Object Store
    success = object_store_manager.upload_universe_data(universe_data)
    if success:
        algorithm.log("Universe data uploaded successfully!")
    
    # Also upload CSV version for backup
    csv_data = examples.create_csv_format_data()
    object_store_manager.upload_csv_data(csv_data)

def quick_start_example_3_api_integration(algorithm):
    """
    OPTION 3: External API Integration
    
    1. Integrate with your data provider
    2. Convert API response to universe format
    3. Upload to Object Store
    """
    object_store_manager = ObjectStoreManager(algorithm)
    
    # Simulate API call (replace with real API)
    api_response = ExternalDataIntegration.simulate_api_response()
    
    # Convert to internal format
    universe_data = ExternalDataIntegration.convert_api_to_universe_format(api_response)
    
    # Upload converted data
    object_store_manager.upload_universe_data(universe_data, "api_universe.json")
    algorithm.log("API data uploaded to Object Store!")

"""
==================================================================================
UNIVERSE DATA FORMATS
==================================================================================

JSON Format (Object Store):
{
  "metadata": {
    "created": "2024-12-01T10:00:00",
    "source": "Financial Data Provider",
    "criteria": {
      "max_float_shares": 20000000,
      "min_market_cap": 10000000,
      "max_market_cap": 2000000000
    },
    "total_stocks": 10
  },
  "stocks": {
    "SONN": {
      "company_name": "Sonnet BioTherapeutics Holdings Inc",
      "float_shares": 15000000,
      "market_cap": 45000000,
      "sector": "Healthcare",
      "industry": "Biotechnology",
      "avg_volume_30d": 250000,
      "last_updated": "2024-12-01"
    }
  }
}

CSV Format:
symbol,company_name,float_shares,market_cap,sector,avg_volume_30d,last_updated
SONN,Sonnet BioTherapeutics Holdings Inc,15000000,45000000,Healthcare,250000,2024-12-01
CLVS,Clovis Oncology Inc,12000000,72000000,Healthcare,180000,2024-12-01

==================================================================================
CONFIGURATION OPTIONS
==================================================================================
"""

class UniverseConfiguration:
    """Configuration examples for universe selection"""
    
    @staticmethod
    def basic_configuration():
        """Basic universe criteria configuration"""
        config = {
            'max_float': 20000000,          # Maximum float (20M shares)
            'min_volume': 200000,           # Minimum daily volume
            'min_market_cap': 10000000,     # Minimum market cap ($10M)
            'max_market_cap': 2000000000,   # Maximum market cap ($2B)
            'update_frequency_days': 7      # Update weekly
        }
        return config
    
    @staticmethod
    def conservative_configuration():
        """More conservative criteria for risk-averse traders"""
        config = {
            'max_float': 15000000,          # Smaller float
            'min_volume': 300000,           # Higher volume requirement
            'min_market_cap': 20000000,     # Higher minimum market cap
            'max_market_cap': 1000000000,   # Lower maximum market cap
            'update_frequency_days': 3      # More frequent updates
        }
        return config
    
    @staticmethod
    def aggressive_configuration():
        """More aggressive criteria for experienced traders"""
        config = {
            'max_float': 25000000,          # Larger float allowed
            'min_volume': 150000,           # Lower volume requirement
            'min_market_cap': 5000000,      # Lower minimum market cap
            'max_market_cap': 3000000000,   # Higher maximum market cap
            'update_frequency_days': 14     # Less frequent updates
        }
        return config

"""
==================================================================================
DATA PROVIDER INTEGRATION EXAMPLES
==================================================================================
"""

class DataProviderExamples:
    """Examples of integrating with various data providers"""
    
    @staticmethod
    def alpha_vantage_example(algorithm, api_key):
        """
        Alpha Vantage API integration example
        
        Alpha Vantage provides fundamental data including shares outstanding
        and market cap which can be used to calculate float.
        """
        # Example API call structure (implement with actual HTTP requests)
        def fetch_alpha_vantage_data():
            # This would be an actual HTTP request in practice
            # url = f"https://www.alphavantage.co/query?function=OVERVIEW&symbol={symbol}&apikey={api_key}"
            
            # Simulated response structure
            sample_response = {
                "Symbol": "SONN",
                "Name": "Sonnet BioTherapeutics Holdings Inc",
                "MarketCapitalization": "45000000",
                "SharesOutstanding": "18750000",
                "Sector": "Healthcare",
                "Industry": "Biotechnology"
            }
            return sample_response
        
        # Convert to universe format
        def convert_alpha_vantage_to_universe(api_data):
            return {
                api_data["Symbol"]: {
                    "company_name": api_data["Name"],
                    "float_shares": int(float(api_data["SharesOutstanding"]) * 0.8),  # Estimate
                    "market_cap": int(api_data["MarketCapitalization"]),
                    "sector": api_data["Sector"],
                    "industry": api_data["Industry"],
                    "last_updated": "2024-12-01"
                }
            }
        
        algorithm.log("Alpha Vantage integration example - implement with actual API calls")
    
    @staticmethod
    def yahoo_finance_example(algorithm):
        """
        Yahoo Finance integration example
        
        Yahoo Finance provides basic fundamental data that can be scraped
        or accessed via unofficial APIs.
        """
        # Example of processing Yahoo Finance data
        def process_yahoo_data(symbol):
            # This would fetch actual data in practice
            sample_data = {
                'symbol': symbol,
                'marketCap': 45000000,
                'sharesOutstanding': 18750000,
                'floatShares': 15000000,  # If available directly
                'averageVolume': 250000,
                'sector': 'Healthcare'
            }
            
            return {
                symbol: {
                    "company_name": f"{symbol} Company",
                    "float_shares": sample_data['floatShares'],
                    "market_cap": sample_data['marketCap'],
                    "sector": sample_data['sector'],
                    "avg_volume_30d": sample_data['averageVolume'],
                    "last_updated": "2024-12-01"
                }
            }
        
        algorithm.log("Yahoo Finance integration example - implement with web scraping or API")
    
    @staticmethod
    def sec_edgar_example(algorithm):
        """
        SEC EDGAR integration example
        
        SEC EDGAR provides official filing data including shares outstanding
        from 10-K and 10-Q reports.
        """
        def parse_sec_filing(symbol):
            # This would parse actual SEC filings in practice
            # Example: extract shares outstanding from 10-K filing
            
            sample_filing_data = {
                'symbol': symbol,
                'shares_outstanding': 18750000,
                'filing_date': '2024-03-31',
                'form_type': '10-K'
            }
            
            # Estimate float (typically 70-90% of shares outstanding)
            estimated_float = int(sample_filing_data['shares_outstanding'] * 0.8)
            
            return {
                symbol: {
                    "company_name": f"{symbol} Corporation",
                    "float_shares": estimated_float,
                    "shares_outstanding": sample_filing_data['shares_outstanding'],
                    "filing_date": sample_filing_data['filing_date'],
                    "source": "SEC EDGAR",
                    "last_updated": "2024-12-01"
                }
            }
        
        algorithm.log("SEC EDGAR integration example - implement with filing parser")

"""
==================================================================================
DATA MANAGEMENT WORKFLOWS
==================================================================================
"""

class DataManagementWorkflows:
    """Examples of data management workflows"""
    
    @staticmethod
    def daily_update_workflow(algorithm, universe_manager):
        """
        Daily Update Workflow
        
        Scheduled to run daily to check for universe updates
        """
        algorithm.log("Starting daily universe update check...")
        
        # 1. Check if update is needed
        if universe_manager.should_update_universe():
            algorithm.log("Universe update needed")
            
            # 2. Backup current data
            current_data = universe_manager.low_float_stocks
            backup_success = universe_manager.save_universe_to_object_store(
                f"universe_backup_{algorithm.time.strftime('%Y%m%d')}.json"
            )
            
            if backup_success:
                algorithm.log("Current universe backed up successfully")
            
            # 3. Fetch fresh data (implement based on your data source)
            # new_data = fetch_external_data()  # Your implementation
            
            # 4. Validate new data
            # validated_data, errors = validate_universe_data(new_data)
            
            # 5. Update if valid
            # if not errors:
            #     universe_manager.low_float_stocks = validated_data
            #     universe_manager.save_universe_to_object_store()
            #     algorithm.log(f"Universe updated with {len(validated_data)} stocks")
            # else:
            #     algorithm.log(f"Validation failed: {errors}")
        else:
            algorithm.log("Universe is up to date")
    
    @staticmethod
    def manual_data_upload_workflow(algorithm):
        """
        Manual Data Upload Workflow
        
        For one-time or manual updates when you have new data
        """
        # Example: You have a CSV file with new universe data
        csv_content = """
symbol,company_name,float_shares,market_cap,sector,avg_volume_30d,last_updated
NEWS,New Stock 1,10000000,50000000,Technology,200000,2024-12-01
TEST,Test Stock 2,15000000,75000000,Healthcare,300000,2024-12-01
"""
        
        # Process the CSV
        import pandas as pd
        from io import StringIO
        
        try:
            df = pd.read_csv(StringIO(csv_content))
            
            # Convert to universe format
            universe_dict = {}
            for _, row in df.iterrows():
                universe_dict[row['symbol']] = {
                    'company_name': row['company_name'],
                    'float_shares': row['float_shares'],
                    'market_cap': row['market_cap'],
                    'sector': row['sector'],
                    'avg_volume_30d': row['avg_volume_30d'],
                    'last_updated': row['last_updated']
                }
            
            # Validate and upload
            examples = UniverseDataExamples()
            validated, errors = examples.validate_universe_data(universe_dict)
            
            if not errors:
                object_store_manager = ObjectStoreManager(algorithm)
                universe_data = {
                    "metadata": {
                        "created": algorithm.time.isoformat(),
                        "source": "Manual Upload",
                        "total_stocks": len(validated)
                    },
                    "stocks": validated
                }
                
                success = object_store_manager.upload_universe_data(universe_data)
                if success:
                    algorithm.log(f"Successfully uploaded {len(validated)} stocks")
                else:
                    algorithm.log("Upload failed")
            else:
                algorithm.log(f"Validation errors: {errors}")
                
        except Exception as e:
            algorithm.log(f"Error processing manual upload: {e}")

"""
==================================================================================
ERROR HANDLING & BEST PRACTICES
==================================================================================
"""

class ErrorHandlingExamples:
    """Examples of error handling and best practices"""
    
    @staticmethod
    def robust_data_loading(algorithm, universe_manager):
        """
        Robust data loading with multiple fallbacks
        """
        try:
            # Primary: Try Object Store
            if universe_manager.load_universe_from_object_store():
                algorithm.log("Universe loaded from Object Store")
                return True
        except Exception as e:
            algorithm.log(f"Object Store failed: {e}")
        
        try:
            # Fallback 1: Try CSV data
            csv_provider = CSVUniverseProvider(algorithm)
            csv_content = csv_provider.create_sample_csv()
            universe_dict = csv_provider.load_from_csv_string(csv_content)
            
            if universe_dict:
                universe_manager.low_float_stocks = universe_dict
                algorithm.log("Universe loaded from CSV fallback")
                return True
        except Exception as e:
            algorithm.log(f"CSV fallback failed: {e}")
        
        try:
            # Fallback 2: Create sample data
            universe_manager.create_sample_universe_data()
            algorithm.log("Using sample universe data")
            return True
        except Exception as e:
            algorithm.log(f"Sample data creation failed: {e}")
        
        # Final fallback: Hardcoded minimal universe
        universe_manager.low_float_stocks = {
            'SONN': {'float_shares': 15000000, 'market_cap': 45000000},
            'CLVS': {'float_shares': 12000000, 'market_cap': 72000000}
        }
        algorithm.log("Using minimal hardcoded universe")
        return False
    
    @staticmethod
    def data_validation_best_practices(algorithm):
        """
        Best practices for data validation
        """
        validation_rules = {
            'required_fields': ['float_shares', 'market_cap'],
            'numeric_fields': ['float_shares', 'market_cap', 'avg_volume_30d'],
            'ranges': {
                'float_shares': (1000000, 50000000),      # 1M to 50M
                'market_cap': (5000000, 5000000000),      # $5M to $5B
                'avg_volume_30d': (50000, 10000000)       # 50K to 10M
            }
        }
        
        def validate_stock_data(symbol, data):
            errors = []
            
            # Check required fields
            for field in validation_rules['required_fields']:
                if field not in data or data[field] is None:
                    errors.append(f"Missing required field: {field}")
            
            # Check numeric fields
            for field in validation_rules['numeric_fields']:
                if field in data:
                    try:
                        value = float(data[field])
                        if field in validation_rules['ranges']:
                            min_val, max_val = validation_rules['ranges'][field]
                            if not (min_val <= value <= max_val):
                                errors.append(f"{field} out of range: {value}")
                    except (ValueError, TypeError):
                        errors.append(f"Invalid numeric value for {field}")
            
            return errors
        
        algorithm.log("Data validation framework configured")
        return validate_stock_data

"""
==================================================================================
NEXT STEPS AND IMPLEMENTATION GUIDE
==================================================================================

1. CHOOSE YOUR DATA SOURCE
   - Object Store: Best for beginners, built into QuantConnect
   - CSV Files: Good for manual management
   - External APIs: Best for real-time data
   - Database: Best for enterprise setups

2. PREPARE YOUR UNIVERSE DATA
   - Use universe_data_examples.py for templates
   - Validate data using built-in validation
   - Test with sample data first

3. UPLOAD DATA TO QUANTCONNECT
   - Use ObjectStoreManager for Object Store uploads
   - Create regular backup schedules
   - Monitor upload success/failure

4. RUN THE STRATEGY
   - Start with sample data for testing
   - Monitor universe updates in logs
   - Validate strategy performance

5. OPTIMIZE AND MAINTAIN
   - Regular data quality checks
   - Performance monitoring
   - Universe composition analysis
   - Update frequency optimization

==================================================================================
IMPORTANT NOTES
==================================================================================

- Data latency: External data may have delays
- API limits: Be aware of rate limiting
- Costs: Professional data sources require subscriptions
- Compliance: Ensure data licensing compliance
- Testing: Always backtest with historical data
- Monitoring: Set up alerts for data failures
- Backup: Always maintain data backups

This data-driven approach makes the strategy MORE ROBUST, MAINTAINABLE, and 
SCALABLE while providing BETTER PERFORMANCE through accurate universe selection.

==================================================================================
"""

# This file serves as a comprehensive guide for implementing data-driven
# universe selection in the Low Float High Volatility Trading Strategy
pass
