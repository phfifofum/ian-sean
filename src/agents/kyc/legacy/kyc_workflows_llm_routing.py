"""
LEGACY: KYC Agent LangGraph Workflow Structure with LLM-Driven Routing
========================================================================

This is a preserved version of the KYC workflows with LLM-driven routing implementation
from August 25, 2025. Key features preserved:

- LLM-driven master supervisor routing using handoff_to_supervisor tool
- Command pattern for dynamic routing without hardcoded edges  
- Context-aware routing decisions (PEP status, risk indicators, customer data)
- Intelligent request analysis with fallback routing
- Clean architecture with tools_condition for LLM tool calls

Key Components:
- Master supervisor with LLM routing analysis
- handoff_to_supervisor tool for structured routing decisions
- Support for onboarding, monitoring, investigation, and communication supervisors
- Dynamic routing based on request content rather than rigid request types

This implementation was replaced with [future implementation] but preserved
here for reference and potential restoration.

Archived: August 25, 2025
Commit: 6076a42 - Implement LLM-driven routing for KYC master supervisor
"""

from typing import Dict, List, Any, Optional, Literal, TypedDict
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, END, START
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph.state import Command
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langgraph.prebuilt import ToolNode, tools_condition
from pydantic import BaseModel
from langgraph.graph.message import add_messages
import uuid
from datetime import datetime
import logging

# Import state schemas and supervisor agents
from .kyc_state_schemas import (
    KYCAgentState, KYCTodoItem, KYCTodoManagement, 
    RequestType, WorkflowStatus, RiskLevel,
    add_reasoning_to_state, create_kyc_state, add_todo_to_state, 
    get_pending_todos_from_state, update_workflow_status
)
from .kyc_onboarding_supervisor import SimpleOnboardingSupervisor
from .kyc_monitoring_supervisor import MonitoringSupervisorAgent
from .kyc_investigation_supervisor import InvestigationSupervisorAgent
from .kyc_swarm_agents import KYCSwarmCoordinator
from services.news.intelligence import LocalIntelligenceService
from utils.elastic_and_neo_search import ElasticAndNeoSearch

logger = logging.getLogger(__name__)

# Initialize LLM for todo management and supervisor routing
llm = ChatAnthropic(model="claude-sonnet-4-20250514", temperature=0)

# ==================== TOOLS ====================

@tool
def handoff_to_supervisor(
    supervisor_name: str,
    task_description: str,
    reasoning: str
) -> Command[KYCAgentState]:
    """Route task to appropriate supervisor based on LLM analysis"""
    return Command(
        goto=supervisor_name,
        update={
            "workflow_stage": "delegating",
            "current_supervisor": supervisor_name,
            "delegation_reasoning": reasoning,
            "task_description": task_description
        }
    )

# Todo Management Schemas for LLM structured output
class TodoPlanningResponse(BaseModel):
    """LLM response for todo planning"""
    complexity_assessment: Literal["simple", "moderate", "complex", "critical"]
    initial_todos: List[Dict[str, str]]  # content, active_form, priority, assigned_supervisor
    completion_criteria: List[str]
    reasoning: List[str]

class TodoUpdateResponse(BaseModel):
    """LLM response for todo updates"""
    new_todos: List[Dict[str, str]]
    updated_priorities: List[Dict[str, str]]  # todo_id, new_priority
    completion_assessment: bool
    reasoning: List[str]
    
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

# Todo Management Node Functions
def todo_planning_node(state: KYCAgentState) -> Command[KYCAgentState]:
    """LLM-powered initial todo planning for complex inquiries"""
    logger.info("=== TODO PLANNING NODE ===")
    
    # Get original inquiry details
    request_type = state.get("request_type")
    user_query = state.get("user_query")
    customer_data = state.get("customer_profile")
    
    # Construct planning prompt
    planning_prompt = f"""
    Analyze this KYC inquiry and create a comprehensive todo list:
    
    Request Type: {request_type}
    User Query: {user_query.get('query_text', user_query) if isinstance(user_query, dict) else user_query}
    Customer Risk Level: {state.get("risk_level")}
    
    Break down the inquiry into specific, actionable tasks. Consider:
    - What information needs to be gathered?
    - Which supervisors need to be involved?
    - What analysis is required?
    - What compliance checks are needed?
    - What reports or communications are required?
    
    Assess complexity as simple, moderate, complex, or critical based on:
    - Risk level and regulatory implications
    - Number of systems/supervisors involved
    - Potential for escalation or investigation
    """
    
    # Conditional Logic: Determine if todo management is needed
    complexity_indicators = [
        request_type in ["investigation", "onboarding"] and state.get("risk_level") in [RiskLevel.HIGH, RiskLevel.CRITICAL],
        user_query and len(str(user_query).split()) > 15,  # Complex queries
        state.get('customer_profile') and state.get('customer_profile', {}).get('pep_status', False),
        request_type == "query" and "multi" in (str(user_query).lower() if user_query else ""),  # Multi-jurisdictional, etc.
    ]
    
    requires_todo_management = any(complexity_indicators)
    
    if not requires_todo_management:
        logger.info("Simple request - skipping todo management")
        add_reasoning_to_state(state, "Request assessed as simple - proceeding without todo management")
        # Use Command to route directly to master_supervisor
        return Command(
            update=state,
            goto="master_supervisor"
        )
    
    try:
        llm_with_structured_output = llm.with_structured_output(TodoPlanningResponse)
        planning_response = llm_with_structured_output.invoke(planning_prompt)
        
        # Create todo management
        original_inquiry = user_query.get('query_text', user_query) if isinstance(user_query, dict) else (user_query or f"{request_type} request")
        todo_mgmt = KYCTodoManagement(
            original_inquiry=original_inquiry,
            inquiry_complexity=planning_response.complexity_assessment,
            completion_criteria=planning_response.completion_criteria,
            inquiry_status="planning"
        )
        
        # Add todos to state
        for todo_data in planning_response.initial_todos:
            add_todo_to_state(
                state, 
                content=todo_data.get("content", ""),
                active_form=todo_data.get("active_form", ""),
                priority=todo_data.get("priority", "medium"),
                assigned_supervisor=todo_data.get("assigned_supervisor")
            )
        
        # Update state - convert Pydantic model to dict for TypedDict compatibility
        state["todo_management"] = todo_mgmt.dict() if hasattr(todo_mgmt, 'dict') else todo_mgmt
        add_reasoning_to_state(state, "Todo planning completed with LLM analysis")
        
        # Use Command to route to master_supervisor with updated state
        return Command(
            update=state,
            goto="master_supervisor"
        )
        
    except Exception as e:
        logger.error(f"Todo planning failed: {e}")
        # Fallback: create basic todo and proceed
        add_todo_to_state(
            state, 
            content=f"Process {request_type} request",
            active_form=f"Processing {request_type} request",
            priority="medium"
        )
        add_reasoning_to_state(state, f"Todo planning failed: {e} - proceeding with basic todo")
        
        return Command(
            update=state,
            goto="master_supervisor"
        )

