"""LangGraph workflow for Country Investment Analysis with parallel agent execution."""
import os
from typing import Literal
from langgraph.graph import StateGraph, END
from dotenv import load_dotenv

from orchestrator.state import InvestmentAnalysisState, AgentResult, create_initial_state
from agents.macroeconomics_agent import MacroeconomicsAgent
from agents.fdi_agent import FDIAgent
from agents.political_agent import PoliticalAgent
from agents.validator_agent import ValidatorAgent
from agents.synthesis_agent import SynthesisAgent

load_dotenv()


# Initialize agents (singleton instances)
_macro_agent = None
_fdi_agent = None
_political_agent = None
_validator_agent = None
_synthesis_agent = None


def get_macro_agent():
    global _macro_agent
    if _macro_agent is None:
        _macro_agent = MacroeconomicsAgent()
    return _macro_agent


def get_fdi_agent():
    global _fdi_agent
    if _fdi_agent is None:
        _fdi_agent = FDIAgent()
    return _fdi_agent


def get_political_agent():
    global _political_agent
    if _political_agent is None:
        _political_agent = PoliticalAgent()
    return _political_agent


def get_validator_agent():
    global _validator_agent
    if _validator_agent is None:
        _validator_agent = ValidatorAgent()
    return _validator_agent


def get_synthesis_agent():
    global _synthesis_agent
    if _synthesis_agent is None:
        _synthesis_agent = SynthesisAgent()
    return _synthesis_agent


# ============================================================================
# NODE FUNCTIONS
# ============================================================================

def run_macro_agent(state: InvestmentAnalysisState) -> dict:
    """Run the Macroeconomics Agent."""
    print("\n[Node] Running Macroeconomics Agent...")
    agent = get_macro_agent()
    result = agent.run(state["country_name"])
    
    # Convert AgentOutput to AgentResult
    agent_result = AgentResult(
        agent_name=result.agent_name,
        status=result.status,
        data=result.data,
        analysis=result.analysis,
        errors=result.errors,
        warnings=result.warnings
    )
    
    completed = state.get("agents_completed", []).copy()
    completed.append("macro")
    
    return {
        "macro_result": agent_result,
        "agents_completed": completed
    }


def run_fdi_agent(state: InvestmentAnalysisState) -> dict:
    """Run the FDI Agent."""
    print("\n[Node] Running FDI Agent...")
    agent = get_fdi_agent()
    result = agent.run(state["country_name"])
    
    agent_result = AgentResult(
        agent_name=result.agent_name,
        status=result.status,
        data=result.data,
        analysis=result.analysis,
        errors=result.errors,
        warnings=result.warnings
    )
    
    completed = state.get("agents_completed", []).copy()
    completed.append("fdi")
    
    return {
        "fdi_result": agent_result,
        "agents_completed": completed
    }


def run_political_agent(state: InvestmentAnalysisState) -> dict:
    """Run the Political Agent."""
    print("\n[Node] Running Political Agent...")
    agent = get_political_agent()
    result = agent.run(state["country_name"])
    
    agent_result = AgentResult(
        agent_name=result.agent_name,
        status=result.status,
        data=result.data,
        analysis=result.analysis,
        errors=result.errors,
        warnings=result.warnings
    )
    
    completed = state.get("agents_completed", []).copy()
    completed.append("political")
    
    return {
        "political_result": agent_result,
        "agents_completed": completed
    }


def run_validator(state: InvestmentAnalysisState) -> dict:
    """Run the Validator Agent."""
    print("\n[Node] Running Validator Agent...")
    agent = get_validator_agent()
    
    result = agent.validate(
        state.get("macro_result"),
        state.get("fdi_result"),
        state.get("political_result")
    )
    
    return {
        "validation_result": result,
        "status": "validating"
    }


def run_synthesis(state: InvestmentAnalysisState) -> dict:
    """Run the Synthesis Agent."""
    print("\n[Node] Running Synthesis Agent...")
    agent = get_synthesis_agent()
    
    executive_summary, final_report = agent.synthesize(
        state["country_name"],
        state.get("macro_result"),
        state.get("fdi_result"),
        state.get("political_result"),
        state.get("validation_result")
    )
    
    return {
        "executive_summary": executive_summary,
        "final_report": final_report,
        "status": "complete"
    }


