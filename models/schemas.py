"""Pydantic schemas for structured data exchange between agents."""
from typing import Optional
from dataclasses import dataclass, field


@dataclass
class IndicatorValue:
    """A single indicator with its latest value and trend."""
    name: str
    latest_value: Optional[float] = None
    latest_year: Optional[int] = None
    previous_value: Optional[float] = None
    previous_year: Optional[int] = None
    unit: str = ""
    trend: str = ""  # "increasing", "decreasing", "stable"


@dataclass
class MacroeconomicsData:
    """Structured macroeconomic data for a country."""
    country_name: str
    country_code: str
    region: str = ""
    income_level: str = ""
    capital_city: str = ""
    
    # Key indicators
    gdp_current_usd: Optional[IndicatorValue] = None
    gdp_growth: Optional[IndicatorValue] = None
    gdp_per_capita: Optional[IndicatorValue] = None
    inflation: Optional[IndicatorValue] = None
    unemployment: Optional[IndicatorValue] = None
    
    # Trade indicators
    exports_pct_gdp: Optional[IndicatorValue] = None
    imports_pct_gdp: Optional[IndicatorValue] = None
    trade_balance_pct_gdp: Optional[IndicatorValue] = None
    current_account_pct_gdp: Optional[IndicatorValue] = None
    
    # Sector composition
    agriculture_pct_gdp: Optional[IndicatorValue] = None
    industry_pct_gdp: Optional[IndicatorValue] = None
    services_pct_gdp: Optional[IndicatorValue] = None
    manufacturing_pct_gdp: Optional[IndicatorValue] = None
    
    # Population
    population: Optional[IndicatorValue] = None
    
    # Analysis
    analysis_summary: str = ""
    key_insights: list = field(default_factory=list)
    data_gaps: list = field(default_factory=list)


@dataclass 
class AgentOutput:
    """Standard output format for all agents."""
    agent_name: str
    country_name: str
    status: str  # "success", "partial", "error"
    data: Optional[dict] = None
    analysis: str = ""
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
