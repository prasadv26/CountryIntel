"""FDI Agent - Fetches and analyzes Foreign Direct Investment data for a country."""
from typing import Optional

from config.settings import get_llm_client
from data_sources.fdi_data_api import FDIDataAPI
from data_sources.unctad_api import UNCTADData
from models.schemas import AgentOutput


class FDIAgent:
    """Agent responsible for gathering and analyzing FDI data.
    
    This agent:
    1. Fetches FDI indicators from World Bank API
    2. Fetches bilateral FDI and sector data from UNCTAD
    3. Cross-validates data between sources
    4. Uses LLM to analyze trends and generate insights
    5. Returns structured output with citations
    
    Data Sources:
    - World Bank Open Data (FDI flows, business climate)
    - UNCTAD World Investment Report (bilateral FDI, sectors)
    """
    
    AGENT_NAME = "FDIAgent"
    
    def __init__(self):
        """Initialize the FDI Agent."""
        # Initialize data source clients
        self.fdi_api = FDIDataAPI()  # World Bank
        self.unctad = UNCTADData()   # UNCTAD
        
        # Initialize LLM client (OpenAI or Azure OpenAI based on config)
        self.llm_client, self.model, self.provider = get_llm_client()
        
        if self.llm_client:
            print(f"[OK] {self.AGENT_NAME} initialized with {self.provider.upper()} LLM")
        else:
            print(f"[WARNING] {self.AGENT_NAME} running without LLM (no API key)")
    
    def _format_value(self, name: str, value: float) -> str:
        """Format a value based on indicator type."""
        if "usd" in name:
            if abs(value) >= 1e9:
                return f"${value/1e9:.2f} billion"
            elif abs(value) >= 1e6:
                return f"${value/1e6:.2f} million"
            else:
                return f"${value:,.0f}"
        elif "pct" in name:
            return f"{value:.2f}%"
        else:
            return f"{value:.2f}"
    
    def _prepare_data_for_llm(self, raw_data: dict) -> str:
        """Prepare the raw data as a formatted string for LLM analysis."""
        lines = [
            f"Country: {raw_data.get('country_name', 'Unknown')}",
            f"Country Code: {raw_data.get('country_code', 'Unknown')}",
            f"Data Sources: {', '.join(raw_data.get('sources', ['World Bank']))}",
            "",
            "="*50,
            "WORLD BANK DATA - FDI Indicators:",
            "="*50,
            ""
        ]
        
        indicators = raw_data.get("indicators", {})
        for name, data in indicators.items():
            if data:
                lines.append(f"{name}:")
                for year in sorted(data.keys(), reverse=True)[:7]:  # Last 7 years
                    value = data[year]
                    formatted = self._format_value(name, value)
                    lines.append(f"    {year}: {formatted}")
            else:
                lines.append(f"{name}: No data available")
            lines.append("")
        
        # Add UNCTAD FDI inflows for cross-reference
        unctad_inflows = raw_data.get("unctad_fdi_inflows", {})
        if unctad_inflows:
            lines.extend([
                "="*50,
                "UNCTAD DATA - FDI Inflows (for cross-reference):",
                "="*50,
                f"Source: {unctad_inflows.get('source', 'UNCTAD')}",
                ""
            ])
            values = unctad_inflows.get("values", {})
            for year in sorted(values.keys(), reverse=True)[:5]:
                lines.append(f"    {year}: ${values[year]:,.0f} million")
            lines.append("")
        
        # Add top source countries
        top_sources = raw_data.get("top_source_countries", {})
        if top_sources:
            lines.extend([
                "="*50,
                "TOP FDI SOURCE COUNTRIES (UNCTAD/National Sources):",
                "="*50,
                f"Year: {top_sources.get('year', 'N/A')}",
                f"Source: {top_sources.get('source', 'UNCTAD')}",
                ""
            ])
            for source in top_sources.get("data", []):
                lines.append(f"    {source['country']}: {source['share_pct']}% - {source.get('notes', '')}")
            lines.append("")
        
        # Add FDI by sector
        fdi_sectors = raw_data.get("fdi_by_sector", {})
        if fdi_sectors:
            lines.extend([
                "="*50,
                "FDI BY SECTOR (UNCTAD/National Sources):",
                "="*50,
                f"Year: {fdi_sectors.get('year', 'N/A')}",
                f"Source: {fdi_sectors.get('source', 'UNCTAD')}",
                ""
            ])
            for sector in fdi_sectors.get("data", []):
                lines.append(f"    {sector['sector']}: {sector['share_pct']}%")
            lines.append("")
        
        # Add derived metrics
        derived = raw_data.get("derived_metrics", {})
        if derived:
            lines.append("Derived Metrics:")
            for name, data in derived.items():
                if data:
                    lines.append(f"  {name}:")
                    for year in sorted(data.keys(), reverse=True)[:5]:
                        value = data[year]
                        formatted = self._format_value(name, value)
                        lines.append(f"      {year}: {formatted}")
        
        return "\n".join(lines)
    
    def _analyze_with_llm(self, data_str: str, country_name: str) -> str:
        """Use LLM to analyze the FDI data and generate insights."""
        if not self.llm_client:
            return "LLM analysis not available (no API key configured)"
        
        prompt = f"""You are an expert investment analyst specializing in Foreign Direct Investment (FDI) flows. 
You are analyzing FDI data for {country_name}.

Based on data from MULTIPLE SOURCES (World Bank and UNCTAD), provide a comprehensive FDI analysis.
Cross-reference the data between sources and note any important findings.

DATA:
{data_str}

Please provide your analysis in the following structure:

## Foreign Direct Investment (FDI) Overview

### Inbound FDI Trends
[Analyze FDI net inflows from both World Bank and UNCTAD data. Compare the sources. Are flows growing, stable, or declining?]

### Major Investing Countries
[Analyze the top FDI source countries from UNCTAD data. What are the main investment corridors? Why are these countries investing?]

### Key Sectors Attracting FDI
[Analyze the sector breakdown from UNCTAD data. Which sectors dominate? What does this say about the investment landscape?]

### Outbound FDI Trends
[Analyze FDI net outflows. Is this country becoming an outward investor?]

### Investment Climate Indicators
[Analyze ease of doing business, time/cost to start a business. How investor-friendly is the environment?]

### Data Cross-Validation
[Compare World Bank and UNCTAD FDI figures. Note any significant differences and explain possible reasons.]

### Key Insights for Investors
[List 5-6 bullet points with the most important takeaways for foreign investors. Include specific countries and sectors to watch.]

### Risks and Considerations
[Note any concerns, regulatory risks, or factors an investor should be aware of]

Be specific with numbers, years, and cite "World Bank" or "UNCTAD" when referencing data.
Keep the analysis professional and suitable for an investment report.
Focus on actionable insights for foreign investors considering this country.
"""
        
        try:
            response = self.llm_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert investment analyst providing FDI analysis for institutional investors."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=2000
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"LLM analysis failed: {str(e)}"
    
    def run(self, country_name: str) -> AgentOutput:
        """Run the FDI agent for a given country.
        
        Args:
            country_name: Name of the country to analyze (e.g., "India")
            
        Returns:
            AgentOutput with FDI data and analysis
        """
        print(f"\n{'='*60}")
        print(f"[{self.AGENT_NAME}] Starting analysis for: {country_name}")
        print(f"{'='*60}")
        
        errors = []
        warnings = []
        citations = []
        
        # Step 1: Fetch data from World Bank
        print("\n[Step 1/3] Fetching FDI data from World Bank API...")
        raw_data = self.fdi_api.get_fdi_data(country_name)
        
        if "error" in raw_data:
            return AgentOutput(
                agent_name=self.AGENT_NAME,
                country_name=country_name,
                status="error",
                errors=[raw_data["error"]]
            )
        
        citations.append("World Bank Open Data, https://data.worldbank.org")
        
        # Step 2: Fetch UNCTAD data (bilateral FDI, sectors)
        print("\n[Step 2/3] Fetching bilateral FDI and sector data from UNCTAD...")
        unctad_data = self.unctad.get_fdi_data(country_name)
        
        if "error" not in unctad_data:
            # Add UNCTAD FDI inflows for comparison
            if unctad_data.get("fdi_inflows"):
                raw_data["unctad_fdi_inflows"] = unctad_data["fdi_inflows"]
            
            # Add top source countries
            if unctad_data.get("top_source_countries"):
                raw_data["top_source_countries"] = unctad_data["top_source_countries"]
                sources = unctad_data["top_source_countries"].get("data", [])
                print(f"  Top FDI sources: {', '.join([s['country'] for s in sources[:3]])}")
            
            # Add FDI by sector
            if unctad_data.get("fdi_by_sector"):
                raw_data["fdi_by_sector"] = unctad_data["fdi_by_sector"]
                sectors = unctad_data["fdi_by_sector"].get("data", [])
                print(f"  Top sectors: {', '.join([s['sector'] for s in sectors[:3]])}")
            
            # Add citations
            for citation in unctad_data.get("citations", []):
                if citation not in citations:
                    citations.append(citation)
        else:
            warnings.append("UNCTAD bilateral FDI data not available for this country")
        
        # Add sources and citations to raw_data
        raw_data["sources"] = ["World Bank Open Data", "UNCTAD World Investment Report"]
        raw_data["citations"] = citations
        
        # Check for data gaps in World Bank indicators
        indicators = raw_data.get("indicators", {})
        for name, data in indicators.items():
            if not data:
                warnings.append(f"No data available for: {name}")
        
        # Display fetched data
        print("\n  Data retrieved successfully!")
        print(f"  Country: {raw_data.get('country_name')}")
        print(f"  Sources: {', '.join(raw_data['sources'])}")
        
        print("\n  Latest FDI Indicator Values:")
        for name, data in indicators.items():
            if data:
                latest_year = max(data.keys())
                val = data[latest_year]
                formatted = self._format_value(name, val)
                print(f"    {name}: {formatted} ({latest_year})")
            else:
                print(f"    {name}: No data")
        
        # Step 3: Analyze with LLM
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
    print("Testing FDI Agent for India...")
    agent = FDIAgent()
    result = agent.run("India")
    
    print(f"\n{'='*60}")
    print("AGENT OUTPUT")
    print(f"{'='*60}")
    print(f"Status: {result.status}")
    print(f"Warnings: {len(result.warnings)}")
    print(f"Errors: {len(result.errors)}")
    print(f"\n--- ANALYSIS ---\n")
    print(result.analysis)
