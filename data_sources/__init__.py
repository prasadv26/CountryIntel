"""Data sources module for fetching country data from various APIs."""
from data_sources.world_bank_api import WorldBankAPI
from data_sources.fdi_data_api import FDIDataAPI
from data_sources.political_data_api import PoliticalDataAPI
from data_sources.imf_api import IMFSimpleAPI
from data_sources.unctad_api import UNCTADData

__all__ = [
    "WorldBankAPI", 
    "FDIDataAPI", 
    "PoliticalDataAPI",
    "IMFSimpleAPI",
    "UNCTADData"
]
