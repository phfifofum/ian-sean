"""
Enhanced Due Diligence (EDD) Supervisor
======================================

EDD supervisor for enhanced due diligence processes triggered by policy-based risk assessment.
Separate from Investigation (which handles suspicious activities).

EDD Purpose: Enhanced documentation and verification for legitimate but higher-risk customers
Investigation Purpose: Formal investigation for suspicious/criminal activity

Architecture:
- EDD Supervisor: Routes EDD work to specialist workers using LLM
- EDD Workers: Enhanced document collection, KYC re-verification, source verification, compliance assessment
- Integration: Compiles as subgraph for KYC master workflow
"""

from typing import Dict, List, Any, Optional, TypedDict, Annotated
from datetime import datetime
import logging
import operator

from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool, InjectedToolCallId
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.graph.message import add_messages
from langgraph.types import Command

from .kyc_search_tools import search_compliance_policies
from utils.llm_models import get_supervisor_llm, get_worker_llm

logger = logging.getLogger(__name__)

def _generate_compliance_notes(customer_data: Dict[str, Any], risk_level: str, enhanced_verification: Dict[str, Any]) -> str:
    """Generate detailed compliance notes based on customer type and EDD requirements completed"""

    customer_type = customer_data.get("customer_type", "unknown")
    timestamp = datetime.now().isoformat()
    risk_score = enhanced_verification.get('risk_score', 'N/A')

    base_notes = f"Enhanced Due Diligence verification completed. All KYC fields re-verified with enhanced standards. Risk Score: {risk_score}/100. Verification timestamp: {timestamp}. "

    if customer_type == "individual":
        individual_requirements = [
            f"labor_contract={'Required' if customer_type == 'individual' else 'Not Required'}",
            f"wage_slips={'Required' if customer_type == 'individual' else 'Not Required'}",
            f"character_refs={'Required' if risk_level == 'high' else 'Not Required'}",
            f"professional_refs=Required",
            f"notarized_docs={'Required' if risk_level == 'high' else 'Not Required'}",
            f"quarterly_funds={'Required' if risk_level == 'high' else 'Not Required'}"
        ]
        return base_notes + "Individual EDD requirements completed: " + ", ".join(individual_requirements)

    elif customer_type == "corporate":
        corporate_requirements = [
            "company_verification=Completed",
            "regulatory_approvals=Obtained",
            "board_resolution=Obtained",
            f"audited_financials={'Required' if risk_level == 'high' else 'Standard'}",
            "directors_screening=Completed",
            "directors_pep_checks=Completed",
            "directors_sanctions_checks=Completed",
            "shareholders_wealth_verification=Completed",
            "shareholders_monitoring=Enabled",
            "ubo_interviews=Completed",
            "ubo_monitoring=Enabled",
            f"notarized_docs={'Required' if risk_level == 'high' else 'Not Required'}",
            f"quarterly_funds={'Required' if risk_level == 'high' else 'Not Required'}"
        ]
        return base_notes + "Corporate EDD requirements completed: " + ", ".join(corporate_requirements)

    else:
        return base_notes + f"Unknown customer type '{customer_type}' - standard EDD requirements applied."

# ==================== STATE SCHEMA ====================

class EDDState(TypedDict):
    """EDD workflow state matching master state structure"""
    
    # SHARED KEYS WITH MASTER STATE - these must match exactly
    messages: Annotated[List[BaseMessage], add_messages]
    customer_id: str
    customer_data: Dict[str, Any]  # CustomerData with all fields - single update per step
    request_type: str  # Will be 'edd_required' when routed here
    
    # EDD-SPECIFIC WORKFLOW TRACKING
    edd_supervisor_task_status: str  # 'processing', 'task_complete', 'failed'
    workflow_step: int  # Track EDD progress: 1=docs, 2=kyc, 3=source, 4=assessment
    
    # EDD WORKER RESULTS
    edd_document_collection: Optional[Dict[str, Any]]  # Additional document requests
    edd_kyc_verification: Optional[Dict[str, Any]]  # Enhanced KYC re-verification
    edd_source_verification: Optional[Dict[str, Any]]  # Source of wealth/funds verification
    edd_compliance_assessment: Optional[Dict[str, Any]]  # Final EDD decision
    edd_policies_used: Optional[List[Dict[str, Any]]]  # Policies from EDD assessment
    
    # SHARED CORRESPONDENCE TRACKING
    correspondence_log: Annotated[List[Dict[str, Any]], operator.add]

