"""State schema for the LangGraph investment analysis workflow."""
from typing import TypedDict, Optional, Annotated
from dataclasses import dataclass, field
import operator


@dataclass
class AgentResult:
    """Result from an individual agent."""
    agent_name: str
    status: str  # "success", "partial", "error"
    data: Optional[dict] = None
    analysis: str = ""
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)


@dataclass
class ValidationResult:
    """Result from the validator agent."""
    is_valid: bool
    completeness_score: float  # 0.0 to 1.0
    issues: list = field(default_factory=list)
    retry_agents: list = field(default_factory=list)  # List of agent names to retry
    can_proceed: bool = True  # Can we generate report even with issues?


class InvestmentAnalysisState(TypedDict):
    """State object that flows through the LangGraph workflow.
    
    This state is passed between all nodes and accumulates results.
    """
    # Input
    country_name: str
    
    # Agent Results (from parallel execution)
    macro_result: Optional[AgentResult]
    fdi_result: Optional[AgentResult]
    political_result: Optional[AgentResult]
    
    # Validation
    validation_result: Optional[ValidationResult]
    retry_count: int
    max_retries: int
    
    # Synthesis
    final_report: Optional[str]
    executive_summary: Optional[str]
    
    # Metadata
    status: str  # "running", "validating", "synthesizing", "complete", "error"
    error_message: Optional[str]
    
    # For tracking parallel execution
    agents_completed: list  # List of completed agent names


def create_initial_state(country_name: str) -> InvestmentAnalysisState:
    """Create the initial state for a new analysis run."""
    return InvestmentAnalysisState(
        country_name=country_name,
        macro_result=None,
        fdi_result=None,
        political_result=None,
        validation_result=None,
        retry_count=0,
        max_retries=2,
        final_report=None,
        executive_summary=None,
        status="running",
        error_message=None,
        agents_completed=[]
    )
