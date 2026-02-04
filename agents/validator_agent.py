"""Validator Agent - Validates completeness, quality, and cross-validates data across sources."""
import os
from typing import Optional, Dict, List, Tuple
from openai import AzureOpenAI
from dotenv import load_dotenv

from orchestrator.state import AgentResult, ValidationResult

load_dotenv()


class ValidatorAgent:
    """Agent responsible for validating data completeness, quality, and cross-source consistency.
    
    This agent:
    1. Checks if all required data was collected from each source
    2. Cross-validates data between World Bank, IMF, and UNCTAD
    3. Flags discrepancies and assigns confidence levels
    4. Decides whether to proceed, retry, or flag warnings
    """
    
    AGENT_NAME = "ValidatorAgent"
    
    # Required fields for each agent
    REQUIRED_MACRO_FIELDS = ["gdp_current_usd", "gdp_growth", "inflation_cpi"]
    REQUIRED_FDI_FIELDS = ["fdi_net_inflows_usd", "fdi_net_inflows_pct_gdp"]
    REQUIRED_POLITICAL_FIELDS = ["control_of_corruption", "government_effectiveness", "political_stability"]
    
    # Acceptable variance thresholds for cross-validation (percentage)
    VARIANCE_THRESHOLDS = {
        "gdp": 5.0,       # GDP should match closely
        "fdi": 25.0,      # FDI can have more variance due to methodology
        "growth": 15.0,   # Growth rates should be relatively close
    }
    
    def __init__(self):
        """Initialize the Validator Agent."""
        print(f"[OK] {self.AGENT_NAME} initialized")
    
    def _check_agent_result(
        self, 
        result: Optional[AgentResult], 
        agent_name: str,
        required_fields: list
    ) -> dict:
        """Check a single agent's result for completeness."""
        issues = []
        missing_fields = []
        score = 0.0
        
        if result is None:
            return {
                "status": "missing",
                "score": 0.0,
                "issues": [f"{agent_name} did not return any result"],
                "missing_fields": required_fields
            }
        
        if result.status == "error":
            return {
                "status": "error",
                "score": 0.0,
                "issues": [f"{agent_name} returned error: {result.errors}"],
                "missing_fields": required_fields
            }
        
        # Check for required fields in data
        if result.data:
            indicators = result.data.get("indicators", {})
            if not indicators:
                # Try governance_indicators for political agent
                indicators = result.data.get("governance_indicators", {})
            
            total_fields = len(required_fields)
            present_fields = 0
            
            for field in required_fields:
                if field in indicators and indicators[field]:
                    present_fields += 1
                else:
                    missing_fields.append(field)
            
            score = present_fields / total_fields if total_fields > 0 else 0.0
            
            if missing_fields:
                issues.append(f"{agent_name}: Missing data for {', '.join(missing_fields)}")
        else:
            score = 0.0
            issues.append(f"{agent_name}: No data returned")
            missing_fields = required_fields
        
        # Check for analysis
        if not result.analysis or result.analysis.startswith("LLM analysis"):
            issues.append(f"{agent_name}: LLM analysis not available or failed")
            score = max(0, score - 0.2)  # Penalize lack of analysis
        
        # Check warnings
        if result.warnings and len(result.warnings) > 5:
            issues.append(f"{agent_name}: High number of warnings ({len(result.warnings)})")
        
        status = "success" if score >= 0.7 else ("partial" if score >= 0.4 else "insufficient")
        
        return {
            "status": status,
            "score": score,
            "issues": issues,
            "missing_fields": missing_fields
        }
    
    def _cross_validate_sources(
        self,
        macro_result: Optional[AgentResult],
        fdi_result: Optional[AgentResult]
    ) -> Tuple[List[Dict], List[str]]:
        """Cross-validate data between different sources.
        
        Returns:
            Tuple of (cross_validation_results, issues)
        """
        cross_validations = []
        issues = []
        
        # Cross-validate GDP growth (World Bank vs IMF)
        if macro_result and macro_result.data:
            wb_growth = macro_result.data.get("indicators", {}).get("gdp_growth", {})
            imf_forecasts = macro_result.data.get("imf_forecasts", {})
            
            if wb_growth and imf_forecasts.get("gdp_growth_2024"):
                # Get latest World Bank value
                if wb_growth:
                    latest_year = max(wb_growth.keys())
                    wb_value = wb_growth[latest_year]
                    imf_value = imf_forecasts.get("gdp_growth_2024")
                    
                    if wb_value and imf_value:
                        variance = abs(wb_value - imf_value)
                        variance_pct = (variance / max(abs(wb_value), 0.1)) * 100
                        
                        cv_result = {
                            "indicator": "GDP Growth Rate",
                            "source1": "World Bank",
                            "value1": f"{wb_value:.1f}% ({latest_year})",
                            "source2": "IMF WEO",
                            "value2": f"{imf_value:.1f}% (2024 forecast)",
                            "variance_pct": round(variance_pct, 1),
                            "status": "consistent" if variance_pct < self.VARIANCE_THRESHOLDS["growth"] else "divergent"
                        }
                        cross_validations.append(cv_result)
                        
                        if variance_pct >= self.VARIANCE_THRESHOLDS["growth"]:
                            issues.append(f"GDP growth variance between World Bank ({wb_value:.1f}%) and IMF ({imf_value:.1f}%): {variance_pct:.1f}%")
        
        # Cross-validate FDI inflows (World Bank vs UNCTAD)
        if fdi_result and fdi_result.data:
            wb_fdi = fdi_result.data.get("indicators", {}).get("fdi_net_inflows_usd", {})
            unctad_fdi = fdi_result.data.get("unctad_fdi_inflows", {}).get("values", {})
            
            if wb_fdi and unctad_fdi:
                # Find common years
                common_years = set(wb_fdi.keys()) & set(unctad_fdi.keys())
                if common_years:
                    latest_year = max(common_years)
                    wb_value = wb_fdi[latest_year]
                    unctad_value = unctad_fdi[latest_year] * 1e6  # UNCTAD is in millions
                    
                    if wb_value and unctad_value:
                        variance = abs(wb_value - unctad_value)
                        variance_pct = (variance / max(abs(wb_value), 1)) * 100
                        
                        cv_result = {
                            "indicator": "FDI Net Inflows",
                            "source1": "World Bank",
                            "value1": f"${wb_value/1e9:.1f}B ({latest_year})",
                            "source2": "UNCTAD",
                            "value2": f"${unctad_value/1e9:.1f}B ({latest_year})",
                            "variance_pct": round(variance_pct, 1),
                            "status": "consistent" if variance_pct < self.VARIANCE_THRESHOLDS["fdi"] else "divergent",
                            "note": "Differences due to methodology and timing are common"
                        }
                        cross_validations.append(cv_result)
                        
                        if variance_pct >= self.VARIANCE_THRESHOLDS["fdi"]:
                            issues.append(f"FDI inflows variance between World Bank and UNCTAD: {variance_pct:.1f}%")
        
        # Check for multi-source coverage
        sources_used = []
        if macro_result and macro_result.data:
            sources_used.extend(macro_result.data.get("sources", []))
        if fdi_result and fdi_result.data:
            sources_used.extend(fdi_result.data.get("sources", []))
        
        unique_sources = list(set(sources_used))
        if len(unique_sources) < 2:
            issues.append("Limited source diversity - data from fewer than 2 independent sources")
        
        return cross_validations, issues
    
    def validate(
        self,
        macro_result: Optional[AgentResult],
        fdi_result: Optional[AgentResult],
        political_result: Optional[AgentResult]
    ) -> ValidationResult:
        """Validate all agent results.
        
        Args:
            macro_result: Result from Macroeconomics Agent
            fdi_result: Result from FDI Agent
            political_result: Result from Political Agent
            
        Returns:
            ValidationResult with validation status and any issues found
        """
        print(f"\n{'='*60}")
        print(f"[{self.AGENT_NAME}] Validating agent results...")
        print(f"{'='*60}")
        
        all_issues = []
        retry_agents = []
        scores = []
        
        # Validate Macro Agent
        macro_check = self._check_agent_result(
            macro_result, "MacroeconomicsAgent", self.REQUIRED_MACRO_FIELDS
        )
        print(f"\n  Macro Agent: {macro_check['status']} (score: {macro_check['score']:.2f})")
        scores.append(macro_check['score'])
        all_issues.extend(macro_check['issues'])
        if macro_check['status'] == "missing" or macro_check['score'] < 0.3:
            retry_agents.append("macro")
        
        # Validate FDI Agent
        fdi_check = self._check_agent_result(
            fdi_result, "FDIAgent", self.REQUIRED_FDI_FIELDS
        )
        print(f"  FDI Agent: {fdi_check['status']} (score: {fdi_check['score']:.2f})")
        scores.append(fdi_check['score'])
        all_issues.extend(fdi_check['issues'])
        if fdi_check['status'] == "missing" or fdi_check['score'] < 0.3:
            retry_agents.append("fdi")
        
        # Validate Political Agent
        political_check = self._check_agent_result(
            political_result, "PoliticalAgent", self.REQUIRED_POLITICAL_FIELDS
        )
        print(f"  Political Agent: {political_check['status']} (score: {political_check['score']:.2f})")
        scores.append(political_check['score'])
        all_issues.extend(political_check['issues'])
        if political_check['status'] == "missing" or political_check['score'] < 0.3:
            retry_agents.append("political")
        
        # Cross-validate data between sources
        print(f"\n  Cross-Source Validation:")
        cross_validations, cv_issues = self._cross_validate_sources(macro_result, fdi_result)
        
        for cv in cross_validations:
            status_icon = "[OK]" if cv["status"] == "consistent" else "[!]"
            print(f"    {status_icon} {cv['indicator']}: {cv['source1']} vs {cv['source2']} - {cv['status']} ({cv['variance_pct']}% variance)")
        
        all_issues.extend(cv_issues)
        
        # Calculate overall completeness
        completeness_score = sum(scores) / len(scores) if scores else 0.0
        
        # Boost score if cross-validation passed
        cv_passed = all(cv["status"] == "consistent" for cv in cross_validations)
        if cv_passed and cross_validations:
            completeness_score = min(1.0, completeness_score + 0.05)
            print(f"    [OK] All cross-validations passed - confidence boosted")
        
        # Determine if we can proceed
        is_valid = completeness_score >= 0.6 and len(retry_agents) == 0
        can_proceed = completeness_score >= 0.4  # Can proceed with warnings
        
        print(f"\n  Overall Completeness: {completeness_score:.2f}")
        print(f"  Is Valid: {is_valid}")
        print(f"  Can Proceed: {can_proceed}")
        print(f"  Retry Agents: {retry_agents}")
        
        if all_issues:
            print(f"\n  Issues Found:")
            for issue in all_issues:
                print(f"    - {issue}")
        
        return ValidationResult(
            is_valid=is_valid,
            completeness_score=completeness_score,
            issues=all_issues,
            retry_agents=retry_agents,
            can_proceed=can_proceed
        )


# Test
if __name__ == "__main__":
    validator = ValidatorAgent()
    
    # Test with mock results
    mock_macro = AgentResult(
        agent_name="MacroeconomicsAgent",
        status="success",
        data={"indicators": {"gdp_current_usd": {2024: 1000}, "gdp_growth": {2024: 5.0}}},
        analysis="Test analysis"
    )
    
    result = validator.validate(mock_macro, None, None)
    print(f"\nValidation Result: {result}")