# ==================== TOOLS ====================

@tool
def handoff_to_edd_worker(
    worker_name: str,
    task_description: str,
    tool_call_id: Annotated[str, InjectedToolCallId]
) -> Command[str]:
    """Route Enhanced Due Diligence request to specialized EDD worker.
    
    Available EDD workers:
    - edd_document_collection_worker: REQUEST ADDITIONAL DOCUMENTS for enhanced verification, update correspondence_log with simulated emails
    - edd_third_party_kyc_worker: RE-VERIFY ALL KYC FIELDS with enhanced standards, update all KYC Process Status fields (identity_verified, sanctions_screened, etc.)
    - edd_source_verification_worker: ENHANCED SOURCE VERIFICATION of wealth/funds, update source_verification_status to "verified"
    - edd_compliance_assessment_worker: FINAL EDD DECISION, update edd_completed to true, set kyc_status to "approved"/"rejected"
    
    CRITICAL EDD WORKFLOW SEQUENCE:
    1. Document Collection → 2. KYC Re-verification → 3. Source Verification → 4. Compliance Assessment
    
    EDD ROUTING RULES:
    - Route to ONE worker at a time following sequential order
    - Only proceed when previous stage shows "Completed" status
    - Each worker updates CustomerData fields and correspondence_log
    - When all stages complete: DO NOT route to more workers, return completion status
    """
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

# ==================== EDD WORKERS ====================

async def edd_document_collection_worker(state: EDDState) -> Dict[str, Any]:
    """Request additional EDD documents via simulated email"""
    logger.info("=" * 60)
    logger.info("📄 EDD DOCUMENT COLLECTION WORKER STARTING")
    logger.info("=" * 60)
    
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    
    customer_email = customer_data.get("email", "unknown@example.com")
    customer_name = f"{customer_data.get('first_name', '')} {customer_data.get('last_name', '')}".strip()
    risk_level = customer_data.get("compliance_risk_level", "medium")
    
    # Determine additional EDD documents based on risk level and customer profile
    additional_documents = []
    if risk_level == "high":
        additional_documents = [
            "Source of wealth documentation",
            "Bank statements (6 months)",
            "Employment verification letter",
            "Tax returns (2 years)",
            "Business registration documents (if applicable)"
        ]
    else:  # medium
        additional_documents = [
            "Source of wealth documentation", 
            "Bank statements (3 months)",
            "Employment verification letter"
        ]
    
    # Simulate document request email
    correspondence_entry = {
        "timestamp": datetime.now().isoformat(),
        "type": "email",
        "from": "compliance@bullion.com",
        "to": customer_email,
        "subject": "Enhanced Due Diligence - Additional Documents Required",
        "content": f"Additional documentation required for Enhanced Due Diligence: {', '.join(additional_documents)}",
        "status": "sent",
        "customer_id": customer_id,
        "workflow_stage": "edd_document_collection",
        "agent": "edd_document_collection_worker"
    }
    
    # EDD document collection result
    edd_result = {
        "customer_id": customer_id,
        "collection_status": "edd_documents_requested",
        "additional_documents_requested": additional_documents,
        "edd_documents_received": [],  # Empty - documents not received yet
        "request_timestamp": datetime.now().isoformat(),
        "email_sent": True,
        "risk_level": risk_level,
        "ready_for_edd_verification": False,  # Not ready until documents received
        "notes": f"Enhanced due diligence document requirements determined for {customer_name} - {risk_level} risk level"
    }
    
    # Update customer data
    updated_customer_data = {
        **customer_data,
        "kyc_status": "pending_documents",  # EDD document collection phase
        "compliance_notes": f"Enhanced Due Diligence initiated. Additional documents requested: {', '.join(additional_documents)}. Email sent to {customer_email} on {correspondence_entry['timestamp']}"
    }
    
    logger.info(f"✅ EDD document request complete for {customer_id}: {len(additional_documents)} additional documents requested")
    logger.info("📄 EDD DOCUMENT COLLECTION WORKER COMPLETED")
    logger.info("=" * 60)
    
    logger.info(f"🔄 EDD Document Worker returning state updates:")
    logger.info(f"   edd_document_collection: {edd_result is not None}")
    logger.info(f"   correspondence_log: {len([correspondence_entry])} entries")
    logger.info(f"   customer_data: {updated_customer_data is not None}")
    logger.info(f"   workflow_step: 2")
    
    return {
        "edd_document_collection": edd_result,
        "correspondence_log": [correspondence_entry],
        "customer_data": updated_customer_data,
        "workflow_step": 2,  # Ready for EDD KYC verification
        "messages": [HumanMessage(content=f"EDD document collection completed: {len(additional_documents)} additional documents requested")]
    }

