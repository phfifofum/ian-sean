"""
Simple KYC Onboarding Supervisor

A minimal implementation with:
- Simple state schema
- One supervisor with handoff tool
- One worker node  
- All code in single file
"""

from typing import Dict, List, Any, Optional, TypedDict, Annotated
from datetime import datetime
import logging
import operator
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool, InjectedToolCallId
from utils.llm_models import get_supervisor_llm
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.graph.message import add_messages
from langgraph.types import Command, Send

logger = logging.getLogger(__name__)

# ==================== STATE SCHEMA ====================

class SimpleOnboardingState(TypedDict):
    """Simple state for onboarding workflow"""
    
    # Shared with parent graph
    messages: Annotated[List[BaseMessage], add_messages]
    
    # Onboarding-specific
    customer_id: str
    customer_data: Dict[str, Any]
    workflow_step: int
    assessment_result: Optional[Dict[str, Any]]

# ==================== TOOLS ====================

@tool
def handoff_to_worker(
    worker_name: str,
    task_description: str,
    tool_call_id: Annotated[str, InjectedToolCallId]
) -> Command[str]:
    """Handoff task to worker node"""
    return Command(
        goto=worker_name,
        update={
            "messages": [
                ToolMessage(
                    content=f"Routing to {worker_name}: {task_description}",
                    tool_call_id=tool_call_id
                )
            ]
        }
    )

# ==================== NODES ====================

async def supervisor_node(state: SimpleOnboardingState) -> Dict[str, Any]:
    """Simple supervisor that routes to worker"""
    logger.info("🎯 Simple Supervisor starting")
    
    customer_id = state.get("customer_id")
    workflow_step = state.get("workflow_step", 0)
    
    # Check if we need to route to worker
    if workflow_step == 0 and not state.get("assessment_result"):
        logger.info("📋 Routing to document assessment worker")
        
        # Create LLM for supervisor decisions using Claude 4 Sonnet
        llm = get_supervisor_llm(tools=[handoff_to_worker])
        
        # Create handoff message
        messages = [
            SystemMessage(content="You are a KYC supervisor. Use handoff_to_worker to route tasks."),
            HumanMessage(content=f"Route customer {customer_id} to document_assessment_worker for document processing.")
        ]
        
        response = await llm.ainvoke(messages)
        
        return {
            "messages": [response],
            "workflow_step": 1
        }
    
    elif workflow_step == 1 and state.get("assessment_result"):
        # Worker completed - workflow done
        logger.info("✅ Workflow completed")
        return {
            "workflow_step": 2,
            "messages": [HumanMessage(content="Onboarding assessment completed")]
        }
    
    else:
        # Already complete
        logger.info("⏭️ Workflow already complete")
        return {}

async def document_assessment_worker(state: SimpleOnboardingState) -> Dict[str, Any]:
    """Simple worker that processes documents"""
    logger.info("📄 Document Assessment Worker starting")
    
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    
    # Simulate document assessment
    result = {
        "customer_id": customer_id,
        "documents_reviewed": ["passport", "proof_of_address"],
        "assessment_score": 85,
        "status": "approved",
        "timestamp": datetime.now().isoformat(),
        "notes": f"Processed documents for {customer_data.get('first_name', 'customer')}"
    }
    
    logger.info(f"✅ Assessment complete for {customer_id}: {result['status']}")
    
    return {
        "assessment_result": result,
        "messages": [HumanMessage(content=f"Document assessment completed: {result['status']}")]
    }

# ==================== GRAPH BUILDER ====================

def create_simple_onboarding_graph():
    """Create simple onboarding workflow graph"""
    
    # Create graph
    workflow = StateGraph(SimpleOnboardingState)
    
    # Add nodes
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("supervisor_tools", ToolNode([handoff_to_worker]))
    workflow.add_node("document_assessment_worker", document_assessment_worker)
    
    # Set entry point
    workflow.set_entry_point("supervisor")
    
    # Add edges
    workflow.add_conditional_edges(
        "supervisor",
        tools_condition,
        {
            "tools": "supervisor_tools",
            END: END
        }
    )
    
    workflow.add_edge("supervisor_tools", "document_assessment_worker")
    workflow.add_edge("document_assessment_worker", "supervisor")
    
    return workflow.compile()

# ==================== HELPER FUNCTIONS ====================

def create_simple_onboarding_state(customer_id: str, customer_data: Dict[str, Any]) -> SimpleOnboardingState:
    """Create initial simple onboarding state"""
    return SimpleOnboardingState(
        messages=[],
        customer_id=customer_id,
        customer_data=customer_data,
        workflow_step=0,
        assessment_result=None
    )

# ==================== MAIN CLASS ====================

class SimpleOnboardingSupervisor:
    """Simple onboarding supervisor for testing"""
    
    def __init__(self):
        self.graph = create_simple_onboarding_graph()
        logger.info("🏗️ Simple Onboarding Supervisor initialized")
    
    async def process_onboarding(self, customer_id: str, customer_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process simple onboarding workflow"""
        logger.info(f"🚀 Starting onboarding for customer {customer_id}")
        
        # Create initial state
        initial_state = create_simple_onboarding_state(customer_id, customer_data)
        
        # Execute workflow
        config = {"configurable": {"thread_id": f"onboarding-{customer_id}"}}
        final_state = await self.graph.ainvoke(initial_state, config)
        
        logger.info(f"✅ Onboarding completed for {customer_id}")
        return final_state
    
    @classmethod
    def create_compiled_subgraph(cls):
        """Create compiled subgraph for master supervisor integration"""
        return create_simple_onboarding_graph()

# ==================== TESTING ====================

async def test_simple_onboarding():
    """Test the simple onboarding supervisor"""
    logger.info("🧪 Testing Simple Onboarding Supervisor")
    
    # Create supervisor
    supervisor = SimpleOnboardingSupervisor()
    
    # Test data
    customer_data = {
        "customer_id": "test-001", 
        "first_name": "John",
        "last_name": "Smith",
        "email": "john.smith@test.com"
    }
    
    # Run test
    result = await supervisor.process_onboarding("test-001", customer_data)
    
    print("=== Test Results ===")
    print(f"Final workflow step: {result.get('workflow_step')}")
    print(f"Assessment result: {result.get('assessment_result')}")
    print(f"Messages: {len(result.get('messages', []))}")
    
    return result

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_simple_onboarding())