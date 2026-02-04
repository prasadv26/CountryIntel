"""IMF Data API client for fetching economic indicators and forecasts."""
import requests
from typing import Optional, Dict, List
from dataclasses import dataclass, field


@dataclass
class DataPoint:
    """A single data point with source citation."""
    value: float
    year: int
    source: str
    indicator_name: str
    unit: str = ""
    notes: str = ""


class IMFDataAPI:
    """Client for IMF Data API.
    
    Documentation: https://datahelp.imf.org/knowledgebase/articles/667681
    
    Key datasets:
    - WEO: World Economic Outlook (forecasts)
    - IFS: International Financial Statistics
    - DOT: Direction of Trade Statistics
    """
    
    BASE_URL = "http://dataservices.imf.org/REST/SDMX_JSON.svc"
    
    # Country name to IMF country code mapping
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
    }
    
    # WEO Indicator codes
    WEO_INDICATORS = {
        "gdp_current_prices": "NGDPD",      # GDP, current prices (USD billions)
        "gdp_growth": "NGDP_RPCH",          # GDP growth rate
        "gdp_per_capita": "NGDPDPC",        # GDP per capita, current prices
        "inflation_avg": "PCPIPCH",         # Inflation, average consumer prices
        "unemployment": "LUR",               # Unemployment rate
        "current_account_pct_gdp": "BCA_NGDPD",  # Current account balance (% of GDP)
        "gov_debt_pct_gdp": "GGXWDG_NGDP",  # Government gross debt (% of GDP)
        "gov_revenue_pct_gdp": "GGR_NGDP",  # Government revenue (% of GDP)
        "gov_expenditure_pct_gdp": "GGX_NGDP",  # Government expenditure (% of GDP)
        "fiscal_balance_pct_gdp": "GGXCNL_NGDP",  # Fiscal balance (% of GDP)
    }
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'Accept': 'application/json'
        })
    
    def get_country_code(self, country_name: str) -> Optional[str]:
        """Get IMF country code for a country name."""
        return self.COUNTRY_CODES.get(country_name.lower().strip())
    
    def _fetch_weo_data(self, country_code: str, indicator_code: str) -> Dict[int, float]:
        """Fetch data from World Economic Outlook database."""
        try:
            # WEO API endpoint
            url = f"{self.BASE_URL}/CompactData/WEO/{indicator_code}.{country_code}"
            
            response = self.session.get(url, timeout=15)
            
            if response.status_code != 200:
                return {}
            
            data = response.json()
            
            result = {}
            
            # Parse the SDMX-JSON response
            if "CompactData" in data:
                dataset = data["CompactData"].get("DataSet", {})
                series = dataset.get("Series", {})
                
                if isinstance(series, dict):
                    obs = series.get("Obs", [])
                    if isinstance(obs, list):
                        for ob in obs:
                            year = int(ob.get("@TIME_PERIOD", 0))
                            value = ob.get("@OBS_VALUE")
                            if year and value:
                                try:
                                    result[year] = float(value)
                                except ValueError:
                                    pass
            
            return result
            
        except Exception as e:
            print(f"[IMF API] Error fetching {indicator_code}: {e}")
            return {}
    
    def get_weo_indicators(self, country_name: str) -> Dict[str, Dict]:
        """Fetch World Economic Outlook data for a country.
        
        Returns:
            Dictionary with indicator data and source citations.
        """
        country_code = self.get_country_code(country_name)
        if not country_code:
            return {"error": f"Country not found: {country_name}"}
        
        print(f"[IMF API] Fetching WEO data for {country_name} ({country_code})...")
        
        indicators = {}
        
        for name, code in self.WEO_INDICATORS.items():
            print(f"  Fetching {name}...")
            data = self._fetch_weo_data(country_code, code)
            
            if data:
                indicators[name] = {
                    "values": data,
                    "source": "IMF World Economic Outlook Database",
                    "source_url": "https://www.imf.org/en/Publications/WEO",
                    "indicator_code": code
                }
        
        return {
            "country_code": country_code,
            "country_name": country_name,
            "indicators": indicators,
            "data_source": "IMF World Economic Outlook",
            "citation": "International Monetary Fund, World Economic Outlook Database"
        }
    
    def get_fiscal_data(self, country_name: str) -> Dict:
        """Get fiscal indicators (government debt, revenue, expenditure)."""
        country_code = self.get_country_code(country_name)
        if not country_code:
            return {}
        
        fiscal_indicators = ["gov_debt_pct_gdp", "gov_revenue_pct_gdp", 
                           "gov_expenditure_pct_gdp", "fiscal_balance_pct_gdp"]
        
        result = {}
        for ind in fiscal_indicators:
            code = self.WEO_INDICATORS.get(ind)
            if code:
                data = self._fetch_weo_data(country_code, code)
                if data:
                    result[ind] = {
                        "values": data,
                        "source": "IMF World Economic Outlook"
                    }
        
        return result