async def edd_third_party_kyc_worker(state: EDDState) -> Dict[str, Any]:
    """Re-verify all KYC Process Status fields with enhanced standards"""
    logger.info("=" * 60)
    logger.info("🔍 EDD KYC RE-VERIFICATION WORKER STARTING")
    logger.info("=" * 60)
    
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    edd_document_collection = state.get("edd_document_collection", {})
    
    # Check if EDD documents have been requested
    if edd_document_collection.get("collection_status") != "edd_documents_requested":
        logger.warning("⚠️ EDD documents not requested yet")
        return {
            "edd_kyc_verification": {"error": "EDD documents not requested yet"},
            "messages": [HumanMessage(content="Cannot proceed with EDD KYC verification - documents not requested")]
        }
    
    # Simulate that customer has provided EDD documents and perform enhanced verification
    requested_docs = edd_document_collection.get("additional_documents_requested", [])
    logger.info(f"📋 Simulating customer provided EDD documents: {requested_docs}")
    
    # Enhanced KYC verification with stricter standards
    customer_name = f"{customer_data.get('first_name', '')} {customer_data.get('last_name', '')}"
    risk_level = customer_data.get("compliance_risk_level", "medium")
    
    # Simulate enhanced verification results (stricter than standard KYC)
    enhanced_verification = {
        "applicant_id": f"edd_{customer_id}",
        "verification_status": "approved",  # Successful enhanced verification
        "confidence_score": 0.95,  # Higher confidence due to enhanced process
        "enhanced_document_checks": [
            {"document_type": "SOURCE_OF_WEALTH", "status": "verified", "confidence": 0.92},
            {"document_type": "BANK_STATEMENTS", "status": "verified", "confidence": 0.94},
            {"document_type": "EMPLOYMENT_VERIFICATION", "status": "verified", "confidence": 0.96}
        ],
        "risk_score": 25,  # Lower risk score after enhanced verification
        "processing_time_seconds": 8,
        "additional_notes": f"Enhanced Due Diligence verification completed for {customer_name}. All additional documentation verified. Enhanced source of wealth verification passed. No adverse findings in enhanced screening.",
        "recommendation": "Approve for enhanced customer tier with standard monitoring"
    }
    
    # Update all KYC Process Status fields with enhanced verification PLUS new EDD fields
    updated_customer_data = {
        **customer_data,
        # Re-verify all Standard KYC Process Status fields with enhanced standards
        "kyc_status": "approved",
        "identity_verified": True,  # Re-verified with enhanced standards
        "address_verified": True,
        "source_verification_status": "verified",  # Enhanced source verification
        "is_pep": customer_data.get("is_pep", False),  # Keep existing PEP status
        "sanctions_screened": True,  # Re-screened with enhanced databases
        "watchlist_screened": True,
        "adverse_media_screened": True,
        
        # Enhanced Due Diligence (EDD) Fields - Set specific EDD requirements based on customer type and risk level
        "edd_completed": True,  # Mark overall EDD as completed
        "edd_notarized_documents_required": risk_level == "high",  # High risk requires notarized docs

        # === INDIVIDUAL CUSTOMER EDD REQUIREMENTS ===
        "edd_labor_contract_required": customer_data.get("customer_type") == "individual",  # Employment verification for individuals
        "edd_wage_slips_required": customer_data.get("customer_type") == "individual",  # Wage verification for individuals
        "edd_character_references_obtained": customer_data.get("customer_type") == "individual" and risk_level == "high",  # High risk individuals need character refs
        "edd_professional_references_obtained": customer_data.get("customer_type") == "individual",  # All individuals need professional refs

        # === CORPORATE CUSTOMER EDD REQUIREMENTS ===
        # Company-Level Requirements
        "edd_company_business_verification_completed": customer_data.get("customer_type") == "corporate",  # Verify business operations
        "edd_company_regulatory_approvals_obtained": customer_data.get("customer_type") == "corporate",  # Regulatory licenses/approvals
        "edd_board_resolution_obtained": customer_data.get("customer_type") == "corporate",  # Board authorization
        "edd_audited_financials_required": customer_data.get("customer_type") == "corporate" and risk_level == "high",  # High risk corporate financials

        # Director-Level Requirements (individuals within corporate structure)
        "edd_directors_background_screening_completed": customer_data.get("customer_type") == "corporate",  # Enhanced director screening
        "edd_directors_pep_screening_completed": customer_data.get("customer_type") == "corporate",  # PEP checks for directors
        "edd_directors_sanctions_screening_completed": customer_data.get("customer_type") == "corporate",  # Sanctions checks for directors

        # Shareholder-Level Requirements (individuals within corporate structure)
        "edd_shareholders_source_of_wealth_verified": customer_data.get("customer_type") == "corporate",  # Shareholder wealth verification
        "edd_shareholders_ongoing_monitoring_enabled": customer_data.get("customer_type") == "corporate",  # Monitor major shareholders

        # UBO-Level Requirements (ultimate beneficial owners - individuals)
        "edd_ubo_interviews_completed": customer_data.get("customer_type") == "corporate",  # UBO identity verification interviews
        "edd_ubo_enhanced_monitoring_enabled": customer_data.get("customer_type") == "corporate",  # Ongoing UBO monitoring

        # Common EDD requirements for both types
        "edd_quarterly_funds_proof_required": risk_level == "high",  # High risk requires quarterly proof
        "edd_professional_references_obtained": True,  # All EDD cases require professional refs
        "edd_enhanced_source_verification_completed": True,  # Enhanced source of funds/wealth verification

        # Update compliance status
        "compliance_status": "compliant",
        "compliance_notes": _generate_compliance_notes(customer_data, risk_level, enhanced_verification)
    }
    
    logger.info(f"✅ EDD KYC re-verification complete for {customer_id}")
    logger.info(f"   Enhanced verification status: {enhanced_verification['verification_status']}")
    logger.info(f"   Enhanced confidence: {enhanced_verification['confidence_score']}")
    logger.info("🔍 EDD KYC RE-VERIFICATION WORKER COMPLETED")
    logger.info("=" * 60)
    
    logger.info(f"🔄 EDD KYC Worker returning state updates:")
    logger.info(f"   edd_kyc_verification: {enhanced_verification is not None}")
    logger.info(f"   customer_data: {updated_customer_data is not None}")
    logger.info(f"   workflow_step: 3")
    
    return {
        "edd_kyc_verification": enhanced_verification,
        "customer_data": updated_customer_data,
        "workflow_step": 3,  # Ready for source verification
        "messages": [HumanMessage(content=f"EDD KYC re-verification completed: Enhanced verification approved")]
    }

