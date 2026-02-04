"""Streamlit UI for Country Investment Analysis Agent."""
import streamlit as st
import sys
sys.path.insert(0, '.')

from agents.macroeconomics_agent import MacroeconomicsAgent
from agents.fdi_agent import FDIAgent
from agents.political_agent import PoliticalAgent

# Page configuration
st.set_page_config(
    page_title="Country Investment Analysis",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better formatting
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1E3A8A;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #6B7280;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #F3F4F6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #3B82F6;
    }
    .success-box {
        background-color: #D1FAE5;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #10B981;
    }
    .warning-box {
        background-color: #FEF3C7;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #F59E0B;
    }
    .section-header {
        font-size: 1.5rem;
        font-weight: bold;
        color: #1F2937;
        margin-top: 2rem;
        margin-bottom: 1rem;
        border-bottom: 2px solid #E5E7EB;
        padding-bottom: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)


def format_large_number(value: float, is_currency: bool = True) -> str:
    """Format large numbers for display."""
    prefix = "$" if is_currency else ""
    if abs(value) >= 1e12:
        return f"{prefix}{value/1e12:.2f}T"
    elif abs(value) >= 1e9:
        return f"{prefix}{value/1e9:.2f}B"
    elif abs(value) >= 1e6:
        return f"{prefix}{value/1e6:.2f}M"
    else:
        return f"{prefix}{value:,.0f}"


def display_indicator_metrics(indicators: dict, title: str):
    """Display indicators as metric cards."""
    st.markdown(f"### {title}")
    
    cols = st.columns(4)
    col_idx = 0
    
    for name, data in indicators.items():
        if data:
            latest_year = max(data.keys())
            value = data[latest_year]
            
            # Format based on indicator type
            if "usd" in name.lower() or "gdp_current" in name.lower():
                formatted = format_large_number(value)
            elif "pct" in name.lower() or "growth" in name.lower() or "inflation" in name.lower():
                formatted = f"{value:.1f}%"
            elif "population" in name.lower():
                formatted = format_large_number(value, is_currency=False)
            else:
                formatted = f"{value:.2f}"
            
            # Calculate delta if previous year exists
            prev_years = sorted([y for y in data.keys() if y < latest_year], reverse=True)
            delta = None
            if prev_years:
                prev_value = data[prev_years[0]]
                if prev_value != 0:
                    delta = f"{((value - prev_value) / abs(prev_value)) * 100:.1f}%"
            
            with cols[col_idx % 4]:
                st.metric(
                    label=name.replace("_", " ").title(),
                    value=formatted,
                    delta=delta,
                    help=f"Latest data: {latest_year}"
                )
            col_idx += 1


