"""Synthesis Agent - Combines all agent outputs into a polished investment report."""
from typing import Optional
from datetime import datetime

from config.settings import get_llm_client
from orchestrator.state import AgentResult, ValidationResult


class SynthesisAgent:
    """Agent responsible for synthesizing all data into a final report.
    
    This agent:
    1. Combines insights from all three domain agents
    2. Creates a cohesive executive summary
    3. Generates a professional 2-page investment report
    4. Formats output as Markdown/HTML
    """
    
    AGENT_NAME = "SynthesisAgent"
    
    def __init__(self):
        """Initialize the Synthesis Agent."""
        # Initialize LLM client (OpenAI or Azure OpenAI based on config)
        self.llm_client, self.model, self.provider = get_llm_client()
        
        if self.llm_client:
            print(f"[OK] {self.AGENT_NAME} initialized with {self.provider.upper()} LLM")
        else:
            print(f"[WARNING] {self.AGENT_NAME} running without LLM (no API key)")
    
    def _extract_key_data(self, result: Optional[AgentResult], data_type: str) -> dict:
        """Extract key data points from an agent result."""
        if not result or not result.data:
            return {}
        
        key_data = {}
        
        if data_type == "macro":
            indicators = result.data.get("indicators", {})
            for key in ["gdp_current_usd", "gdp_growth", "gdp_per_capita", 
                       "inflation_cpi", "unemployment", "population"]:
                if key in indicators and indicators[key]:
                    latest_year = max(indicators[key].keys())
                    key_data[key] = {
                        "value": indicators[key][latest_year],
                        "year": latest_year
                    }
            key_data["region"] = result.data.get("region", "")
            key_data["income_level"] = result.data.get("income_level", "")
            
        elif data_type == "fdi":
            indicators = result.data.get("indicators", {})
            for key in ["fdi_net_inflows_usd", "fdi_net_inflows_pct_gdp",
                       "fdi_net_outflows_usd", "trade_pct_gdp"]:
                if key in indicators and indicators[key]:
                    latest_year = max(indicators[key].keys())
                    key_data[key] = {
                        "value": indicators[key][latest_year],
                        "year": latest_year
                    }
                    
        elif data_type == "political":
            governance = result.data.get("governance_indicators", {})
            for key in ["control_of_corruption", "government_effectiveness",
                       "political_stability", "regulatory_quality", "rule_of_law"]:
                if key in governance and governance[key]:
                    latest_year = max(governance[key].keys())
                    key_data[key] = {
                        "value": governance[key][latest_year],
                        "year": latest_year
                    }
            
            basic_info = result.data.get("basic_info", {})
            key_data["capital"] = basic_info.get("capital", "")
            key_data["languages"] = basic_info.get("languages", [])
        
        return key_data
    
    def _format_number(self, value: float, format_type: str) -> str:
        """Format a number for display."""
        if format_type == "currency_large":
            if abs(value) >= 1e12:
                return f"${value/1e12:.2f} trillion"
            elif abs(value) >= 1e9:
                return f"${value/1e9:.2f} billion"
            else:
                return f"${value/1e6:.2f} million"
        elif format_type == "percent":
            return f"{value:.1f}%"
        elif format_type == "score":
            return f"{value:.2f}"
        elif format_type == "population":
            if value >= 1e9:
                return f"{value/1e9:.2f} billion"
            else:
                return f"{value/1e6:.1f} million"
        else:
            return f"{value:,.0f}"
    
    def synthesize(
        self,
        country_name: str,
        macro_result: Optional[AgentResult],
        fdi_result: Optional[AgentResult],
        political_result: Optional[AgentResult],
        validation_result: Optional[ValidationResult]
    ) -> tuple[str, str]:
        """Synthesize all agent outputs into a final report.
        
        Args:
            country_name: Name of the country
            macro_result: Result from Macroeconomics Agent
            fdi_result: Result from FDI Agent
            political_result: Result from Political Agent
            validation_result: Validation status
            
        Returns:
            Tuple of (executive_summary, full_report)
        """
        print(f"\n{'='*60}")
        print(f"[{self.AGENT_NAME}] Synthesizing final report for: {country_name}")
        print(f"{'='*60}")
        
        # Extract key data from each agent
        macro_data = self._extract_key_data(macro_result, "macro")
        fdi_data = self._extract_key_data(fdi_result, "fdi")
        political_data = self._extract_key_data(political_result, "political")
        
        # Get individual analyses
        macro_analysis = macro_result.analysis if macro_result else ""
        fdi_analysis = fdi_result.analysis if fdi_result else ""
        political_analysis = political_result.analysis if political_result else ""
        
        # Generate executive summary and synthesized report using LLM
        if self.llm_client:
            executive_summary, final_report = self._generate_with_llm(
                country_name,
                macro_data, fdi_data, political_data,
                macro_analysis, fdi_analysis, political_analysis,
                validation_result
            )
        else:
            # Fallback: combine analyses without LLM synthesis
            executive_summary = self._generate_fallback_summary(country_name, macro_data, fdi_data, political_data)
            final_report = self._generate_fallback_report(
                country_name,
                macro_analysis, fdi_analysis, political_analysis,
                validation_result
            )
        
        print("\n[Step Complete] Report synthesized successfully!")
        
        return executive_summary, final_report
    
    def _generate_with_llm(
        self,
        country_name: str,
        macro_data: dict,
        fdi_data: dict,
        political_data: dict,
        macro_analysis: str,
        fdi_analysis: str,
        political_analysis: str,
        validation_result: Optional[ValidationResult]
    ) -> tuple[str, str]:
        """Generate the final report using LLM."""
        
        # Prepare data summary
        data_summary = f"""
KEY DATA POINTS FOR {country_name.upper()}:

MACROECONOMIC:
- GDP: {self._format_number(macro_data.get('gdp_current_usd', {}).get('value', 0), 'currency_large')} ({macro_data.get('gdp_current_usd', {}).get('year', 'N/A')})
- GDP Growth: {self._format_number(macro_data.get('gdp_growth', {}).get('value', 0), 'percent')}
- GDP per Capita: ${macro_data.get('gdp_per_capita', {}).get('value', 0):,.0f}
- Inflation: {self._format_number(macro_data.get('inflation_cpi', {}).get('value', 0), 'percent')}
- Unemployment: {self._format_number(macro_data.get('unemployment', {}).get('value', 0), 'percent')}
- Population: {self._format_number(macro_data.get('population', {}).get('value', 0), 'population')}
- Region: {macro_data.get('region', 'N/A')}
- Income Level: {macro_data.get('income_level', 'N/A')}

FDI:
- FDI Inflows: {self._format_number(fdi_data.get('fdi_net_inflows_usd', {}).get('value', 0), 'currency_large')}
- FDI as % of GDP: {self._format_number(fdi_data.get('fdi_net_inflows_pct_gdp', {}).get('value', 0), 'percent')}
- Trade Openness: {self._format_number(fdi_data.get('trade_pct_gdp', {}).get('value', 0), 'percent')} of GDP

GOVERNANCE (World Bank Indicators, scale -2.5 to +2.5):
- Control of Corruption: {self._format_number(political_data.get('control_of_corruption', {}).get('value', 0), 'score')}
- Government Effectiveness: {self._format_number(political_data.get('government_effectiveness', {}).get('value', 0), 'score')}
- Political Stability: {self._format_number(political_data.get('political_stability', {}).get('value', 0), 'score')}
- Regulatory Quality: {self._format_number(political_data.get('regulatory_quality', {}).get('value', 0), 'score')}
- Rule of Law: {self._format_number(political_data.get('rule_of_law', {}).get('value', 0), 'score')}
"""
        
        prompt = f"""You are a senior investment analyst creating a professional Country Investment Analysis Report for {country_name}.

You have data from MULTIPLE VERIFIED SOURCES that have been cross-validated:
- World Bank Open Data (macroeconomic indicators, FDI flows)
- IMF World Economic Outlook (GDP forecasts, fiscal data)
- UNCTAD World Investment Report (bilateral FDI, sector breakdown)
- World Bank Governance Indicators (governance quality)
- REST Countries API (country information)

{data_summary}

--- MACROECONOMIC ANALYSIS (World Bank + IMF) ---
{macro_analysis[:2000] if macro_analysis else "Not available"}

--- FDI ANALYSIS (World Bank + UNCTAD) ---
{fdi_analysis[:2000] if fdi_analysis else "Not available"}

--- POLITICAL & GOVERNANCE ANALYSIS (World Bank WGI) ---
{political_analysis[:2000] if political_analysis else "Not available"}

Please create a professional, cohesive investment report with the following structure:

# Country Investment Analysis Report: {country_name}
**Report Date:** {datetime.now().strftime('%B %d, %Y')}

## Executive Summary
[Write a compelling 150-200 word executive summary highlighting the key investment opportunities and risks. This should be suitable for C-level executives making quick decisions.]

## 1. Macroeconomic Overview
[Synthesize the key macroeconomic insights in 2-3 paragraphs. Include specific numbers and cite sources (e.g., "according to World Bank data" or "IMF forecasts suggest")]

## 2. Foreign Direct Investment Landscape
[Synthesize FDI trends, top investing countries, and key sectors in 2-3 paragraphs. Reference UNCTAD data for bilateral FDI and sector information.]

## 3. Political & Governance Environment
[Synthesize governance quality, political stability, and regulatory environment in 2-3 paragraphs. Reference World Bank Governance Indicators.]

## 4. Investment Outlook & Recommendations

### Opportunities
[List 3-5 key investment opportunities as bullet points]

### Risks
[List 3-5 key risks as bullet points]

### Recommendation
[Provide a clear investment recommendation: Favorable / Cautiously Favorable / Neutral / Cautious / Unfavorable, with brief justification]

---

## Data Sources & Methodology

This report synthesizes data from multiple trusted sources:
- **World Bank Open Data** - Macroeconomic indicators, FDI statistics
- **IMF World Economic Outlook** - Economic forecasts, fiscal indicators
- **UNCTAD World Investment Report** - Bilateral FDI flows, sector analysis
- **World Bank Governance Indicators** - Governance quality metrics
- **REST Countries API** - Country information

Data has been cross-validated across sources where applicable. Analysis generated using AI synthesis of verified public data.

Keep the report professional, balanced, and approximately 900-1100 words total.
"""
        
        try:
            response = self.llm_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a senior investment analyst at a major financial institution, creating professional country risk and investment analysis reports."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.4,
                max_tokens=3000
            )
            
            full_report = response.choices[0].message.content
            
            # Extract executive summary from the report
            exec_start = full_report.find("## Executive Summary")
            exec_end = full_report.find("## 1.")
            if exec_start != -1 and exec_end != -1:
                executive_summary = full_report[exec_start:exec_end].replace("## Executive Summary", "").strip()
            else:
                executive_summary = "Executive summary not available."
            
            return executive_summary, full_report
            
        except Exception as e:
            print(f"[ERROR] LLM synthesis failed: {e}")
            return self._generate_fallback_summary(country_name, macro_data, fdi_data, political_data), \
                   self._generate_fallback_report(country_name, macro_analysis, fdi_analysis, political_analysis, validation_result)
    
    def _generate_fallback_summary(
        self,
        country_name: str,
        macro_data: dict,
        fdi_data: dict,
        political_data: dict
    ) -> str:
        """Generate a basic summary without LLM."""
        gdp = macro_data.get('gdp_current_usd', {}).get('value', 0)
        growth = macro_data.get('gdp_growth', {}).get('value', 0)
        fdi = fdi_data.get('fdi_net_inflows_usd', {}).get('value', 0)
        
        return f"""{country_name} has a GDP of {self._format_number(gdp, 'currency_large')} with growth of {growth:.1f}%. 
FDI inflows stand at {self._format_number(fdi, 'currency_large')}. 
See detailed analysis below for investment considerations."""
    
    def _generate_fallback_report(
        self,
        country_name: str,
        macro_analysis: str,
        fdi_analysis: str,
        political_analysis: str,
        validation_result: Optional[ValidationResult]
    ) -> str:
        """Generate a basic report by combining analyses without LLM synthesis."""
        report = f"""# Country Investment Analysis Report: {country_name}
**Report Date:** {datetime.now().strftime('%B %d, %Y')}

---

## Macroeconomic Overview

{macro_analysis if macro_analysis else "Macroeconomic analysis not available."}

---

## Foreign Direct Investment Analysis

{fdi_analysis if fdi_analysis else "FDI analysis not available."}

---

## Political and Governance Landscape

{political_analysis if political_analysis else "Political analysis not available."}

---

*Data Sources: World Bank Open Data, World Bank Governance Indicators, REST Countries API*
"""
        
        if validation_result and validation_result.issues:
            report += "\n\n### Data Quality Notes\n"
            for issue in validation_result.issues:
                report += f"- {issue}\n"
        
        return report


# Test
if __name__ == "__main__":
    agent = SynthesisAgent()
    
    mock_macro = AgentResult(
        agent_name="MacroeconomicsAgent",
        status="success",
        data={"indicators": {"gdp_current_usd": {2024: 3.9e12}}},
        analysis="India's economy is growing..."
    )
    
    summary, report = agent.synthesize("India", mock_macro, None, None, None)
    print(f"\nExecutive Summary:\n{summary}")
    print(f"\nFull Report:\n{report[:500]}...")
