"""
KYC Agent LangGraph Workflow Structure with ReAct Patterns
Implements the supervisor agent hierarchy with intelligent decision making
"""

from typing import Dict, List, Any, Optional, Literal, TypedDict
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, END, START
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
import uuid
from datetime import datetime
import logging

# Import supervisor agents
from .kyc_onboarding_supervisor import OnboardingSupervisorAgent
from .kyc_monitoring_supervisor import MonitoringSupervisorAgent
from .kyc_investigation_supervisor import InvestigationSupervisorAgent
from .kyc_swarm_agents import KYCSwarmCoordinator

logger = logging.getLogger(__name__)

# Core Agent State Schema
class KYCAgentState(TypedDict):
    """Central state management for all KYC agent workflows"""
    
    # Request Identification
    request_id: str
    request_type: Literal["onboarding", "transaction", "query", "investigation", "annual_review", "alert"]
    customer_id: Optional[str]
    
    # Current Workflow Status  
    current_supervisor: str
    current_agent: str
    workflow_status: Literal["initiated", "in_progress", "pending_hitl", "completed", "escalated"]
    
    # Risk and Decision Context
    risk_level: Literal["low", "medium", "high", "critical"]
    hitl_required: bool
    account_blocked: bool
    
    # Agent Decisions and Actions
    decisions_made: List[Dict[str, Any]]
    actions_taken: List[Dict[str, Any]]
    next_actions: List[str]
    
    # Data Context
    customer_data: Optional[Dict[str, Any]]
    transaction_data: Optional[Dict[str, Any]]
    kyc_results: Optional[Dict[str, Any]]
    
    # Messages and Communication
    messages: List[Dict[str, str]]
    user_query: Optional[str]
    query_response: Optional[str]
    
    # Compliance and Reporting
    compliance_flags: List[str]
    edd_required: bool
    sar_recommended: bool
    
    # Reasoning and Explanation
    reasoning: List[str]
    explanation: str
    confidence_score: float

