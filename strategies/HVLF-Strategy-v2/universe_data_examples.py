# region imports
from AlgorithmImports import *
import json
import pandas as pd
from datetime import datetime
# endregion

"""
Examples of how to prepare and manage universe data for the Low Float Strategy

This file contains examples and utilities for:
1. Preparing universe data in different formats
2. Uploading data to QuantConnect Object Store
3. Integrating with external data sources
4. Data validation and cleaning
"""

class UniverseDataExamples:
    """Examples of universe data preparation and management"""
    
    @staticmethod
    def create_comprehensive_universe_data():
        """Create a comprehensive universe dataset with real-world structure"""
        
        # Example of comprehensive low float stock data
        # In practice, this would come from financial data providers
        universe_data = {
            "metadata": {
                "created": datetime.now().isoformat(),
                "source": "Example Dataset",
                "criteria": {
                    "max_float_shares": 20000000,
                    "min_market_cap": 10000000,
                    "max_market_cap": 2000000000,
                    "min_avg_volume": 100000
                },
                "total_stocks": 0
            },
            "stocks": {
                # Healthcare/Biotech sector (common for low float)
                "SONN": {
                    "company_name": "Sonnet BioTherapeutics Holdings Inc",
                    "float_shares": 15000000,
                    "shares_outstanding": 18750000,
                    "market_cap": 45000000,
                    "sector": "Healthcare",
                    "industry": "Biotechnology",
                    "avg_volume_30d": 250000,
                    "price_range_52w": {"low": 1.25, "high": 8.50},
                    "last_updated": "2024-12-01",
                    "risk_factors": ["high_volatility", "low_liquidity", "clinical_trials"]
                },
                "CLVS": {
                    "company_name": "Clovis Oncology Inc",
                    "float_shares": 12000000,
                    "shares_outstanding": 15000000,
                    "market_cap": 72000000,
                    "sector": "Healthcare",
                    "industry": "Biotechnology",
                    "avg_volume_30d": 180000,
                    "price_range_52w": {"low": 2.10, "high": 12.75},
                    "last_updated": "2024-12-01",
                    "risk_factors": ["high_volatility", "debt_concerns", "regulatory_risk"]
                },
                "ACOR": {
                    "company_name": "Acorda Therapeutics Inc",
                    "float_shares": 18000000,
                    "shares_outstanding": 22500000,
                    "market_cap": 85000000,
                    "sector": "Healthcare",
                    "industry": "Biotechnology",
                    "avg_volume_30d": 320000,
                    "price_range_52w": {"low": 1.80, "high": 9.25},
                    "last_updated": "2024-12-01",
                    "risk_factors": ["restructuring", "limited_products", "cash_burn"]
                },
                
                # Technology sector examples
                "XERS": {
                    "company_name": "Xeris Pharmaceuticals Inc",
                    "float_shares": 16000000,
                    "shares_outstanding": 20000000,
                    "market_cap": 95000000,
                    "sector": "Healthcare",
                    "industry": "Drug Manufacturers",
                    "avg_volume_30d": 275000,
                    "price_range_52w": {"low": 2.50, "high": 11.80},
                    "last_updated": "2024-12-01",
                    "risk_factors": ["competition", "regulatory_approval", "market_penetration"]
                },
                "CDXS": {
                    "company_name": "Codexis Inc",
                    "float_shares": 19000000,
                    "shares_outstanding": 24000000,
                    "market_cap": 120000000,
                    "sector": "Healthcare",
                    "industry": "Biotechnology",
                    "avg_volume_30d": 195000,
                    "price_range_52w": {"low": 3.20, "high": 14.50},
                    "last_updated": "2024-12-01",
                    "risk_factors": ["technology_risk", "customer_concentration", "scaling_challenges"]
                },
                
                # Energy/Materials sector
                "RXRX": {
                    "company_name": "Recursion Pharmaceuticals Inc",
                    "float_shares": 14000000,
                    "shares_outstanding": 17500000,
                    "market_cap": 180000000,
                    "sector": "Healthcare",
                    "industry": "Drug Discovery",
                    "avg_volume_30d": 410000,
                    "price_range_52w": {"low": 4.75, "high": 18.20},
                    "last_updated": "2024-12-01",
                    "risk_factors": ["ai_dependency", "long_development_cycles", "validation_risk"]
                },
                "MNOV": {
                    "company_name": "MediciNova Inc",
                    "float_shares": 17000000,
                    "shares_outstanding": 21250000,
                    "market_cap": 200000000,
                    "sector": "Healthcare",
                    "industry": "Biotechnology",
                    "avg_volume_30d": 155000,
                    "price_range_52w": {"low": 5.10, "high": 16.75},
                    "last_updated": "2024-12-01",
                    "risk_factors": ["clinical_trial_risk", "regulatory_delays", "funding_needs"]
                }
            }
        }
        
        # Update total count
        universe_data["metadata"]["total_stocks"] = len(universe_data["stocks"])
        
        return universe_data
    
    @staticmethod
    def create_csv_format_data():
        """Create universe data in CSV format for easy external management"""
        
        csv_data = """
symbol,company_name,float_shares,shares_outstanding,market_cap,sector,industry,avg_volume_30d,price_52w_low,price_52w_high,last_updated,risk_level
SONN,Sonnet BioTherapeutics Holdings Inc,15000000,18750000,45000000,Healthcare,Biotechnology,250000,1.25,8.50,2024-12-01,High
CLVS,Clovis Oncology Inc,12000000,15000000,72000000,Healthcare,Biotechnology,180000,2.10,12.75,2024-12-01,High
ACOR,Acorda Therapeutics Inc,18000000,22500000,85000000,Healthcare,Biotechnology,320000,1.80,9.25,2024-12-01,Medium
XERS,Xeris Pharmaceuticals Inc,16000000,20000000,95000000,Healthcare,Drug Manufacturers,275000,2.50,11.80,2024-12-01,Medium
CDXS,Codexis Inc,19000000,24000000,120000000,Healthcare,Biotechnology,195000,3.20,14.50,2024-12-01,Medium
RXRX,Recursion Pharmaceuticals Inc,14000000,17500000,180000000,Healthcare,Drug Discovery,410000,4.75,18.20,2024-12-01,High
MNOV,MediciNova Inc,17000000,21250000,200000000,Healthcare,Biotechnology,155000,5.10,16.75,2024-12-01,Medium
CGEM,Cullinan Oncology Inc,13000000,16250000,155000000,Healthcare,Biotechnology,225000,3.85,13.40,2024-12-01,High
TXMD,TherapeuticsMD Inc,19500000,24375000,220000000,Healthcare,Drug Manufacturers,340000,2.75,11.20,2024-12-01,Medium
KOSA,Kazia Therapeutics Ltd,15500000,19375000,190000000,Healthcare,Biotechnology,165000,4.20,15.60,2024-12-01,High
"""
        return csv_data.strip()
    
    @staticmethod
    def validate_universe_data(universe_dict, criteria=None):
        """Validate universe data against specified criteria"""
        
        if criteria is None:
            criteria = {
                'max_float': 20000000,
                'min_market_cap': 10000000,
                'max_market_cap': 2000000000,
                'min_volume': 100000
            }
        
        validated_stocks = {}
        validation_errors = []
        
        for symbol, data in universe_dict.items():
            errors = []
            
            # Check required fields
            required_fields = ['float_shares', 'market_cap']
            for field in required_fields:
                if field not in data or not data[field]:
                    errors.append(f"Missing {field}")
            
            if errors:
                validation_errors.append(f"{symbol}: {', '.join(errors)}")
                continue
            
            # Check criteria
            float_shares = data.get('float_shares', 0)
            market_cap = data.get('market_cap', 0)
            avg_volume = data.get('avg_volume_30d', 0)
            
            if float_shares > criteria['max_float']:
                errors.append(f"Float too high: {float_shares:,}")
            
            if market_cap < criteria['min_market_cap']:
                errors.append(f"Market cap too low: ${market_cap:,}")
            elif market_cap > criteria['max_market_cap']:
                errors.append(f"Market cap too high: ${market_cap:,}")
            
            if avg_volume < criteria['min_volume']:
                errors.append(f"Volume too low: {avg_volume:,}")
            
            if errors:
                validation_errors.append(f"{symbol}: {', '.join(errors)}")
            else:
                validated_stocks[symbol] = data
        
        return validated_stocks, validation_errors

