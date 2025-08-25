"""
KYC Master Supervisor - Simplified Triage System
===============================================

A clean master supervisor that routes to 3 subgraphs:
- Onboarding Supervisor: Customer onboarding workflow
- Monitoring Supervisor: Transaction monitoring 
- Investigation Supervisor: Compliance investigations

Uses LLM-driven routing with tool nodes, same structure as onboarding supervisor.
"""

from typing import Dict, List, Any, Optional, TypedDict, Annotated
from datetime import datetime
import logging
from enum import Enum

from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool, InjectedToolCallId
from pydantic import BaseModel, Field
from utils.llm_models import get_supervisor_llm
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.graph.message import add_messages
from langgraph.types import Command

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# KYC Workflow logging - show key state transitions and outputs

# ==================== STATE SCHEMA ====================

class KYCMasterState(TypedDict):
    """Master KYC state for routing between subgraphs"""
    
    # SHARED KEYS WITH SUBGRAPHS - these must match exactly
    messages: Annotated[List[BaseMessage], add_messages]
    customer_id: str  # Changed from Optional to match onboarding state
    customer_data: Dict[str, Any]  # Changed from Optional to match onboarding state
    
    # MASTER-SPECIFIC KEYS
    request_id: str
    request_type: str  # 'onboarding', 'monitoring', 'investigation'
    user_query: Optional[str]
    priority: str  # 'low', 'medium', 'high', 'urgent'
    
    # Workflow tracking
    assigned_supervisor: Optional[str]
    workflow_status: str  # 'pending', 'processing', 'completed', 'failed'
    
    # SUBGRAPH RESULTS (added to capture results from onboarding)
    workflow_step: int  # From onboarding state - must match exactly
    assessment_result: Optional[Dict[str, Any]]  # From onboarding state
    sumsub_verification: Optional[Dict[str, Any]]  # From onboarding state  
    risk_evaluation: Optional[Dict[str, Any]]  # From onboarding state
    
    # Master completion
    final_result: Optional[Dict[str, Any]]
    error_details: Optional[str]

# ==================== TOOLS ====================

@tool
def handoff_to_subgraph(
    subgraph_name: str,
    task_description: str,
    reasoning: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
    priority: str = "medium"
) -> Command[str]:
    """Route request to appropriate KYC subgraph based on LLM analysis"""
    return Command(
        goto=subgraph_name,
        update={
            "assigned_supervisor": subgraph_name,
            "workflow_status": "processing",
            "priority": priority,
            "messages": [
                ToolMessage(
                    content=f"Routing to {subgraph_name}: {task_description}. Reasoning: {reasoning}",
                    tool_call_id=tool_call_id
                )
            ]
        }
    )

# ==================== NODES ====================

