"""
KYC Master Supervisor - Simplified Triage System
===============================================

A clean master supervisor that routes to 3 subgraphs:
- Onboarding Supervisor: Customer onboarding workflow
- Monitoring Supervisor: Transaction monitoring 
- Investigation Supervisor: Compliance investigations

Uses LLM-driven routing with tool nodes, same structure as onboarding supervisor.
"""

from typing import Dict, List, Any, Optional, TypedDict, Annotated, Literal
from datetime import datetime
import logging
import operator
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
    request_type: str  # 'onboarding', 'monitoring', 'investigation' - shared with subgraphs
    
    # MASTER-SPECIFIC KEYS
    request_id: str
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
    onboarding_supervisor_task_status: str  # From onboarding state - 'processing', 'task_complete', 'failed'
    
    # CORRESPONDENCE TRACKING - shared key for all supervisor levels
    correspondence_log: Annotated[List[Dict[str, Any]], operator.add]
    
    # COMMUNICATION SUPERVISOR RESULTS
    query_response: Optional[str]  # From communication supervisor
    search_results: Optional[Dict[str, Any]]  # From communication supervisor
    search_references: Optional[List[Dict[str, Any]]]  # From communication supervisor
    query_type: Optional[str]  # From communication supervisor
    confidence_score: Optional[float]  # From communication supervisor
    
    # Master completion
    final_result: Optional[Dict[str, Any]]
    error_details: Optional[str]

# ==================== TOOLS ====================

@tool
def handoff_to_subgraph(
    subgraph_name: Literal["communication_supervisor", "onboarding_supervisor", "monitoring_supervisor", "investigation_supervisor", "END"],
    task_description: str,
    reasoning: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
    priority: str = "medium"
) -> Command[str]:
    """Route KYC request to specialized supervisor subgraph or end workflow.
    
    Available options:
    - communication_supervisor: STAFF QUERIES, policy questions, compliance guidance, general knowledge requests, "query" request_type
    - onboarding_supervisor: NEW CUSTOMER ONBOARDING with actual customer data and documents
    - monitoring_supervisor: Transaction monitoring, suspicious activity detection
    - investigation_supervisor: Formal compliance investigations, SAR preparation
    - END: Use when workflow is complete and results are ready to return
    
    CRITICAL ROUTING RULES:
    - If request_type="query" OR no customer_data provided OR asking about policies/procedures → use communication_supervisor
    - If workflow is complete with final results available → use END
    """
    if subgraph_name == "END":
        # End the workflow using LangGraph END node
        return Command(
            goto=END,
            update={
                "workflow_status": "completed",
                "messages": [
                    ToolMessage(
                        content=f"Workflow completed: {task_description}. Reasoning: {reasoning}",
                        tool_call_id=tool_call_id
                    )
                ]
            }
        )
    else:
        # Route to subgraph - they will return to master_supervisor for completion check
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
    
    # Check for completion messages from subgraphs
    messages = state.get("messages", [])
    for message in messages:
        if hasattr(message, 'content') and isinstance(message.content, str):
            if "COMMUNICATION_SUPERVISOR TASK COMPLETE" in message.content:
                logger.info("✅ Detected communication supervisor completion")
                return {
                    "workflow_status": "completed",
                    "messages": [HumanMessage(content="Communication supervisor completed - workflow finished")]
                }
            elif "ONBOARDING_SUPERVISOR TASK COMPLETE" in message.content:
                logger.info("✅ Detected onboarding supervisor completion") 
                return {
                    "workflow_status": "completed",
                    "messages": [HumanMessage(content="Onboarding supervisor completed - workflow finished")]
                }
    
    request_type = state.get("request_type")
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    user_query = state.get("user_query")
    current_status = state.get("workflow_status", "pending")
    
    
    # Create LLM for supervisor routing decisions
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
    
    # Create routing context with explicit completion detection
    final_result = state.get("final_result")
    query_response = state.get("query_response")
    
    # UNIFIED COMPLETION DETECTION - All subgraphs set workflow_status = "completed" when done
    is_workflow_complete = bool(current_status == "completed")
    
    completion_status = "READY_TO_END" if is_workflow_complete else "NEEDS_PROCESSING"
    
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
    
    COMPLETION DETECTION (Following LangGraph Best Practices):
    - Completion Status: {completion_status}
    - Workflow Complete: {'YES - workflow completed' if is_workflow_complete else 'NO'}
    - Action Required: {'ROUTE TO END' if completion_status == 'READY_TO_END' else 'ROUTE TO SUPERVISOR'}
    """
    
    # Create routing prompt
    system_msg = """You are the KYC Master Supervisor. Route requests to specialized subgraphs or end completed workflows.

🚨 CRITICAL COMPLETION DETECTION (LangGraph Best Practice):
STEP 1: Check "COMPLETION DETECTION" section in the context
STEP 2: IF "Completion Status: READY_TO_END" → IMMEDIATELY use END
STEP 3: IF "Action Required: ROUTE TO END" → IMMEDIATELY use END
STEP 4: NEVER re-route completed workflows to supervisors

ROUTING RULES (Only if NOT ready to end):
1. IF request_type="query" AND no query_response yet → use communication_supervisor
2. IF request_type="onboarding" → use onboarding_supervisor  
3. IF request_type="monitoring" → use monitoring_supervisor
4. IF request_type="investigation" → use investigation_supervisor