# Master Supervisor Agent Workflow
def create_master_supervisor_workflow():
    """
    Master Supervisor Agent - Central orchestration with intelligent routing
    Handles: Request classification, routing, query processing, coordination
    """
    
    def master_supervisor_node(state: KYCAgentState) -> KYCAgentState:
        """
        Master Supervisor: Intelligent request routing and coordination
        Uses ReAct pattern for complex decision making
        """
        request_type = state["request_type"]
        user_query = state.get("user_query")
        
        # ReAct Pattern: Reason about the request type and routing
        reasoning = []
        
        if user_query:
            # Handle staff queries about compliance, policy, legal
            reasoning.append(f"Analyzing user query: '{user_query}'")
            
            # Determine if this is a customer-specific query or general compliance question
            if state.get("customer_id"):
                reasoning.append("Customer-specific query detected - routing to Communication Sub-Supervisor for report generation")
                next_supervisor = "communication_supervisor"
                next_actions = ["generate_customer_report", "search_compliance_knowledge"]
            else:
                reasoning.append("General compliance/policy query - routing to Communication Sub-Supervisor for knowledge search")
                next_supervisor = "communication_supervisor"
                next_actions = ["search_aml_regulations", "search_internal_policy"]
        
        elif request_type == "onboarding":
            reasoning.append("New customer onboarding request - assessing complexity")
            
            # Check for high-risk indicators
            if state.get("customer_data", {}).get("high_risk_jurisdiction") or state.get("customer_data", {}).get("pep_status"):
                reasoning.append("High-risk customer detected - enhanced onboarding workflow required")
                risk_level = "high"
                hitl_required = True
            else:
                reasoning.append("Standard risk customer - normal onboarding workflow")
                risk_level = "medium"
                hitl_required = False
                
            next_supervisor = "onboarding_supervisor"
            next_actions = ["collect_documents", "initiate_kyc_verification", "assess_risk"]
        
        elif request_type == "transaction":
            reasoning.append("Transaction processing request - analyzing transaction context")
            
            transaction_amount = state.get("transaction_data", {}).get("amount", 0)
            if transaction_amount > 10000:  # High-value transaction
                reasoning.append(f"High-value transaction (${transaction_amount}) - enhanced monitoring required")
                risk_level = "high" 
                next_actions = ["analyze_transaction_pattern", "check_source_of_funds", "validate_against_profile"]
            else:
                reasoning.append("Standard transaction - routine monitoring")
                risk_level = "medium"
                next_actions = ["validate_transaction", "update_customer_profile"]
                
            next_supervisor = "monitoring_supervisor"
        
        elif request_type == "investigation":
            reasoning.append("Investigation request - determining investigation scope")
            risk_level = "high"
            hitl_required = True
            next_supervisor = "investigation_supervisor"
            next_actions = ["gather_evidence", "analyze_suspicious_patterns", "prepare_case_file"]
        
        elif request_type == "annual_review":
            reasoning.append("Annual KYC review - assessing customer profile changes")
            risk_level = "medium"
            next_supervisor = "onboarding_supervisor"  # Reuse onboarding logic for reviews
            next_actions = ["review_customer_profile", "check_transaction_patterns", "update_risk_assessment"]
        
        else:
            reasoning.append(f"Unknown request type: {request_type} - routing to investigation for analysis")
            next_supervisor = "investigation_supervisor"
            next_actions = ["analyze_request", "determine_appropriate_action"]
            risk_level = "medium"
        
        # Update state with master supervisor decisions
        updated_state = state.copy()
        updated_state.update({
            "current_supervisor": "master_supervisor",
            "current_agent": "master_supervisor_agent",
            "workflow_status": "in_progress",
            "risk_level": risk_level,
            "hitl_required": hitl_required,
            "next_actions": next_actions,
            "reasoning": reasoning,
            "explanation": f"Master Supervisor routed request to {next_supervisor} based on analysis of request type and risk factors",
            "confidence_score": 0.9,
            "decisions_made": [
                {
                    "agent": "master_supervisor",
                    "decision": f"route_to_{next_supervisor}",
                    "reasoning": reasoning[-1],
                    "timestamp": datetime.now().isoformat()
                }
            ]
        })
        
        return updated_state
    
    def route_to_subsupervisor(state: KYCAgentState) -> str:
        """Routing logic to determine next sub-supervisor"""
        request_type = state["request_type"]
        user_query = state.get("user_query")
        
        if user_query:
            return "communication_supervisor"
        elif request_type in ["onboarding", "annual_review"]:
            return "onboarding_supervisor"
        elif request_type == "transaction":
            return "monitoring_supervisor"
        elif request_type in ["investigation", "alert"]:
            return "investigation_supervisor"
        else:
            return "investigation_supervisor"  # Default fallback
    
    # Build the workflow graph
    workflow = StateGraph(KYCAgentState)
    
    # Add master supervisor node
    workflow.add_node("master_supervisor", master_supervisor_node)
    
    # Initialize supervisor agents
    onboarding_agent = OnboardingSupervisorAgent()
    monitoring_agent = MonitoringSupervisorAgent()
    investigation_agent = InvestigationSupervisorAgent()
    swarm_coordinator = KYCSwarmCoordinator()
    
    # Add sub-supervisor nodes with actual agent implementations
    workflow.add_node("onboarding_supervisor", lambda state: onboarding_agent.process_onboarding_request(state))
    workflow.add_node("monitoring_supervisor", lambda state: monitoring_agent.process_transaction_monitoring(state))
    workflow.add_node("investigation_supervisor", lambda state: investigation_agent.process_investigation_request(state))
    workflow.add_node("communication_supervisor", communication_supervisor_node)
    
    # Set entry point
    workflow.set_entry_point("master_supervisor")
    
    # Add conditional routing from master supervisor
    workflow.add_conditional_edges(
        "master_supervisor",
        route_to_subsupervisor,
        {
            "onboarding_supervisor": "onboarding_supervisor",
            "monitoring_supervisor": "monitoring_supervisor", 
            "investigation_supervisor": "investigation_supervisor",
            "communication_supervisor": "communication_supervisor"
        }
    )
    
    # Add handoff protocols for complex cases
    workflow.add_node("evaluate_handoff", evaluate_handoff_requirements)
    workflow.add_node("coordinate_swarm_tasks", coordinate_specialized_tasks)
    workflow.add_node("finalize_workflow", finalize_workflow_results)
    
    # Enhanced routing with handoff logic
    workflow.add_edge("onboarding_supervisor", "evaluate_handoff")
    workflow.add_edge("monitoring_supervisor", "evaluate_handoff") 
    workflow.add_edge("investigation_supervisor", "evaluate_handoff")
    workflow.add_edge("communication_supervisor", "evaluate_handoff")
    
    # Conditional handoff routing
    workflow.add_conditional_edges(
        "evaluate_handoff",
        determine_handoff_action,
        {
            "investigation_escalation": "investigation_supervisor",
            "swarm_coordination": "coordinate_swarm_tasks",
            "finalize": "finalize_workflow"
        }
    )
    
    workflow.add_edge("coordinate_swarm_tasks", "finalize_workflow")
    workflow.add_edge("finalize_workflow", END)
    
    return workflow.compile(checkpointer=MemorySaver())