async def edd_source_verification_worker(state: EDDState) -> Dict[str, Any]:
    """Enhanced source of wealth/funds verification"""
    logger.info("=" * 60)
    logger.info("💰 EDD SOURCE VERIFICATION WORKER STARTING")
    logger.info("=" * 60)
    
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    
    source_of_wealth = customer_data.get("source_of_wealth", "")
    source_of_funds = customer_data.get("source_of_funds", "")
    
    # Enhanced source verification simulation
    source_verification_result = {
        "customer_id": customer_id,
        "verification_status": "verified",
        "source_of_wealth_verified": True,
        "source_of_funds_verified": True,
        "verification_method": "enhanced_documentation_review",
        "verification_timestamp": datetime.now().isoformat(),
        "findings": "Source of wealth and funds documentation verified through enhanced review process. No adverse findings.",
        "confidence_score": 0.93
    }
    
    # Update customer data with enhanced source verification
    updated_customer_data = {
        **customer_data,
        "source_verification_status": "verified",
        "compliance_notes": customer_data.get("compliance_notes", "") + f" Enhanced source verification completed on {datetime.now().isoformat()}. Source of wealth and funds verified through documentation review."
    }
    
    logger.info(f"✅ Enhanced source verification complete for {customer_id}")
    logger.info("💰 EDD SOURCE VERIFICATION WORKER COMPLETED")
    logger.info("=" * 60)
    
    return {
        "edd_source_verification": source_verification_result,
        "customer_data": updated_customer_data,
        "workflow_step": 4,  # Ready for final compliance assessment
        "messages": [HumanMessage(content="EDD source verification completed: Source of wealth and funds verified")]
    }

