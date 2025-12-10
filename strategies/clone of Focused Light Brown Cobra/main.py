#region imports
from AlgorithmImports import *

from DrugManufacturerUniverseSelection import DrugManufacturerUniverseSelection
from DrugNewsSentimentAlphaModel import DrugNewsSentimentAlphaModel
#endregion


class NewsSentimentDrugManufacturerAlgorithm(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2019, 1, 1)
        self.set_start_date(2022, 1, 1)
        self.set_cash(100000)
        
        self.set_universe_selection(DrugManufacturerUniverseSelection())
        self.universe_settings.resolution = Resolution.MINUTE
        
        self.set_alpha(DrugNewsSentimentAlphaModel())
        
        self.set_portfolio_construction(EqualWeightingPortfolioConstructionModel())
        
        self.set_execution(ImmediateExecutionModel())
        
