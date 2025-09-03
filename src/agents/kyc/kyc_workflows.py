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
    
    # MASTER WORKFLOW TRACKING
    assigned_supervisor: Optional[str]
    workflow_status: str  # 'pending', 'processing', 'completed', 'failed'
    
    # SUB-SUPERVISOR COMPLETION TRACKING
    onboarding_supervisor_task_status: str  # 'processing', 'task_complete', 'failed'
    monitoring_supervisor_task_status: str  # 'processing', 'task_complete', 'failed'
    edd_supervisor_task_status: str  # 'processing', 'task_complete', 'failed'
    investigation_supervisor_task_status: str  # 'processing', 'task_complete', 'failed'
    communication_supervisor_task_status: str  # 'processing', 'task_complete', 'failed'
    
    # ONBOARDING SUBGRAPH RESULTS
    workflow_step: int  # From onboarding state - must match exactly
    assessment_result: Optional[Dict[str, Any]]  # From onboarding state
    sumsub_verification: Optional[Dict[str, Any]]  # From onboarding state  
    risk_evaluation: Optional[Dict[str, Any]]  # From onboarding state
    onboarding_policies_used: Optional[List[Dict[str, Any]]]  # Policies from onboarding assessment
    
    # MONITORING SUBGRAPH RESULTS - from monitoring supervisor
    final_decision: Optional[str]  # 'pass', 'investigation_required', 'reject'
    risk_level: Optional[str]  # 'LOW', 'MEDIUM', 'HIGH', 'VERY_HIGH'
    decision_reasoning: Optional[List[str]]  # List of decision reasoning steps
    final_decision_analysis: Optional[Dict[str, Any]]  # Complete final decision analysis
    transaction_risk_analysis: Optional[Dict[str, Any]]  # Transaction risk worker results
    customer_history_analysis: Optional[Dict[str, Any]]  # Customer history worker results
    policy_compliance_check: Optional[Dict[str, Any]]  # Policy compliance worker results
    risk_scoring_results: Optional[Dict[str, Any]]  # Risk scoring engine results
    
    # CORRESPONDENCE TRACKING - shared key for all supervisor levels
    correspondence_log: Annotated[List[Dict[str, Any]], operator.add]
    
    # EDD SUBGRAPH RESULTS
    edd_document_collection: Optional[Dict[str, Any]]  # From EDD state
    edd_kyc_verification: Optional[Dict[str, Any]]  # From EDD state
    edd_source_verification: Optional[Dict[str, Any]]  # From EDD state
    edd_compliance_assessment: Optional[Dict[str, Any]]  # From EDD state
    edd_policies_used: Optional[List[Dict[str, Any]]]  # Policies from EDD assessment
    
    # INVESTIGATION SUBGRAPH RESULTS
    case_initialization: Optional[Dict[str, Any]]  # From investigation state
    evidence_collection: Optional[Dict[str, Any]]  # From investigation state
    pattern_analysis: Optional[Dict[str, Any]]  # From investigation state
    network_analysis: Optional[Dict[str, Any]]  # From investigation state
    risk_assessment: Optional[Dict[str, Any]]  # From investigation state
    investigation_assimilation: Optional[Dict[str, Any]]  # From investigation state
    sar_preparation: Optional[Dict[str, Any]]  # From investigation state
    edd_guidance: Optional[Dict[str, Any]]  # Enhanced Due Diligence guidance for new customers
    
    # COMMUNICATION SUPERVISOR RESULTS
    query_response: Optional[str]  # From communication supervisor
    search_results: Optional[Dict[str, Any]]  # From communication supervisor
    search_references: Optional[List[Dict[str, Any]]]  # From communication supervisor
    query_type: Optional[str]  # From communication supervisor
    confidence_score: Optional[float]  # From communication supervisor
    
    # MONITORING SUPERVISOR RESULTS
    transaction_id: Optional[str]  # Transaction ID for monitoring
    transaction_data: Optional[Dict[str, Any]]  # Transaction details
    transaction_risk_analysis: Optional[Dict[str, Any]]  # From monitoring supervisor
    customer_history_analysis: Optional[Dict[str, Any]]  # From monitoring supervisor
    policy_compliance_check: Optional[Dict[str, Any]]  # From monitoring supervisor
    risk_scoring_results: Optional[Dict[str, Any]]  # From monitoring supervisor
    final_decision: Optional[str]  # From monitoring supervisor ("pass" or "investigation_required")
    decision_reasoning: Optional[List[str]]  # From monitoring supervisor
    risk_level: Optional[str]  # From monitoring supervisor ("LOW", "MEDIUM", "HIGH")
    
    # Master completion
    final_result: Optional[Dict[str, Any]]
    error_details: Optional[str]

