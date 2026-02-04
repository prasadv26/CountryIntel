# Country Investment Analysis Agent

A Generative AI-powered multi-agent system that automatically generates comprehensive Country Investment Analysis Reports. The system retrieves data from multiple trusted public sources, validates and cross-references the information, and synthesizes it into a professional investment brief.
<img width="1656" height="722" alt="arch" src="https://github.com/user-attachments/assets/efb3a113-5d33-4662-ac0a-36366c4ae20f" />


## Overview

This POC demonstrates how Generative AI can:

- **Reduce manual research effort** by automating data collection from multiple sources
- **Improve consistency** through structured, validated analysis
- **Provide rapid intelligence** with on-demand country reports using trusted data

## Features

- **Multi-Source Data Integration**: Aggregates data from World Bank, IMF, UNCTAD, and REST Countries APIs
- **Parallel Agent Execution**: Three specialized agents run concurrently for faster analysis
- **Cross-Source Validation**: Automatically fact-checks data across different sources
- **AI-Powered Synthesis**: Generates professional investment reports with citations
- **Interactive UI**: Streamlit-based interface with detailed visualizations

---

## Quick Start

### Prerequisites

- Python 3.10+
- OpenAI API key (GPT-4o recommended)

### Installation

1. **Clone the repository**

   ```bash
   cd invst_agent
   ```

2. **Create virtual environment**

   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   # or
   source .venv/bin/activate  # Linux/Mac
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**

   ```bash
   cp .env.example .env
   # Edit .env and add your OpenAI API key
   ```

5. **Run the application**

   ```bash
   streamlit run app.py
   ```

6. **Open browser** at `http://localhost:8501`

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           STREAMLIT UI                                   │
│                    (User Input & Report Display)                         │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      LANGGRAPH ORCHESTRATOR                              │
│                   (Workflow State Management)                            │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    │               │               │
                    ▼               ▼               ▼
         ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
         │    MACRO     │ │     FDI      │ │  POLITICAL   │
         │    AGENT     │ │    AGENT     │ │    AGENT     │
         │              │ │              │ │              │
         │ • World Bank │ │ • World Bank │ │ • World Bank │
         │ • IMF WEO    │ │ • UNCTAD     │ │ • REST API   │
         └──────────────┘ └──────────────┘ └──────────────┘
                    │               │               │
                    └───────────────┼───────────────┘
                                    │
                                    ▼
                         ┌──────────────────┐
                         │  VALIDATOR AGENT │
                         │                  │
                         │ • Completeness   │
                         │ • Cross-Source   │
                         │ • Fact-Check     │
                         └──────────────────┘
                                    │
                                    ▼
                         ┌──────────────────┐
                         │  SYNTHESIS AGENT │
                         │                  │
                         │ • Executive Sum  │
                         │ • Full Report    │
                         │ • Citations      │
                         └──────────────────┘
                                    │
                                    ▼
                    ┌───────────────────────────┐
                    │     INVESTMENT REPORT     │
                    │   (Markdown/HTML/PDF)     │
                    └───────────────────────────┘
