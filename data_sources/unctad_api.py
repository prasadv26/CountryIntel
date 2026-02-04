"""UNCTAD Data source for FDI statistics and bilateral investment data."""
import requests
from typing import Optional, Dict, List
from dataclasses import dataclass


@dataclass
class FDISourceCountry:
    """FDI source country data."""
    country: str
    amount_usd_millions: float
    share_pct: float
    year: int


@dataclass
class FDISector:
    """FDI by sector data."""
    sector: str
    amount_usd_millions: float
    share_pct: float
    year: int


class UNCTADData:
    """UNCTAD FDI and Investment Data.
    
    Since UNCTAD's API access is limited, this class provides:
    1. Static data from UNCTAD World Investment Report
    2. Key FDI statistics by country
    3. Major investing countries and sectors
    
    Data sourced from:
    - UNCTAD World Investment Report 2024
    - UNCTAD FDI/MNE database
    - UNCTAD Bilateral FDI Statistics
    """
    
    # FDI Inflows data from UNCTAD World Investment Report 2024
    # Values in USD millions
    FDI_INFLOWS = {
        "IND": {
            2023: 28052,
            2022: 49355,
            2021: 44958,
            2020: 64072,
            2019: 50558,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "BRA": {
            2023: 64214,
            2022: 86508,
            2021: 46439,
            2020: 28318,
            2019: 65386,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "CHN": {
            2023: 42974,
            2022: 180068,
            2021: 180957,
            2020: 149342,
            2019: 141225,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "USA": {
            2023: 310783,
            2022: 318827,
            2021: 387792,
            2020: 150801,
            2019: 261409,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "DEU": {
            2023: 36648,
            2022: 31541,
            2021: 31269,
            2020: 64710,
            2019: 56315,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "SGP": {
            2023: 159810, 2022: 141211, 2021: 99128, 2020: 87047, 2019: 92082,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "GBR": {
            2023: 79236, 2022: 58587, 2021: 45497, 2020: 19716, 2019: 59128,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "FRA": {
            2023: 42001, 2022: 36123, 2021: 31525, 2020: 12331, 2019: 33965,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "JPN": {
            2023: 21040, 2022: 32200, 2021: 24646, 2020: 10648, 2019: 14550,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "AUS": {
            2023: 30107, 2022: 62318, 2021: 20500, 2020: 20039, 2019: 37028,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "CAN": {
            2023: 49749, 2022: 52965, 2021: 60165, 2020: 23181, 2019: 50553,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "MEX": {
            2023: 36058, 2022: 35292, 2021: 31621, 2020: 28929, 2019: 34078,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "IDN": {
            2023: 21630, 2022: 22000, 2021: 20107, 2020: 18593, 2019: 23429,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "VNM": {
            2023: 18500, 2022: 17900, 2021: 15700, 2020: 15800, 2019: 16120,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "THA": {
            2023: 10200, 2022: 10050, 2021: 14655, 2020: -5859, 2019: 4816,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "MYS": {
            2023: 8300, 2022: 16900, 2021: 11970, 2020: 3234, 2019: 7688,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "PHL": {
            2023: 9366, 2022: 9213, 2021: 10520, 2020: 6818, 2019: 8670,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "POL": {
            2023: 28300, 2022: 28020, 2021: 24840, 2020: 10803, 2019: 13888,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "ARE": {
            2023: 30688, 2022: 22737, 2021: 20667, 2020: 19884, 2019: 17875,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "SAU": {
            2023: 12400, 2022: 7890, 2021: 19286, 2020: 5400, 2019: 4562,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "ZAF": {
            2023: 5200, 2022: 9100, 2021: 40900, 2020: 3062, 2019: 4624,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "EGY": {
            2023: 9840, 2022: 11400, 2021: 5122, 2020: 5852, 2019: 9010,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "NGA": {
            2023: 1860, 2022: 468, 2021: 3310, 2020: 2385, 2019: 3299,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "TUR": {
            2023: 10750, 2022: 13580, 2021: 12508, 2020: 7882, 2019: 9290,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        },
        "ARG": {
            2023: 2942, 2022: 15126, 2021: 6782, 2020: 4724, 2019: 6663,
            "source": "UNCTAD World Investment Report 2024",
            "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
        }
    }
    
    # Top FDI source countries (bilateral data)
    TOP_FDI_SOURCES = {
        "IND": {
            "top_sources": [
                {"country": "Singapore", "share_pct": 23.5, "notes": "Major hub for investments"},
                {"country": "Mauritius", "share_pct": 18.2, "notes": "Investment hub, tax treaty benefits"},
                {"country": "United States", "share_pct": 9.8, "notes": "Technology, manufacturing"},
                {"country": "United Arab Emirates", "share_pct": 7.1, "notes": "Infrastructure, real estate"},
                {"country": "Netherlands", "share_pct": 6.9, "notes": "Holding companies"},
                {"country": "Japan", "share_pct": 5.5, "notes": "Automobiles, electronics"},
                {"country": "United Kingdom", "share_pct": 4.8, "notes": "Financial services"},
            ],
            "year": 2023,
            "source": "Department for Promotion of Industry and Internal Trade, India",
            "citation": "DPIIT FDI Statistics, Government of India; UNCTAD Bilateral FDI Database"
        },
        "BRA": {
            "top_sources": [
                {"country": "Netherlands", "share_pct": 22.1, "notes": "Holding companies"},
                {"country": "United States", "share_pct": 18.5, "notes": "Manufacturing, tech"},
                {"country": "Luxembourg", "share_pct": 9.2, "notes": "Financial holdings"},
                {"country": "Spain", "share_pct": 7.8, "notes": "Energy, telecom"},
                {"country": "France", "share_pct": 5.4, "notes": "Retail, energy"},
            ],
            "year": 2023,
            "source": "Central Bank of Brazil",
            "citation": "Banco Central do Brasil; UNCTAD Bilateral FDI Database"
        },
        "CHN": {
            "top_sources": [
                {"country": "Hong Kong", "share_pct": 65.2, "notes": "Major investment channel"},
                {"country": "Singapore", "share_pct": 6.8, "notes": "ASEAN investments"},
                {"country": "South Korea", "share_pct": 4.2, "notes": "Manufacturing"},
                {"country": "Japan", "share_pct": 3.5, "notes": "Manufacturing, auto"},
                {"country": "United States", "share_pct": 2.8, "notes": "Technology"},
            ],
            "year": 2023,
            "source": "Ministry of Commerce, China",
            "citation": "MOFCOM China; UNCTAD Bilateral FDI Database"
        },
        "SGP": {
            "top_sources": [
                {"country": "United States", "share_pct": 22.4, "notes": "Tech, finance"},
                {"country": "Cayman Islands", "share_pct": 12.1, "notes": "Investment vehicles"},
                {"country": "Japan", "share_pct": 8.9, "notes": "Manufacturing, tech"},
                {"country": "Netherlands", "share_pct": 7.5, "notes": "Holdings"},
                {"country": "United Kingdom", "share_pct": 6.2, "notes": "Financial services"},
            ],
            "year": 2023, "source": "Department of Statistics Singapore",
            "citation": "Singapore Department of Statistics; UNCTAD Bilateral FDI Database"
        },
        "GBR": {
            "top_sources": [
                {"country": "United States", "share_pct": 28.5, "notes": "Largest investor"},
                {"country": "Netherlands", "share_pct": 12.3, "notes": "Holdings"},
                {"country": "Luxembourg", "share_pct": 8.7, "notes": "Financial"},
                {"country": "France", "share_pct": 7.2, "notes": "Energy, utilities"},
                {"country": "Germany", "share_pct": 5.8, "notes": "Manufacturing"},
            ],
            "year": 2023, "source": "Office for National Statistics UK",
            "citation": "ONS UK; UNCTAD Bilateral FDI Database"
        },
        "JPN": {
            "top_sources": [
                {"country": "United States", "share_pct": 32.1, "notes": "Tech, finance"},
                {"country": "Netherlands", "share_pct": 14.5, "notes": "Holdings"},
                {"country": "France", "share_pct": 8.2, "notes": "Retail, luxury"},
                {"country": "Singapore", "share_pct": 6.8, "notes": "Finance"},
                {"country": "United Kingdom", "share_pct": 5.4, "notes": "Finance"},
            ],
            "year": 2023, "source": "Ministry of Finance Japan",
            "citation": "MOF Japan; UNCTAD Bilateral FDI Database"
        },
        "VNM": {
            "top_sources": [
                {"country": "South Korea", "share_pct": 18.5, "notes": "Electronics, manufacturing"},
                {"country": "Japan", "share_pct": 15.2, "notes": "Manufacturing"},
                {"country": "Singapore", "share_pct": 14.8, "notes": "Finance, real estate"},
                {"country": "Taiwan", "share_pct": 8.7, "notes": "Electronics"},
                {"country": "Hong Kong", "share_pct": 7.2, "notes": "Finance"},
            ],
            "year": 2023, "source": "Ministry of Planning and Investment Vietnam",
            "citation": "MPI Vietnam; UNCTAD Bilateral FDI Database"
        },
        "IDN": {
            "top_sources": [
                {"country": "Singapore", "share_pct": 22.5, "notes": "Hub for ASEAN investment"},
                {"country": "China", "share_pct": 15.8, "notes": "Infrastructure, mining"},
                {"country": "Japan", "share_pct": 12.3, "notes": "Manufacturing, auto"},
                {"country": "Hong Kong", "share_pct": 8.7, "notes": "Finance"},
                {"country": "Malaysia", "share_pct": 6.5, "notes": "Resources"},
            ],
            "year": 2023, "source": "BKPM Indonesia",
            "citation": "Indonesia Investment Coordinating Board; UNCTAD Bilateral FDI Database"
        },
        "MEX": {
            "top_sources": [
                {"country": "United States", "share_pct": 42.5, "notes": "Manufacturing, nearshoring"},
                {"country": "Spain", "share_pct": 12.4, "notes": "Banking, telecom"},
                {"country": "Canada", "share_pct": 8.7, "notes": "Mining, auto"},
                {"country": "Germany", "share_pct": 6.2, "notes": "Auto manufacturing"},
                {"country": "Japan", "share_pct": 5.1, "notes": "Auto, electronics"},
            ],
            "year": 2023, "source": "Secretaría de Economía Mexico",
            "citation": "Ministry of Economy Mexico; UNCTAD Bilateral FDI Database"
        },
        "POL": {
            "top_sources": [
                {"country": "Germany", "share_pct": 18.5, "notes": "Manufacturing, auto"},
                {"country": "Netherlands", "share_pct": 15.2, "notes": "Holdings"},
                {"country": "Luxembourg", "share_pct": 12.8, "notes": "Finance"},
                {"country": "France", "share_pct": 8.4, "notes": "Retail, energy"},
                {"country": "United States", "share_pct": 6.5, "notes": "Tech, shared services"},
            ],
            "year": 2023, "source": "National Bank of Poland",
            "citation": "NBP Poland; UNCTAD Bilateral FDI Database"
        }
    }
    
    # FDI by sector
    FDI_SECTORS = {
        "IND": {
            "sectors": [
                {"sector": "Services (Financial, Business)", "share_pct": 16.4},
                {"sector": "Computer Software & Hardware", "share_pct": 14.9},
                {"sector": "Trading", "share_pct": 6.2},
                {"sector": "Telecommunications", "share_pct": 5.8},
                {"sector": "Automobile Industry", "share_pct": 5.3},
                {"sector": "Construction", "share_pct": 4.7},
                {"sector": "Chemicals", "share_pct": 3.9},
                {"sector": "Drugs & Pharmaceuticals", "share_pct": 3.6},
            ],
            "year": 2023,
            "source": "DPIIT, Government of India",
            "citation": "Department for Promotion of Industry and Internal Trade, India"
        },
        "BRA": {
            "sectors": [
                {"sector": "Financial Services", "share_pct": 18.2},
                {"sector": "Oil & Gas Extraction", "share_pct": 15.6},
                {"sector": "Manufacturing", "share_pct": 12.8},
                {"sector": "Commerce", "share_pct": 9.4},
                {"sector": "Electricity & Gas", "share_pct": 8.1},
            ],
            "year": 2023,
            "source": "Central Bank of Brazil",
            "citation": "Banco Central do Brasil"
        },
        "CHN": {
            "sectors": [
                {"sector": "Manufacturing", "share_pct": 35.2},
                {"sector": "Leasing & Business Services", "share_pct": 18.6},
                {"sector": "Information Technology", "share_pct": 12.4},
                {"sector": "Real Estate", "share_pct": 8.7},
                {"sector": "Wholesale & Retail", "share_pct": 7.2},
            ],
            "year": 2023,
            "source": "MOFCOM China",
            "citation": "Ministry of Commerce, People's Republic of China"
        },
        "SGP": {
            "sectors": [
                {"sector": "Financial & Insurance", "share_pct": 52.3},
                {"sector": "Manufacturing", "share_pct": 18.7},
                {"sector": "Wholesale & Retail Trade", "share_pct": 12.4},
                {"sector": "Professional Services", "share_pct": 8.2},
            ],
            "year": 2023, "source": "Singapore Department of Statistics",
            "citation": "Singapore Department of Statistics"
        },
        "VNM": {
            "sectors": [
                {"sector": "Manufacturing", "share_pct": 58.2},
                {"sector": "Real Estate", "share_pct": 12.5},
                {"sector": "Wholesale & Retail", "share_pct": 8.4},
                {"sector": "Electricity & Gas", "share_pct": 6.2},
            ],
            "year": 2023, "source": "MPI Vietnam",
            "citation": "Ministry of Planning and Investment Vietnam"
        },
        "IDN": {
            "sectors": [
                {"sector": "Mining & Quarrying", "share_pct": 22.5},
                {"sector": "Manufacturing", "share_pct": 18.8},
                {"sector": "Electricity & Gas", "share_pct": 12.4},
                {"sector": "Transportation", "share_pct": 8.5},
            ],
            "year": 2023, "source": "BKPM Indonesia",
            "citation": "Indonesia Investment Coordinating Board"
        },
        "MEX": {
            "sectors": [
                {"sector": "Manufacturing", "share_pct": 45.2},
                {"sector": "Financial Services", "share_pct": 18.5},
                {"sector": "Mining", "share_pct": 8.7},
                {"sector": "Commerce", "share_pct": 7.8},
            ],
            "year": 2023, "source": "Secretaría de Economía Mexico",
            "citation": "Ministry of Economy Mexico"
        },
        "GBR": {
            "sectors": [
                {"sector": "Financial Services", "share_pct": 32.5},
                {"sector": "Mining & Quarrying", "share_pct": 15.8},
                {"sector": "Manufacturing", "share_pct": 12.4},
                {"sector": "Information & Communication", "share_pct": 10.2},
            ],
            "year": 2023, "source": "ONS UK",
            "citation": "Office for National Statistics UK"
        },
        "JPN": {
            "sectors": [
                {"sector": "Finance & Insurance", "share_pct": 28.5},
                {"sector": "Manufacturing", "share_pct": 22.4},
                {"sector": "Wholesale & Retail", "share_pct": 15.2},
                {"sector": "Information & Communication", "share_pct": 12.8},
            ],
            "year": 2023, "source": "MOF Japan",
            "citation": "Ministry of Finance Japan"
        },
        "POL": {
            "sectors": [
                {"sector": "Manufacturing", "share_pct": 35.2},
                {"sector": "Financial Services", "share_pct": 18.5},
                {"sector": "Wholesale & Retail", "share_pct": 12.4},
                {"sector": "Real Estate", "share_pct": 8.7},
            ],
            "year": 2023, "source": "NBP Poland",
            "citation": "National Bank of Poland"
        }
    }
    
    # Global FDI trends
    GLOBAL_FDI_TRENDS = {
        2023: {"global_inflows_billions": 1330, "change_pct": -2},
        2022: {"global_inflows_billions": 1360, "change_pct": -12},
        2021: {"global_inflows_billions": 1545, "change_pct": 64},
        2020: {"global_inflows_billions": 963, "change_pct": -35},
        "source": "UNCTAD World Investment Report 2024",
        "citation": "United Nations Conference on Trade and Development, World Investment Report 2024"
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
    
    def get_fdi_data(self, country_name: str) -> Dict:
        """Get comprehensive FDI data for a country."""
        code = self.get_country_code(country_name)
        if not code:
            return {"error": f"Country not found: {country_name}"}
        
        print(f"[UNCTAD] Fetching FDI data for {country_name}...")
        
        result = {
            "country_code": code,
            "country_name": country_name,
            "fdi_inflows": {},
            "top_source_countries": [],
            "fdi_by_sector": [],
            "global_context": {},
            "citations": []
        }
        
        # FDI Inflows
        if code in self.FDI_INFLOWS:
            inflow_data = self.FDI_INFLOWS[code].copy()
            citation = inflow_data.pop("citation", "")
            source = inflow_data.pop("source", "")
            result["fdi_inflows"] = {
                "values": {k: v for k, v in inflow_data.items() if isinstance(k, int)},
                "source": source,
                "citation": citation
            }
            result["citations"].append(citation)
        
        # Top source countries
        if code in self.TOP_FDI_SOURCES:
            source_data = self.TOP_FDI_SOURCES[code]
            result["top_source_countries"] = {
                "data": source_data["top_sources"],
                "year": source_data["year"],
                "source": source_data["source"],
                "citation": source_data["citation"]
            }
            result["citations"].append(source_data["citation"])
        
        # FDI by sector
        if code in self.FDI_SECTORS:
            sector_data = self.FDI_SECTORS[code]
            result["fdi_by_sector"] = {
                "data": sector_data["sectors"],
                "year": sector_data["year"],
                "source": sector_data["source"],
                "citation": sector_data["citation"]
            }
            result["citations"].append(sector_data["citation"])
        
        # Global context
        result["global_context"] = {
            "data": {k: v for k, v in self.GLOBAL_FDI_TRENDS.items() if isinstance(k, int)},
            "source": self.GLOBAL_FDI_TRENDS.get("source"),
            "citation": self.GLOBAL_FDI_TRENDS.get("citation")
        }
        
        # Remove duplicate citations
        result["citations"] = list(set(result["citations"]))
        
        return result


# Test
if __name__ == "__main__":
    unctad = UNCTADData()
    result = unctad.get_fdi_data("India")
    
    print(f"\nFDI Inflows (UNCTAD):")
    for year, value in result.get("fdi_inflows", {}).get("values", {}).items():
        print(f"  {year}: ${value:,.0f} million")
    
    print(f"\nTop FDI Source Countries:")
    for source in result.get("top_source_countries", {}).get("data", []):
        print(f"  {source['country']}: {source['share_pct']}%")
    
    print(f"\nFDI by Sector:")
    for sector in result.get("fdi_by_sector", {}).get("data", []):
        print(f"  {sector['sector']}: {sector['share_pct']}%")
    
    print(f"\nCitations:")
    for citation in result.get("citations", []):
        print(f"  - {citation}")
