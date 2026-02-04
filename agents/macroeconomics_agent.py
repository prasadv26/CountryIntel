"""Macroeconomics Agent - Fetches and analyzes macroeconomic data for a country."""
import json
from typing import Optional

from config.settings import get_llm_client
from data_sources.world_bank_api import WorldBankAPI
from data_sources.imf_api import IMFSimpleAPI
from models.schemas import AgentOutput


class MacroeconomicsAgent:
    """Agent responsible for gathering and analyzing macroeconomic data.
    
    This agent:
    1. Fetches macroeconomic indicators from World Bank API
    2. Fetches forecasts and fiscal data from IMF
    3. Cross-validates data between sources
    4. Uses LLM to analyze trends and generate insights
    5. Returns structured output with citations
    
    Data Sources:
    - World Bank Open Data (historical indicators)
    - IMF World Economic Outlook (forecasts, fiscal)
    """
    
    AGENT_NAME = "MacroeconomicsAgent"
    
    def __init__(self):
        """Initialize the Macroeconomics Agent."""
        # Initialize data source clients
        self.world_bank = WorldBankAPI()
        self.imf = IMFSimpleAPI()
        
        # Initialize LLM client (OpenAI or Azure OpenAI based on config)
        self.llm_client, self.model, self.provider = get_llm_client()
        
        if self.llm_client:
            print(f"[OK] {self.AGENT_NAME} initialized with {self.provider.upper()} LLM")
        else:
            print(f"[WARNING] {self.AGENT_NAME} running without LLM (no API key)")
    
    def _format_indicator_for_display(self, name: str, data: dict) -> str:
        """Format an indicator's historical data for display."""
        if not data:
            return f"  {name}: No data available"
        
        sorted_years = sorted(data.keys(), reverse=True)
        latest_year = sorted_years[0]
        latest_value = data[latest_year]
        
        # Format based on indicator type
        if "pct" in name or "growth" in name or "inflation" in name or "unemployment" in name:
            formatted = f"{latest_value:.1f}%"
        elif "gdp_current" in name:
            # Convert to trillions/billions
            if latest_value >= 1e12:
                formatted = f"${latest_value/1e12:.2f} trillion"
            elif latest_value >= 1e9:
                formatted = f"${latest_value/1e9:.2f} billion"
            else:
                formatted = f"${latest_value:,.0f}"
        elif "per_capita" in name:
            formatted = f"${latest_value:,.0f}"
        elif "population" in name:
            if latest_value >= 1e9:
                formatted = f"{latest_value/1e9:.2f} billion"
            elif latest_value >= 1e6:
                formatted = f"{latest_value/1e6:.1f} million"
            else:
                formatted = f"{latest_value:,.0f}"
        else:
            formatted = f"{latest_value:.2f}"
        
        return f"  {name}: {formatted} ({latest_year})"
    
    def _prepare_data_for_llm(self, raw_data: dict) -> str:
        """Prepare the raw data as a formatted string for LLM analysis."""
        lines = [
            f"Country: {raw_data.get('country_name', 'Unknown')}",
            f"Region: {raw_data.get('region', 'Unknown')}",
            f"Income Level: {raw_data.get('income_level', 'Unknown')}",
            f"Capital City: {raw_data.get('capital_city', 'Unknown')}",
            f"Data Sources: {', '.join(raw_data.get('sources', ['World Bank']))}",
            "",
            "="*50,
            "WORLD BANK DATA - Historical Indicators:",
            "="*50,
            ""
        ]
        
        indicators = raw_data.get("indicators", {})
        for name, data in indicators.items():
            if data:
                lines.append(f"{name}:")
                for year in sorted(data.keys(), reverse=True)[:5]:  # Last 5 years
                    value = data[year]
                    if "pct" in name or "growth" in name or "inflation" in name or "unemployment" in name:
                        lines.append(f"    {year}: {value:.2f}%")
                    elif "gdp_current" in name:
                        lines.append(f"    {year}: ${value/1e9:.2f} billion")
                    elif "per_capita" in name:
                        lines.append(f"    {year}: ${value:,.0f}")
                    elif "population" in name:
                        lines.append(f"    {year}: {value/1e6:.1f} million")
                    else:
                        lines.append(f"    {year}: {value:.2f}")
            else:
                lines.append(f"{name}: No data available")
            lines.append("")
        
        # Add IMF forecasts if available
        imf_forecasts = raw_data.get("imf_forecasts", {})
        if imf_forecasts:
            lines.extend([
                "="*50,
                "IMF WORLD ECONOMIC OUTLOOK - Forecasts:",
                "="*50,
                "",
                f"GDP Growth 2024 (forecast): {imf_forecasts.get('gdp_growth_2024', 'N/A')}%",
                f"GDP Growth 2025 (forecast): {imf_forecasts.get('gdp_growth_2025', 'N/A')}%",
                f"Inflation 2024 (forecast): {imf_forecasts.get('inflation_2024', 'N/A')}%",
                f"Government Debt (% of GDP): {imf_forecasts.get('gov_debt_pct_gdp', 'N/A')}%",
                f"Current Account (% of GDP): {imf_forecasts.get('current_account_pct_gdp', 'N/A')}%",
                "",
                f"Source: {imf_forecasts.get('source', 'IMF WEO')}",
                ""
            ])
        
        return "\n".join(lines)
    
    def _analyze_with_llm(self, data_str: str, country_name: str) -> str:
        """Use LLM to analyze the macroeconomic data and generate insights."""
        if not self.llm_client:
            return "LLM analysis not available (no API key configured)"
        
        prompt = f"""You are an expert economist analyzing macroeconomic data for {country_name}.

Based on data from MULTIPLE SOURCES (World Bank and IMF), provide a concise macroeconomic analysis.
Cross-reference the data and note any important findings from comparing sources.

DATA:
{data_str}

Please provide your analysis in the following structure:

## Macroeconomic Overview

### Economic Size and Growth
[Analyze GDP, GDP per capita, and growth trends. Include IMF forecasts for 2024-2025 if available. Compare to regional/global context.]

### Fiscal Position
[Analyze government debt, fiscal balance from IMF data if available. Comment on fiscal sustainability.]

### Inflation and Employment
[Analyze inflation trends and unemployment rates. Compare current data with IMF forecasts. Note any concerns.]

### Trade Profile
[Analyze exports, imports, trade balance, current account. Is this an export-oriented or import-dependent economy?]

### Economic Structure
[Analyze the composition of the economy - agriculture vs industry vs services. Is it diversifying?]

### Key Insights
[List 4-5 bullet points with the most important takeaways for an investor. Include forward-looking insights from IMF forecasts.]

### Data Quality Notes
[Note any discrepancies between sources or data gaps. List any important indicators that are missing.]

Be specific with numbers, years, and sources. Cite "World Bank" or "IMF" when referencing specific data.
Keep the analysis professional and suitable for an investment report.
"""
        
        try:
            response = self.llm_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert economist providing investment analysis."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=2000
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"LLM analysis failed: {str(e)}"
    
    def run(self, country_name: str) -> AgentOutput:
        """Run the macroeconomics agent for a given country.
        
        Args:
            country_name: Name of the country to analyze (e.g., "India")
            
        Returns:
            AgentOutput with macroeconomic data and analysis
        """
        print(f"\n{'='*60}")
        print(f"[{self.AGENT_NAME}] Starting analysis for: {country_name}")
        print(f"{'='*60}")
        
        errors = []
        warnings = []
        citations = []
        
        # Step 1: Fetch data from World Bank
        print("\n[Step 1/3] Fetching data from World Bank API...")
        raw_data = self.world_bank.get_macroeconomic_data(country_name)
        
        if "error" in raw_data:
            return AgentOutput(
                agent_name=self.AGENT_NAME,
                country_name=country_name,
                status="error",
                errors=[raw_data["error"]]
            )
        
        citations.append("World Bank Open Data, https://data.worldbank.org")
        
        # Step 2: Fetch IMF forecasts
        print("\n[Step 2/3] Fetching data from IMF World Economic Outlook...")
        imf_data = self.imf.get_forecasts(country_name)
        
        if imf_data and "forecasts" in imf_data:
            raw_data["imf_forecasts"] = imf_data["forecasts"]
            citations.append(imf_data.get("citation", "IMF World Economic Outlook Database"))
            print(f"  IMF GDP Growth Forecast 2024: {imf_data['forecasts'].get('gdp_growth_2024', 'N/A')}%")
            print(f"  IMF GDP Growth Forecast 2025: {imf_data['forecasts'].get('gdp_growth_2025', 'N/A')}%")
        else:
            warnings.append("IMF forecast data not available for this country")
        
        # Check for data gaps
        indicators = raw_data.get("indicators", {})
        for name, data in indicators.items():
            if not data:
                warnings.append(f"No data available for: {name}")
        
        # Add sources and citations to raw_data
        raw_data["sources"] = ["World Bank Open Data", "IMF World Economic Outlook"]
        raw_data["citations"] = citations
        
        # Step 3: Display fetched data
        print("\n  Data retrieved successfully!")
        print(f"  Country: {raw_data.get('country_name')}")
        print(f"  Region: {raw_data.get('region')}")
        print(f"  Income Level: {raw_data.get('income_level')}")
        print(f"  Sources: {', '.join(raw_data['sources'])}")
        
        print("\n  Latest Indicator Values:")
        for name, data in indicators.items():
            print(self._format_indicator_for_display(name, data))
        
        # Step 4: Analyze with LLM
        print("\n[Step 3/3] Generating LLM analysis...")
        data_str = self._prepare_data_for_llm(raw_data)
        analysis = self._analyze_with_llm(data_str, country_name)
        
        # Add citations to analysis
        if analysis and not analysis.startswith("LLM analysis"):
            analysis += "\n\n---\n**Data Sources:**\n"
            for citation in citations:
                analysis += f"- {citation}\n"
        
        print("\n[Complete] Analysis complete!")
        
        # Determine status
        if len(warnings) > 5:
            status = "partial"
        else:
            status = "success"
        
        return AgentOutput(
            agent_name=self.AGENT_NAME,
            country_name=country_name,
            status=status,
            data=raw_data,
            analysis=analysis,
            errors=errors,
            warnings=warnings
        )


# Test the agent
if __name__ == "__main__":
    print("Testing Macroeconomics Agent for India...")
    agent = MacroeconomicsAgent()
    result = agent.run("India")
    
    print(f"\n{'='*60}")
    print("AGENT OUTPUT")
    print(f"{'='*60}")
    print(f"Status: {result.status}")
    print(f"Warnings: {len(result.warnings)}")
    print(f"Errors: {len(result.errors)}")
    print(f"\n--- ANALYSIS ---\n")
    print(result.analysis)