def handle_retry(state: InvestmentAnalysisState) -> dict:
    """Handle retry logic for failed agents."""
    print("\n[Node] Handling retry...")
    validation = state.get("validation_result")
    retry_count = state.get("retry_count", 0) + 1
    
    # Clear results for agents that need retry
    updates = {"retry_count": retry_count}
    
    if validation and validation.retry_agents:
        for agent_name in validation.retry_agents:
            if agent_name == "macro":
                updates["macro_result"] = None
            elif agent_name == "fdi":
                updates["fdi_result"] = None
            elif agent_name == "political":
                updates["political_result"] = None
    
    return updates


def set_error(state: InvestmentAnalysisState) -> dict:
    """Set error state."""
    return {
        "status": "error",
        "error_message": "Maximum retries exceeded or critical validation failure"
    }


# ============================================================================
# CONDITIONAL EDGES
# ============================================================================

def should_retry_or_proceed(state: InvestmentAnalysisState) -> Literal["retry", "synthesize", "error"]:
    """Determine whether to retry agents, proceed to synthesis, or error out."""
    validation = state.get("validation_result")
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 2)
    
    if validation is None:
        return "synthesize"  # No validation, just proceed
    
    if validation.is_valid or validation.can_proceed:
        return "synthesize"
    
    if retry_count < max_retries and validation.retry_agents:
        return "retry"
    
    # If we can't proceed and have exceeded retries, still try to synthesize
    # The synthesis agent will handle missing data gracefully
    if validation.completeness_score >= 0.3:
        return "synthesize"
    
    return "error"


def route_after_retry(state: InvestmentAnalysisState) -> Literal["macro", "fdi", "political", "validate"]:
    """Route to the specific agent(s) that need retry."""
    validation = state.get("validation_result")
    
    if validation and validation.retry_agents:
        # Return first agent to retry (simplified - could be enhanced for parallel retry)
        if "macro" in validation.retry_agents:
            return "macro"
        elif "fdi" in validation.retry_agents:
            return "fdi"
        elif "political" in validation.retry_agents:
            return "political"
    
    return "validate"


# ============================================================================
# GRAPH CONSTRUCTION
# ============================================================================

def create_investment_analysis_graph() -> StateGraph:
    """Create the LangGraph workflow for investment analysis.
    
    The graph structure:
    
    START
      │
      ├──► macro_agent ──┐
      ├──► fdi_agent ────┼──► validator ──► [should_retry_or_proceed]
      └──► political ────┘        │                │
                                  │         ┌──────┴──────┐
                                  │      retry          synthesize
                                  │         │               │
                                  │         ▼               ▼
                                  │    [route_after_retry] synthesis
                                  │         │               │
                                  └─────────┘               ▼
                                                          END
    """
    
    # Create the graph with our state schema
    workflow = StateGraph(InvestmentAnalysisState)
    
    # Add nodes
    workflow.add_node("macro", run_macro_agent)
    workflow.add_node("fdi", run_fdi_agent)
    workflow.add_node("political", run_political_agent)
    workflow.add_node("validate", run_validator)
    workflow.add_node("synthesize", run_synthesis)
    workflow.add_node("retry", handle_retry)
    workflow.add_node("error", set_error)
    
    # Set entry point - fan out to all three agents
    # Note: LangGraph doesn't support true parallel from START in simple mode
    # We'll use sequential for simplicity, but the agents are independent
    workflow.set_entry_point("macro")
    
    # Sequential flow through data agents (for simplicity)
    # In production, you could use async/threading for true parallelism
    workflow.add_edge("macro", "fdi")
    workflow.add_edge("fdi", "political")
    workflow.add_edge("political", "validate")
    
    # Conditional edge after validation
    workflow.add_conditional_edges(
        "validate",
        should_retry_or_proceed,
        {
            "retry": "retry",
            "synthesize": "synthesize",
            "error": "error"
        }
    )
    
    # Retry routing
    workflow.add_conditional_edges(
        "retry",
        route_after_retry,
        {
            "macro": "macro",
            "fdi": "fdi",
            "political": "political",
            "validate": "validate"
        }
    )
    
    # Terminal edges
    workflow.add_edge("synthesize", END)
    workflow.add_edge("error", END)
    
    return workflow