```

---

## Components

### 1. Data Agents (Parallel Execution)

#### Macroeconomics Agent

Fetches and analyzes economic indicators:

- **World Bank API**: GDP, GDP Growth, Inflation, Unemployment, Trade Balance
- **IMF World Economic Outlook**: GDP Forecasts, Fiscal Data, Current Account

#### FDI Agent

Analyzes Foreign Direct Investment landscape:

- **World Bank API**: FDI Inflows/Outflows, FDI as % of GDP, Trade Openness
- **UNCTAD Data**: Historical FDI Trends, Top Investing Countries, Sector Breakdown

#### Political Agent

Assesses governance and political stability:

- **World Bank WGI**: Political Stability, Rule of Law, Corruption Control, Regulatory Quality
- **REST Countries API**: Government Type, Region, Population

### 2. Validator Agent

Ensures data quality and consistency:

- **Completeness Check**: Verifies all required data fields are present
- **Cross-Source Validation**: Compares overlapping data points (e.g., GDP growth from World Bank vs IMF)
- **Variance Detection**: Flags discrepancies above threshold (>15% variance)
- **Quality Scoring**: Calculates overall confidence score

### 3. Synthesis Agent

Generates the final investment report:

- **Executive Summary**: Key highlights and investment rating
- **Detailed Analysis**: Comprehensive coverage of all three domains
- **Citations**: All data points attributed to their sources
- **Recommendations**: Investment opportunities and risks

### 4. LangGraph Orchestrator

Manages the workflow:

- **State Management**: Tracks agent results, validation status, retry counts
- **Parallel Execution**: Runs data agents concurrently using ThreadPoolExecutor
- **Conditional Routing**: Handles retries and error recovery
- **Progress Tracking**: Monitors workflow completion

---

## Data Sources

| Source                         | Data Provided                                      | API Type    |
| ------------------------------ | -------------------------------------------------- | ----------- |
| **World Bank Open Data**       | Economic indicators, FDI flows, Governance indices | REST API    |
| **IMF World Economic Outlook** | GDP forecasts, Fiscal projections                  | Static/API  |
| **UNCTAD**                     | Bilateral FDI, Sector breakdown, Investment trends | Static Data |
| **REST Countries**             | Basic country info, Government type, Region        | REST API    |

---

## Project Structure

```
invst_agent/
├── agents/
│   ├── macroeconomics_agent.py   # Economic data collection & analysis
│   ├── fdi_agent.py              # FDI data collection & analysis
│   ├── political_agent.py        # Governance data collection & analysis
│   ├── validator_agent.py        # Data validation & cross-checking
│   └── synthesis_agent.py        # Report generation
│
├── data_sources/
│   ├── world_bank_api.py         # World Bank API client
│   ├── fdi_data_api.py           # World Bank FDI indicators
│   ├── political_data_api.py     # WGI & REST Countries client
│   ├── imf_api.py                # IMF data (WEO forecasts)
│   └── unctad_api.py             # UNCTAD FDI statistics
│
├── orchestrator/
│   ├── graph.py                  # LangGraph workflow definition
│   └── state.py                  # State schema definitions
│
├── models/
│   └── schemas.py                # Data models (Pydantic/dataclass)
│
├── config/
│   └── settings.py               # Configuration management
│
├── app_langgraph.py              # Main Streamlit application
├── requirements.txt              # Python dependencies
└── .env.example                  # Environment template
```

---

## Report Output

The generated report includes:

### 1. Executive Summary

- Investment attractiveness rating
- Key economic highlights
- Primary opportunities and risks

### 2. Macroeconomic Overview

- GDP and growth trends (5-year historical)
- Inflation and monetary stability
- Employment situation
- Trade composition

### 3. FDI Analysis

- Inbound/outbound investment trends
- Top investing countries
- Key investment sectors
- Recent developments

### 4. Political & Governance Landscape

- Political system overview
- Governance quality scores
- Regulatory environment
- Stability assessment

### 5. Investment Outlook

- Opportunities for investors
- Key risks to consider
- Strategic recommendations

---

## Supported Countries

The system supports **200+ countries** through World Bank API. Enhanced data (IMF forecasts, UNCTAD bilateral FDI) is available for major economies including:

- **Americas**: USA, Brazil, Canada, Mexico, Argentina
- **Europe**: Germany, UK, France, Italy, Spain, Poland, Netherlands
- **Asia-Pacific**: India, China, Japan, Singapore, Indonesia, Vietnam, Thailand, Malaysia, Australia
- **Middle East & Africa**: UAE, Saudi Arabia, Turkey, South Africa, Egypt, Nigeria

---

## Technical Stack

| Component           | Technology           |
| ------------------- | -------------------- |
| **Language**        | Python 3.10+         |
| **LLM Framework**   | LangChain, LangGraph |
| **LLM Provider**    | OpenAI GPT-4o        |
| **Web Framework**   | Streamlit            |
| **HTTP Client**     | Requests, aiohttp    |
| **Data Processing** | Pandas               |

---

## Workflow Execution

1. **User Input**: Enter country name in the UI
2. **Parallel Data Fetch**: All three agents fetch data simultaneously (~10-15 seconds)
3. **Validation**: Cross-source fact-checking and completeness verification (~2-3 seconds)
4. **Synthesis**: LLM generates comprehensive report (~30-45 seconds)
5. **Display**: Results shown in interactive tabs with download options

**Total execution time**: ~60-90 seconds per country

---

## Data Sources

- World Bank Open Data Initiative
- International Monetary Fund (IMF)
- United Nations Conference on Trade and Development (UNCTAD)
- REST Countries API