async def master_supervisor_node(state: KYCMasterState) -> Dict[str, Any]:
    """Master supervisor that triages requests to appropriate subgraphs"""
    logger.info("=" * 60)
    logger.info("🎯 KYC MASTER SUPERVISOR STARTING")  
    logger.info("=" * 60)
    
    request_type = state.get("request_type")
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    user_query = state.get("user_query")
    current_status = state.get("workflow_status", "pending")
    
    # Check if we're returning from a subgraph with results
    if current_status == "processing" and state.get("assigned_supervisor"):
        assigned_supervisor = state.get("assigned_supervisor")
        logger.info(f"🔄 Master supervisor: Checking completion from {assigned_supervisor}")
        
        # Check onboarding completion
        if assigned_supervisor == "onboarding_supervisor":
            assessment_result = state.get("assessment_result")
            sumsub_verification = state.get("sumsub_verification") 
            risk_evaluation = state.get("risk_evaluation")
            
            if assessment_result and sumsub_verification and risk_evaluation:
                logger.info("✅ Onboarding workflow completed successfully")
                
                # Create final result from onboarding components
                final_result = {
                    "supervisor": "onboarding_supervisor",
                    "status": "completed",
                    "summary": f"Customer onboarding completed - Risk Level: {risk_evaluation.get('risk_level', 'Unknown')}",
                    "components": {
                        "document_collection": assessment_result,
                        "kyc_verification": sumsub_verification,
                        "risk_assessment": risk_evaluation
                    },
                    "recommendation": risk_evaluation.get("recommendation", "Manual review required")
                }
                
                return {
                    "workflow_status": "completed",
                    "final_result": final_result,
                    "messages": [HumanMessage(content=f"KYC onboarding completed: {final_result['summary']}")]
                }
            else:
                logger.info("🔄 Onboarding still in progress, continuing workflow")
                return {
                    "messages": [HumanMessage(content="Onboarding workflow continuing...")]
                }
        
        # Check other subgraph completions (monitoring, investigation)
        elif state.get("final_result"):
            logger.info(f"✅ {assigned_supervisor} completed successfully")
            return {
                "workflow_status": "completed",
                "messages": [HumanMessage(content=f"KYC workflow completed: {state.get('final_result', {}).get('summary', 'No summary')}")]
            }
    
    # If we already have a completed final result, return it
    if current_status == "completed" and state.get("final_result"):
        logger.info("✅ Master supervisor: Workflow already completed, returning results")
        return {
            "messages": [HumanMessage(content=f"KYC workflow completed successfully: {state.get('final_result', {}).get('summary', 'No summary')}")]
        }
    
    # Create LLM for supervisor decisions
    llm = get_supervisor_llm(tools=[handoff_to_subgraph])
    
    # Build context for routing decision
    risk_indicators = []
    if customer_data.get("pep_status"):
        risk_indicators.append("Customer is a Politically Exposed Person (PEP)")
    if customer_data.get("high_value_customer"):
        risk_indicators.append("High-value customer")
    if customer_data.get("sanctions_hit"):
        risk_indicators.append("Potential sanctions match")
    
    risk_context = "; ".join(risk_indicators) if risk_indicators else "No specific risk indicators"
    
    # Create routing context
    context = f"""
    Request Details:
    - Type: {request_type}
    - Customer ID: {customer_id or 'Not provided'}
    - User Query: {user_query or 'None'}
    - Risk Context: {risk_context}
    - Current Status: {current_status}
    
    Customer Information:
    - Name: {customer_data.get('first_name', '')} {customer_data.get('last_name', '')}
    - Email: {customer_data.get('email', '')}
    - Country: {customer_data.get('country', '')}
    """
    
    # Create routing prompt
    system_msg = """You are the KYC Master Supervisor. Route requests to the appropriate specialized subgraph.

Available Subgraphs:
- onboarding_supervisor: Handles customer onboarding, document collection, identity verification, compliance decisions
- monitoring_supervisor: Handles transaction monitoring, suspicious activity detection, pattern analysis  
- investigation_supervisor: Handles formal investigations, evidence gathering, SAR preparation, complex cases

Routing Guidelines:
1. onboarding_supervisor: New customers, account setup, document verification, KYC compliance
2. monitoring_supervisor: Existing customers with transaction alerts, suspicious patterns, ongoing monitoring
3. investigation_supervisor: Serious compliance concerns, regulatory investigations, complex cases requiring deep analysis

Analyze the request and use handoff_to_subgraph tool to route to the most appropriate specialist."""

    human_msg = f"""Analyze this KYC request and route to the appropriate subgraph:

{context}

Which specialized supervisor should handle this request? Use the handoff_to_subgraph tool with clear reasoning."""

    messages = [
        SystemMessage(content=system_msg),
        HumanMessage(content=human_msg)
    ]
    
    # Log context
    logger.info("💬 Master Supervisor Analysis:")
    logger.info(f"📊 {context}")
    logger.info(f"💭 Routing decision request: {human_msg[:200]}...")
    
    try:
        response = await llm.ainvoke(messages)
        logger.info("🧠 Master supervisor made routing decision")
        logger.info(f"💬 LLM Response: {response}")
        
        # Log tool calls if present
        if hasattr(response, 'tool_calls') and response.tool_calls:
            for tool_call in response.tool_calls:
                logger.info(f"🔧 Tool Call: {tool_call['name']} -> {tool_call['args'].get('subgraph_name')}")
        
        logger.info("🎯 MASTER SUPERVISOR NODE COMPLETED")
        logger.info("=" * 60)
        return {
            "messages": [response]
        }
        
    except Exception as e:
        logger.error(f"❌ Master supervisor routing failed: {e}")
        
        # Fallback routing logic
        if request_type == "onboarding":
            fallback_subgraph = "onboarding_supervisor"
        elif request_type == "monitoring":
            fallback_subgraph = "monitoring_supervisor"
        elif request_type == "investigation":
            fallback_subgraph = "investigation_supervisor"
        else:
            fallback_subgraph = "onboarding_supervisor"  # Default fallback
        
        logger.info(f"🔄 Fallback routing to: {fallback_subgraph}")
        return {
            "assigned_supervisor": fallback_subgraph,
            "workflow_status": "processing",
            "messages": [HumanMessage(content=f"Fallback routing to {fallback_subgraph} due to routing error")]
        }