def main():
    # Header
    st.markdown('<p class="main-header">🌍 Country Investment Analysis</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">AI-powered investment intelligence from trusted data sources</p>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.header("🎯 Configuration")
        
        # Country selection
        country = st.text_input(
            "Enter Country Name",
            value="India",
            help="Enter the name of the country you want to analyze"
        )
        
        # Quick country buttons
        st.markdown("**Quick Select:**")
        quick_countries = ["India", "Brazil", "China", "Germany", "USA", "Singapore"]
        cols = st.columns(2)
        for i, c in enumerate(quick_countries):
            with cols[i % 2]:
                if st.button(c, use_container_width=True):
                    st.session_state.country = c
                    st.rerun()
        
        # Use session state country if set
        if "country" in st.session_state:
            country = st.session_state.country
        
        st.divider()
        
        # Agent selection
        st.header("📊 Select Analysis")
        run_macro = st.checkbox("Macroeconomic Analysis", value=True)
        run_fdi = st.checkbox("FDI Analysis", value=True)
        run_political = st.checkbox("Political & Governance", value=True)
        
        st.divider()
        
        # Run button
        run_analysis = st.button("🚀 Run Analysis", type="primary", use_container_width=True)
        
        st.divider()
        st.markdown("**Data Sources:**")
        st.markdown("- World Bank Open Data")
        st.markdown("- World Bank Governance Indicators")
        st.markdown("- REST Countries API")
    
    # Main content area
    if run_analysis and country:
        # Initialize results storage
        results = {}
        
        # Progress tracking
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        total_agents = sum([run_macro, run_fdi, run_political])
        completed = 0
        
        # Run Macroeconomics Agent
        if run_macro:
            status_text.text("🔄 Running Macroeconomics Agent...")
            with st.spinner(f"Fetching macroeconomic data for {country}..."):
                try:
                    macro_agent = MacroeconomicsAgent()
                    macro_result = macro_agent.run(country)
                    results["macro"] = macro_result
                    completed += 1
                    progress_bar.progress(completed / total_agents)
                except Exception as e:
                    st.error(f"Macroeconomics Agent Error: {str(e)}")
        
        # Run FDI Agent
        if run_fdi:
            status_text.text("🔄 Running FDI Agent...")
            with st.spinner(f"Fetching FDI data for {country}..."):
                try:
                    fdi_agent = FDIAgent()
                    fdi_result = fdi_agent.run(country)
                    results["fdi"] = fdi_result
                    completed += 1
                    progress_bar.progress(completed / total_agents)
                except Exception as e:
                    st.error(f"FDI Agent Error: {str(e)}")
        
        # Run Political Agent
        if run_political:
            status_text.text("🔄 Running Political & Governance Agent...")
            with st.spinner(f"Fetching political and governance data for {country}..."):
                try:
                    political_agent = PoliticalAgent()
                    political_result = political_agent.run(country)
                    results["political"] = political_result
                    completed += 1
                    progress_bar.progress(completed / total_agents)
                except Exception as e:
                    st.error(f"Political Agent Error: {str(e)}")
        
        progress_bar.empty()
        status_text.empty()
        
        # Display Results
        if results:
            st.success(f"✅ Analysis complete for **{country}**")
            
            # Create tabs for different sections
            tabs = st.tabs(["📊 Overview", "💰 Macroeconomics", "🌐 FDI Analysis", "🏛️ Political", "📄 Full Report"])
            
            # Tab 1: Overview
            with tabs[0]:
                st.markdown("## Country Overview")
                
                if "macro" in results and results["macro"].data:
                    data = results["macro"].data
                    
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.info(f"**Country:** {data.get('country_name', country)}")
                    with col2:
                        st.info(f"**Region:** {data.get('region', 'N/A')}")
                    with col3:
                        st.info(f"**Income Level:** {data.get('income_level', 'N/A')}")
                    with col4:
                        st.info(f"**Capital:** {data.get('capital_city', 'N/A')}")
                    
                    # Key metrics
                    indicators = data.get("indicators", {})
                    if indicators:
                        st.markdown("### Key Economic Indicators")
                        key_indicators = {
                            k: v for k, v in indicators.items() 
                            if k in ["gdp_current_usd", "gdp_growth", "gdp_per_capita", "inflation_cpi", "unemployment", "population"]
                        }
                        display_indicator_metrics(key_indicators, "")
            
            # Tab 2: Macroeconomics
            with tabs[1]:
                if "macro" in results:
                    macro_result = results["macro"]
                    
                    # Status badge
                    if macro_result.status == "success":
                        st.success(f"Status: {macro_result.status.upper()}")
                    elif macro_result.status == "partial":
                        st.warning(f"Status: {macro_result.status.upper()} (some data missing)")
                    else:
                        st.error(f"Status: {macro_result.status.upper()}")
                    
                    # Display all indicators
                    if macro_result.data:
                        indicators = macro_result.data.get("indicators", {})
                        display_indicator_metrics(indicators, "All Macroeconomic Indicators")
                    
                    # LLM Analysis
                    st.markdown("---")
                    st.markdown("### 🤖 AI Analysis")
                    if macro_result.analysis:
                        st.markdown(macro_result.analysis)
                    else:
                        st.info("No AI analysis available")
                    
                    # Warnings
                    if macro_result.warnings:
                        with st.expander(f"⚠️ Warnings ({len(macro_result.warnings)})"):
                            for warning in macro_result.warnings:
                                st.warning(warning)
            
            # Tab 3: FDI Analysis
            with tabs[2]:
                if "fdi" in results:
                    fdi_result = results["fdi"]
                    
                    # Status badge
                    if fdi_result.status == "success":
                        st.success(f"Status: {fdi_result.status.upper()}")
                    elif fdi_result.status == "partial":
                        st.warning(f"Status: {fdi_result.status.upper()} (some data missing)")
                    else:
                        st.error(f"Status: {fdi_result.status.upper()}")
                    
                    # Display FDI indicators
                    if fdi_result.data:
                        indicators = fdi_result.data.get("indicators", {})
                        display_indicator_metrics(indicators, "FDI Indicators")
                    
                    # LLM Analysis
                    st.markdown("---")
                    st.markdown("### 🤖 AI Analysis")
                    if fdi_result.analysis:
                        st.markdown(fdi_result.analysis)
                    else:
                        st.info("No AI analysis available")
                    
                    # Warnings
                    if fdi_result.warnings:
                        with st.expander(f"⚠️ Warnings ({len(fdi_result.warnings)})"):
                            for warning in fdi_result.warnings:
                                st.warning(warning)
            
            # Tab 4: Political Analysis
            with tabs[3]:
                if "political" in results:
                    political_result = results["political"]
                    
                    # Status badge
                    if political_result.status == "success":
                        st.success(f"Status: {political_result.status.upper()}")
                    elif political_result.status == "partial":
                        st.warning(f"Status: {political_result.status.upper()} (some data missing)")
                    else:
                        st.error(f"Status: {political_result.status.upper()}")
                    
                    # Display basic info
                    if political_result.data:
                        basic_info = political_result.data.get("basic_info", {})
                        if basic_info:
                            st.markdown("### Country Information")
                            col1, col2 = st.columns(2)
                            with col1:
                                st.markdown(f"**Official Name:** {basic_info.get('official_name', 'N/A')}")
                                st.markdown(f"**Capital:** {basic_info.get('capital', 'N/A')}")
                                st.markdown(f"**Region:** {basic_info.get('region', 'N/A')} / {basic_info.get('subregion', 'N/A')}")
                                st.markdown(f"**UN Member:** {'Yes' if basic_info.get('un_member') else 'No'}")
                            with col2:
                                st.markdown(f"**Languages:** {', '.join(basic_info.get('languages', []))}")
                                st.markdown(f"**Currencies:** {', '.join(basic_info.get('currencies', []))}")
                                st.markdown(f"**Neighbors:** {', '.join(basic_info.get('borders', [])) or 'None/Island'}")
                        
                        # Display governance indicators
                        st.markdown("---")
                        st.markdown("### World Bank Governance Indicators")
                        st.markdown("*Scale: -2.5 (weakest) to +2.5 (strongest)*")
                        
                        governance_summary = political_result.data.get("governance_summary", {})
                        latest_values = governance_summary.get("latest_values", {})
                        
                        if latest_values:
                            cols = st.columns(3)
                            for idx, (name, info) in enumerate(latest_values.items()):
                                with cols[idx % 3]:
                                    # Color based on score
                                    value = info["value"]
                                    if value >= 0.5:
                                        delta_color = "normal"
                                    elif value >= 0:
                                        delta_color = "off"
                                    else:
                                        delta_color = "inverse"
                                    
                                    st.metric(
                                        label=name.replace("_", " ").title(),
                                        value=f"{value:.2f}",
                                        delta=info["interpretation"],
                                        delta_color=delta_color,
                                        help=f"Year: {info['year']}"
                                    )
                            
                            # Summary
                            st.markdown("---")
                            avg_score = governance_summary.get("average_score", 0)
                            strongest = governance_summary.get("strongest_area", "N/A")
                            weakest = governance_summary.get("weakest_area", "N/A")
                            
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.info(f"**Average Score:** {avg_score:.2f}")
                            with col2:
                                st.success(f"**Strongest:** {strongest.replace('_', ' ').title()}")
                            with col3:
                                st.warning(f"**Weakest:** {weakest.replace('_', ' ').title()}")
                    
                    # LLM Analysis
                    st.markdown("---")
                    st.markdown("### 🤖 AI Analysis")
                    if political_result.analysis:
                        st.markdown(political_result.analysis)
                    else:
                        st.info("No AI analysis available")
                    
                    # Warnings
                    if political_result.warnings:
                        with st.expander(f"⚠️ Warnings ({len(political_result.warnings)})"):
                            for warning in political_result.warnings:
                                st.warning(warning)
                else:
                    st.info("Political analysis not selected. Enable it in the sidebar to see results.")
            
            # Tab 5: Full Report
            with tabs[4]:
                st.markdown(f"# Country Investment Analysis Report: {country}")
                st.markdown("---")
                
                # Combine all analyses
                if "macro" in results and results["macro"].analysis:
                    st.markdown("## Macroeconomic Overview")
                    st.markdown(results["macro"].analysis)
                
                if "fdi" in results and results["fdi"].analysis:
                    st.markdown("---")
                    st.markdown("## Foreign Direct Investment Analysis")
                    st.markdown(results["fdi"].analysis)
                
                if "political" in results and results["political"].analysis:
                    st.markdown("---")
                    st.markdown("## Political and Governance Landscape")
                    st.markdown(results["political"].analysis)
                
                st.markdown("---")
                st.markdown("### Data Sources")
                st.markdown("- World Bank Open Data API")
                st.markdown("- World Bank Governance Indicators")
                st.markdown("- REST Countries API")
                st.markdown("- Analysis powered by Azure OpenAI via DIAL")
                
                # Download button for the report
                macro_analysis = results["macro"].analysis if "macro" in results else ""
                fdi_analysis = results["fdi"].analysis if "fdi" in results else ""
                political_analysis = results["political"].analysis if "political" in results else ""
                full_report = f"""# Country Investment Analysis Report: {country}

## Macroeconomic Overview
{macro_analysis}

---

## Foreign Direct Investment Analysis
{fdi_analysis}

---

## Political and Governance Landscape
{political_analysis}

---
Data Sources: World Bank Open Data API, World Bank Governance Indicators, REST Countries API
Analysis: Azure OpenAI via DIAL
"""
                st.download_button(
                    label="📥 Download Report (Markdown)",
                    data=full_report,
                    file_name=f"{country.lower().replace(' ', '_')}_investment_report.md",
                    mime="text/markdown"
                )
    
    else:
        # Initial state - show instructions
        st.markdown("## 👋 Welcome!")
        st.markdown("""
        This tool generates comprehensive country investment analysis reports using AI and trusted data sources.
        
        **To get started:**
        1. Enter a country name in the sidebar (or use quick select)
        2. Choose which analyses to run
        3. Click **Run Analysis**
        
        **The report will include:**
        - 📊 **Macroeconomic Overview**: GDP, growth, inflation, trade, sectors
        - 🌐 **FDI Analysis**: Investment flows, business climate, trends
        - 🏛️ **Political Landscape**: Governance indicators, political system, risks
        """)
        
        st.info("💡 **Tip:** Start with 'India' to see a sample analysis!")


if __name__ == "__main__":
    main()