# Advanced Handoff Protocol Functions

def evaluate_handoff_requirements(state: KYCAgentState) -> KYCAgentState:
    """Evaluate if handoff to another supervisor or specialized tasks is required"""
    logger.info("=== EVALUATING HANDOFF REQUIREMENTS ===")
    
    reasoning = state.get("reasoning", [])
    decisions_made = state.get("decisions_made", [])
    workflow_status = state.get("workflow_status", "completed")
    
    # Analyze the current state to determine next steps
    handoff_reasoning = []
    
    # Check for investigation escalation triggers
    investigation_triggers = [
        state.get("sar_recommended", False),
        "investigation" in str(decisions_made).lower(),
        state.get("risk_level") == "critical",
        len(state.get("compliance_flags", [])) > 3
    ]
    
    if any(investigation_triggers):
        handoff_reasoning.append("Investigation escalation required due to high-risk indicators")
        next_action = "investigation_escalation"
    
    # Check for specialized swarm task requirements
    elif any("network_analysis" in str(decisions_made).lower() or 
             "document_analysis" in str(decisions_made).lower() or
             "risk_assessment" in str(decisions_made).lower()
             for decision in decisions_made):
        handoff_reasoning.append("Specialized swarm tasks required for comprehensive analysis")
        next_action = "swarm_coordination"
    
    # Default to finalization
    else:
        handoff_reasoning.append("No additional handoffs required - proceeding to finalization")
        next_action = "finalize"
    
    # Update state with handoff evaluation
    updated_state = state.copy()
    updated_state.update({
        "reasoning": reasoning + handoff_reasoning,
        "next_handoff_action": next_action
    })
    
    return updated_state

def determine_handoff_action(state: KYCAgentState) -> str:
    """Determine the specific handoff action based on state analysis"""
    return state.get("next_handoff_action", "finalize")

def coordinate_specialized_tasks(state: KYCAgentState) -> KYCAgentState:
    """Coordinate specialized swarm tasks for complex analysis"""
    logger.info("=== COORDINATING SPECIALIZED SWARM TASKS ===")
    
    from .kyc_swarm_agents import KYCSwarmCoordinator
    
    swarm_coordinator = KYCSwarmCoordinator()
    customer_id = state.get("customer_id")
    
    # Determine required specialized tasks based on state
    specialized_tasks = []
    
    # Risk assessment task
    if state.get("risk_level") in ["high", "critical"]:
        specialized_tasks.append({
            "task_type": "risk_assessment",
            "entity_id": customer_id,
            "assessment_type": "customer",
            "risk_factors": {
                "compliance_flags": state.get("compliance_flags", []),
                "edd_required": state.get("edd_required", False)
            }
        })
    
    # Network analysis for investigation cases
    if "investigation" in state.get("request_type", ""):
        specialized_tasks.append({
            "task_type": "network_analysis",
            "primary_entity_id": customer_id,
            "depth": 2,
            "relationship_types": ["all"]
        })
    
    # Document analysis if documents are involved
    if state.get("customer_data", {}).get("documents_provided"):
        specialized_tasks.append({
            "task_type": "document_analysis",
            "document_id": "customer_docs",
            "document_type": "mixed",
            "document_data": state.get("customer_data", {}).get("documents_provided", {})
        })
    
    # Execute specialized tasks (async coordination)
    swarm_results = []
    try:
        import asyncio
        swarm_results = asyncio.run(swarm_coordinator.coordinate_swarm_tasks(specialized_tasks))
    except Exception as e:
        logger.error(f"Swarm task coordination failed: {e}")
        swarm_results = [{"task_type": "error", "error": str(e)}]
    
    # Update state with swarm results
    updated_state = state.copy()
    updated_state.update({
        "swarm_task_results": swarm_results,
        "specialized_analysis_completed": True,
        "reasoning": state.get("reasoning", []) + [
            f"Completed {len(specialized_tasks)} specialized swarm tasks",
            f"Swarm analysis results integrated into workflow"
        ]
    })
    
    return updated_state