def todo_management_node(state: KYCAgentState) -> Command[KYCAgentState]:
    """LLM-powered todo updates and completion assessment with intelligent routing"""
    logger.info("=== TODO MANAGEMENT NODE ===")
    
    # Skip todo management if not initialized (simple requests)
    if not state.get("todo_management") or not state.get("current_todos"):
        logger.info("No todo management active - routing to evaluate_handoff")
        return Command(
            update=state,
            goto="evaluate_handoff"
        )
    
    # Get current state
    current_todos = state.get("current_todos", [])
    completed_todos = [t for t in current_todos if t.status == "completed"]
    pending_todos = [t for t in current_todos if t.status == "pending"]
    decisions_made = state.get("decisions_made", [])
    recent_findings = [d.reasoning for d in decisions_made[-3:] if decisions_made]
    
    # Construct update prompt
    todo_management = state.get("todo_management")
    original_inquiry = todo_management.original_inquiry if todo_management else "Unknown inquiry"
    risk_level = state.get("risk_level", "medium")
    
    update_prompt = f"""
    Assess the current KYC workflow progress and determine next steps:
    
    Original Inquiry: {original_inquiry}
    Completed Todos: {len(completed_todos)}
    Pending Todos: {len(pending_todos)}
    
    Recent Findings: {recent_findings}
    Current Risk Level: {risk_level}
    
    Based on completed work and findings:
    1. Are any new todos needed?
    2. Should any priorities be updated?
    3. Is the original inquiry fully addressed?
    
    Consider if we have sufficient information to answer the original question or if additional analysis is required.
    """
    
    try:
        llm_with_structured_output = llm.with_structured_output(TodoUpdateResponse)
        update_response = llm_with_structured_output.invoke(update_prompt)
        
        # Add new todos if needed
        for new_todo in update_response.new_todos:
            add_todo_to_state(
                state, 
                content=new_todo.get("content", ""),
                active_form=new_todo.get("active_form", ""),
                priority=new_todo.get("priority", "medium"),
                assigned_supervisor=new_todo.get("assigned_supervisor")
            )
        
        # Update completion assessment
        inquiry_complete = update_response.completion_assessment and not get_pending_todos_from_state(state)
        
        if state.get("todo_management"):
            if inquiry_complete:
                state["todo_management"]["inquiry_status"] = "completed"
                update_workflow_status(state, WorkflowStatus.COMPLETED)
                add_reasoning_to_state(state, "Todo management: Original inquiry fully addressed")
                
                # Route to finalization
                return Command(
                    update=state,
                    goto="finalize_workflow"
                )
            else:
                state["todo_management"]["inquiry_status"] = "executing"
                # Check if new todos require different supervisors
                pending = get_pending_todos_from_state(state)
                if pending:
                    next_todo = pending[0]  # Get highest priority pending todo
                    if next_todo.assigned_supervisor:
                        add_reasoning_to_state(state, f"Todo management: Routing to {next_todo.assigned_supervisor} for next task")
                        return Command(
                            update=state,
                            goto=next_todo.assigned_supervisor
                        )
                
                # Default: continue with handoff evaluation
                return Command(
                    update=state,
                    goto="evaluate_handoff"
                )
                
        add_reasoning_to_state(state, "Todo management updated with LLM assessment")
        
        return Command(
            update=state,
            goto="evaluate_handoff"
        )
        
    except Exception as e:
        logger.error(f"Todo management failed: {e}")
        add_reasoning_to_state(state, f"Todo management error: {e}")
        
        return Command(
            update=state,
            goto="evaluate_handoff"
        )