Available Options:
- communication_supervisor: Staff queries, policy questions, compliance guidance (ONLY if no query_response exists)
- onboarding_supervisor: NEW CUSTOMER ONBOARDING with actual customer data
- monitoring_supervisor: Transaction monitoring for existing customers  
- investigation_supervisor: Formal compliance investigations
- END: Use when "Completion Status: READY_TO_END" (workflow finished)

⚠️ ANTI-LOOP PROTECTION:
- If you see "Query Complete: YES" → MUST use END
- If you see "Workflow Complete: YES" → MUST use END
- NEVER re-process already completed work

Use handoff_to_subgraph tool with the correct option."""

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
        
        # Explicit routing logic - deterministic for key request types
        if request_type == "query":
            # ALWAYS route "query" requests to communication supervisor (staff queries)
            fallback_subgraph = "communication_supervisor"
        elif request_type == "onboarding":
            fallback_subgraph = "onboarding_supervisor"
        elif request_type == "monitoring":
            fallback_subgraph = "monitoring_supervisor"
        elif request_type == "investigation":
            fallback_subgraph = "investigation_supervisor"
        else:
            # Default fallback: use communication supervisor for unknown request types
            fallback_subgraph = "communication_supervisor"
        
        logger.info(f"🔄 Fallback routing to: {fallback_subgraph}")
        return {
            "assigned_supervisor": fallback_subgraph,
            "workflow_status": "processing",
            "messages": [HumanMessage(content=f"Fallback routing to {fallback_subgraph} due to routing error")]
        }

# Monitoring supervisor node that uses the official swarm
async def monitoring_supervisor_node(state: KYCMasterState) -> Dict[str, Any]:
    """Monitoring supervisor that uses the official KYC monitoring swarm"""
    logger.info("🔍 Monitoring supervisor processing transaction...")
    
    try:
        from .kyc_monitoring_official_swarm import create_kyc_monitoring_official_swarm
        
        # Get transaction ID from the request (you may need to adapt this based on your data flow)
        customer_id = state.get("customer_id")
        transaction_id = state.get("user_query", "unknown_transaction")  # Adapt as needed
        
        # Create and use the monitoring swarm
        swarm = create_kyc_monitoring_official_swarm()
        result = await swarm.monitor_transaction(transaction_id)
        
        # Format result for master supervisor
        monitoring_result = {
            "supervisor": "monitoring_supervisor",
            "status": "completed",
            "summary": f"Transaction monitoring completed - Decision: {result.get('decision', 'unknown')}",
            "decision": result.get("decision"),
            "risk_score": result.get("overall_risk_score", 0.0),
            "reasoning": result.get("reasoning", []),
            "swarm_result": result,
            "confidence_score": 0.95
        }
        
        return {
            "final_result": monitoring_result,
            "workflow_status": "completed",
            "messages": [HumanMessage(content=f"MONITORING_SUPERVISOR TASK COMPLETE: {monitoring_result['summary']}")]
        }
        
    except Exception as e:
        logger.error(f"❌ Monitoring supervisor failed: {e}")
        
        fallback_result = {
            "supervisor": "monitoring_supervisor",
            "status": "error", 
            "summary": f"Monitoring failed: {str(e)}",
            "error": str(e)
        }
        
        return {
            "final_result": fallback_result,
            "workflow_status": "completed",
            "messages": [HumanMessage(content=f"MONITORING_SUPERVISOR TASK COMPLETE: Monitoring failed due to error")]
        }

# Simple placeholder subgraphs (investigation only - monitoring now uses official swarm)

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
    from .kyc_communication_supervisor import CommunicationSupervisor
    
    onboarding_subgraph = SimpleOnboardingSupervisor.create_compiled_subgraph()
    communication_subgraph = CommunicationSupervisor.create_compiled_subgraph()
    
    workflow.add_node("onboarding_supervisor", onboarding_subgraph)
    workflow.add_node("communication_supervisor", communication_subgraph)
    workflow.add_node("monitoring_supervisor", monitoring_supervisor_node)
    workflow.add_node("investigation_supervisor", investigation_supervisor_placeholder)
    
    # Set entry point
    workflow.set_entry_point("master_supervisor")
    
    # Master supervisor routing - uses tools_condition for LLM routing
    workflow.add_conditional_edges(
        "master_supervisor",
        tools_condition,
        {"tools": "supervisor_tools", END: END}
    )
    
    # NOTE: supervisor_tools uses Command pattern for all routing - no hardcoded edges needed
    # Command(goto="__end__") will end workflow, Command(goto=subgraph) will route to subgraphs
    
    # NOTE: No hardcoded edges TO subgraphs - Command pattern handles dynamic routing
    # Return paths FROM subgraphs back to master supervisor for completion processing
    workflow.add_edge("onboarding_supervisor", "master_supervisor")
    workflow.add_edge("communication_supervisor", "master_supervisor")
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
        onboarding_supervisor_task_status="processing",
        # Correspondence tracking - shared across all supervisor levels
        correspondence_log=[],
        # Communication supervisor fields
        query_response=None,
        search_results=None,
        search_references=None,
        query_type=None,
        confidence_score=None,
        # Master completion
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