def run_analysis(country_name: str, callback=None) -> InvestmentAnalysisState:
    """Run the complete investment analysis workflow.
    
    Args:
        country_name: Name of the country to analyze
        callback: Optional callback function for progress updates
        
    Returns:
        Final state with all results
    """
    print(f"\n{'='*70}")
    print(f"  INVESTMENT ANALYSIS WORKFLOW")
    print(f"  Country: {country_name}")
    print(f"{'='*70}")
    
    # Create the graph
    workflow = create_investment_analysis_graph()
    
    # Compile the graph
    app = workflow.compile()
    
    # Create initial state
    initial_state = create_initial_state(country_name)
    
    # Run the workflow
    final_state = None
    for step in app.stream(initial_state):
        print(f"\n[Workflow Step] {list(step.keys())}")
        
        # Get the latest state
        for node_name, node_output in step.items():
            if callback:
                callback(node_name, node_output)
        
        final_state = step
    
    # Extract the actual state from the last step
    if final_state:
        # The state is nested under the last node name
        last_node = list(final_state.keys())[0]
        if isinstance(final_state[last_node], dict):
            # Merge with initial state to get complete state
            complete_state = {**initial_state, **final_state[last_node]}
            return complete_state
    
    return initial_state


# ============================================================================
# PARALLEL EXECUTION HELPER (Alternative approach)
# ============================================================================

import concurrent.futures
from typing import Callable


def run_agents_parallel(country_name: str) -> dict:
    """Run all three data agents in parallel using ThreadPoolExecutor.
    
    This is an alternative to LangGraph's sequential execution for true parallelism.
    """
    print(f"\n[Parallel Execution] Starting parallel agent execution for {country_name}")
    
    results = {}
    
    def run_agent(agent_func: Callable, agent_name: str):
        """Wrapper to run an agent and return its result."""
        try:
            agent = agent_func()
            result = agent.run(country_name)
            return agent_name, AgentResult(
                agent_name=result.agent_name,
                status=result.status,
                data=result.data,
                analysis=result.analysis,
                errors=result.errors,
                warnings=result.warnings
            )
        except Exception as e:
            return agent_name, AgentResult(
                agent_name=agent_name,
                status="error",
                errors=[str(e)]
            )
    
    # Run agents in parallel
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        futures = {
            executor.submit(run_agent, get_macro_agent, "macro"): "macro",
            executor.submit(run_agent, get_fdi_agent, "fdi"): "fdi",
            executor.submit(run_agent, get_political_agent, "political"): "political",
        }
        
        for future in concurrent.futures.as_completed(futures):
            agent_name, result = future.result()
            results[f"{agent_name}_result"] = result
            print(f"  [Parallel] {agent_name} completed: {result.status}")
    
    return results


def run_analysis_parallel(country_name: str) -> InvestmentAnalysisState:
    """Run the analysis with parallel agent execution.
    
    This uses ThreadPoolExecutor for true parallel execution of data agents,
    then runs validation and synthesis sequentially.
    """
    print(f"\n{'='*70}")
    print(f"  INVESTMENT ANALYSIS WORKFLOW (PARALLEL)")
    print(f"  Country: {country_name}")
    print(f"{'='*70}")
    
    # Step 1: Run data agents in parallel
    print("\n[Step 1/3] Running data agents in parallel...")
    agent_results = run_agents_parallel(country_name)
    
    # Step 2: Validate
    print("\n[Step 2/3] Validating results...")
    validator = get_validator_agent()
    validation_result = validator.validate(
        agent_results.get("macro_result"),
        agent_results.get("fdi_result"),
        agent_results.get("political_result")
    )
    
    # Step 3: Synthesize
    print("\n[Step 3/3] Synthesizing report...")
    synthesizer = get_synthesis_agent()
    executive_summary, final_report = synthesizer.synthesize(
        country_name,
        agent_results.get("macro_result"),
        agent_results.get("fdi_result"),
        agent_results.get("political_result"),
        validation_result
    )
    
    # Build final state
    final_state = InvestmentAnalysisState(
        country_name=country_name,
        macro_result=agent_results.get("macro_result"),
        fdi_result=agent_results.get("fdi_result"),
        political_result=agent_results.get("political_result"),
        validation_result=validation_result,
        retry_count=0,
        max_retries=2,
        final_report=final_report,
        executive_summary=executive_summary,
        status="complete",
        error_message=None,
        agents_completed=["macro", "fdi", "political"]
    )
    
    print(f"\n{'='*70}")
    print(f"  WORKFLOW COMPLETE")
    print(f"  Status: {final_state['status']}")
    print(f"  Validation: {'PASSED' if validation_result.is_valid else 'PASSED WITH WARNINGS'}")
    print(f"{'='*70}")
    
    return final_state


# Test
if __name__ == "__main__":
    # Test with parallel execution
    result = run_analysis_parallel("India")
    
    print(f"\n\n{'='*70}")
    print("FINAL REPORT PREVIEW")
    print(f"{'='*70}")
    print(result.get("final_report", "No report generated")[:2000])
