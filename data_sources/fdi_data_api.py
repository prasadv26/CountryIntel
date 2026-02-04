"""FDI Data API client for fetching Foreign Direct Investment indicators."""
import requests
from typing import Optional
from dataclasses import dataclass


class FDIDataAPI:
    """Client for fetching FDI data from World Bank and other sources.
    
    World Bank FDI Indicators:
    - BX.KLT.DINV.CD.WD: Foreign direct investment, net inflows (BoP, current US$)
    - BX.KLT.DINV.WD.GD.ZS: Foreign direct investment, net inflows (% of GDP)
    - BM.KLT.DINV.CD.WD: Foreign direct investment, net outflows (BoP, current US$)
    - BM.KLT.DINV.WD.GD.ZS: Foreign direct investment, net outflows (% of GDP)
    """
    
    BASE_URL = "https://api.worldbank.org/v2"
    
    # FDI-specific indicators from World Bank
    INDICATORS = {
        # FDI Inflows
        "fdi_net_inflows_usd": "BX.KLT.DINV.CD.WD",        # FDI net inflows (current US$)
        "fdi_net_inflows_pct_gdp": "BX.KLT.DINV.WD.GD.ZS", # FDI net inflows (% of GDP)
        
        # FDI Outflows
        "fdi_net_outflows_usd": "BM.KLT.DINV.CD.WD",       # FDI net outflows (current US$)
        "fdi_net_outflows_pct_gdp": "BM.KLT.DINV.WD.GD.ZS", # FDI net outflows (% of GDP)
        
        # Portfolio Investment
        "portfolio_equity_inflows": "BX.PEF.TOTL.CD.WD",   # Portfolio equity, net inflows
        
        # Investment Climate Indicators
        "ease_of_doing_business": "IC.BUS.DFRN.XQ",        # Ease of doing business score
        "time_to_start_business": "IC.REG.DURS",           # Time required to start a business (days)
        "cost_to_start_business": "IC.REG.COST.PC.ZS",     # Cost of business start-up (% of GNI)
        
        # Trade Openness (related to FDI)
        "trade_pct_gdp": "NE.TRD.GNFS.ZS",                 # Trade (% of GDP)
        
        # Gross Fixed Capital Formation
        "gross_capital_formation_pct_gdp": "NE.GDI.FTOT.ZS", # Gross capital formation (% of GDP)
        
        # High-tech exports
        "high_tech_exports_pct": "TX.VAL.TECH.MF.ZS",      # High-tech exports (% of manufactured exports)
    }
    
    # Country name to ISO code mapping (reuse from world_bank_api)
    COUNTRY_CODES = {
        "india": "IND",
        "brazil": "BRA",
        "china": "CHN",
        "united states": "USA",
        "usa": "USA",
        "germany": "DEU",
        "japan": "JPN",
        "united kingdom": "GBR",
        "uk": "GBR",
        "france": "FRA",
        "italy": "ITA",
        "canada": "CAN",
        "australia": "AUS",
        "south korea": "KOR",
        "korea": "KOR",
        "mexico": "MEX",
        "indonesia": "IDN",
        "russia": "RUS",
        "south africa": "ZAF",
        "saudi arabia": "SAU",
        "turkey": "TUR",
        "argentina": "ARG",
        "nigeria": "NGA",
        "egypt": "EGY",
        "pakistan": "PAK",
        "bangladesh": "BGD",
        "vietnam": "VNM",
        "thailand": "THA",
        "malaysia": "MYS",
        "singapore": "SGP",
        "philippines": "PHL",
        "poland": "POL",
        "netherlands": "NLD",
        "sweden": "SWE",
        "switzerland": "CHE",
        "spain": "ESP",
        "uae": "ARE",
        "united arab emirates": "ARE",
    }
    
    def __init__(self):
        self.session = requests.Session()
    
    def get_country_code(self, country_name: str) -> Optional[str]:
        """Get ISO 3166-1 alpha-3 code for a country name."""
        normalized = country_name.lower().strip()
        
        if normalized in self.COUNTRY_CODES:
            return self.COUNTRY_CODES[normalized]
        
        # Try searching via World Bank API
        try:
            response = self.session.get(
                f"{self.BASE_URL}/country",
                params={"format": "json", "per_page": 300}
            )
            response.raise_for_status()
            data = response.json()
            
            if len(data) >= 2:
                for country in data[1]:
                    if country["name"].lower() == normalized:
                        return country["id"]
        except Exception as e:
            print(f"[WARNING] Could not search for country code: {e}")
        
        return None
    
    def get_indicator(
        self, 
        country_code: str, 
        indicator_code: str,
        start_year: int = 2015,
        end_year: int = 2024
    ) -> dict:
        """Fetch a specific indicator for a country."""
        try:
            response = self.session.get(
                f"{self.BASE_URL}/country/{country_code}/indicator/{indicator_code}",
                params={
                    "format": "json",
                    "date": f"{start_year}:{end_year}",
                    "per_page": 50
                }
            )
            response.raise_for_status()
            data = response.json()
            
            result = {}
            if len(data) >= 2 and data[1]:
                for entry in data[1]:
                    year = entry.get("date")
                    value = entry.get("value")
                    if year and value is not None:
                        result[int(year)] = value
            
            return result
            
        except Exception as e:
            print(f"[ERROR] Could not fetch indicator {indicator_code}: {e}")
            return {}
    
    def get_top_fdi_sources(self, country_name: str) -> dict:
        """Get information about top FDI source countries.
        
        Note: World Bank doesn't provide bilateral FDI data directly.
        This returns general guidance that the LLM can use to research further.
        """
        # This is contextual information - actual bilateral FDI data 
        # would need to come from UNCTAD or country-specific sources
        return {
            "note": "Bilateral FDI data not available from World Bank API",
            "suggested_sources": [
                "UNCTAD World Investment Report",
                "National Central Bank FDI Statistics",
                "Ministry of Commerce Investment Data"
            ]
        }
    
    def get_fdi_data(self, country_name: str) -> dict:
        """Fetch all FDI-related indicators for a country.
        
        Args:
            country_name: Name of the country (e.g., "India", "Brazil")
            
        Returns:
            Dictionary containing FDI indicators with historical data.
        """
        # Get country code
        country_code = self.get_country_code(country_name)
        if not country_code:
            return {"error": f"Could not find country code for '{country_name}'"}
        
        # Fetch all FDI indicators
        indicators_data = {}
        for name, code in self.INDICATORS.items():
            print(f"  Fetching {name}...")
            indicators_data[name] = self.get_indicator(country_code, code)
        
        # Calculate some derived metrics
        derived = {}
        
        # Net FDI position (inflows - outflows)
        inflows = indicators_data.get("fdi_net_inflows_usd", {})
        outflows = indicators_data.get("fdi_net_outflows_usd", {})
        if inflows and outflows:
            net_position = {}
            for year in inflows.keys():
                if year in outflows:
                    net_position[year] = inflows[year] - outflows[year]
            derived["net_fdi_position_usd"] = net_position
        
        # Structure the result
        result = {
            "country_code": country_code,
            "country_name": country_name,
            "indicators": indicators_data,
            "derived_metrics": derived,
            "data_source": "World Bank Open Data API",
            "top_fdi_sources": self.get_top_fdi_sources(country_name),
        }
        
        return result


# Quick test
if __name__ == "__main__":
    api = FDIDataAPI()
    print("Testing FDI Data API for India...")
    data = api.get_fdi_data("India")
    
    print(f"\nCountry: {data.get('country_name')}")
    print("\nFDI Indicators fetched:")
    for name, values in data.get("indicators", {}).items():
        if values:
            latest_year = max(values.keys())
            val = values[latest_year]
            if "usd" in name:
                print(f"  {name}: ${val/1e9:.2f} billion ({latest_year})")
            elif "pct" in name:
                print(f"  {name}: {val:.2f}% ({latest_year})")
            else:
                print(f"  {name}: {val:.2f} ({latest_year})")
        else:
            print(f"  {name}: No data")
