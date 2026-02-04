"""Political and Governance Data API client."""
import requests
from typing import Optional
from dataclasses import dataclass


@dataclass
class GovernanceIndicators:
    """World Bank Governance Indicators."""
    control_of_corruption: Optional[float] = None  # -2.5 to 2.5
    government_effectiveness: Optional[float] = None
    political_stability: Optional[float] = None
    regulatory_quality: Optional[float] = None
    rule_of_law: Optional[float] = None
    voice_and_accountability: Optional[float] = None


class PoliticalDataAPI:
    """Client for fetching political and governance data.
    
    Data Sources:
    1. World Bank Governance Indicators (WGI)
    2. REST Countries API for basic political info
    """
    
    WORLD_BANK_URL = "https://api.worldbank.org/v2"
    REST_COUNTRIES_URL = "https://restcountries.com/v3.1"
    
    # World Bank Governance Indicators
    # These range from -2.5 (weak) to 2.5 (strong)
    GOVERNANCE_INDICATORS = {
        "control_of_corruption": "CC.EST",           # Control of Corruption
        "government_effectiveness": "GE.EST",        # Government Effectiveness
        "political_stability": "PV.EST",             # Political Stability and Absence of Violence
        "regulatory_quality": "RQ.EST",              # Regulatory Quality
        "rule_of_law": "RL.EST",                     # Rule of Law
        "voice_and_accountability": "VA.EST",        # Voice and Accountability
    }
    
    # Additional relevant indicators
    ADDITIONAL_INDICATORS = {
        # Transparency and Institutions
        "tax_revenue_pct_gdp": "GC.TAX.TOTL.GD.ZS",           # Tax revenue (% of GDP)
        "gov_expenditure_pct_gdp": "GC.XPN.TOTL.GD.ZS",       # Government expenditure (% of GDP)
        "military_expenditure_pct_gdp": "MS.MIL.XPND.GD.ZS",  # Military expenditure (% of GDP)
        
        # Human Development related (governance outcomes)
        "life_expectancy": "SP.DYN.LE00.IN",                  # Life expectancy at birth
        "literacy_rate": "SE.ADT.LITR.ZS",                    # Adult literacy rate
        "school_enrollment": "SE.SEC.ENRR",                   # Secondary school enrollment
    }
    
    # Country name to ISO code mapping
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
    
    # ISO Alpha-3 to Alpha-2 mapping for REST Countries API
    ALPHA3_TO_ALPHA2 = {
        "IND": "IN", "BRA": "BR", "CHN": "CN", "USA": "US", "DEU": "DE",
        "JPN": "JP", "GBR": "GB", "FRA": "FR", "ITA": "IT", "CAN": "CA",
        "AUS": "AU", "KOR": "KR", "MEX": "MX", "IDN": "ID", "RUS": "RU",
        "ZAF": "ZA", "SAU": "SA", "TUR": "TR", "ARG": "AR", "NGA": "NG",
        "EGY": "EG", "PAK": "PK", "BGD": "BD", "VNM": "VN", "THA": "TH",
        "MYS": "MY", "SGP": "SG", "PHL": "PH", "POL": "PL", "NLD": "NL",
        "SWE": "SE", "CHE": "CH", "ESP": "ES", "ARE": "AE",
    }
    
    def __init__(self):
        self.session = requests.Session()
    
    def get_country_code(self, country_name: str) -> Optional[str]:
        """Get ISO 3166-1 alpha-3 code for a country name."""
        normalized = country_name.lower().strip()
        return self.COUNTRY_CODES.get(normalized)
    
    def get_indicator(
        self, 
        country_code: str, 
        indicator_code: str,
        start_year: int = 2015,
        end_year: int = 2024
    ) -> dict:
        """Fetch a specific indicator from World Bank."""
        try:
            response = self.session.get(
                f"{self.WORLD_BANK_URL}/country/{country_code}/indicator/{indicator_code}",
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
    
    def get_country_basic_info(self, country_code: str) -> dict:
        """Get basic country info from REST Countries API."""
        alpha2 = self.ALPHA3_TO_ALPHA2.get(country_code)
        if not alpha2:
            return {}
        
        try:
            response = self.session.get(
                f"{self.REST_COUNTRIES_URL}/alpha/{alpha2}",
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            
            if data and len(data) > 0:
                country = data[0]
                
                # Extract relevant political info
                return {
                    "official_name": country.get("name", {}).get("official", ""),
                    "common_name": country.get("name", {}).get("common", ""),
                    "capital": country.get("capital", [""])[0] if country.get("capital") else "",
                    "region": country.get("region", ""),
                    "subregion": country.get("subregion", ""),
                    "population": country.get("population", 0),
                    "area_sq_km": country.get("area", 0),
                    "currencies": list(country.get("currencies", {}).keys()),
                    "languages": list(country.get("languages", {}).values()),
                    "borders": country.get("borders", []),
                    "un_member": country.get("unMember", False),
                    "independent": country.get("independent", True),
                    "government_form": self._infer_government_form(country),
                    "flag_emoji": country.get("flag", ""),
                }
        except Exception as e:
            print(f"[WARNING] Could not fetch REST Countries data: {e}")
        
        return {}
    
    def _infer_government_form(self, country_data: dict) -> str:
        """Infer government form from country data (REST Countries doesn't provide this directly)."""
        # This is a simplified inference - in reality, we'd need a separate data source
        # For the POC, we'll let the LLM provide this based on its knowledge
        return "See analysis below"
    
    def get_governance_indicators(self, country_code: str) -> dict:
        """Fetch World Bank Governance Indicators."""
        print("  Fetching governance indicators...")
        indicators = {}
        
        for name, code in self.GOVERNANCE_INDICATORS.items():
            print(f"    Fetching {name}...")
            indicators[name] = self.get_indicator(country_code, code)
        
        return indicators
    
    def get_additional_indicators(self, country_code: str) -> dict:
        """Fetch additional governance-related indicators."""
        print("  Fetching additional indicators...")
        indicators = {}
        
        for name, code in self.ADDITIONAL_INDICATORS.items():
            print(f"    Fetching {name}...")
            indicators[name] = self.get_indicator(country_code, code)
        
        return indicators
    
    def get_political_data(self, country_name: str) -> dict:
        """Fetch all political and governance data for a country.
        
        Args:
            country_name: Name of the country (e.g., "India", "Brazil")
            
        Returns:
            Dictionary containing governance indicators and political info.
        """
        # Get country code
        country_code = self.get_country_code(country_name)
        if not country_code:
            return {"error": f"Could not find country code for '{country_name}'"}
        
        print(f"\n[PoliticalDataAPI] Fetching data for {country_name} ({country_code})")
        
        # Get basic country info
        print("  Fetching basic country info...")
        basic_info = self.get_country_basic_info(country_code)
        
        # Get governance indicators
        governance = self.get_governance_indicators(country_code)
        
        # Get additional indicators
        additional = self.get_additional_indicators(country_code)
        
        # Calculate governance score summary
        governance_summary = self._calculate_governance_summary(governance)
        
        # Structure the result
        result = {
            "country_code": country_code,
            "country_name": country_name,
            "basic_info": basic_info,
            "governance_indicators": governance,
            "additional_indicators": additional,
            "governance_summary": governance_summary,
            "data_source": "World Bank Governance Indicators, REST Countries API",
        }
        
        return result
    
    def _calculate_governance_summary(self, governance: dict) -> dict:
        """Calculate summary statistics for governance indicators."""
        summary = {
            "latest_values": {},
            "average_score": None,
            "strongest_area": None,
            "weakest_area": None,
        }
        
        latest_values = {}
        for name, data in governance.items():
            if data:
                latest_year = max(data.keys())
                latest_values[name] = {
                    "value": data[latest_year],
                    "year": latest_year,
                    "interpretation": self._interpret_governance_score(data[latest_year])
                }
        
        summary["latest_values"] = latest_values
        
        if latest_values:
            values = [v["value"] for v in latest_values.values()]
            summary["average_score"] = sum(values) / len(values)
            
            # Find strongest and weakest
            sorted_indicators = sorted(latest_values.items(), key=lambda x: x[1]["value"], reverse=True)
            summary["strongest_area"] = sorted_indicators[0][0] if sorted_indicators else None
            summary["weakest_area"] = sorted_indicators[-1][0] if sorted_indicators else None
        
        return summary
    
    def _interpret_governance_score(self, score: float) -> str:
        """Interpret a governance indicator score (-2.5 to 2.5 scale)."""
        if score >= 1.5:
            return "Very Strong"
        elif score >= 0.5:
            return "Strong"
        elif score >= 0:
            return "Moderate"
        elif score >= -0.5:
            return "Weak"
        elif score >= -1.5:
            return "Very Weak"
        else:
            return "Critical"


# Quick test
if __name__ == "__main__":
    api = PoliticalDataAPI()
    print("Testing Political Data API for India...")
    data = api.get_political_data("India")
    
    print(f"\n{'='*60}")
    print("BASIC INFO:")
    basic = data.get("basic_info", {})
    print(f"  Official Name: {basic.get('official_name', 'N/A')}")
    print(f"  Capital: {basic.get('capital', 'N/A')}")
    print(f"  Region: {basic.get('region', 'N/A')} / {basic.get('subregion', 'N/A')}")
    print(f"  Languages: {', '.join(basic.get('languages', []))}")
    print(f"  UN Member: {basic.get('un_member', 'N/A')}")
    
    print(f"\n{'='*60}")
    print("GOVERNANCE INDICATORS (Latest):")
    summary = data.get("governance_summary", {})
    for name, info in summary.get("latest_values", {}).items():
        print(f"  {name}: {info['value']:.2f} ({info['interpretation']}) - {info['year']}")
    
    print(f"\n  Average Score: {summary.get('average_score', 0):.2f}")
    print(f"  Strongest: {summary.get('strongest_area', 'N/A')}")
    print(f"  Weakest: {summary.get('weakest_area', 'N/A')}")
