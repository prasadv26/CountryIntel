"""Multi-source data aggregator that combines data from multiple sources with citations."""
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime

from data_sources.world_bank_api import WorldBankAPI
from data_sources.imf_api import IMFSimpleAPI
from data_sources.unctad_api import UNCTADData
from data_sources.fdi_data_api import FDIDataAPI
from data_sources.political_data_api import PoliticalDataAPI


@dataclass
class SourcedDataPoint:
    """A data point with source attribution."""
    value: Any
    year: Optional[int]
    source: str
    citation: str
    confidence: str = "high"  # high, medium, low


@dataclass
class CrossValidatedData:
    """Data that has been cross-validated across sources."""
    indicator: str
    primary_value: Any
    primary_source: str
    secondary_value: Optional[Any] = None
    secondary_source: Optional[str] = None
    variance_pct: Optional[float] = None
    is_validated: bool = False
    notes: str = ""


class MultiSourceAggregator:
    """Aggregates data from multiple sources with cross-validation and citations.
    
    Data Sources:
    - World Bank Open Data (macroeconomic, FDI, governance)
    - IMF World Economic Outlook (forecasts, fiscal data)
    - UNCTAD (FDI bilateral, sectors)
    - REST Countries API (political/country info)
    """
    
    def __init__(self):
        self.world_bank = WorldBankAPI()
        self.world_bank_fdi = FDIDataAPI()
        self.world_bank_political = PoliticalDataAPI()
        self.imf = IMFSimpleAPI()
        self.unctad = UNCTADData()
        
        print("[MultiSourceAggregator] Initialized with 4 data sources")
    
    def get_macroeconomic_data(self, country_name: str) -> Dict:
        """Get macroeconomic data from multiple sources with cross-validation."""
        print(f"\n[MultiSource] Fetching macroeconomic data for {country_name}...")
        
        result = {
            "country_name": country_name,
            "indicators": {},
            "imf_forecasts": {},
            "sources_used": [],
            "citations": [],
            "cross_validation": []
        }
        
        # Source 1: World Bank
        print("  [1/2] Fetching from World Bank...")
        wb_data = self.world_bank.get_macroeconomic_data(country_name)
        
        if "error" not in wb_data:
            result["country_code"] = wb_data.get("country_code")
            result["region"] = wb_data.get("region")
            result["income_level"] = wb_data.get("income_level")
            result["capital_city"] = wb_data.get("capital_city")
            
            wb_indicators = wb_data.get("indicators", {})
            for name, values in wb_indicators.items():
                if values:
                    result["indicators"][name] = {
                        "values": values,
                        "source": "World Bank Open Data",
                        "citation": "World Bank Open Data, https://data.worldbank.org"
                    }
            
            result["sources_used"].append("World Bank Open Data")
            result["citations"].append("World Bank Open Data, https://data.worldbank.org")
        
        # Source 2: IMF Forecasts
        print("  [2/2] Fetching from IMF...")
        imf_data = self.imf.get_forecasts(country_name)
        
        if imf_data and "forecasts" in imf_data:
            forecasts = imf_data["forecasts"]
            result["imf_forecasts"] = {
                "gdp_growth_2024_forecast": forecasts.get("gdp_growth_2024"),
                "gdp_growth_2025_forecast": forecasts.get("gdp_growth_2025"),
                "inflation_2024_forecast": forecasts.get("inflation_2024"),
                "gov_debt_pct_gdp": forecasts.get("gov_debt_pct_gdp"),
                "current_account_pct_gdp": forecasts.get("current_account_pct_gdp"),
                "source": forecasts.get("source", "IMF World Economic Outlook"),
                "citation": imf_data.get("citation", "IMF World Economic Outlook Database")
            }
            result["sources_used"].append("IMF World Economic Outlook")
            result["citations"].append(imf_data.get("citation", "IMF World Economic Outlook Database"))
        
        # Cross-validate GDP growth if both sources have recent data
        if result["indicators"].get("gdp_growth") and result["imf_forecasts"].get("gdp_growth_2024_forecast"):
            wb_growth = result["indicators"]["gdp_growth"]["values"]
            if wb_growth:
                latest_wb_year = max(wb_growth.keys())
                wb_value = wb_growth[latest_wb_year]
                imf_value = result["imf_forecasts"]["gdp_growth_2024_forecast"]
                
                # Calculate variance
                if wb_value and imf_value:
                    variance = abs(wb_value - imf_value) / max(abs(wb_value), 0.1) * 100
                    result["cross_validation"].append({
                        "indicator": "GDP Growth",
                        "world_bank": f"{wb_value:.1f}% ({latest_wb_year})",
                        "imf": f"{imf_value:.1f}% (2024 forecast)",
                        "variance_pct": round(variance, 1),
                        "status": "consistent" if variance < 20 else "divergent"
                    })
        
        # Remove duplicate citations
        result["citations"] = list(set(result["citations"]))
        
        return result
    
    def get_fdi_data(self, country_name: str) -> Dict:
        """Get FDI data from multiple sources."""
        print(f"\n[MultiSource] Fetching FDI data for {country_name}...")
        
        result = {
            "country_name": country_name,
            "indicators": {},
            "bilateral_fdi": {},
            "fdi_by_sector": {},
            "global_context": {},
            "sources_used": [],
            "citations": [],
            "cross_validation": []
        }
        
        # Source 1: World Bank FDI indicators
        print("  [1/2] Fetching from World Bank...")
        wb_data = self.world_bank_fdi.get_fdi_data(country_name)
        
        if "error" not in wb_data:
            result["country_code"] = wb_data.get("country_code")
            
            wb_indicators = wb_data.get("indicators", {})
            for name, values in wb_indicators.items():
                if values:
                    result["indicators"][name] = {
                        "values": values,
                        "source": "World Bank Open Data",
                        "citation": "World Bank Open Data, https://data.worldbank.org"
                    }
            
            result["sources_used"].append("World Bank Open Data")
            result["citations"].append("World Bank Open Data, https://data.worldbank.org")
        
        # Source 2: UNCTAD (bilateral, sectors)
        print("  [2/2] Fetching from UNCTAD...")
        unctad_data = self.unctad.get_fdi_data(country_name)
        
        if "error" not in unctad_data:
            # UNCTAD FDI inflows
            if unctad_data.get("fdi_inflows"):
                inflows = unctad_data["fdi_inflows"]
                result["indicators"]["fdi_inflows_unctad"] = {
                    "values": inflows.get("values", {}),
                    "source": inflows.get("source", "UNCTAD"),
                    "citation": inflows.get("citation", "UNCTAD World Investment Report")
                }
            
            # Top source countries
            if unctad_data.get("top_source_countries"):
                result["bilateral_fdi"] = unctad_data["top_source_countries"]
            
            # FDI by sector
            if unctad_data.get("fdi_by_sector"):
                result["fdi_by_sector"] = unctad_data["fdi_by_sector"]
            
            # Global context
            if unctad_data.get("global_context"):
                result["global_context"] = unctad_data["global_context"]
            
            result["sources_used"].append("UNCTAD World Investment Report")
            result["citations"].extend(unctad_data.get("citations", []))
        
        # Cross-validate FDI inflows between World Bank and UNCTAD
        wb_fdi = result["indicators"].get("fdi_net_inflows_usd", {}).get("values", {})
        unctad_fdi = result["indicators"].get("fdi_inflows_unctad", {}).get("values", {})
        
        if wb_fdi and unctad_fdi:
            # Find common years
            common_years = set(wb_fdi.keys()) & set(unctad_fdi.keys())
            if common_years:
                latest_year = max(common_years)
                wb_value = wb_fdi[latest_year]
                unctad_value = unctad_fdi[latest_year] * 1e6  # UNCTAD is in millions
                
                if wb_value and unctad_value:
                    variance = abs(wb_value - unctad_value) / max(abs(wb_value), 1) * 100
                    result["cross_validation"].append({
                        "indicator": "FDI Net Inflows",
                        "world_bank": f"${wb_value/1e9:.1f}B ({latest_year})",
                        "unctad": f"${unctad_value/1e9:.1f}B ({latest_year})",
                        "variance_pct": round(variance, 1),
                        "status": "consistent" if variance < 25 else "divergent",
                        "note": "Minor differences due to methodology and timing"
                    })
        
        # Remove duplicate citations
        result["citations"] = list(set(result["citations"]))
        
        return result
    
    def get_political_data(self, country_name: str) -> Dict:
        """Get political/governance data from multiple sources."""
        print(f"\n[MultiSource] Fetching political data for {country_name}...")
        
        result = {
            "country_name": country_name,
            "basic_info": {},
            "governance_indicators": {},
            "additional_indicators": {},
            "governance_summary": {},
            "sources_used": [],
            "citations": []
        }
        
        # Source 1: World Bank Governance Indicators + REST Countries
        print("  [1/1] Fetching from World Bank & REST Countries...")
        pol_data = self.world_bank_political.get_political_data(country_name)
        
        if "error" not in pol_data:
            result["country_code"] = pol_data.get("country_code")
            result["basic_info"] = pol_data.get("basic_info", {})
            result["governance_indicators"] = pol_data.get("governance_indicators", {})
            result["additional_indicators"] = pol_data.get("additional_indicators", {})
            result["governance_summary"] = pol_data.get("governance_summary", {})
            
            result["sources_used"].extend([
                "World Bank Governance Indicators",
                "REST Countries API"
            ])
            result["citations"].extend([
                "World Bank Worldwide Governance Indicators, https://info.worldbank.org/governance/wgi/",
                "REST Countries API, https://restcountries.com"
            ])
        
        return result
    
    def get_all_data(self, country_name: str) -> Dict:
        """Get all data from all sources for comprehensive analysis."""
        print(f"\n{'='*60}")
        print(f"[MultiSourceAggregator] Full data collection for: {country_name}")
        print(f"{'='*60}")
        
        macro_data = self.get_macroeconomic_data(country_name)
        fdi_data = self.get_fdi_data(country_name)
        political_data = self.get_political_data(country_name)
        
        # Combine all citations
        all_citations = []
        all_citations.extend(macro_data.get("citations", []))
        all_citations.extend(fdi_data.get("citations", []))
        all_citations.extend(political_data.get("citations", []))
        
        # Combine all cross-validations
        all_cross_validations = []
        all_cross_validations.extend(macro_data.get("cross_validation", []))
        all_cross_validations.extend(fdi_data.get("cross_validation", []))
        
        return {
            "country_name": country_name,
            "timestamp": datetime.now().isoformat(),
            "macroeconomic": macro_data,
            "fdi": fdi_data,
            "political": political_data,
            "all_citations": list(set(all_citations)),
            "cross_validations": all_cross_validations,
            "sources_summary": {
                "macro_sources": macro_data.get("sources_used", []),
                "fdi_sources": fdi_data.get("sources_used", []),
                "political_sources": political_data.get("sources_used", [])
            }
        }


# Test
if __name__ == "__main__":
    aggregator = MultiSourceAggregator()
    result = aggregator.get_all_data("India")
    
    print(f"\n{'='*60}")
    print("MULTI-SOURCE DATA SUMMARY")
    print(f"{'='*60}")
    
    print(f"\nSources Used:")
    for category, sources in result["sources_summary"].items():
        print(f"  {category}: {', '.join(sources)}")
    
    print(f"\nCross-Validations:")
    for cv in result["cross_validations"]:
        print(f"  {cv['indicator']}: {cv['status']}")
        print(f"    World Bank: {cv.get('world_bank', 'N/A')}")
        print(f"    IMF/UNCTAD: {cv.get('imf', cv.get('unctad', 'N/A'))}")
    
    print(f"\nCitations ({len(result['all_citations'])}):")
    for citation in result["all_citations"]:
        print(f"  - {citation}")