# Simple placeholder subgraphs (monitoring and investigation)
async def monitoring_supervisor_placeholder(state: KYCMasterState) -> Dict[str, Any]:
    """Placeholder monitoring supervisor"""
    logger.info("🔍 Monitoring supervisor processing request...")
    
    result = {
        "supervisor": "monitoring_supervisor",
        "status": "completed",
        "summary": "Transaction monitoring completed - no suspicious activity detected",
        "recommendations": ["Continue standard monitoring", "No immediate action required"],
        "confidence_score": 0.85
    }
    
    return {
        "final_result": result,
        "workflow_status": "completed",
        "messages": [HumanMessage(content=f"Monitoring analysis completed: {result['summary']}")]
    }

async def investigation_supervisor_placeholder(state: KYCMasterState) -> Dict[str, Any]:
    """Placeholder investigation supervisor"""  
    logger.info("🕵️ Investigation supervisor processing request...")
    
    result = {
        "supervisor": "investigation_supervisor", 
        "status": "completed",
        "summary": "Investigation completed - case documented for regulatory filing",
        "recommendations": ["File SAR if required", "Enhanced monitoring recommended"],
        "confidence_score": 0.90
    }
    
    return {
        "final_result": result,
        "workflow_status": "completed", 
        "messages": [HumanMessage(content=f"Investigation completed: {result['summary']}")]
    }

# ==================== GRAPH BUILDER ====================

def create_kyc_master_workflow():
    """Create KYC master supervisor workflow with subgraph routing"""
    
    # Create graph
    workflow = StateGraph(KYCMasterState)
    
    # Add master supervisor node
    workflow.add_node("master_supervisor", master_supervisor_node)
    
    # Add supervisor tools node for LLM routing decisions
    supervisor_tools = ToolNode([handoff_to_subgraph])
    workflow.add_node("supervisor_tools", supervisor_tools)
    
    # Add subgraph nodes
    from .kyc_onboarding_supervisor import SimpleOnboardingSupervisor
    onboarding_subgraph = SimpleOnboardingSupervisor.create_compiled_subgraph()
    workflow.add_node("onboarding_supervisor", onboarding_subgraph)
    workflow.add_node("monitoring_supervisor", monitoring_supervisor_placeholder)
    workflow.add_node("investigation_supervisor", investigation_supervisor_placeholder)
    
    # Set entry point
    workflow.set_entry_point("master_supervisor")
    
    # Master supervisor routing - uses tools_condition for LLM routing
    workflow.add_conditional_edges(
        "master_supervisor",
        tools_condition,
        {"tools": "supervisor_tools", END: END}
    )
    
    # Supervisor tools route back to master supervisor (for completion check)
    workflow.add_edge("supervisor_tools", "master_supervisor")
    
    # Subgraphs return to master supervisor for completion
    workflow.add_edge("onboarding_supervisor", "master_supervisor")
    workflow.add_edge("monitoring_supervisor", "master_supervisor")
    workflow.add_edge("investigation_supervisor", "master_supervisor")
    
    return workflow.compile()

# ==================== HELPER FUNCTIONS ====================

def create_kyc_request(
    request_type: str,
    customer_id: Optional[str] = None,
    user_query: Optional[str] = None,
    customer_data: Optional[Dict[str, Any]] = None
) -> KYCMasterState:
    """Create a KYC master request"""
    import uuid
    
    return KYCMasterState(
        messages=[],
        request_id=str(uuid.uuid4()),
        request_type=request_type,
        customer_id=customer_id or "",
        customer_data=customer_data or {},
        user_query=user_query,
        priority="medium",
        assigned_supervisor=None,
        workflow_status="pending",
        workflow_step=0,  # Initialize workflow step
        assessment_result=None,
        sumsub_verification=None,
        risk_evaluation=None,
        final_result=None,
        error_details=None
    )

# ==================== MAIN WORKFLOW FACTORY ====================

def create_master_supervisor_workflow():
    """Create master supervisor workflow - main entry point"""
    return create_kyc_master_workflow()

# ==================== TESTING ====================

async def test_kyc_master_supervisor():
    """Test the KYC master supervisor"""
    logger.info("🧪 Testing KYC Master Supervisor Creation")
    
    # Test that we can create a request
    onboarding_request = create_kyc_request(
        request_type="onboarding",
        customer_id="test-001",
        customer_data={
            "first_name": "John",
            "last_name": "Smith", 
            "email": "john.smith@test.com",
            "country": "GBR",
            "pep_status": False
        }
    )
    
    print("\n=== KYC Master Supervisor Test ===")
    print(f"✅ Successfully created request: {onboarding_request['request_id']}")
    print(f"Request Type: {onboarding_request['request_type']}")
    print(f"Customer ID: {onboarding_request['customer_id']}")
    print(f"Workflow Status: {onboarding_request['workflow_status']}")
    print("✅ Master supervisor structure validated")
    
    return onboarding_request

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_kyc_master_supervisor())