def finalize_workflow_results(state: KYCAgentState) -> KYCAgentState:
    """Finalize workflow with comprehensive results summary"""
    logger.info("=== FINALIZING WORKFLOW RESULTS ===")
    
    # Compile comprehensive workflow summary
    workflow_summary = {
        "request_id": state.get("request_id"),
        "request_type": state.get("request_type"),
        "customer_id": state.get("customer_id"),
        "supervisors_involved": [
            decision.get("agent", "unknown") 
            for decision in state.get("decisions_made", [])
            if "supervisor" in decision.get("agent", "")
        ],
        "total_decisions": len(state.get("decisions_made", [])),
        "actions_taken": len(state.get("actions_taken", [])),
        "final_risk_level": state.get("risk_level"),
        "hitl_required": state.get("hitl_required", False),
        "compliance_flags": state.get("compliance_flags", []),
        "edd_required": state.get("edd_required", False),
        "sar_recommended": state.get("sar_recommended", False),
        "account_blocked": state.get("account_blocked", False),
        "specialized_analysis": state.get("specialized_analysis_completed", False),
        "workflow_duration_ms": 0,  # Would calculate actual duration
        "confidence_score": state.get("confidence_score", 0.0)
    }
    
    # Generate final explanation
    final_explanation = f"""
    KYC Workflow Completed:
    - Request Type: {state.get('request_type', 'unknown')}
    - Risk Level: {state.get('risk_level', 'medium')}
    - Supervisors Involved: {len(set(workflow_summary['supervisors_involved']))}
    - Total Decisions: {workflow_summary['total_decisions']}
    - HITL Required: {workflow_summary['hitl_required']}
    - Compliance Actions: {len(workflow_summary['compliance_flags'])} flags identified
    """
    
    # Final state update
    updated_state = state.copy()
    updated_state.update({
        "workflow_status": "completed",
        "current_agent": "workflow_finalizer",
        "workflow_summary": workflow_summary,
        "explanation": final_explanation.strip(),
        "reasoning": state.get("reasoning", []) + [
            "Workflow finalization completed",
            "All required analysis and decisions recorded",
            "Results ready for human review if required"
        ]
    })
    
    return updated_state