# Master Supervisor Agent Workflow
def create_master_supervisor_workflow(checkpointer=None):
    """
    Master Supervisor Agent - Central orchestration with intelligent routing
    Handles: Request classification, routing, query processing, coordination
    """
    from langgraph.checkpoint.memory import MemorySaver
    
    if checkpointer is None:
        checkpointer = MemorySaver()
    
    def master_supervisor_node(state: KYCAgentState) -> Command[KYCAgentState]:
        """
        Master Supervisor: Central orchestrator for ALL KYC requests with LLM-driven routing
        - Receives all requests
        - Uses LLM to analyze and route intelligently
        - Delegates via tool calls and Command functions  
        - Collects and assimilates outputs from delegated work
        - Controls completion and iteration
        - Ends workflow for user's next input
        """
        request_type = state["request_type"]
        user_query = state.get("user_query", None)
        workflow_stage = state.get("workflow_stage", "initial")
        
        reasoning = []
        reasoning.append(f"=== MASTER SUPERVISOR: Stage '{workflow_stage}' ===")
        
        # STAGE 1: Initial Request Processing & LLM-Driven Routing
        if workflow_stage == "initial":
            reasoning.append(f"Initial request received: {request_type}, query: {user_query}")
            
            # Use LLM to intelligently analyze and route the request
            llm_with_tools = llm.bind_tools([handoff_to_supervisor])
            
            # Build context for LLM routing decision
            customer_data = state.get("customer_data", {})
            risk_indicators = []
            
            # Gather risk context
            if customer_data.get("pep_status"):
                risk_indicators.append("Customer is a Politically Exposed Person (PEP)")
            if customer_data.get("high_value_customer"):
                risk_indicators.append("High-value customer status")
            if state.get("compliance_flags"):
                risk_indicators.append(f"{len(state.get('compliance_flags', []))} compliance flags present")
            
            risk_context = "; ".join(risk_indicators) if risk_indicators else "No specific risk indicators"
            
            # Create intelligent routing prompt
            routing_prompt = f"""You are the KYC Master Supervisor. Analyze this request and determine the best supervisor to handle it.

Request Details:
- Type: {request_type}
- User Query: {user_query if user_query else 'None provided'}
- Customer Risk Context: {risk_context}
- Customer Data Available: {bool(customer_data)}

Available Supervisors:
- onboarding_supervisor: Handles customer onboarding, document collection, identity verification, risk assessment, compliance decisions
- monitoring_supervisor: Handles transaction monitoring, pattern analysis, suspicious activity detection
- investigation_supervisor: Handles compliance investigations, detailed analysis, evidence gathering, complex cases
- communication_supervisor: Handles queries about policies, regulations, compliance guidance, general questions

Routing Guidelines:
1. onboarding_supervisor: For new customer setup, document verification, KYC compliance, risk assessment
2. monitoring_supervisor: For transaction analysis, monitoring alerts, pattern detection
3. investigation_supervisor: For suspicious activity cases, complex investigations, high-risk scenarios
4. communication_supervisor: For policy questions, compliance guidance, general inquiries

Based on the request details, use the handoff_to_supervisor tool to route to the most appropriate supervisor with clear reasoning."""

            try:
                # Get LLM routing decision
                routing_response = llm_with_tools.invoke([HumanMessage(content=routing_prompt)])
                
                # Check if LLM made tool calls for routing
                if hasattr(routing_response, 'tool_calls') and routing_response.tool_calls:
                    reasoning.append("LLM made routing tool calls - returning to supervisor_tools")
                    
                    # Update state to track that we're in initial routing phase
                    state["workflow_stage"] = "routing"
                    state["current_supervisor"] = "master_supervisor"
                    
                    for reason in reasoning:
                        add_reasoning_to_state(state, reason)
                    
                    # Return the LLM response with tool calls - ToolNode will execute them
                    return {
                        "messages": [routing_response]
                    }
                
                else:
                    # Fallback if no tool calls made
                    reasoning.append("LLM did not make tool call - using fallback routing")
                    fallback_supervisor = "communication_supervisor"
                    
                    state["workflow_stage"] = "delegating"
                    state["master_plan"] = f"Process {request_type} request"
                    state["delegation_targets"] = [fallback_supervisor]
                    state["delegated_results"] = {}
                    state["current_supervisor"] = "master_supervisor"
                    
                    for reason in reasoning:
                        add_reasoning_to_state(state, reason)
                    
                    return Command(update=state, goto=fallback_supervisor)
                    
            except Exception as e:
                reasoning.append(f"LLM routing failed: {e} - using fallback routing")
                
                # Simple fallback routing logic
                if request_type == "onboarding":
                    fallback_supervisor = "onboarding_supervisor"
                elif request_type == "transaction":
                    fallback_supervisor = "monitoring_supervisor"
                elif request_type == "investigation":
                    fallback_supervisor = "investigation_supervisor"
                else:
                    fallback_supervisor = "communication_supervisor"
                
                state["workflow_stage"] = "delegating"
                state["master_plan"] = f"Process {request_type} request"
                state["delegation_targets"] = [fallback_supervisor]
                state["delegated_results"] = {}
                state["current_supervisor"] = "master_supervisor"
                
                for reason in reasoning:
                    add_reasoning_to_state(state, reason)
                
                return Command(update=state, goto=fallback_supervisor)
        
        # STAGE 2: Collection & Assimilation (when sub-supervisors return)
        elif workflow_stage == "collecting":
            current_supervisor = state.get("current_supervisor", None)
            delegated_results = state.get("delegated_results", {})
            
            reasoning.append(f"Collecting results from {current_supervisor}")
            
            # Collect results from the returning sub-supervisor
            if current_supervisor in ["communication_supervisor", "onboarding_supervisor", "monitoring_supervisor", "investigation_supervisor"]:
                # Store the results from this supervisor
                delegated_results[current_supervisor] = {
                    "status": "completed",
                    "output": state.get("output", ""),
                    "decisions": state.get("decisions_made", []),
                    "timestamp": datetime.now().isoformat(),
                    # Capture search_results from communication supervisor for propagation to final result
                    "search_results": state.get("search_results", {}) if current_supervisor == "communication_supervisor" else {}
                }
                
                reasoning.append(f"Collected results from {current_supervisor}")
            
            # Check if all delegations are complete
            delegation_targets = state.get("delegation_targets", [])
            completed_delegations = len([t for t in delegation_targets if t in delegated_results])
            
            if completed_delegations >= len(delegation_targets):
                # All delegations complete - move to completion stage
                reasoning.append("All delegations completed - moving to completion assessment")
                state["workflow_stage"] = "completing"
                state["delegated_results"] = delegated_results
                for reason in reasoning:
                    add_reasoning_to_state(state, reason)
                
                # Continue to completion stage (recursive call within same function)
                return master_supervisor_node(state)
            
            else:
                # More delegations needed - continue delegation process
                remaining_targets = [t for t in delegation_targets if t not in delegated_results]
                next_target = remaining_targets[0]
                
                reasoning.append(f"More delegations needed - delegating to {next_target}")
                return Command(update=state, goto=next_target)
        
        # STAGE 3: Completion Control & Iteration Check
        elif workflow_stage == "completing":
            reasoning.append("Assimilating all delegated results and checking completion")
            
            delegated_results = state.get("delegated_results", {})
            todos = state.get("todos", [])
            
            # Assimilate results from all delegations
            all_outputs = []
            all_decisions = []
            
            for supervisor, result in delegated_results.items():
                all_outputs.append(f"{supervisor}: {result.get('output', '')}")
                all_decisions.extend(result.get('decisions', []))
            
            # Check if iteration needed or if we can complete
            risk_level = state.get("risk_level", "medium")
            
            if risk_level == "high" or state.get("hitl_required", False):
                # High-risk cases need further iteration through todo management
                reasoning.append("High-risk case - routing through todo management for iteration")
                state["workflow_stage"] = "iterating"
                state["assimilated_output"] = "\n".join(all_outputs)
                state["all_decisions"] = all_decisions
                for reason in reasoning:
                    add_reasoning_to_state(state, reason)
                return Command(update=state, goto="todo_management")
            
            else:
                # Standard completion - end workflow
                reasoning.append("Standard case completed - ending workflow for user's next input")
                state["workflow_status"] = "completed"
                state["workflow_stage"] = "completed"
                state["final_output"] = "\n".join(all_outputs)
                state["final_decisions"] = all_decisions
                state["explanation"] = f"Master Supervisor completed {request_type} workflow with delegated results"
                
                # Propagate search_results from communication_supervisor to final workflow state
                logger.info(f"🔍 DEBUG completion: delegated_results keys: {list(delegated_results.keys())}")
                comm_supervisor_results = delegated_results.get("communication_supervisor", {})
                logger.info(f"🔍 DEBUG completion: comm_supervisor_results keys: {list(comm_supervisor_results.keys()) if comm_supervisor_results else 'None'}")
                if comm_supervisor_results and "search_results" in comm_supervisor_results:
                    state["search_results"] = comm_supervisor_results["search_results"]
                    logger.info(f"🔄 Propagated search_results to final workflow state: {len(state.get('search_results', {}).get('articles', []))} articles")
                else:
                    logger.warning(f"🔍 No search_results found in comm_supervisor_results")
                
                for reason in reasoning:
                    add_reasoning_to_state(state, reason)
                return Command(update=state, goto="__end__")
        
        # STAGE 4: Iteration Stage (from todo_management)
        elif workflow_stage == "iterating":
            reasoning.append("Returned from todo management - checking for additional iteration")
            
            # After todo management, decide if more work needed or completion
            todo_status = state.get("todo_status", "complete")
            
            if todo_status == "needs_more_work":
                # More iteration needed - delegate again
                additional_targets = state.get("additional_delegation_targets", [])
                if additional_targets:
                    next_target = additional_targets[0]
                    reasoning.append(f"Additional work needed - delegating to {next_target}")
                    return Command(update=state, goto=next_target)
            
            # Final completion
            reasoning.append("All iteration complete - ending workflow for user's next input")
            state["workflow_status"] = "completed"
            state["workflow_stage"] = "completed"
            state["explanation"] = "Master Supervisor completed complex workflow with iteration"
            for reason in reasoning:
                add_reasoning_to_state(state, reason)
            return Command(update=state, goto="__end__")
        
        # Fallback - should not reach here
        else:
            reasoning.append(f"Unknown workflow stage: {workflow_stage} - completing workflow")
            state["workflow_status"] = "completed"
            for reason in reasoning:
                add_reasoning_to_state(state, reason)
            return Command(update=state, goto="__end__")
    
    # Removed hardcoded routing function - master supervisor now uses LLM for all routing decisions
    
    # Build the workflow graph
    workflow = StateGraph(KYCAgentState)
    
    # Add todo management nodes
    workflow.add_node("todo_planning", todo_planning_node)
    workflow.add_node("todo_management", todo_management_node)
    
    # Add master supervisor node with LLM routing tools
    workflow.add_node("master_supervisor", master_supervisor_node)
    
    # Add supervisor tools node for LLM routing decisions
    supervisor_tools = ToolNode([handoff_to_supervisor])
    workflow.add_node("supervisor_tools", supervisor_tools)
    
    # Create simple pass-through supervisor nodes for testing
    async def enhanced_communication_supervisor(state: KYCAgentState) -> KYCAgentState:
        """Enhanced communication supervisor with Elasticsearch + Neo4j Graph RAG search"""
        add_reasoning_to_state(state, "Communication supervisor: Processing query with comprehensive search")
        
        user_query = state.get("user_query")
        if not user_query or not isinstance(user_query, dict):
            state["output"] = "No valid query provided"
            return state
            
        query_text = user_query.get("query_text", "")
        add_reasoning_to_state(state, f"Query received: {query_text}")
        
        try:
            # Initialize shared search utility with KYC-specific index
            from utils.elastic_and_neo_search import ElasticAndNeoSearch
            
            # Use shared search utility configured for KYC knowledge base (same as main.py)
            search_util = ElasticAndNeoSearch(elasticsearch_index="kyc_knowledge_base")
            
            add_reasoning_to_state(state, "Initialized KYC knowledge base search")
            
            # KYC-SPECIFIC SEARCH with proper deduplication
            elasticsearch_results = []
            graph_results = []
            
            # 1. ELASTICSEARCH SEARCH - KYC Knowledge Base (direct matches)
            try:
                logger.error(f"🚨 KYC SEARCH STARTING for query: {query_text}")
                add_reasoning_to_state(state, f"🚨 KYC SEARCH STARTING - Searching KYC knowledge base for: {query_text}")
                add_reasoning_to_state(state, f"DEBUG: Search util type: {type(search_util)}")
                # Use unified search utility that returns both ES and Neo4j results
                unified_search_results = await search_util.db_search(
                    query=query_text,
                    agent_type="kyc",
                    limit=10,
                    graph_service=True  # Enable graph RAG for KYC queries
                )
                add_reasoning_to_state(state, f"DEBUG: Unified search completed, type: {type(unified_search_results)}")
                add_reasoning_to_state(state, f"DEBUG: Unified search keys: {list(unified_search_results.keys()) if isinstance(unified_search_results, dict) else 'Not a dict'}")
                search_results = unified_search_results.get("articles", [])
                # Graph results are directly in the unified search response
                unified_graph_results = unified_search_results.get("graph_results", [])
                
                add_reasoning_to_state(state, f"DEBUG: Unified search returned {len(search_results)} articles and {len(unified_graph_results)} graph results")
                
                # Format Elasticsearch results with match reasoning
                elasticsearch_results = []
                elasticsearch_ids = set()  # Track IDs for deduplication
                
                for result in (search_results or [])[:5]:  # Top 5 direct matches
                    result_id = result.get("id", result.get("title", ""))
                    elasticsearch_ids.add(result_id)
                    
                    elasticsearch_results.append({
                        "id": result_id,
                        "title": result.get("title", ""),
                        "content": result.get("content", "")[:1000],  # First 1000 chars
                        "document_type": result.get("document_type", "aml_regulation"),
                        "category": result.get("category", "compliance"),
                        "score": result.get("score", 0.0),
                        "source": "KYC Knowledge Base",
                        "match_reason": f"Direct text match for query terms: '{query_text}'"
                    })
                
                add_reasoning_to_state(state, f"KYC Elasticsearch: Found {len(elasticsearch_results)} direct matches")
                
            except Exception as e:
                add_reasoning_to_state(state, f"KYC unified search failed: {e}")
                import traceback
                add_reasoning_to_state(state, f"DEBUG: Full error traceback: {traceback.format_exc()}")
                # Let it fail - don't mask the error with fallback data
                raise e
            
            # 2. NEO4J GRAPH RAG SEARCH - Use results from unified search
            try:
                add_reasoning_to_state(state, f"DEBUG: Processing KYC graph relationships from unified search")
                
                # Use graph results from unified search utility (already deduplicated)
                graph_results = []
                for graph_result in (unified_graph_results or []):
                    graph_id = graph_result.get("id", "")
                    if graph_id not in elasticsearch_ids:  # Additional deduplication check
                        graph_results.append(graph_result)
                        add_reasoning_to_state(state, f"✅ Keeping unique graph relationship: {graph_result.get('source_title', 'Unknown')}")
                    else:
                        add_reasoning_to_state(state, f"🔄 Deduplicating graph result: {graph_result.get('source_title', 'Unknown')} (already in ES results)")
                
                add_reasoning_to_state(state, f"KYC Graph RAG: Found {len(graph_results)} unique relationship connections from unified search")
                
            except Exception as e:
                add_reasoning_to_state(state, f"KYC Graph RAG processing failed: {e}")
                graph_results = []  # Fallback to empty results
            
            # 3. LLM-POWERED RESPONSE GENERATION using Claude Sonnet 4
            references = []
            
            # Build references list from search results
            for result in elasticsearch_results:
                doc_type = result.get("document_type", "regulation").replace("_", " ").title()
                title = result.get("title", "Untitled")
                references.append({
                    "type": "elasticsearch_direct",
                    "source": f"KYC Knowledge Base - {doc_type}",
                    "title": title,
                    "relevance_score": result.get("score", 0.0),
                    "document_type": result.get("document_type"),
                    "category": result.get("category")
                })
            
            for relation in graph_results:
                references.append({
                    "type": "graph_relationship",
                    "relationship_type": relation.get("relationship_type", "RELATED_TO"),
                    "strength": relation.get("relationship_strength", 0.0),
                    "connected_elements": relation.get("connected_topics", relation.get("related_procedures", []))
                })
            
            # Use Claude Sonnet 4 to generate intelligent response
            try:
                intelligence_service = LocalIntelligenceService()
                llm_response = await intelligence_service.generate_kyc_response(
                    user_query=query_text,
                    elasticsearch_results=elasticsearch_results,
                    graph_results=graph_results
                )
                
                # Build comprehensive response from LLM output
                final_response = llm_response["primary_answer"]
                
                # Add structured sections
                if llm_response.get("key_requirements"):
                    final_response += f"\n\n**Key Requirements:**"
                    for req in llm_response["key_requirements"][:5]:
                        final_response += f"\n• {req}"
                
                if llm_response.get("practical_steps"):
                    final_response += f"\n\n**Implementation Steps:**"
                    for step in llm_response["practical_steps"][:5]:
                        final_response += f"\n• {step}"
                
                if llm_response.get("applicable_thresholds"):
                    final_response += f"\n\n**Applicable Thresholds:**"
                    for threshold, value in llm_response["applicable_thresholds"].items():
                        final_response += f"\n• {threshold}: {value}"
                
                # Add source summaries
                if llm_response.get("elasticsearch_summary"):
                    final_response += f"\n\n**📚 Elasticsearch Results:** {llm_response['elasticsearch_summary']}"
                
                if llm_response.get("graph_relationships_summary"):
                    final_response += f"\n\n**🔗 Graph Relationships:** {llm_response['graph_relationships_summary']}"
                
                # Add reference summary
                if references:
                    final_response += f"\n\n**🔍 Search Results Summary:**"
                    final_response += f"\n• Elasticsearch Direct Matches: {len([r for r in references if r['type'] == 'elasticsearch_direct'])}"
                    final_response += f"\n• Graph Relationship Connections: {len([r for r in references if r['type'] == 'graph_relationship'])}"
                
                add_reasoning_to_state(state, f"Generated LLM response with confidence: {llm_response.get('confidence_score', 0.0)}")
                
            except Exception as e:
                add_reasoning_to_state(state, f"LLM response generation failed: {e}")
                # Fallback to basic response
                if elasticsearch_results:
                    top_result = elasticsearch_results[0]
                    primary_content = top_result.get("content", "")
                    final_response = f"Based on our compliance knowledge base: {primary_content[:500]}..."
                else:
                    final_response = f"No specific guidance found for '{query_text}'. Please consult compliance documentation."
            
            state["output"] = final_response
            
            # Store comprehensive search results for UI display - preserve all unified search details
            state["search_results"] = {
                # Summary counts for UI display using new structure
                "elasticsearch_results": unified_search_results.get("summary", {}).get("elasticsearch_count", 0),
                "neo4j_graph_results": unified_search_results.get("summary", {}).get("graph_count", 0),
                "duplicates_removed_count": unified_search_results.get("summary", {}).get("duplicates_count", 0),
                "final_total_count": unified_search_results.get("summary", {}).get("final_unique_count", 0),
                
                # Raw results arrays for UI display
                "articles": unified_search_results.get("elasticsearch_results", []),      # Raw ES results
                "graph_results": unified_search_results.get("graph_results", []),        # Raw Graph results  
                "duplicates_removed": unified_search_results.get("duplicates_removed", []),  # Duplicates found
                "final_total_results": unified_search_results.get("final_total_results", []), # Final deduplicated
                
                # Summary object for technical details
                "summary": unified_search_results.get("summary", {
                    "elasticsearch_count": 0,
                    "graph_count": 0, 
                    "duplicates_count": 0,
                    "final_unique_count": 0
                }),
                
                # Complete unified search response for debugging
                "unified_search_response": unified_search_results,
                
                # Total found for legacy compatibility
                "total_found": unified_search_results.get("summary", {}).get("final_unique_count", 0)
            }
            
            # Store detailed references for audit/debugging - deduplicate by title
            seen_titles = set()
            unique_references = []
            for ref in references:
                title = ref.get("title", "")
                if title and title not in seen_titles:
                    seen_titles.add(title)
                    unique_references.append(ref)
            
            state["search_references"] = unique_references
            
            add_reasoning_to_state(state, f"Generated comprehensive response with {len(references)} total references")
            
        except Exception as e:
            add_reasoning_to_state(state, f"Communication supervisor error: {e}")
            # Fallback response based only on search results
            state["output"] = f"No specific information found for query: {query_text}. Please ensure KYC knowledge base is populated."
        
        return state
    
    async def _search_kyc_neo4j_relationships(query_text: str, elasticsearch_ids: set) -> List[dict]:
        """Search Neo4j for KYC compliance relationships using centralized utility"""
        try:
            from utils.neo4j_search import Neo4jGraphSearch
            
            # Define KYC domain configuration for Neo4j node labels and relationships
            kyc_domain_config = {
                'name': 'kyc_compliance',
                'entity_label': 'Entity',  # KYC uses same Entity nodes as news
                'article_label': 'Regulation',  # But primary documents are Regulations, not Articles
                'topic_label': 'Topic',
                'source_label': 'Source',
                'mentions_relationship': 'MENTIONS',
                'covers_relationship': 'COVERS', 
                'published_by_relationship': 'PUBLISHED_BY',
                # KYC-specific relationships
                'implemented_by_relationship': 'IMPLEMENTED_BY',
                'defines_relationship': 'DEFINES'
            }
            
            # Use centralized Neo4j search utility with KYC domain config
            neo4j_search = Neo4jGraphSearch(domain_config=kyc_domain_config)
            
            # Use the centralized KYC compliance discovery method
            neo4j_results = await neo4j_search.kyc_compliance_discovery(query_text, limit=5)
            
            # Close the connection
            await neo4j_search.close()
            
            return neo4j_results
            
        except Exception as e:
            logger.error(f"Neo4j KYC relationship search failed: {e}")
            return []
    
    # enhanced_onboarding_supervisor function removed - now using direct subgraph import
        
    def simple_monitoring_supervisor(state: KYCAgentState) -> KYCAgentState:
        """Simple monitoring supervisor for testing"""
        add_reasoning_to_state(state, "Monitoring supervisor: Processing transaction")
        state["output"] = "Transaction monitoring completed"
        return state
        
    def simple_investigation_supervisor(state: KYCAgentState) -> KYCAgentState:
        """Simple investigation supervisor for testing"""  
        add_reasoning_to_state(state, "Investigation supervisor: Processing investigation")
        state["output"] = "Investigation completed"
        return state
    
    # Add onboarding supervisor as compiled subgraph
    onboarding_subgraph = SimpleOnboardingSupervisor.create_compiled_subgraph()
    workflow.add_node("onboarding_supervisor", onboarding_subgraph)
    workflow.add_node("monitoring_supervisor", simple_monitoring_supervisor)
    workflow.add_node("investigation_supervisor", simple_investigation_supervisor)
    workflow.add_node("communication_supervisor", enhanced_communication_supervisor)
    
    # ALL requests go directly to master supervisor
    workflow.set_entry_point("master_supervisor")
    
    # Master supervisor uses LLM routing via tools_condition
    workflow.add_conditional_edges(
        "master_supervisor",
        tools_condition,
        {"tools": "supervisor_tools", END: END}
    )
    
    # Supervisor tools route back to master supervisor
    workflow.add_edge("supervisor_tools", "master_supervisor")
    
    # All other routing is handled by Command functions in the nodes
    # No hardcoded edges needed - LLM makes intelligent routing decisions
    
    return workflow.compile(checkpointer=checkpointer)