class ObjectStoreManager:
    """Utility class for managing Object Store operations"""
    
    def __init__(self, algorithm):
        self.algorithm = algorithm
    
    def upload_universe_data(self, universe_data, filename="low_float_universe.json"):
        """Upload universe data to Object Store"""
        try:
            json_content = json.dumps(universe_data, indent=2)
            self.algorithm.object_store.save(filename, json_content)
            self.algorithm.log(f"Successfully uploaded {filename} to Object Store")
            return True
        except Exception as e:
            self.algorithm.log(f"Error uploading to Object Store: {e}")
            return False
    
    def upload_csv_data(self, csv_content, filename="low_float_universe.csv"):
        """Upload CSV data to Object Store"""
        try:
            self.algorithm.object_store.save(filename, csv_content)
            self.algorithm.log(f"Successfully uploaded {filename} to Object Store")
            return True
        except Exception as e:
            self.algorithm.log(f"Error uploading CSV to Object Store: {e}")
            return False
    
    def backup_current_universe(self, universe_data):
        """Create a timestamped backup of universe data"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"universe_backup_{timestamp}.json"
        return self.upload_universe_data(universe_data, backup_filename)

class ExternalDataIntegration:
    """Examples of integrating with external data sources"""
    
    @staticmethod
    def simulate_api_response():
        """Simulate an API response for external data integration"""
        
        # This simulates what you might receive from a financial data API
        api_response = {
            "status": "success",
            "timestamp": datetime.now().isoformat(),
            "data": {
                "screening_criteria": {
                    "float_max": 20000000,
                    "market_cap_min": 10000000,
                    "market_cap_max": 2000000000
                },
                "results": [
                    {
                        "symbol": "SONN",
                        "name": "Sonnet BioTherapeutics Holdings Inc",
                        "float": 15000000,
                        "market_cap": 45000000,
                        "sector": "Healthcare",
                        "volume_avg_30d": 250000,
                        "price_current": 2.40,
                        "volatility_30d": 0.085,
                        "analyst_rating": "Hold"
                    },
                    {
                        "symbol": "CLVS",
                        "name": "Clovis Oncology Inc",
                        "float": 12000000,
                        "market_cap": 72000000,
                        "sector": "Healthcare",
                        "volume_avg_30d": 180000,
                        "price_current": 4.80,
                        "volatility_30d": 0.092,
                        "analyst_rating": "Sell"
                    }
                ]
            }
        }
        
        return api_response
    
    @staticmethod
    def convert_api_to_universe_format(api_response):
        """Convert external API response to internal universe format"""
        
        universe_data = {
            "metadata": {
                "source": "External API",
                "created": api_response.get("timestamp"),
                "criteria": api_response["data"]["screening_criteria"]
            },
            "stocks": {}
        }
        
        for stock in api_response["data"]["results"]:
            symbol = stock["symbol"]
            universe_data["stocks"][symbol] = {
                "company_name": stock["name"],
                "float_shares": stock["float"],
                "market_cap": stock["market_cap"],
                "sector": stock["sector"],
                "avg_volume_30d": stock["volume_avg_30d"],
                "current_price": stock["price_current"],
                "volatility_30d": stock["volatility_30d"],
                "analyst_rating": stock["analyst_rating"],
                "last_updated": datetime.now().strftime("%Y-%m-%d")
            }
        
        universe_data["metadata"]["total_stocks"] = len(universe_data["stocks"])
        return universe_data

# Example usage in an algorithm:
"""
To use these utilities in your algorithm:

1. In initialize():
   # Create and upload initial data
   examples = UniverseDataExamples()
   object_store_manager = ObjectStoreManager(self)
   
   # Create comprehensive universe data
   universe_data = examples.create_comprehensive_universe_data()
   
   # Validate the data
   validated_stocks, errors = examples.validate_universe_data(universe_data["stocks"])
   if errors:
       self.log(f"Validation errors: {errors}")
   
   # Upload to Object Store
   object_store_manager.upload_universe_data(universe_data)
   
   # Also upload CSV version
   csv_data = examples.create_csv_format_data()
   object_store_manager.upload_csv_data(csv_data)

2. For external API integration:
   # Simulate API call
   api_response = ExternalDataIntegration.simulate_api_response()
   universe_data = ExternalDataIntegration.convert_api_to_universe_format(api_response)
   
   # Upload converted data
   object_store_manager.upload_universe_data(universe_data, "api_universe.json")

3. For regular updates (in a scheduled function):
   # Backup current data
   object_store_manager.backup_current_universe(current_universe_data)
   
   # Update with new data
   # ... fetch new data ...
   
   # Upload updated data
   object_store_manager.upload_universe_data(new_universe_data)
"""