# Alternative approach using a simpler endpoint
class IMFSimpleAPI:
    """Simplified IMF data access using direct JSON endpoints."""
    
    # Pre-compiled WEO data for common countries (as fallback)
    # This would be updated periodically from IMF publications
    WEO_2024_DATA = {
        "IND": {
            "gdp_growth_2024": 6.8, "gdp_growth_2025": 6.5, "inflation_2024": 4.6,
            "gov_debt_pct_gdp": 83.2, "current_account_pct_gdp": -1.8,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "BRA": {
            "gdp_growth_2024": 3.0, "gdp_growth_2025": 2.2, "inflation_2024": 4.4,
            "gov_debt_pct_gdp": 87.6, "current_account_pct_gdp": -1.7,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "CHN": {
            "gdp_growth_2024": 4.8, "gdp_growth_2025": 4.5, "inflation_2024": 0.5,
            "gov_debt_pct_gdp": 83.6, "current_account_pct_gdp": 1.4,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "DEU": {
            "gdp_growth_2024": 0.0, "gdp_growth_2025": 0.8, "inflation_2024": 2.2,
            "gov_debt_pct_gdp": 62.7, "current_account_pct_gdp": 6.2,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "USA": {
            "gdp_growth_2024": 2.8, "gdp_growth_2025": 2.2, "inflation_2024": 2.9,
            "gov_debt_pct_gdp": 121.6, "current_account_pct_gdp": -2.9,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "SGP": {
            "gdp_growth_2024": 2.6, "gdp_growth_2025": 2.5, "inflation_2024": 2.8,
            "gov_debt_pct_gdp": 168.3, "current_account_pct_gdp": 19.0,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "JPN": {
            "gdp_growth_2024": 0.3, "gdp_growth_2025": 1.0, "inflation_2024": 2.5,
            "gov_debt_pct_gdp": 252.4, "current_account_pct_gdp": 3.5,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "GBR": {
            "gdp_growth_2024": 0.5, "gdp_growth_2025": 1.5, "inflation_2024": 2.5,
            "gov_debt_pct_gdp": 104.3, "current_account_pct_gdp": -3.1,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "FRA": {
            "gdp_growth_2024": 1.1, "gdp_growth_2025": 1.7, "inflation_2024": 2.4,
            "gov_debt_pct_gdp": 112.0, "current_account_pct_gdp": -0.7,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "ITA": {
            "gdp_growth_2024": 0.7, "gdp_growth_2025": 0.8, "inflation_2024": 1.3,
            "gov_debt_pct_gdp": 139.2, "current_account_pct_gdp": 0.8,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "CAN": {
            "gdp_growth_2024": 1.3, "gdp_growth_2025": 2.4, "inflation_2024": 2.5,
            "gov_debt_pct_gdp": 107.5, "current_account_pct_gdp": -1.0,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "AUS": {
            "gdp_growth_2024": 1.2, "gdp_growth_2025": 2.1, "inflation_2024": 3.5,
            "gov_debt_pct_gdp": 52.7, "current_account_pct_gdp": 1.4,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "KOR": {
            "gdp_growth_2024": 2.5, "gdp_growth_2025": 2.3, "inflation_2024": 2.5,
            "gov_debt_pct_gdp": 55.2, "current_account_pct_gdp": 3.5,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "MEX": {
            "gdp_growth_2024": 2.4, "gdp_growth_2025": 1.4, "inflation_2024": 4.5,
            "gov_debt_pct_gdp": 57.7, "current_account_pct_gdp": -1.2,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "IDN": {
            "gdp_growth_2024": 5.0, "gdp_growth_2025": 5.1, "inflation_2024": 2.8,
            "gov_debt_pct_gdp": 39.3, "current_account_pct_gdp": -0.5,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "TUR": {
            "gdp_growth_2024": 3.0, "gdp_growth_2025": 2.7, "inflation_2024": 58.9,
            "gov_debt_pct_gdp": 30.4, "current_account_pct_gdp": -2.3,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "SAU": {
            "gdp_growth_2024": 1.5, "gdp_growth_2025": 6.0, "inflation_2024": 1.9,
            "gov_debt_pct_gdp": 26.2, "current_account_pct_gdp": 4.5,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "ZAF": {
            "gdp_growth_2024": 1.1, "gdp_growth_2025": 1.5, "inflation_2024": 4.9,
            "gov_debt_pct_gdp": 73.7, "current_account_pct_gdp": -1.5,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "ARG": {
            "gdp_growth_2024": -3.5, "gdp_growth_2025": 5.0, "inflation_2024": 249.8,
            "gov_debt_pct_gdp": 89.5, "current_account_pct_gdp": 0.8,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "THA": {
            "gdp_growth_2024": 2.8, "gdp_growth_2025": 3.0, "inflation_2024": 0.5,
            "gov_debt_pct_gdp": 63.4, "current_account_pct_gdp": 1.2,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "MYS": {
            "gdp_growth_2024": 4.4, "gdp_growth_2025": 4.4, "inflation_2024": 2.0,
            "gov_debt_pct_gdp": 66.0, "current_account_pct_gdp": 2.5,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "VNM": {
            "gdp_growth_2024": 5.8, "gdp_growth_2025": 6.5, "inflation_2024": 4.0,
            "gov_debt_pct_gdp": 37.0, "current_account_pct_gdp": 5.0,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "PHL": {
            "gdp_growth_2024": 6.0, "gdp_growth_2025": 6.2, "inflation_2024": 3.5,
            "gov_debt_pct_gdp": 60.9, "current_account_pct_gdp": -2.8,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "NGA": {
            "gdp_growth_2024": 3.3, "gdp_growth_2025": 3.0, "inflation_2024": 26.3,
            "gov_debt_pct_gdp": 42.0, "current_account_pct_gdp": 0.5,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "EGY": {
            "gdp_growth_2024": 2.7, "gdp_growth_2025": 4.1, "inflation_2024": 32.5,
            "gov_debt_pct_gdp": 96.4, "current_account_pct_gdp": -5.5,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "POL": {
            "gdp_growth_2024": 3.0, "gdp_growth_2025": 3.5, "inflation_2024": 4.0,
            "gov_debt_pct_gdp": 53.7, "current_account_pct_gdp": 0.5,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "NLD": {
            "gdp_growth_2024": 0.6, "gdp_growth_2025": 1.4, "inflation_2024": 2.8,
            "gov_debt_pct_gdp": 46.5, "current_account_pct_gdp": 9.0,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "CHE": {
            "gdp_growth_2024": 1.3, "gdp_growth_2025": 1.5, "inflation_2024": 1.4,
            "gov_debt_pct_gdp": 38.3, "current_account_pct_gdp": 7.5,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "SWE": {
            "gdp_growth_2024": 0.6, "gdp_growth_2025": 2.1, "inflation_2024": 2.2,
            "gov_debt_pct_gdp": 33.2, "current_account_pct_gdp": 6.0,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "ESP": {
            "gdp_growth_2024": 2.4, "gdp_growth_2025": 2.1, "inflation_2024": 2.9,
            "gov_debt_pct_gdp": 105.5, "current_account_pct_gdp": 2.5,
            "source": "IMF World Economic Outlook, October 2024"
        },
        "ARE": {
            "gdp_growth_2024": 3.5, "gdp_growth_2025": 4.2, "inflation_2024": 2.3,
            "gov_debt_pct_gdp": 30.0, "current_account_pct_gdp": 8.0,
            "source": "IMF World Economic Outlook, October 2024"
        }
    }
    
    COUNTRY_CODES = {
        "india": "IND", "brazil": "BRA", "china": "CHN",
        "united states": "USA", "usa": "USA", "germany": "DEU",
        "singapore": "SGP", "japan": "JPN", "uk": "GBR",
        "united kingdom": "GBR", "france": "FRA", "italy": "ITA",
        "canada": "CAN", "australia": "AUS", "south korea": "KOR",
        "korea": "KOR", "mexico": "MEX", "indonesia": "IDN",
        "russia": "RUS", "south africa": "ZAF", "saudi arabia": "SAU",
        "turkey": "TUR", "argentina": "ARG", "nigeria": "NGA",
        "egypt": "EGY", "pakistan": "PAK", "bangladesh": "BGD",
        "vietnam": "VNM", "thailand": "THA", "malaysia": "MYS",
        "philippines": "PHL", "poland": "POL", "netherlands": "NLD",
        "sweden": "SWE", "switzerland": "CHE", "spain": "ESP",
        "uae": "ARE", "united arab emirates": "ARE"
    }
    
    def get_country_code(self, country_name: str) -> Optional[str]:
        return self.COUNTRY_CODES.get(country_name.lower().strip())
    
    def get_forecasts(self, country_name: str) -> Dict:
        """Get IMF forecasts for a country."""
        code = self.get_country_code(country_name)
        if code and code in self.WEO_2024_DATA:
            data = self.WEO_2024_DATA[code].copy()
            return {
                "country_code": code,
                "forecasts": data,
                "citation": data.get("source", "IMF World Economic Outlook")
            }
        return {}


# Test
if __name__ == "__main__":
    # Test simplified API
    api = IMFSimpleAPI()
    result = api.get_forecasts("India")
    print(f"IMF Forecasts for India:")
    for key, value in result.get("forecasts", {}).items():
        print(f"  {key}: {value}")
