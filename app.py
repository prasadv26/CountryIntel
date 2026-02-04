"""Streamlit UI for Country Investment Analysis with LangGraph Orchestration."""
import streamlit as st
import sys
import time
sys.path.insert(0, '.')

from orchestrator.graph import run_analysis_parallel
from orchestrator.state import InvestmentAnalysisState

# Page configuration
st.set_page_config(
    page_title="Country Investment Analysis",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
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
    .exec-summary {
        background-color: #EFF6FF;
        padding: 1.5rem;
        border-radius: 0.75rem;
        border-left: 4px solid #3B82F6;
        margin-bottom: 1.5rem;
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
    if value is None or value == 0:
        return "N/A"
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
    if title:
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


def display_governance_metrics(governance_indicators: dict):
    """Display governance indicators with color coding."""
    st.markdown("### Governance Indicators")
    st.caption("*World Bank Governance Indicators (Scale: -2.5 to +2.5)*")
    
    cols = st.columns(3)
    col_idx = 0
    
    for name, data in governance_indicators.items():
        if data:
            latest_year = max(data.keys())
            value = data[latest_year]
            
            # Interpret score
            if value >= 0.5:
                interpretation = "Strong"
                delta_color = "normal"
            elif value >= 0:
                interpretation = "Moderate"
                delta_color = "off"
            else:
                interpretation = "Weak"
                delta_color = "inverse"
            
            with cols[col_idx % 3]:
                st.metric(
                    label=name.replace("_", " ").title(),
                    value=f"{value:.2f}",
                    delta=interpretation,
                    delta_color=delta_color,
                    help=f"Year: {latest_year}"
                )
            col_idx += 1


def display_validation_results(validation_result):
    """Display validation results in a compact format."""
    if not validation_result:
        return
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        score = validation_result.completeness_score * 100
        if score >= 80:
            st.success(f"**Completeness:** {score:.0f}%")
        elif score >= 50:
            st.warning(f"**Completeness:** {score:.0f}%")
        else:
            st.error(f"**Completeness:** {score:.0f}%")
    
    with col2:
        if validation_result.is_valid:
            st.success("**Validation:** Passed")
        elif validation_result.can_proceed:
            st.warning("**Validation:** Passed with warnings")
        else:
            st.error("**Validation:** Failed")
    
    with col3:
        issues_count = len(validation_result.issues) if validation_result.issues else 0
        if issues_count == 0:
            st.success("**Issues:** None")
        else:
            st.warning(f"**Issues:** {issues_count} found")


def main():
    # Header
    st.markdown('<p class="main-header">🌍 Country Investment Analysis</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">AI-powered investment intelligence with LangGraph orchestration</p>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.header("🎯 Configuration")
        
        # Initialize session state for country if not exists
        if "selected_country" not in st.session_state:
            st.session_state.selected_country = "India"
        
        # Country selection
        country = st.text_input(
            "Enter Country Name",
            value=st.session_state.selected_country,
            help="Enter the name of any country (e.g., India, Brazil, France, Japan)"
        )
        
        # Quick country buttons
        st.markdown("**Quick Select:**")
        quick_countries = ["India", "Brazil", "China", "Germany", "USA", "Singapore"]
        cols = st.columns(2)
        for i, c in enumerate(quick_countries):
            with cols[i % 2]:
                if st.button(c, use_container_width=True, key=f"quick_{c}"):
                    st.session_state.selected_country = c
                    st.rerun()
        
        # Update country from text input if changed
        if country != st.session_state.selected_country:
            st.session_state.selected_country = country
        
        st.divider()
        
        # Execution info
        st.header("⚡ Execution Mode")
        st.info("**Parallel Execution**\nAll 3 data agents run simultaneously for faster analysis")
        
        st.divider()
        
        # Run button
        run_analysis_btn = st.button("🚀 Run Full Analysis", type="primary", use_container_width=True)
        
        st.divider()
        
        st.markdown("**Data Sources:**")
        st.markdown("- World Bank Open Data")
        st.markdown("- World Bank Governance Indicators")
        st.markdown("- REST Countries API")
    
    # Main content
    if run_analysis_btn and country:
        st.session_state.running = True
        st.session_state.country = country
        
        # Progress display
        progress_container = st.empty()
        
        with progress_container.container():
            st.info(f"🔄 Starting investment analysis for **{country}**...")
            
            # Show detailed agent progress
            st.markdown("### 📡 Fetching Data from Multiple Sources")
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown("**💰 Macroeconomics Agent**")
                st.markdown("""
                <div style="font-size: 0.85em; color: #666;">
                ⏳ Fetching from World Bank API:<br>
                &nbsp;&nbsp;• GDP & Growth Trends<br>
                &nbsp;&nbsp;• Inflation Rate<br>
                &nbsp;&nbsp;• Unemployment<br>
                &nbsp;&nbsp;• Trade Balance<br>
                ⏳ Fetching from IMF WEO:<br>
                &nbsp;&nbsp;• GDP Forecasts 2024-25<br>
                &nbsp;&nbsp;• Fiscal Data<br>
                &nbsp;&nbsp;• Current Account
                </div>
                """, unsafe_allow_html=True)
            with col2:
                st.markdown("**🌐 FDI Agent**")
                st.markdown("""
                <div style="font-size: 0.85em; color: #666;">
                ⏳ Fetching from World Bank API:<br>
                &nbsp;&nbsp;• FDI Net Inflows<br>
                &nbsp;&nbsp;• FDI % of GDP<br>
                &nbsp;&nbsp;• Trade Openness<br>
                ⏳ Fetching from UNCTAD:<br>
                &nbsp;&nbsp;• Historical FDI Trends<br>
                &nbsp;&nbsp;• Top Investing Countries<br>
                &nbsp;&nbsp;• FDI by Sector
                </div>
                """, unsafe_allow_html=True)
            with col3:
                st.markdown("**🏛️ Political Agent**")
                st.markdown("""
                <div style="font-size: 0.85em; color: #666;">
                ⏳ Fetching from World Bank WGI:<br>
                &nbsp;&nbsp;• Political Stability<br>
                &nbsp;&nbsp;• Rule of Law<br>
                &nbsp;&nbsp;• Control of Corruption<br>
                &nbsp;&nbsp;• Regulatory Quality<br>
                ⏳ Fetching from REST Countries:<br>
                &nbsp;&nbsp;• Government Type<br>
                &nbsp;&nbsp;• Region & Population
                </div>
                """, unsafe_allow_html=True)
            
            st.markdown("---")
            st.markdown("**⏳ Next Steps:** Validation → Cross-Source Fact-Check → AI Synthesis → Final Report")
        
        # Run the analysis
        start_time = time.time()
        
        with st.spinner("🔄 Running parallel agent workflow... Please wait 60-90 seconds."):
            try:
                result = run_analysis_parallel(country)
                st.session_state.result = result
                st.session_state.running = False
                elapsed = time.time() - start_time
                st.session_state.elapsed = elapsed
            except Exception as e:
                st.error(f"Error during analysis: {str(e)}")
                import traceback
                st.code(traceback.format_exc())
                st.session_state.running = False
                return
        
        progress_container.empty()
        st.rerun()
    
    # Display results if available
    if "result" in st.session_state and st.session_state.result:
        result = st.session_state.result
        country = result.get("country_name", "Unknown")
        elapsed = st.session_state.get("elapsed", 0)
        
        # Success banner
        st.success(f"✅ Analysis complete for **{country}** in {elapsed:.1f} seconds")
        
        # Create tabs
        tabs = st.tabs([
            "📊 Overview",
            "💰 Macroeconomics",
            "🌐 FDI Analysis",
            "🏛️ Political",
            "📄 Full Report",
            "📥 Download"
        ])
        
        # =====================================================================
        # Tab 1: Overview
        # =====================================================================
        with tabs[0]:
            st.markdown("## Country Overview")
            
            # Basic country info
            macro = result.get("macro_result")
            if macro and macro.data:
                data = macro.data
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.info(f"**Country:** {data.get('country_name', country)}")
                with col2:
                    st.info(f"**Region:** {data.get('region', 'N/A')}")
                with col3:
                    st.info(f"**Income Level:** {data.get('income_level', 'N/A')}")
                with col4:
                    st.info(f"**Capital:** {data.get('capital_city', 'N/A')}")
            
            # Key Economic Indicators
            st.markdown("---")
            if macro and macro.data:
                indicators = macro.data.get("indicators", {})
                key_macro = {k: v for k, v in indicators.items() 
                            if k in ["gdp_current_usd", "gdp_growth", "gdp_per_capita", 
                                    "inflation_cpi", "unemployment", "population"]}
                display_indicator_metrics(key_macro, "Key Economic Indicators")
            
            # Key FDI Indicators
            st.markdown("---")
            fdi = result.get("fdi_result")
            if fdi and fdi.data:
                indicators = fdi.data.get("indicators", {})
                key_fdi = {k: v for k, v in indicators.items() 
                          if k in ["fdi_net_inflows_usd", "fdi_net_inflows_pct_gdp", 
                                  "fdi_net_outflows_usd", "trade_pct_gdp"]}
                display_indicator_metrics(key_fdi, "Key FDI Indicators")
            
            # Governance Summary
            st.markdown("---")
            political = result.get("political_result")
            if political and political.data:
                governance = political.data.get("governance_indicators", {})
                if governance:
                    display_governance_metrics(governance)
            
            # Validation Summary
            st.markdown("---")
            st.markdown("### Validation Status")
            display_validation_results(result.get("validation_result"))
        
        # =====================================================================
        # Tab 2: Macroeconomics
        # =====================================================================
        with tabs[1]:
            if macro:
                # Status
                if macro.status == "success":
                    st.success(f"Status: {macro.status.upper()}")
                elif macro.status == "partial":
                    st.warning(f"Status: {macro.status.upper()} (some data missing)")
                else:
                    st.error(f"Status: {macro.status.upper()}")
                
                # All indicators
                if macro.data:
                    indicators = macro.data.get("indicators", {})
                    display_indicator_metrics(indicators, "All Macroeconomic Indicators")
                
                # LLM Analysis
                st.markdown("---")
                st.markdown("### 🤖 AI Analysis")
                if macro.analysis:
                    st.markdown(macro.analysis)
                else:
                    st.info("No AI analysis available")
                
                # Warnings
                if macro.warnings:
                    with st.expander(f"⚠️ Warnings ({len(macro.warnings)})"):
                        for warning in macro.warnings:
                            st.warning(warning)
            else:
                st.warning("Macroeconomic data not available")
        
        # =====================================================================
        # Tab 3: FDI Analysis
        # =====================================================================
        with tabs[2]:
            if fdi:
                # Status
                if fdi.status == "success":
                    st.success(f"Status: {fdi.status.upper()}")
                elif fdi.status == "partial":
                    st.warning(f"Status: {fdi.status.upper()} (some data missing)")
                else:
                    st.error(f"Status: {fdi.status.upper()}")
                
                # All indicators
                if fdi.data:
                    indicators = fdi.data.get("indicators", {})
                    display_indicator_metrics(indicators, "All FDI Indicators")
                
                # LLM Analysis
                st.markdown("---")
                st.markdown("### 🤖 AI Analysis")
                if fdi.analysis:
                    st.markdown(fdi.analysis)
                else:
                    st.info("No AI analysis available")
                
                # Warnings
                if fdi.warnings:
                    with st.expander(f"⚠️ Warnings ({len(fdi.warnings)})"):
                        for warning in fdi.warnings:
                            st.warning(warning)
            else:
                st.warning("FDI data not available")
        
        # =====================================================================
        # Tab 4: Political
        # =====================================================================
        with tabs[3]:
            if political:
                # Status
                if political.status == "success":
                    st.success(f"Status: {political.status.upper()}")
                elif political.status == "partial":
                    st.warning(f"Status: {political.status.upper()} (some data missing)")
                else:
                    st.error(f"Status: {political.status.upper()}")
                
                # Basic info
                if political.data:
                    basic_info = political.data.get("basic_info", {})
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
                    
                    # Governance indicators
                    st.markdown("---")
                    governance = political.data.get("governance_indicators", {})
                    if governance:
                        display_governance_metrics(governance)
                        
                        # Governance summary
                        summary = political.data.get("governance_summary", {})
                        if summary.get("average_score") is not None:
                            st.markdown("---")
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.info(f"**Average Score:** {summary['average_score']:.2f}")
                            with col2:
                                strongest = summary.get('strongest_area', 'N/A')
                                st.success(f"**Strongest:** {strongest.replace('_', ' ').title()}")
                            with col3:
                                weakest = summary.get('weakest_area', 'N/A')
                                st.warning(f"**Weakest:** {weakest.replace('_', ' ').title()}")
                
                # LLM Analysis
                st.markdown("---")
                st.markdown("### 🤖 AI Analysis")
                if political.analysis:
                    st.markdown(political.analysis)
                else:
                    st.info("No AI analysis available")
                
                # Warnings
                if political.warnings:
                    with st.expander(f"⚠️ Warnings ({len(political.warnings)})"):
                        for warning in political.warnings:
                            st.warning(warning)
            else:
                st.warning("Political data not available")
        
        # =====================================================================
        # Tab 5: Full Report
        # =====================================================================
        with tabs[4]:
            if result.get("final_report"):
                st.markdown(result["final_report"])
            else:
                # Fallback: combine individual analyses
                st.markdown(f"# Country Investment Analysis Report: {country}")
                st.markdown("---")
                
                if macro and macro.analysis:
                    st.markdown("## Macroeconomic Overview")
                    st.markdown(macro.analysis)
                
                if fdi and fdi.analysis:
                    st.markdown("---")
                    st.markdown("## Foreign Direct Investment Analysis")
                    st.markdown(fdi.analysis)
                
                if political and political.analysis:
                    st.markdown("---")
                    st.markdown("## Political and Governance Landscape")
                    st.markdown(political.analysis)
                
                st.markdown("---")
                st.markdown("*Data Sources: World Bank, REST Countries API*")
        
        # =====================================================================
        # Tab 6: Download
        # =====================================================================
        with tabs[5]:
            st.markdown("## 📥 Download Report")
            
            final_report = result.get("final_report", "")
            
            # If no synthesized report, create one from individual analyses
            if not final_report:
                macro_analysis = macro.analysis if macro else ""
                fdi_analysis = fdi.analysis if fdi else ""
                political_analysis = political.analysis if political else ""
                
                final_report = f"""# Country Investment Analysis Report: {country}

## Macroeconomic Overview
{macro_analysis}

---

## Foreign Direct Investment Analysis
{fdi_analysis}

---

## Political and Governance Landscape
{political_analysis}

---
*Data Sources: World Bank Open Data, World Bank Governance Indicators, REST Countries API*
*Generated by AI Investment Analysis System*
"""
            
            if final_report:
                col1, col2 = st.columns(2)
                
                with col1:
                    st.download_button(
                        label="📄 Download as Markdown",
                        data=final_report,
                        file_name=f"{country.lower().replace(' ', '_')}_investment_report.md",
                        mime="text/markdown",
                        use_container_width=True
                    )
                
                with col2:
                    # HTML version
                    html_report = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Investment Report: {country}</title>
    <style>
        body {{ font-family: 'Segoe UI', Arial, sans-serif; max-width: 900px; margin: 0 auto; padding: 2rem; line-height: 1.6; color: #1F2937; }}
        h1 {{ color: #1E3A8A; border-bottom: 3px solid #3B82F6; padding-bottom: 0.5rem; }}
        h2 {{ color: #1E40AF; margin-top: 2rem; }}
        h3 {{ color: #374151; }}
        ul {{ padding-left: 1.5rem; }}
        li {{ margin-bottom: 0.5rem; }}
        hr {{ border: none; border-top: 2px solid #E5E7EB; margin: 2rem 0; }}
        .footer {{ font-size: 0.875rem; color: #6B7280; margin-top: 2rem; padding-top: 1rem; border-top: 1px solid #E5E7EB; }}
        strong {{ color: #1F2937; }}
    </style>
</head>
<body>
<div style="white-space: pre-wrap;">{final_report}</div>
</body>
</html>"""
                    
                    st.download_button(
                        label="🌐 Download as HTML",
                        data=html_report,
                        file_name=f"{country.lower().replace(' ', '_')}_investment_report.html",
                        mime="text/html",
                        use_container_width=True
                    )
                
                st.markdown("---")
                st.markdown("### Preview")
                with st.expander("View Report Content"):
                    st.markdown(final_report)
    
    else:
        # Welcome screen
        st.markdown("## 👋 Welcome!")
        st.markdown("""
        This tool generates comprehensive **Country Investment Analysis Reports** using AI and trusted data sources.
        
        **To get started:**
        1. Enter a country name in the sidebar (or use quick select)
        2. Click **Run Full Analysis**
        3. View the results across the different tabs
        
        **The report will include:**
        - 📊 **Macroeconomic Overview**: GDP, growth, inflation, trade, sectors
        - 🌐 **FDI Analysis**: Investment flows, business climate, trends
        - 🏛️ **Political Landscape**: Governance indicators, political system, risks
        - 📝 **Synthesized Report**: AI-generated professional investment brief
        """)
        
        st.info("💡 **Tip:** The system runs 3 agents in parallel, generating a complete report in ~60-90 seconds!")
        
        # Show workflow diagram
        st.markdown("---")
        st.markdown("### 🔄 How It Works")
        
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            st.markdown("**1️⃣ Input**")
            st.caption("Country name")
        with col2:
            st.markdown("**2️⃣ Data Agents**")
            st.caption("Parallel execution")
        with col3:
            st.markdown("**3️⃣ Validate**")
            st.caption("Check quality")
        with col4:
            st.markdown("**4️⃣ Synthesize**")
            st.caption("Generate report")
        with col5:
            st.markdown("**5️⃣ Output**")
            st.caption("Download PDF/HTML")


if __name__ == "__main__":
    main()