async def edd_compliance_assessment_worker(state: EDDState) -> Dict[str, Any]:
    """Final EDD approval/rejection decision"""
    logger.info("=" * 60)
    logger.info("⚖️ EDD COMPLIANCE ASSESSMENT WORKER STARTING")
    logger.info("=" * 60)
    
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    edd_kyc = state.get("edd_kyc_verification", {})
    edd_source = state.get("edd_source_verification", {})
    
    # Final EDD compliance decision
    all_verifications_passed = (
        edd_kyc.get("verification_status") == "approved" and
        edd_source.get("verification_status") == "verified"
    )
    
    if all_verifications_passed:
        final_decision = "approved"
        compliance_status = "compliant"
        final_kyc_status = "approved"
    else:
        final_decision = "rejected"
        compliance_status = "non_compliant"
        final_kyc_status = "rejected"
    
    # EDD compliance assessment result
    compliance_assessment = {
        "customer_id": customer_id,
        "edd_decision": final_decision,
        "edd_completed": True,
        "assessment_timestamp": datetime.now().isoformat(),
        "verification_summary": {
            "document_collection": "completed",
            "kyc_verification": edd_kyc.get("verification_status", "unknown"),
            "source_verification": edd_source.get("verification_status", "unknown")
        },
        "final_recommendation": f"EDD process completed - customer {final_decision} for account opening",
        "compliance_notes": f"Enhanced Due Diligence process completed. All verification stages passed. Customer approved for enhanced monitoring tier."
    }
    
    # Final customer data update
    updated_customer_data = {
        **customer_data,
        "kyc_status": final_kyc_status,
        "compliance_status": compliance_status,
        "edd_completed": True,
        "compliance_notes": compliance_assessment["compliance_notes"]
    }
    
    logger.info(f"✅ EDD compliance assessment complete for {customer_id}: {final_decision}")
    logger.info("⚖️ EDD COMPLIANCE ASSESSMENT WORKER COMPLETED")
    logger.info("=" * 60)
    
    # Save EDD policies used for frontend display
    edd_policies_for_frontend = [
        {
            "title": "Enhanced Due Diligence Requirements",
            "relevance_score": 0.95,
            "source": "EDD Policy Framework",
            "content_preview": "Enhanced verification standards for higher-risk customers including additional documentation, enhanced screening, and source verification..."
        },
        {
            "title": "High-Risk Customer Assessment Procedures", 
            "relevance_score": 0.90,
            "source": "Risk Management Policy",
            "content_preview": "Assessment procedures for customers requiring enhanced due diligence based on risk factors, jurisdiction, and customer profile..."
        }
    ]
    
    return {
        "edd_compliance_assessment": compliance_assessment,
        "customer_data": updated_customer_data,
        "edd_policies_used": edd_policies_for_frontend,  # Save EDD policies for frontend
        "workflow_step": 5,  # EDD workflow complete
        "messages": [HumanMessage(content=f"EDD compliance assessment completed: Customer {final_decision}")]
    }

# ==================== EDD SUPERVISOR ====================

