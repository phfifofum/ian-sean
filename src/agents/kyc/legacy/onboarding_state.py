"""
Onboarding Subgraph State Schema

This is a focused state schema specifically for the KYC onboarding subgraph.
It contains only the fields needed for onboarding workflow and shares minimal
keys with the parent graph for communication.
"""

from typing import Dict, List, Any, Optional, Literal, TypedDict, Annotated
from datetime import datetime
from enum import Enum
import operator
import uuid

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field

# Onboarding-specific enums
class OnboardingStatus(str, Enum):
    """Onboarding workflow status"""
    INITIATED = "initiated"
    DOCUMENTS_PENDING = "documents_pending"
    VERIFICATION_IN_PROGRESS = "verification_in_progress" 
    RISK_ASSESSMENT = "risk_assessment"
    DECISION_PENDING = "decision_pending"
    COMMUNICATION_PENDING = "communication_pending"
    COMPLETED = "completed"
    BLOCKED = "blocked"
    REJECTED = "rejected"

class OnboardingDecision(str, Enum):
    """Final onboarding decision"""
    APPROVED = "approved"
    REJECTED = "rejected" 
    REQUIRES_REVIEW = "requires_review"
    EDD_REQUIRED = "edd_required"

# Onboarding-specific todo item
class OnboardingTodo(BaseModel):
    """Todo item for onboarding workflow"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str = Field(description="Task description")
    active_form: str = Field(description="Present continuous form")
    status: Literal["pending", "in_progress", "completed"] = "pending"
    assigned_worker: Optional[str] = None
    created_timestamp: datetime = Field(default_factory=datetime.now)
    completed_timestamp: Optional[datetime] = None

# Onboarding results that get passed back to parent
class OnboardingResult(BaseModel):
    """Results from onboarding workflow"""
    decision: OnboardingDecision
    confidence_score: float = Field(ge=0.0, le=1.0)
    risk_level: Literal["low", "medium", "high", "critical"]
    document_completeness: float = Field(ge=0.0, le=1.0)
    verification_status: str
    reasoning: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    next_actions: List[str] = Field(default_factory=list)

class OnboardingState(TypedDict):
    """
    Focused state for KYC onboarding subgraph.
    
    Shared with parent:
    - messages: Communication channel with parent graph
    
    Onboarding-specific:
    - All other fields are internal to onboarding workflow
    """
    
    # === SHARED WITH PARENT GRAPH ===
    messages: Annotated[List[BaseMessage], add_messages]  # Shared communication
    
    # === ONBOARDING-SPECIFIC FIELDS ===
    # Core identifiers
    customer_id: str
    customer_data: Dict[str, Any]  # Customer profile data
    
    # Workflow management  
    onboarding_status: OnboardingStatus
    workflow_step: int  # Simple step counter instead of complex todo management
    workflow_path: Annotated[List[str], operator.add]
    
    # Processing results
    document_assessment: Optional[Dict[str, Any]]
    kyc_verification: Optional[Dict[str, Any]]  
    risk_evaluation: Optional[Dict[str, Any]]
    final_decision: Optional[Dict[str, Any]]
    
    # Final output for parent
    onboarding_result: Optional[OnboardingResult]
    
    # Error handling
    error_messages: Annotated[List[str], operator.add]

# Helper functions for onboarding state management
def add_onboarding_todo(state: OnboardingState, content: str, active_form: str, 
                       assigned_worker: Optional[str] = None) -> str:
    """Add a new todo to the onboarding workflow"""
    todo = OnboardingTodo(
        content=content,
        active_form=active_form,
        assigned_worker=assigned_worker
    )
    state["current_todos"].append(todo)
    return todo.id

def get_pending_onboarding_todos(state: OnboardingState) -> List[OnboardingTodo]:
    """Get all pending todos from onboarding state"""
    return [todo for todo in state.get("current_todos", []) if todo.status == "pending"]

def complete_onboarding_todo(state: OnboardingState, todo_id: str):
    """Mark a todo as completed"""
    todos = state.get("current_todos", [])
    for todo in todos:
        if todo.id == todo_id:
            todo.status = "completed"
            todo.completed_timestamp = datetime.now()
            break

def create_onboarding_result(
    decision: OnboardingDecision,
    confidence_score: float,
    risk_level: str,
    document_completeness: float,
    verification_status: str,
    reasoning: List[str] = None,
    recommendations: List[str] = None,
    next_actions: List[str] = None
) -> OnboardingResult:
    """Create onboarding result for parent graph"""
    return OnboardingResult(
        decision=decision,
        confidence_score=confidence_score,
        risk_level=risk_level,
        document_completeness=document_completeness,
        verification_status=verification_status,
        reasoning=reasoning or [],
        recommendations=recommendations or [],
        next_actions=next_actions or []
    )

def create_initial_onboarding_state(customer_id: str, customer_data: Dict[str, Any]) -> OnboardingState:
    """Create initial state for onboarding subgraph"""
    return OnboardingState(
        # Shared
        messages=[],
        
        # Onboarding-specific
        customer_id=customer_id,
        customer_data=customer_data,
        onboarding_status=OnboardingStatus.INITIATED,
        workflow_step=0,  # Start at step 0
        workflow_path=[],
        document_assessment=None,
        kyc_verification=None,
        risk_evaluation=None,
        final_decision=None,
        onboarding_result=None,
        error_messages=[]
    )