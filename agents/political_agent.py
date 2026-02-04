"""Political Agent - Fetches and analyzes political and governance data for a country."""
from typing import Optional

from config.settings import get_llm_client
from data_sources.political_data_api import PoliticalDataAPI
from models.schemas import AgentOutput


class PoliticalAgent:
    """Agent responsible for gathering and analyzing political/governance data.
    
    This agent:
    1. Fetches governance indicators from World Bank
    2. Fetches basic political info from REST Countries API
    3. Uses LLM to analyze and provide political context
    4. Returns structured output for downstream processing
    """
    
    AGENT_NAME = "PoliticalAgent"
    
    def __init__(self):
        """Initialize the Political Agent."""
        # Initialize Political Data API client
        self.political_api = PoliticalDataAPI()
        
        # Initialize LLM client (OpenAI or Azure OpenAI based on config)
        self.llm_client, self.model, self.provider = get_llm_client()
        
        if self.llm_client:
            print(f"[OK] {self.AGENT_NAME} initialized with {self.provider.upper()} LLM")
        else:
            print(f"[WARNING] {self.AGENT_NAME} running without LLM (no API key)")
    
    def _interpret_score(self, score: float) -> str:
        """Interpret a governance indicator score."""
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
    
    def _prepare_data_for_llm(self, raw_data: dict) -> str:
        """Prepare the raw data as a formatted string for LLM analysis."""
        lines = []
        
        # Basic Info
        basic = raw_data.get("basic_info", {})
        lines.extend([
            "BASIC COUNTRY INFORMATION:",
            f"  Official Name: {basic.get('official_name', 'N/A')}",
            f"  Capital: {basic.get('capital', 'N/A')}",
            f"  Region: {basic.get('region', 'N/A')} / {basic.get('subregion', 'N/A')}",
            f"  Population: {basic.get('population', 0):,}",
            f"  Area: {basic.get('area_sq_km', 0):,} sq km",
            f"  Languages: {', '.join(basic.get('languages', []))}",
            f"  Currencies: {', '.join(basic.get('currencies', []))}",
            f"  UN Member: {basic.get('un_member', 'N/A')}",
            f"  Independent: {basic.get('independent', 'N/A')}",
            f"  Neighboring Countries: {', '.join(basic.get('borders', []))}",
            ""
        ])
        
        # Governance Indicators
        lines.append("WORLD BANK GOVERNANCE INDICATORS:")
        lines.append("(Scale: -2.5 = weakest, +2.5 = strongest)")
        lines.append("")
        
        governance = raw_data.get("governance_indicators", {})
        for name, data in governance.items():
            if data:
                lines.append(f"  {name.replace('_', ' ').title()}:")
                for year in sorted(data.keys(), reverse=True)[:5]:
                    value = data[year]
                    interpretation = self._interpret_score(value)
                    lines.append(f"      {year}: {value:.2f} ({interpretation})")
            else:
                lines.append(f"  {name.replace('_', ' ').title()}: No data")
            lines.append("")
        
        # Governance Summary
        summary = raw_data.get("governance_summary", {})
        if summary.get("average_score") is not None:
            lines.extend([
                "GOVERNANCE SUMMARY:",
                f"  Average Governance Score: {summary['average_score']:.2f}",
                f"  Strongest Area: {summary.get('strongest_area', 'N/A').replace('_', ' ').title()}",
                f"  Weakest Area: {summary.get('weakest_area', 'N/A').replace('_', ' ').title()}",
                ""
            ])
        
        # Additional Indicators
        lines.append("ADDITIONAL GOVERNANCE-RELATED INDICATORS:")
        additional = raw_data.get("additional_indicators", {})
        for name, data in additional.items():
            if data:
                latest_year = max(data.keys())
                value = data[latest_year]
                if "pct" in name:
                    lines.append(f"  {name.replace('_', ' ').title()}: {value:.1f}% ({latest_year})")
                else:
                    lines.append(f"  {name.replace('_', ' ').title()}: {value:.1f} ({latest_year})")
            else:
                lines.append(f"  {name.replace('_', ' ').title()}: No data")
        
        return "\n".join(lines)
    
    def _analyze_with_llm(self, data_str: str, country_name: str) -> str:
        """Use LLM to analyze the political data and generate insights."""
        if not self.llm_client:
            return "LLM analysis not available (no API key configured)"
        
        prompt = f"""You are an expert political analyst specializing in country risk assessment for international investors.
You are analyzing political and governance data for {country_name}.

Based on the following data and your knowledge, provide a comprehensive political analysis.

DATA:
{data_str}

Please provide your analysis in the following structure:

## Political and Governance Landscape

### Political System
[Describe the type of government (democracy, republic, monarchy, etc.), political structure, and how power is organized. Include information about the executive, legislative, and judicial branches.]

### Current Leadership
[Provide information about the current head of state, head of government, and key political figures. Include the ruling party/coalition and any notable recent political developments.]

### Governance Quality Assessment
[Analyze the World Bank Governance Indicators. What do they tell us about:
- Government effectiveness and bureaucratic quality
- Rule of law and judicial independence
- Control of corruption
- Political stability
- Regulatory environment]

### Key Decision-Making Bodies
[Identify the key institutions and bodies that influence economic policy, investment decisions, and business regulation. Include central bank, key ministries, regulatory agencies, etc.]

### Geopolitical Considerations
[Analyze the country's regional position, key alliances, potential tensions, and how geopolitical factors might affect foreign investment.]

### Key Insights for Investors
[List 4-5 bullet points with the most important political/governance takeaways for foreign investors]

### Political Risks
[Identify key political risks that investors should monitor:
- Regulatory risks
- Political stability concerns
- Policy continuity risks
- Geopolitical risks]

Be specific and factual. Keep the analysis professional and suitable for an investment report.
Focus on factors that would be most relevant to foreign investors.
"""
        
        try:
            response = self.llm_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert political analyst providing country risk assessment for institutional investors. Use your knowledge to supplement the data provided."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=2500
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"LLM analysis failed: {str(e)}"
    
    def run(self, country_name: str) -> AgentOutput:
        """Run the political agent for a given country.
        
        Args:
            country_name: Name of the country to analyze (e.g., "India")
            
        Returns:
            AgentOutput with political/governance data and analysis
        """
        print(f"\n{'='*60}")
        print(f"[{self.AGENT_NAME}] Starting analysis for: {country_name}")
        print(f"{'='*60}")
        
        errors = []
        warnings = []
        
        # Step 1: Fetch data
        print("\n[Step 1] Fetching political and governance data...")
        raw_data = self.political_api.get_political_data(country_name)
        
        if "error" in raw_data:
            return AgentOutput(
                agent_name=self.AGENT_NAME,
                country_name=country_name,
                status="error",
                errors=[raw_data["error"]]
            )
        
        # Check for data gaps
        governance = raw_data.get("governance_indicators", {})
        for name, data in governance.items():
            if not data:
                warnings.append(f"No data available for: {name}")
        
        # Step 2: Display fetched data
        print("\n[Step 2] Data retrieved successfully!")
        basic = raw_data.get("basic_info", {})
        print(f"  Official Name: {basic.get('official_name', 'N/A')}")
        print(f"  Capital: {basic.get('capital', 'N/A')}")
        
        print("\n  Governance Indicators (Latest):")
        summary = raw_data.get("governance_summary", {})
        for name, info in summary.get("latest_values", {}).items():
            print(f"    {name}: {info['value']:.2f} ({info['interpretation']})")
        
        # Step 3: Analyze with LLM
        print("\n[Step 3] Generating LLM analysis...")
        data_str = self._prepare_data_for_llm(raw_data)
        analysis = self._analyze_with_llm(data_str, country_name)
        
        print("\n[Step 4] Analysis complete!")
        
        # Determine status
        if len(warnings) > 3:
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
    print("Testing Political Agent for India...")
    agent = PoliticalAgent()
    result = agent.run("India")
    
    print(f"\n{'='*60}")
    print("AGENT OUTPUT")
    print(f"{'='*60}")
    print(f"Status: {result.status}")
    print(f"Warnings: {len(result.warnings)}")
    print(f"Errors: {len(result.errors)}")
    print(f"\n--- ANALYSIS ---\n")
    print(result.analysis)