async def edd_supervisor_node(state: EDDState) -> Dict[str, Any]:
    """EDD supervisor that routes enhanced due diligence work to specialist workers"""
    logger.info("=" * 60)
    logger.info("📋 EDD SUPERVISOR NODE STARTING")
    logger.info("=" * 60)
    
    # DEBUG: Complete state analysis
    logger.info("🔍 EDD SUPERVISOR - RECEIVED STATE ANALYSIS:")
    logger.info(f"📊 State Keys: {list(state.keys())}")
    logger.info(f"📊 State Size: {len(state)} total keys")
    
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    request_type = state.get("request_type", "edd_required")
    
    # Get EDD worker results
    edd_documents = state.get("edd_document_collection")
    edd_kyc = state.get("edd_kyc_verification")
    edd_source = state.get("edd_source_verification")
    edd_assessment = state.get("edd_compliance_assessment")
    
    # Create LLM for EDD supervisor decisions
    llm = get_supervisor_llm(tools=[handoff_to_edd_worker])
    
    # Build context for EDD supervisor decision
    context = f"""
    Customer: {customer_id} ({customer_data.get('first_name', '')} {customer_data.get('last_name', '')})
    Request Type: {request_type}
    Risk Level: {customer_data.get('compliance_risk_level', 'unknown')}
    
    Current EDD Workflow State:
    - Document Collection: {'Completed' if edd_documents else 'Not Started'}
    - KYC Re-verification: {'Completed' if edd_kyc else 'Not Started'}
    - Source Verification: {'Completed' if edd_source else 'Not Started'}
    - Compliance Assessment: {'Completed' if edd_assessment else 'Not Started'}
    
    EDD Document Collection: {edd_documents if edd_documents else 'None'}
    EDD KYC Verification: {edd_kyc if edd_kyc else 'None'}
    EDD Source Verification: {edd_source if edd_source else 'None'}
    EDD Compliance Assessment: {edd_assessment if edd_assessment else 'None'}
    """
    
    # Determine EDD workflow routing
    task_status = "processing"  # Default status
    
    if not edd_documents:
        # Route to EDD document collection
        logger.info("📄 Routing to EDD document collection worker")
    elif not edd_kyc:
        # Route to EDD KYC re-verification
        logger.info("🔍 Routing to EDD KYC re-verification worker")
    elif not edd_source:
        # Route to EDD source verification
        logger.info("💰 Routing to EDD source verification worker")
    elif not edd_assessment:
        # Route to EDD compliance assessment
        logger.info("⚖️ Routing to EDD compliance assessment worker")
    else:
        # All EDD stages complete
        task_status = "task_complete"
        logger.info("✅ EDD WORKFLOW COMPLETE - All enhanced due diligence stages completed")
    
    # Create supervisor prompt
    system_msg = """You are an ENHANCED DUE DILIGENCE (EDD) SUPERVISOR. Your role is to:
1. DELEGATE EDD tasks to specialist workers (never do the work yourself)
2. MONITOR completion status of all EDD workflow stages
3. DETERMINE EDD workflow completion

AVAILABLE EDD WORKERS:
- edd_document_collection_worker: Request additional documents for enhanced verification
- edd_third_party_kyc_worker: Re-verify all KYC fields with enhanced standards
- edd_source_verification_worker: Enhanced source of wealth/funds verification
- edd_compliance_assessment_worker: Final EDD approval/rejection decision

DELEGATION RULES:
• Route to ONE worker at a time using handoff_to_edd_worker tool
• Documents → KYC → Source → Assessment (sequential order)
• Only proceed when previous stage shows "Completed"

COMPLETION DETECTION:
When ALL four EDD stages show "Completed" status, check the final assessment result:

📋 EDD WORKFLOW COMPLETE:
- All stages completed → Response: "EDD_SUPERVISOR TASK COMPLETE"
- Do NOT use any tools

CRITICAL: When all EDD stages are complete, DO NOT route to more workers. Just respond with completion message.

You are an EDD SUPERVISOR - delegate tasks and monitor completion. Do not perform worker tasks yourself."""
    
    human_msg = f"""Current EDD workflow state:

{context}

EDD SUPERVISOR DECISION REQUIRED:
- If EDD stage incomplete: Route to appropriate EDD worker
- If all EDD stages complete: EDD TASK COMPLETE"""
    
    messages = [
        SystemMessage(content=system_msg),
        HumanMessage(content=human_msg)
    ]
    
    logger.info("💬 EDD Supervisor Analysis:")
    logger.info(f"📊 {context}")
    
    response = await llm.ainvoke(messages)
    logger.info("🧠 EDD Supervisor made routing decision")
    logger.info(f"💬 LLM Response: {response}")
    
    # Log tool calls if present
    if hasattr(response, 'tool_calls') and response.tool_calls:
        for tool_call in response.tool_calls:
            logger.info(f"🔧 Tool Call: {tool_call['name']} with args: {tool_call['args']}")
    
    logger.info("📋 EDD SUPERVISOR NODE COMPLETED")
    logger.info("=" * 60)
    
    logger.info(f"🔄 EDD Supervisor returning state updates:")
    logger.info(f"   edd_supervisor_task_status: {task_status}")
    logger.info(f"   messages: {len([response])} message(s)")
    logger.info(f"   tool_calls in response: {len(response.tool_calls) if hasattr(response, 'tool_calls') and response.tool_calls else 0}")
    
    return {
        "edd_supervisor_task_status": task_status,
        "messages": [response]
    }