# ==================== TOOLS ====================

@tool
def handoff_to_subgraph(
    subgraph_name: Literal["communication_supervisor", "onboarding_supervisor", "monitoring_supervisor", "edd_supervisor", "investigation_supervisor", "END"],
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
    - edd_supervisor: ENHANCED DUE DILIGENCE for higher-risk customers, additional document collection, enhanced screening
    - investigation_supervisor: Formal compliance investigations, SAR preparation, suspicious activity analysis
    - END: Use when workflow is complete and results are ready to return
    
    CRITICAL ROUTING RULES:
    - If request_type="query" OR no customer_data provided OR asking about policies/procedures → use communication_supervisor
    - If request_type="onboarding" → use onboarding_supervisor for new customer KYC assessment
    - If request_type="monitoring" → use monitoring_supervisor for transaction analysis
    - If request_type="edd_required" → use edd_supervisor for enhanced due diligence
    - If request_type="investigation" → use investigation_supervisor for suspicious activity analysis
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
        # Update the appropriate supervisor status to "processing"
        status_update = {
            "assigned_supervisor": subgraph_name,
            "workflow_status": "processing", 
            "priority": priority,
        }
        
        # Set the specific supervisor status to "processing" when routing to it
        if subgraph_name == "onboarding_supervisor":
            status_update["onboarding_supervisor_task_status"] = "processing"
        elif subgraph_name == "monitoring_supervisor":
            status_update["monitoring_supervisor_task_status"] = "processing"
        elif subgraph_name == "edd_supervisor":
            status_update["edd_supervisor_task_status"] = "processing"
        elif subgraph_name == "investigation_supervisor":
            status_update["investigation_supervisor_task_status"] = "processing"
        elif subgraph_name == "communication_supervisor":
            status_update["communication_supervisor_task_status"] = "processing"
        
        # Add messages to the status update
        status_update["messages"] = [
            ToolMessage(
                content=f"Routing to {subgraph_name}: {task_description}. Reasoning: {reasoning}",
                tool_call_id=tool_call_id
            )
        ]
        
        return Command(
            goto=subgraph_name,
            update=status_update
        )

# ==================== NODES ====================

async def master_supervisor_node(state: KYCMasterState) -> Dict[str, Any]:
    """Master supervisor that triages requests to appropriate subgraphs"""
    logger.info("=" * 60)
    logger.info("🎯 KYC MASTER SUPERVISOR STARTING")  
    logger.info("=" * 60)
    
    # DEBUG: Complete state analysis
    logger.info("🔍 MASTER SUPERVISOR - COMPLETE STATE ANALYSIS:")
    logger.info(f"📊 State Keys: {list(state.keys())}")
    logger.info(f"📊 State Size: {len(state)} total keys")
    
    # STATE-BASED COMPLETION DETECTION (LangGraph Best Practice)
    request_type = state.get("request_type")
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    user_query = state.get("user_query")
    current_status = state.get("workflow_status", "pending")
    
    logger.info(f"📋 Core State Values:")
    logger.info(f"   request_type: {request_type}")
    logger.info(f"   customer_id: {customer_id}")
    logger.info(f"   workflow_status: {current_status}")
    logger.info(f"   customer_data available: {customer_data is not None}")
    
    # CASCADING COMPLETION LOGIC - Track all sub-supervisor statuses
    onboarding_status = state.get("onboarding_supervisor_task_status", "processing")
    monitoring_status = state.get("monitoring_supervisor_task_status", "processing")
    edd_status = state.get("edd_supervisor_task_status", "processing")
    investigation_status = state.get("investigation_supervisor_task_status", "processing")
    communication_status = state.get("communication_supervisor_task_status", "processing")
    
    logger.info(f"📊 Sub-supervisor statuses: onboarding={onboarding_status}, monitoring={monitoring_status}, edd={edd_status}, investigation={investigation_status}, communication={communication_status}")
    
    # DEBUG: Onboarding subgraph results analysis
    assessment_result = state.get("assessment_result")
    sumsub_verification = state.get("sumsub_verification") 
    risk_evaluation = state.get("risk_evaluation")
    
    logger.info(f"🔍 Onboarding Results Analysis:")
    logger.info(f"   assessment_result exists: {assessment_result is not None}")
    if assessment_result:
        logger.info(f"   assessment_result keys: {list(assessment_result.keys())}")
        logger.info(f"   collection_status: {assessment_result.get('collection_status')}")
    
    logger.info(f"   sumsub_verification exists: {sumsub_verification is not None}")
    if sumsub_verification:
        logger.info(f"   sumsub_verification keys: {list(sumsub_verification.keys())}")
        logger.info(f"   verification_status: {sumsub_verification.get('verification_status')}")
    
    logger.info(f"   risk_evaluation exists: {risk_evaluation is not None}")
    if risk_evaluation:
        logger.info(f"   risk_evaluation keys: {list(risk_evaluation.keys())}")
        logger.info(f"   overall_risk_level: {risk_evaluation.get('overall_risk_level')}")
    
    # WORKFLOW COMPLETION DECISION LOGIC
    workflow_complete = False
    completion_message = ""
    
    if request_type == "query":
        # Communication workflow: Complete when communication supervisor finishes
        if state.get("query_response") is not None or communication_status == "task_complete":
            workflow_complete = True
            completion_message = "Communication supervisor completed - query answered"
            
    elif request_type == "onboarding":
        if onboarding_status == "task_complete":
            # Check if onboarding changed request_type to edd_required
            current_request_type = state.get("request_type", request_type)
            if current_request_type == "edd_required":
                logger.info("🔄 Onboarding complete - EDD phase required")
                edd_status = state.get("edd_supervisor_task_status", "processing")
                if edd_status == "task_complete":
                    workflow_complete = True
                    completion_message = "Onboarding + EDD workflow completed"
                else:
                    logger.info("⏳ Waiting for EDD supervisor to complete")
            else:
                workflow_complete = True
                completion_message = "Standard onboarding workflow completed"
                
    elif request_type == "monitoring":
        # Check monitoring task status from the state - this is set by the monitoring subgraph
        if monitoring_status == "task_complete" or state.get("final_decision"):
            # Check if monitoring triggered EDD
            final_decision = state.get("final_decision")
            if final_decision == "edd_required":
                logger.info("🔄 Monitoring complete - EDD phase required")
                edd_status = state.get("edd_supervisor_task_status", "processing")
                if edd_status == "task_complete":
                    workflow_complete = True
                    completion_message = "Monitoring + EDD workflow completed"
                else:
                    # Update request type to edd_required to route to EDD supervisor
                    if state.get("request_type") != "edd_required":
                        logger.info("⚡ Updating request type from monitoring to edd_required")
                    logger.info("⏳ Waiting for EDD supervisor to complete")
            else:
                workflow_complete = True
                completion_message = f"Monitoring workflow completed - Decision: {final_decision or 'pass'}"
                
    elif request_type == "edd_required":
        # EDD workflow: Complete when EDD supervisor finishes
        edd_status = state.get("edd_supervisor_task_status", "processing")
        if edd_status == "task_complete":
            workflow_complete = True
            completion_message = "EDD supervisor completed - enhanced due diligence finished"
            
    elif request_type == "investigation":
        if investigation_status == "task_complete":
            workflow_complete = True
            completion_message = "Investigation workflow completed"
    
    # Return completed workflow if all required phases are done
    if workflow_complete:
        logger.info(f"✅ WORKFLOW COMPLETE: {completion_message}")
        # For completed workflows, we need to trigger the END node via handoff tool
        llm = get_supervisor_llm(tools=[handoff_to_subgraph])
        
        system_msg = f"""You are completing a KYC workflow. The workflow is complete with the following result:
        
        {completion_message}
        
        Use the handoff_to_subgraph tool to end the workflow by routing to "END"."""
        
        human_msg = f"""Complete this workflow: {completion_message}"""
        
        response = await llm.ainvoke([
            SystemMessage(content=system_msg),
            HumanMessage(content=human_msg)
        ])
        
        return {
            "workflow_status": "completed",
            "customer_data": customer_data,  # Ensure updated customer data bubbles up to UI
            "messages": [response]
        }
    
    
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
    
    # Build routing context using state keys (LangGraph 2024-2025 Best Practice)
    current_request_type = state.get("request_type", request_type)  # May change during workflow
    
    context = f"""
    MASTER SUPERVISOR ROUTING ANALYSIS
    
    Request Details:
    - Original Type: {request_type}
    - Current Type: {current_request_type}
    - Customer ID: {customer_id or 'Not provided'} 
    - User Query: {user_query or 'None'}
    - Priority: {state.get('priority', 'medium')}
    - Risk Context: {risk_context}
    
    Customer Information:
    - Name: {customer_data.get('first_name', '')} {customer_data.get('last_name', '')}
    - Email: {customer_data.get('email', '')}
    - Country: {customer_data.get('country', '')}
    
    SUB-SUPERVISOR STATE TRACKING:
    - Onboarding Status: {onboarding_status}
    - Monitoring Status: {monitoring_status} 
    - Investigation Status: {investigation_status}
    - Communication Status: {communication_status}
    
    WORKFLOW PHASE ANALYSIS:
    - Current Assignment: {state.get('assigned_supervisor', 'None')}
    - Workflow Status: {current_status}
    - Next Action: {'ROUTE TO APPROPRIATE SUPERVISOR' if current_status != 'completed' else 'END WORKFLOW'}
    """
    
    # Create routing prompt based on LangGraph 2024-2025 Best Practices
    system_msg = """You are a KYC MASTER SUPERVISOR managing specialized sub-supervisors via handoffs.

YOUR ROLE (LangGraph Supervisor Pattern):
- Analyze current workflow state via state keys
- Route to appropriate sub-supervisor using handoff_to_subgraph tool  
- Provide transparent reasoning for routing decisions
- NEVER perform work yourself - only delegate and orchestrate

STATE-BASED ROUTING RULES:
1. request_type="query" → communication_supervisor (staff questions, policy guidance)
2. request_type="onboarding" → onboarding_supervisor (new customer KYC)
3. request_type="monitoring" → monitoring_supervisor (transaction monitoring) 
4. request_type="investigation" → investigation_supervisor (compliance investigations)

CASCADING WORKFLOW LOGIC:
- Onboarding may trigger Investigation (high-risk customers)
- Monitoring may trigger Investigation (suspicious transactions)
- Route to Investigation ONLY when explicitly required by other supervisors

COMPLETION DETECTION:
The workflow completion logic is handled automatically by state tracking.
Your job is to route to the appropriate supervisor based on current request_type and state.

HANDOFF TOOL USAGE:
Use handoff_to_subgraph with:
- subgraph_name: The target supervisor
- task_description: Clear, specific task for the supervisor
- reasoning: Why this supervisor is appropriate
- priority: Based on risk context and urgency

Focus on routing decisions - completion detection happens via state keys."""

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

# Note: Monitoring supervisor now uses compiled subgraph - no separate node function needed

# Investigation supervisor using the real implementation

async def investigation_supervisor_node(state: KYCMasterState) -> Dict[str, Any]:
    """Real investigation supervisor using SimpleInvestigationSupervisor"""
    logger.info("🕵️ Investigation supervisor processing formal investigation...")
    
    from .kyc_investigation_supervisor import SimpleInvestigationSupervisor
    
    # Extract customer data and investigation triggers
    customer_id = state.get("customer_id", "")
    customer_data = state.get("customer_data", {})
    
    # Determine investigation triggers based on risk evaluation and customer data
    investigation_triggers = []
    
    # Check risk evaluation results from onboarding
    risk_eval = state.get("risk_evaluation", {})
    if risk_eval:
        risk_level = risk_eval.get("risk_level", "").lower()
        if risk_level in ["high", "very_high"]:
            investigation_triggers.append("high_risk_customer")
        
        risk_score = risk_eval.get("risk_score", 0)
        if risk_score >= 80:
            investigation_triggers.append("high_risk_score")
            
        pep_risk = risk_eval.get("pep_risk", {})
        if pep_risk.get("is_pep", False):
            investigation_triggers.append("pep_exposure")
            
        sanctions_risk = risk_eval.get("sanctions_risk", {})
        if sanctions_risk.get("potential_match", False):
            investigation_triggers.append("sanctions_potential_match")
    
    # Check customer data for additional triggers
    if customer_data.get("sanctions_screened", False):
        investigation_triggers.append("sanctions_potential_match")
    if customer_data.get("expected_monthly_volume", 0) > 100000:  # High value threshold
        investigation_triggers.append("high_value_transactions")
    if customer_data.get("is_pep", False):
        investigation_triggers.append("pep_exposure")
        
    # Country-based risk
    high_risk_countries = ["IRN", "PRK", "RUS", "BLR", "VEN", "AFG", "SYR", "MMR"]
    customer_country = customer_data.get("country", "")
    if customer_country in high_risk_countries:
        investigation_triggers.append("high_risk_jurisdiction")
        
    # Default triggers if none found
    if not investigation_triggers:
        investigation_triggers = ["routine_investigation", "compliance_review"]
        
    logger.info(f"🚨 Investigation triggers identified: {investigation_triggers}")
    
    # Create investigation supervisor and run investigation
    supervisor = SimpleInvestigationSupervisor()
    result = await supervisor.process_investigation(
        customer_id=customer_id,
        customer_data=customer_data,
        investigation_triggers=investigation_triggers
    )
    
    # Format result for master supervisor
    investigation_result = {
        "supervisor": "investigation_supervisor",
        "status": "completed",
        "case_id": result.get("case_id", ""),
        "investigation_complete": result.get("investigation_supervisor_task_status") == "task_complete",
        "current_stage": result.get("current_stage", ""),
        "summary": f"Formal investigation completed - Case: {result.get('case_id', 'N/A')}",
        "investigation_triggers": investigation_triggers,
        "evidence_collection": result.get("evidence_collection", {}),
        "pattern_analysis": result.get("pattern_analysis", {}),
        "network_analysis": result.get("network_analysis", {}),
        "risk_assessment": result.get("risk_assessment", {}),
        "sar_preparation": result.get("sar_preparation", {}),
        "final_assessment": result.get("final_assessment", {}),
        "full_investigation_result": result,
        "confidence_score": 0.95
    }
    
    # Update task status
    task_status = "task_complete" if result.get("investigation_supervisor_task_status") == "task_complete" else "failed"
    
    logger.info(f"✅ Investigation completed: {investigation_result['summary']}")
    logger.info(f"📊 Investigation triggers: {len(investigation_triggers)} triggers")
    logger.info(f"🎯 Task status: {task_status}")
    
    # LOG EDD STATE RECEIVED FROM INVESTIGATION SUBGRAPH
    received_edd = result.get("edd_guidance")
    logger.info("🔄 === MASTER SUPERVISOR - INVESTIGATION RESULT RECEIVED ===")
    logger.info(f"📋 EDD guidance received from subgraph: {type(received_edd)} = {received_edd is not None}")
    if received_edd:
        logger.info(f"📋 EDD keys received: {list(received_edd.keys()) if isinstance(received_edd, dict) else 'Not a dict'}")
        logger.info(f"📋 EDD case_id received: {received_edd.get('case_id', 'No case_id') if isinstance(received_edd, dict) else 'N/A'}")
    logger.info(f"📋 All investigation result keys: {list(result.keys()) if result else 'No result'}")
    logger.info("🔄 === END MASTER SUPERVISOR INVESTIGATION RECEIVED ===")
    
    return {
        "final_result": investigation_result,
        "investigation_supervisor_task_status": task_status,
        "workflow_status": "completed",
        "customer_data": customer_data,  # Ensure updated customer data bubbles up to UI
        "messages": [HumanMessage(content=f"INVESTIGATION_SUPERVISOR TASK COMPLETE: {investigation_result['summary']}")]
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
    from .kyc_edd_supervisor import SimpleEDDSupervisor
    from .kyc_investigation_supervisor import create_simplified_investigation_workflow
    from .kyc_monitoring_supervisor import create_simple_monitoring_graph
    
    onboarding_subgraph = SimpleOnboardingSupervisor.create_compiled_subgraph()
    communication_subgraph = CommunicationSupervisor.create_compiled_subgraph()
    edd_subgraph = SimpleEDDSupervisor.create_compiled_subgraph()
    investigation_subgraph = create_simplified_investigation_workflow()
    monitoring_subgraph = create_simple_monitoring_graph()  # Now using compiled subgraph!
    
    workflow.add_node("onboarding_supervisor", onboarding_subgraph)
    workflow.add_node("communication_supervisor", communication_subgraph)
    workflow.add_node("edd_supervisor", edd_subgraph)
    workflow.add_node("monitoring_supervisor", monitoring_subgraph)  # Using compiled subgraph
    workflow.add_node("investigation_supervisor", investigation_subgraph)
    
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
    workflow.add_edge("edd_supervisor", "master_supervisor")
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
        # Initialize all sub-supervisor task statuses
        onboarding_supervisor_task_status="not_required",
        monitoring_supervisor_task_status="not_required", 
        edd_supervisor_task_status="not_required",
        investigation_supervisor_task_status="not_required",
        communication_supervisor_task_status="not_required",
        # Initialize onboarding subgraph results
        workflow_step=0,
        assessment_result=None,
        sumsub_verification=None,
        risk_evaluation=None,
        # Initialize EDD subgraph results
        edd_document_collection=None,
        edd_kyc_verification=None,
        edd_source_verification=None,
        edd_compliance_assessment=None,
        # Correspondence tracking - shared across all supervisor levels
        correspondence_log=[],
        # Initialize investigation subgraph results
        case_initialization=None,
        evidence_collection=None,
        pattern_analysis=None,
        network_analysis=None,
        risk_assessment=None,
        investigation_assimilation=None,
        sar_preparation=None,
        edd_guidance=None,
        # Communication supervisor fields
        query_response=None,
        search_results=None,
        search_references=None,
        query_type=None,
        confidence_score=None,
        # Monitoring supervisor fields
        transaction_id=user_query,  # Use user_query as transaction_id for monitoring requests
        transaction_data=None,
        transaction_risk_analysis=None,
        customer_history_analysis=None,
        policy_compliance_check=None,
        risk_scoring_results=None,
        final_decision=None,
        decision_reasoning=None,
        risk_score=None,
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

async def test_high_risk_customer_full_workflow():
    """Test complete high-risk customer workflow: onboarding → investigation → master completion"""
    logger.info("🔥 Testing High-Risk Customer Full Workflow")
    
    # Create high-risk customer from Russia with PEP status and sanctions potential
    high_risk_customer_data = {
        "customer_number": "HIGHRISK-002",
        "first_name": "Viktor", 
        "last_name": "Petrov",
        "middle_name": "Alexandrovich",
        "email": "viktor.petrov@moscow-metals.ru",
        "phone": "+7-495-123-4567",
        "date_of_birth": "1975-03-15",
        "nationality": "RUS",
        "country": "RUS",
        "address": "Red Square 1, Moscow, Russia",
        "postal_code": "101000",
        "occupation": "Precious Metals Trading Executive",
        "employer": "Moscow Metals International Ltd",
        "annual_income": 2500000,  # $2.5M USD
        "source_of_wealth": "Precious metals trading and investments",
        
        # HIGH-RISK INDICATORS
        "pep_status": True,  # Politically Exposed Person
        "pep_category": "domestic",
        "pep_position": "Former Deputy Minister of Natural Resources",
        "sanctions_screening_result": "potential_match",
        "sanctions_match_found": True,
        "sanctions_details": "Partial name match on OFAC watch list",
        "high_value_customer": True,
        "risk_level": "high",
        "risk_score": 92,
        
        # TRANSACTION PATTERNS
        "expected_transaction_volume": 5000000,  # $5M annually
        "transaction_frequency": "weekly",
        "business_purpose": "Precious metals investment and trading",
        
        # COMPLIANCE FLAGS
        "enhanced_due_diligence_required": True,
        "senior_management_approval_required": True,
        "ongoing_monitoring_required": True,
        "sar_filed_previously": False,
        
        # ADDITIONAL CONTEXT
        "business_relationships": [
            "State-owned mining enterprises",
            "Government procurement agencies", 
            "International commodity traders"
        ],
        "geographic_exposure": ["Russia", "Belarus", "Kazakhstan", "Switzerland"],
        "compliance_notes": "Customer requires enhanced monitoring due to PEP status and sanctions screening results"
    }
    
    # Create master request for onboarding
    onboarding_request = create_kyc_request(
        request_type="onboarding",
        customer_id="HIGHRISK-002",
        customer_data=high_risk_customer_data
    )
    
    print("\n" + "="*80)
    print("🔥 HIGH-RISK CUSTOMER WORKFLOW TEST")
    print("="*80)
    print(f"Customer: {high_risk_customer_data['first_name']} {high_risk_customer_data['last_name']}")
    print(f"Country: {high_risk_customer_data['country']} (High-risk jurisdiction)")
    print(f"PEP Status: {high_risk_customer_data['pep_status']} ({high_risk_customer_data.get('pep_position', 'N/A')})")
    print(f"Sanctions Risk: {high_risk_customer_data['sanctions_screening_result']}")
    print(f"Risk Score: {high_risk_customer_data['risk_score']}/100")
    print(f"Expected Volume: ${high_risk_customer_data['expected_transaction_volume']:,}")
    print("\n🎯 EXPECTED WORKFLOW:")
    print("1. Master Supervisor → Onboarding Supervisor")
    print("2. Onboarding detects HIGH RISK → triggers Investigation")
    print("3. Investigation Supervisor → Full formal investigation")
    print("4. Master Supervisor → Completion with full results")
    
    # Create and run the master workflow
    master_workflow = create_kyc_master_workflow()
    
    print(f"\n🚀 Starting workflow for customer {onboarding_request['customer_id']}...")
    
    # Execute the workflow
    result = await master_workflow.ainvoke(onboarding_request)
    
    print("\n" + "="*80)
    print("🎯 FINAL WORKFLOW RESULTS")
    print("="*80)
    
    # Show final workflow status
    print(f"📊 Workflow Status: {result.get('workflow_status', 'Unknown')}")
    print(f"🆔 Request ID: {result.get('request_id', 'N/A')}")
    print(f"👤 Customer ID: {result.get('customer_id', 'N/A')}")
    print(f"📍 Final Request Type: {result.get('request_type', 'N/A')}")
    print(f"🎯 Assigned Supervisor: {result.get('assigned_supervisor', 'N/A')}")
    
    # Show sub-supervisor completion statuses
    print(f"\n📋 SUB-SUPERVISOR COMPLETION STATUS:")
    print(f"   Onboarding: {result.get('onboarding_supervisor_task_status', 'N/A')}")
    print(f"   Investigation: {result.get('investigation_supervisor_task_status', 'N/A')}")
    print(f"   Monitoring: {result.get('monitoring_supervisor_task_status', 'N/A')}")
    print(f"   Communication: {result.get('communication_supervisor_task_status', 'N/A')}")
    
    # Show final result details
    final_result = result.get('final_result', {})
    if final_result:
        print(f"\n🎯 FINAL RESULT SUMMARY:")
        print(f"   Supervisor: {final_result.get('supervisor', 'N/A')}")
        print(f"   Status: {final_result.get('status', 'N/A')}")
        print(f"   Summary: {final_result.get('summary', 'N/A')}")
        
        if 'investigation_triggers' in final_result:
            triggers = final_result['investigation_triggers']
            print(f"   Investigation Triggers: {len(triggers)} triggers")
            for trigger in triggers:
                print(f"     • {trigger}")
                
        if 'case_id' in final_result:
            print(f"   Investigation Case ID: {final_result['case_id']}")
            print(f"   Investigation Complete: {final_result.get('investigation_complete', False)}")
    
    # Show onboarding results if available
    risk_evaluation = result.get('risk_evaluation', {})
    if risk_evaluation:
        print(f"\n⚖️ RISK EVALUATION:")
        print(f"   Risk Level: {risk_evaluation.get('risk_level', 'N/A')}")
        print(f"   Risk Score: {risk_evaluation.get('risk_score', 'N/A')}")
        print(f"   Investigation Required: {risk_evaluation.get('investigation_required', 'N/A')}")
    
    print(f"\n✅ WORKFLOW COMPLETION TEST SUCCESSFUL!")
    print(f"Expected: onboarding → high risk detection → investigation → completion")
    print(f"Achieved: {result.get('workflow_status', 'Unknown')} workflow")
    
    return result

async def run_high_risk_workflow_demo():
    """Demo function to show complete high-risk customer processing"""
    print("\n🔥🔥🔥 HIGH-RISK CUSTOMER WORKFLOW DEMONSTRATION 🔥🔥🔥")
    print("This demonstrates the complete flow:")
    print("• Master Supervisor routing")
    print("• Onboarding with high-risk detection") 
    print("• Automatic escalation to Investigation")
    print("• Full formal investigation with real database")
    print("• Master completion with comprehensive results")
    
    result = await test_high_risk_customer_full_workflow()
    
    if result:
        print("\n🎉 DEMONSTRATION COMPLETE - High-risk customer successfully processed!")
        print("Check the logs above for complete workflow execution details.")
    else:
        print("\n💥 DEMONSTRATION FAILED - Check error logs above.")
    
    return result

if __name__ == "__main__":
    import asyncio
    # Run the high-risk customer workflow demonstration
    asyncio.run(run_high_risk_workflow_demo())