# Removed hardcoded handoff protocol functions - all routing now handled by LLM via Command pattern

# Communication Sub-Supervisor with Query Intelligence  
def create_communication_supervisor_workflow():
    """
    Communication Sub-Supervisor - Handles queries, reports, and customer communications
    Implements ReAct pattern for intelligent query processing
    Returns a StateGraph that can be compiled as a subgraph
    """
    
    # Initialize services with proper dependencies
    from services.kyc.kyc_knowledge_base import KYCKnowledgeBaseService
    from services.kyc.kyc_database_service import KYCDatabaseService
    from elasticsearch import Elasticsearch
    import os
    
    # Use the same Elasticsearch configuration as the main app
    elasticsearch_client = Elasticsearch(hosts=['http://localhost:9200'])
    
    knowledge_base = KYCKnowledgeBaseService(elasticsearch_client)
    
    # Configure database service with environment variables or defaults
    postgres_dsn = os.getenv('KYC_POSTGRES_DSN', 'postgresql://localhost/kyc_test')
    elasticsearch_url = os.getenv('KYC_ELASTICSEARCH_URL', 'http://localhost:9200')
    neo4j_uri = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
    neo4j_user = os.getenv('NEO4J_USER', 'neo4j')
    neo4j_password = os.getenv('NEO4J_PASSWORD', 'password')
    
    database_service = KYCDatabaseService(
        postgres_dsn=postgres_dsn,
        elasticsearch_url=elasticsearch_url,
        neo4j_uri=neo4j_uri,
        neo4j_user=neo4j_user,
        neo4j_password=neo4j_password
    )
    
    async def communication_supervisor_node(state: KYCAgentState) -> KYCAgentState:
        """
        Communication Supervisor: Query processing and response generation
        ReAct Pattern: Think -> Act -> Observe for query handling
        """
        user_query_obj = state.get("user_query", {})
        user_query_text = user_query_obj.get("query_text", "") if isinstance(user_query_obj, dict) else str(user_query_obj)
        customer_id = state.get("customer_id")
        
        reasoning = []
        actions_taken = []
        
        # THINK: Analyze the query type and determine strategy
        reasoning.append(f"Analyzing query: '{user_query_text}'")
        
        query_type = "unknown"
        if any(keyword in user_query_text.lower() for keyword in ["aml", "money laundering", "regulation", "compliance"]):
            query_type = "aml_regulation"
            reasoning.append("AML/regulatory query detected - need to search regulation knowledge base")
        elif any(keyword in user_query_text.lower() for keyword in ["policy", "procedure", "process", "how to"]):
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
                    "query": user_query_text,
                    "timestamp": datetime.now().isoformat()
                })
                
                # Search AML regulations using actual knowledge base (async)
                try:
                    search_results = await knowledge_base.search_knowledge_base(
                        query=user_query_text,
                        document_types=["aml_regulation"]
                    )
                    search_results = {"results": search_results}  # Wrap in expected format
                except Exception as e:
                    logger.warning(f"Knowledge base search failed: {e}")
                    search_results = {"results": []}
                
                # Format response with actual search results
                regulations = search_results.get("results", [])
                if regulations:
                    response_parts = [f"Based on UK Money Laundering Regulations for '{user_query_text}':"]
                    for reg in regulations[:3]:  # Top 3 results
                        response_parts.append(f"• {reg.get('title', 'Regulation')}: {reg.get('content', 'No details available')[:200]}...")
                    query_response = "\n".join(response_parts)
                else:
                    query_response = f"No specific AML regulations found for '{user_query}'. Please consult with compliance team for detailed guidance."
                
            elif query_type == "internal_policy":
                actions_taken.append({
                    "action": "search_elasticsearch_internal_policy", 
                    "query": user_query_text,
                    "timestamp": datetime.now().isoformat()
                })
                
                # Search internal policies (async)
                try:
                    search_results = await knowledge_base.search_knowledge_base(
                        query=user_query_text,
                        document_types=["internal_policy"]
                    )
                    search_results = {"results": search_results}  # Wrap in expected format
                except Exception as e:
                    logger.warning(f"Knowledge base search failed: {e}")
                    search_results = {"results": []}
                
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
                    "query": user_query_text,
                    "timestamp": datetime.now().isoformat()
                })
                
                # Search both regulations and policies (async)
                try:
                    search_results = await knowledge_base.search_knowledge_base(
                        query=user_query_text
                    )
                    search_results = {"results": search_results}  # Wrap in expected format
                except Exception as e:
                    logger.warning(f"Knowledge base search failed: {e}")
                    search_results = {"results": []}
                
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
                    query_response = f"No specific guidance found for '{user_query_text}'. Please consult with compliance team for assistance."
        
        except Exception as e:
            logger.error(f"Communication supervisor query processing failed: {e}")
            query_response = f"Error processing query '{user_query_text}': {str(e)}. Please try again or contact technical support."
        
        # OBSERVE: Evaluate the response quality and determine if additional actions needed
        reasoning.append(f"Generated response of type: {query_type}")
        reasoning.append("Response requires human review before delivery to staff member")
        
        # Collect all search references from the knowledge base queries made
        search_references = []
        
        # Add search references based on the actual searches performed
        # Note: search_results variable is defined in each query_type branch above
        if query_type == "aml_regulation" and 'search_results' in locals():
            for reg in search_results.get("results", []):
                search_references.append({
                    "type": "elasticsearch_direct",
                    "title": reg.get("title", "AML Regulation"),
                    "document_type": "aml_regulation",
                    "source": reg.get("source", "Knowledge Base"),
                    "relevance_score": reg.get("score", 0.8),
                    "category": "regulatory"
                })
        elif query_type == "internal_policy" and 'search_results' in locals():
            for policy in search_results.get("results", []):
                search_references.append({
                    "type": "elasticsearch_direct", 
                    "title": policy.get("title", "Internal Policy"),
                    "document_type": "internal_policy",
                    "source": policy.get("source", "Company Policy"),
                    "relevance_score": policy.get("score", 0.8),
                    "category": "policy"
                })
        elif 'search_results' in locals():
            # For general queries, add all results
            for result in search_results.get("results", []):
                search_references.append({
                    "type": "elasticsearch_direct",
                    "title": result.get("title", "Knowledge Document"),
                    "document_type": result.get("document_type", "general"),
                    "source": result.get("source", "Knowledge Base"),
                    "relevance_score": result.get("score", 0.8),
                    "category": result.get("category", "compliance")
                })
        
        # Add some Neo4j graph relationships (simulated for now until actual Neo4j integration)
        # TODO: Replace with actual Neo4j graph queries
        if len(search_references) > 0:
            search_references.append({
                "type": "graph_relationship",
                "relationship_type": "RELATED_REGULATION",
                "strength": 0.85,
                "connected_elements": ["AML Requirements", "Customer Due Diligence", "Transaction Monitoring"]
            })

        # Update state with communication supervisor results
        updated_state = state.copy()
        updated_state.update({
            "current_supervisor": "communication_supervisor",
            "current_agent": "communication_query_agent", 
            "workflow_status": "pending_hitl",
            "query_response": query_response,
            "search_references": search_references,  # Include actual search references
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
    
    # Build communication supervisor workflow (return uncompiled for subgraph usage)
    workflow = StateGraph(KYCAgentState)
    workflow.add_node("communication_supervisor", communication_supervisor_node)
    workflow.set_entry_point("communication_supervisor")
    workflow.add_edge("communication_supervisor", END)
    
    return workflow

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