# Communication Sub-Supervisor with Query Intelligence  
def create_communication_supervisor_workflow():
    """
    Communication Sub-Supervisor - Handles queries, reports, and customer communications
    Implements ReAct pattern for intelligent query processing
    """
    
    from ...services.kyc.kyc_knowledge_base import KYCKnowledgeBaseService
    from ...services.kyc.kyc_database_service import KYCDatabaseService
    
    knowledge_base = KYCKnowledgeBaseService()
    database_service = KYCDatabaseService()
    
    def communication_supervisor_node(state: KYCAgentState) -> KYCAgentState:
        """
        Communication Supervisor: Query processing and response generation
        ReAct Pattern: Think -> Act -> Observe for query handling
        """
        user_query = state.get("user_query", "")
        customer_id = state.get("customer_id")
        
        reasoning = []
        actions_taken = []
        
        # THINK: Analyze the query type and determine strategy
        reasoning.append(f"Analyzing query: '{user_query}'")
        
        query_type = "unknown"
        if any(keyword in user_query.lower() for keyword in ["aml", "money laundering", "regulation", "compliance"]):
            query_type = "aml_regulation"
            reasoning.append("AML/regulatory query detected - need to search regulation knowledge base")
        elif any(keyword in user_query.lower() for keyword in ["policy", "procedure", "process", "how to"]):
            query_type = "internal_policy" 
            reasoning.append("Internal policy query detected - need to search company policy documents")
        elif customer_id:
            query_type = "customer_report"
            reasoning.append(f"Customer-specific query for customer {customer_id} - need to generate comprehensive report")
        else:
            query_type = "general_compliance"
            reasoning.append("General compliance query - will search both regulations and policies")
        
        # ACT: Execute the appropriate search/analysis actions
        try:
            if query_type == "aml_regulation":
                actions_taken.append({
                    "action": "search_elasticsearch_aml_regulations",
                    "query": user_query,
                    "timestamp": datetime.now().isoformat()
                })
                
                # Search AML regulations using knowledge base
                search_results = knowledge_base.search_knowledge_base(
                    query=user_query,
                    document_types=["aml_regulation"],
                    max_results=5
                )
                
                # Format response with actual search results
                regulations = search_results.get("results", [])
                if regulations:
                    response_parts = [f"Based on UK Money Laundering Regulations for '{user_query}':"]
                    for reg in regulations[:3]:  # Top 3 results
                        response_parts.append(f"• {reg.get('title', 'Regulation')}: {reg.get('content', 'No details available')[:200]}...")
                    query_response = "\n".join(response_parts)
                else:
                    query_response = f"No specific AML regulations found for '{user_query}'. Please consult with compliance team for detailed guidance."
                
            elif query_type == "internal_policy":
                actions_taken.append({
                    "action": "search_elasticsearch_internal_policy", 
                    "query": user_query,
                    "timestamp": datetime.now().isoformat()
                })
                
                # Search internal policies
                search_results = knowledge_base.search_knowledge_base(
                    query=user_query,
                    document_types=["internal_policy"],
                    max_results=5
                )
                
                policies = search_results.get("results", [])
                if policies:
                    response_parts = [f"According to internal company policy for '{user_query}':"]
                    for policy in policies[:3]:
                        response_parts.append(f"• {policy.get('title', 'Policy')}: {policy.get('content', 'No details available')[:200]}...")
                    query_response = "\n".join(response_parts)
                else:
                    query_response = f"No specific internal policies found for '{user_query}'. Please consult policy documentation or compliance team."
                
            elif query_type == "customer_report":
                actions_taken.extend([
                    {
                        "action": "gather_customer_data",
                        "customer_id": customer_id,
                        "timestamp": datetime.now().isoformat()
                    },
                    {
                        "action": "analyze_kyc_status",
                        "customer_id": customer_id, 
                        "timestamp": datetime.now().isoformat()
                    },
                    {
                        "action": "generate_compliance_report",
                        "customer_id": customer_id,
                        "timestamp": datetime.now().isoformat()
                    }
                ])
                
                # Generate comprehensive customer report
                customer_data = database_service.get_customer_profile(customer_id)
                kyc_records = database_service.get_customer_kyc_records(customer_id)
                transaction_summary = database_service.get_customer_transaction_summary(customer_id, days=90)
                alerts = database_service.get_customer_alerts(customer_id)
                
                if customer_data:
                    report_parts = [
                        f"Comprehensive KYC Report for Customer {customer_id}:",
                        f"• Customer Type: {customer_data.get('customer_type', 'Unknown')}",
                        f"• Risk Level: {customer_data.get('risk_level', 'Unknown')}",
                        f"• Onboarding Status: {customer_data.get('onboarding_status', 'Unknown')}",
                        f"• PEP Status: {'Yes' if customer_data.get('pep_status') else 'No'}",
                        f"• KYC Records: {len(kyc_records) if kyc_records else 0} records found",
                        f"• Recent Transactions: {transaction_summary.get('count', 0)} in last 90 days",
                        f"• Total Volume: £{transaction_summary.get('total_amount', 0):,.2f}",
                        f"• Active Alerts: {len([a for a in alerts if a.get('status') == 'active']) if alerts else 0}",
                        "",
                        "Compliance Status: All requirements met" if not alerts else "Compliance Status: Active alerts require review"
                    ]
                    query_response = "\n".join(report_parts)
                else:
                    query_response = f"Customer {customer_id} not found in system. Please verify customer ID."
                
            else:
                actions_taken.append({
                    "action": "search_comprehensive_knowledge_base",
                    "query": user_query,
                    "timestamp": datetime.now().isoformat()
                })
                
                # Search both regulations and policies
                search_results = knowledge_base.search_knowledge_base(
                    query=user_query,
                    max_results=8
                )
                
                all_results = search_results.get("results", [])
                if all_results:
                    response_parts = [f"Compliance guidance for '{user_query}':"]
                    
                    # Group by document type
                    regulations = [r for r in all_results if r.get('document_type') == 'aml_regulation'][:2]
                    policies = [r for r in all_results if r.get('document_type') == 'internal_policy'][:2]
                    
                    if regulations:
                        response_parts.append("Regulatory Requirements:")
                        for reg in regulations:
                            response_parts.append(f"• {reg.get('title', 'Regulation')}: {reg.get('content', 'No details')[:150]}...")
                    
                    if policies:
                        response_parts.append("Internal Policies:")
                        for policy in policies:
                            response_parts.append(f"• {policy.get('title', 'Policy')}: {policy.get('content', 'No details')[:150]}...")
                    
                    query_response = "\n".join(response_parts)
                else:
                    query_response = f"No specific guidance found for '{user_query}'. Please consult with compliance team for assistance."
        
        except Exception as e:
            logger.error(f"Communication supervisor query processing failed: {e}")
            query_response = f"Error processing query '{user_query}': {str(e)}. Please try again or contact technical support."
        
        # OBSERVE: Evaluate the response quality and determine if additional actions needed
        reasoning.append(f"Generated response of type: {query_type}")
        reasoning.append("Response requires human review before delivery to staff member")
        
        # Update state with communication supervisor results
        updated_state = state.copy()
        updated_state.update({
            "current_supervisor": "communication_supervisor",
            "current_agent": "communication_query_agent", 
            "workflow_status": "pending_hitl",
            "query_response": query_response,
            "hitl_required": True,  # All responses require human validation
            "actions_taken": actions_taken,
            "reasoning": reasoning,
            "explanation": f"Processed {query_type} query and generated response requiring human approval",
            "confidence_score": 0.85,
            "decisions_made": [
                {
                    "agent": "communication_supervisor",
                    "decision": f"generate_response_for_{query_type}",
                    "reasoning": f"Query classified as {query_type} based on content analysis",
                    "timestamp": datetime.now().isoformat()
                }
            ]
        })
        
        return updated_state
    
    # Build communication supervisor workflow
    workflow = StateGraph(KYCAgentState)
    workflow.add_node("communication_supervisor", communication_supervisor_node)
    workflow.set_entry_point("communication_supervisor")
    workflow.add_edge("communication_supervisor", END)
    
    return workflow.compile(checkpointer=MemorySaver())

# Utility function to create a new KYC request
def create_kyc_request(
    request_type: str,
    customer_id: Optional[str] = None,
    user_query: Optional[str] = None,
    transaction_data: Optional[Dict] = None,
    customer_data: Optional[Dict] = None
) -> KYCAgentState:
    """Create a new KYC agent request with proper state initialization"""
    
    return KYCAgentState(
        request_id=str(uuid.uuid4()),
        request_type=request_type,
        customer_id=customer_id,
        current_supervisor="",
        current_agent="", 
        workflow_status="initiated",
        risk_level="medium",
        hitl_required=False,
        account_blocked=False,
        decisions_made=[],
        actions_taken=[],
        next_actions=[],
        customer_data=customer_data,
        transaction_data=transaction_data,
        kyc_results=None,
        messages=[],
        user_query=user_query,
        query_response=None,
        compliance_flags=[],
        edd_required=False,
        sar_recommended=False,
        reasoning=[],
        explanation="",
        confidence_score=0.0
    )