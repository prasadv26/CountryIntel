"""World Bank API client for fetching macroeconomic indicators."""
import requests
from typing import Optional
from dataclasses import dataclass


@dataclass
class CountryInfo:
    """Basic country information from World Bank."""
    id: str  # ISO 3166-1 alpha-3 code
    name: str
    region: str
    income_level: str
    capital_city: str


class WorldBankAPI:
    """Client for World Bank Open Data API.
    
    Documentation: https://datahelpdesk.worldbank.org/knowledgebase/articles/889392
    """
    
    BASE_URL = "https://api.worldbank.org/v2"
    
    # Key macroeconomic indicators
    INDICATORS = {
        # GDP and Growth
        "gdp_current_usd": "NY.GDP.MKTP.CD",           # GDP (current US$)
        "gdp_growth": "NY.GDP.MKTP.KD.ZG",             # GDP growth (annual %)
        "gdp_per_capita": "NY.GDP.PCAP.CD",            # GDP per capita (current US$)
        
        # Inflation and Prices
        "inflation_cpi": "FP.CPI.TOTL.ZG",             # Inflation, consumer prices (annual %)
        
        # Employment
        "unemployment": "SL.UEM.TOTL.ZS",              # Unemployment, total (% of labor force)
        
        # Trade
        "exports_pct_gdp": "NE.EXP.GNFS.ZS",           # Exports of goods and services (% of GDP)
        "imports_pct_gdp": "NE.IMP.GNFS.ZS",           # Imports of goods and services (% of GDP)
        "trade_balance_pct_gdp": "NE.RSB.GNFS.ZS",     # External balance on goods and services (% of GDP)
        "current_account_pct_gdp": "BN.CAB.XOKA.GD.ZS", # Current account balance (% of GDP)
        
        # Population
        "population": "SP.POP.TOTL",                   # Population, total
        
        # Sectors (% of GDP)
        "agriculture_pct_gdp": "NV.AGR.TOTL.ZS",       # Agriculture, forestry, fishing (% of GDP)
        "industry_pct_gdp": "NV.IND.TOTL.ZS",          # Industry (including construction) (% of GDP)
        "services_pct_gdp": "NV.SRV.TOTL.ZS",          # Services (% of GDP)
        "manufacturing_pct_gdp": "NV.IND.MANF.ZS",     # Manufacturing (% of GDP)
    }
    
    # Country name to ISO code mapping (common countries)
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
        
        # Check predefined mapping first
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
    
    def get_country_info(self, country_code: str) -> Optional[CountryInfo]:
        """Get basic country information."""
        try:
            response = self.session.get(
                f"{self.BASE_URL}/country/{country_code}",
                params={"format": "json"}
            )
            response.raise_for_status()
            data = response.json()
            
            if len(data) >= 2 and data[1]:
                c = data[1][0]
                return CountryInfo(
                    id=c.get("id", ""),
                    name=c.get("name", ""),
                    region=c.get("region", {}).get("value", ""),
                    income_level=c.get("incomeLevel", {}).get("value", ""),
                    capital_city=c.get("capitalCity", "")
                )
        except Exception as e:
            print(f"[ERROR] Could not fetch country info: {e}")
        
        return None
    
    def get_indicator(
        self, 
        country_code: str, 
        indicator_code: str,
        start_year: int = 2018,
        end_year: int = 2024
    ) -> dict:
        """Fetch a specific indicator for a country.
        
        Returns:
            Dictionary with year as key and value as the indicator value.
        """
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
    
    def get_macroeconomic_data(self, country_name: str) -> dict:
        """Fetch all macroeconomic indicators for a country.
        
        Args:
            country_name: Name of the country (e.g., "India", "Brazil")
            
        Returns:
            Dictionary containing country info and all indicators with historical data.
        """
        # Get country code
        country_code = self.get_country_code(country_name)
        if not country_code:
            return {"error": f"Could not find country code for '{country_name}'"}
        
        # Get basic country info
        country_info = self.get_country_info(country_code)
        
        # Fetch all indicators
        indicators_data = {}
        for name, code in self.INDICATORS.items():
            print(f"  Fetching {name}...")
            indicators_data[name] = self.get_indicator(country_code, code)
        
        # Structure the result
        result = {
            "country_code": country_code,
            "country_name": country_info.name if country_info else country_name,
            "region": country_info.region if country_info else "",
            "income_level": country_info.income_level if country_info else "",
            "capital_city": country_info.capital_city if country_info else "",
            "indicators": indicators_data,
            "data_source": "World Bank Open Data API",
        }
        
        return result


# Quick test
if __name__ == "__main__":
    api = WorldBankAPI()
    print("Testing World Bank API for India...")
    data = api.get_macroeconomic_data("India")
    
    print(f"\nCountry: {data.get('country_name')}")
    print(f"Region: {data.get('region')}")
    print(f"Income Level: {data.get('income_level')}")
    print(f"Capital: {data.get('capital_city')}")
    print("\nIndicators fetched:")
    for name, values in data.get("indicators", {}).items():
        if values:
            latest_year = max(values.keys())
            print(f"  {name}: {values[latest_year]:.2f} ({latest_year})")
