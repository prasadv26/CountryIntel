"""Test script for the Macroeconomics Agent."""
import sys
sys.path.insert(0, '.')

from agents.macroeconomics_agent import MacroeconomicsAgent


def test_world_bank_api_only():
    """Test just the World Bank API without LLM."""
    print("=" * 60)
    print("TEST 1: World Bank API Data Retrieval")
    print("=" * 60)
    
    from data_sources.world_bank_api import WorldBankAPI
    
    api = WorldBankAPI()
    data = api.get_macroeconomic_data("India")
    
    print(f"\nCountry: {data.get('country_name')}")
    print(f"Country Code: {data.get('country_code')}")
    print(f"Region: {data.get('region')}")
    print(f"Income Level: {data.get('income_level')}")
    print(f"Capital: {data.get('capital_city')}")
    
    print("\n--- Indicators ---")
    indicators = data.get("indicators", {})
    for name, values in indicators.items():
        if values:
            latest_year = max(values.keys())
            latest_val = values[latest_year]
            print(f"  {name}: {latest_val} ({latest_year})")
        else:
            print(f"  {name}: No data")
    
    return data


def test_full_agent():
    """Test the full agent with LLM analysis."""
    print("\n" + "=" * 60)
    print("TEST 2: Full Macroeconomics Agent (with LLM)")
    print("=" * 60)
    
    agent = MacroeconomicsAgent()
    result = agent.run("India")
    
    print(f"\n--- Result Summary ---")
    print(f"Agent: {result.agent_name}")
    print(f"Country: {result.country_name}")
    print(f"Status: {result.status}")
    print(f"Warnings: {result.warnings}")
    print(f"Errors: {result.errors}")
    
    print(f"\n--- LLM Analysis ---")
    print(result.analysis)
    
    return result


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test Macroeconomics Agent")
    parser.add_argument(
        "--mode", 
        choices=["api", "full"], 
        default="api",
        help="Test mode: 'api' for World Bank API only, 'full' for complete agent with LLM"
    )
    parser.add_argument(
        "--country",
        default="India",
        help="Country to analyze (default: India)"
    )
    
    args = parser.parse_args()
    
    if args.mode == "api":
        test_world_bank_api_only()
    else:
        test_full_agent()