# ==================== EDD SUPERVISOR CLASS ====================

class SimpleEDDSupervisor:
    """Simple EDD supervisor following the same pattern as SimpleOnboardingSupervisor"""
    
    @staticmethod
    def create_compiled_subgraph():
        """Create compiled EDD subgraph for integration with master workflow"""
        
        # Create EDD workflow graph
        edd_graph = StateGraph(EDDState)
        
        # Add EDD supervisor node
        edd_graph.add_node("edd_supervisor", edd_supervisor_node)
        
        # Add EDD worker nodes
        edd_graph.add_node("edd_document_collection_worker", edd_document_collection_worker)
        edd_graph.add_node("edd_third_party_kyc_worker", edd_third_party_kyc_worker)
        edd_graph.add_node("edd_source_verification_worker", edd_source_verification_worker)
        edd_graph.add_node("edd_compliance_assessment_worker", edd_compliance_assessment_worker)
        
        # Add supervisor tools node for LLM routing
        supervisor_tools = ToolNode([handoff_to_edd_worker])
        edd_graph.add_node("edd_supervisor_tools", supervisor_tools)
        
        # Set entry point
        edd_graph.set_entry_point("edd_supervisor")
        
        # EDD supervisor routing
        edd_graph.add_conditional_edges(
            "edd_supervisor",
            tools_condition,
            {"tools": "edd_supervisor_tools", END: END}
        )
        
        # Worker return paths back to supervisor
        edd_graph.add_edge("edd_document_collection_worker", "edd_supervisor")
        edd_graph.add_edge("edd_third_party_kyc_worker", "edd_supervisor")
        edd_graph.add_edge("edd_source_verification_worker", "edd_supervisor")
        edd_graph.add_edge("edd_compliance_assessment_worker", "edd_supervisor")
        
        # NOTE: No hardcoded edges TO workers - Command pattern handles all routing
        # The handoff_to_edd_worker tool returns Command(goto=worker_name) for dynamic routing
        
        return edd_graph.compile()

# ==================== TESTING ====================

async def test_edd_workflow():
    """Test EDD workflow with sample customer data"""
    
    sample_customer = {
        "id": "edd-test-001",
        "customer_number": "EDD001",
        "customer_type": "individual",
        "first_name": "John",
        "last_name": "Smith", 
        "email": "john.smith@test.com",
        "compliance_risk_level": "high",
        "kyc_status": "approved",
        "edd_completed": False
    }
    
    # Create test state
    test_state = {
        "customer_id": "EDD001",
        "customer_data": sample_customer,
        "request_type": "edd_required",
        "messages": [],
        "correspondence_log": [],
        "workflow_step": 1,
        "edd_supervisor_task_status": "processing"
    }
    
    # Run EDD workflow
    edd_supervisor = SimpleEDDSupervisor()
    compiled_workflow = edd_supervisor.create_compiled_subgraph()
    
    print("🔒 Testing EDD Workflow...")
    result = await compiled_workflow.ainvoke(test_state)
    
    print("=== EDD Test Results ===")
    print(f"EDD Status: {result.get('edd_supervisor_task_status')}")
    print(f"Customer EDD Completed: {result.get('customer_data', {}).get('edd_completed')}")
    print(f"Final KYC Status: {result.get('customer_data', {}).get('kyc_status')}")
    print(f"Correspondence Entries: {len(result.get('correspondence_log', []))}")
    
    return result

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_edd_workflow())