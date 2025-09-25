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
from enum import Enum

# Load environment variables
load_dotenv()

from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from .kyc_search_tools import search_compliance_policies, search_compliance_policies_expanded
# Use centralized search tools from kyc_search_tools.py
from services.kyc.corporate_individual_processor import CorporateIndividualProcessor
from pydantic import BaseModel, Field
from enum import Enum
from utils.llm_models import get_supervisor_llm, get_worker_llm
from langgraph.graph import StateGraph, END
# InjectedToolCallId not available in current LangGraph version
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.graph.message import add_messages
from langgraph.types import Command, Send

# Configure logging to show all messages
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# ==================== SUMSUB RESPONSE MODELS ====================

class VerificationStatus(str, Enum):
    """Sumsub verification status options"""
    APPROVED = "approved"
    PENDING = "pending"
    REJECTED = "rejected"
    ON_REVIEW = "onReview"

class DocumentType(str, Enum):
    """Document types for verification"""
    PASSPORT = "PASSPORT"
    ID_CARD = "ID_CARD"
    DRIVERS_LICENSE = "DRIVERS_LICENSE"
    PROOF_OF_ADDRESS = "PROOF_OF_ADDRESS"
    # Corporate document types
    BUSINESS_REGISTRATION = "BUSINESS_REGISTRATION"
    CERTIFICATE_OF_INCORPORATION = "CERTIFICATE_OF_INCORPORATION"
    MEMORANDUM_AND_ARTICLES = "MEMORANDUM_AND_ARTICLES"
    CERTIFICATE_OF_INCUMBENCY = "CERTIFICATE_OF_INCUMBENCY"
    ORGANIZATION_CHART = "ORGANIZATION_CHART"
    DIRECTORS_SHAREHOLDERS_LIST = "DIRECTORS_SHAREHOLDERS_LIST"
    SHAREHOLDER_PASSPORT = "SHAREHOLDER_PASSPORT"
    PRIMARY_CONTACT_PASSPORT = "PRIMARY_CONTACT_PASSPORT"

class DocumentCheck(BaseModel):
    """Individual document verification check"""
    document_type: DocumentType = Field(description="Type of document verified")
    status: VerificationStatus = Field(description="Verification status of this document")
    confidence_score: float = Field(description="Confidence score from 0.0 to 1.0")
    issues: List[str] = Field(default=[], description="Any issues found with the document")

class SumsubVerificationResponse(BaseModel):
    """Structured Sumsub API response simulation"""
    applicant_id: str = Field(description="Unique Sumsub applicant ID")
    verification_status: VerificationStatus = Field(description="Overall verification status")
    confidence_score: float = Field(description="Overall confidence score from 0.0 to 1.0")
    document_checks: List[DocumentCheck] = Field(description="Individual document verification results")
    risk_score: int = Field(description="Risk assessment score from 1-100")
    processing_time_seconds: int = Field(description="Time taken for verification")
    additional_notes: str = Field(description="Additional verification notes")
    recommendation: str = Field(description="Recommendation for next steps")

class OnboardingSupervisorDecision(BaseModel):
    """Structured decision from onboarding supervisor"""
    workflow_status: str = Field(description="Current workflow status: 'processing' or 'completed'")
    next_action: str = Field(description="Next action needed: worker name or 'complete'")
    reasoning: str = Field(description="Explanation of the decision")
    completion_message: Optional[str] = Field(description="Completion message if workflow is done")

# ==================== STATE SCHEMA ====================

class OnboardingState(TypedDict):
    """Simple state for onboarding workflow"""
    
    # Shared with parent graph
    messages: Annotated[List[BaseMessage], add_messages]
    
    # Onboarding-specific
    customer_id: str
    customer_data: Dict[str, Any]
    request_type: str  # 'onboarding', 'monitoring', 'investigation' - passed from master state
    workflow_step: int
    assessment_result: Optional[Dict[str, Any]]
    sumsub_verification: Optional[Dict[str, Any]]
    risk_evaluation: Optional[Dict[str, Any]]
    onboarding_policies_used: Optional[List[Dict[str, Any]]]  # Policies from risk assessment
    
    # Correspondence tracking - shared key for all supervisor levels
    correspondence_log: Annotated[List[Dict[str, Any]], operator.add]
    
    # Supervisor task status tracking
    onboarding_supervisor_task_status: str  # 'processing', 'task_complete', 'failed'

# ==================== TOOLS ====================

@tool
def handoff_to_worker(
    worker_name: str,
    task_description: str
) -> Command[str]:
    """Handoff task to worker node"""
    return Command(
        goto=worker_name
    )

# Import the shared search tools and add them to our tools for ToolNode access
from .kyc_search_tools import search_compliance_policies, search_compliance_policies_expanded

# ==================== NODES ====================

async def supervisor_node(state: OnboardingState) -> Dict[str, Any]:
    """Intelligent supervisor that uses LLM to decide workflow routing"""
    logger.info("=" * 60)
    logger.info("🎯 SUPERVISOR NODE STARTING")
    logger.info("=" * 60)
    
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    request_type = state.get("request_type", "onboarding")
    assessment_result = state.get("assessment_result")
    sumsub_verification = state.get("sumsub_verification")
    
    # Create LLM for supervisor decisions using Claude 4 Sonnet
    llm = get_supervisor_llm(tools=[handoff_to_worker])
    
    # Build context for supervisor decision
    risk_evaluation = state.get("risk_evaluation")
    context = f"""
    Customer: {customer_id} ({customer_data.get('first_name', '')} {customer_data.get('last_name', '')})
    Request Type: {request_type}
    
    Current Workflow State:
    - Document Collection: {'Completed' if assessment_result else 'Not Started'}
    - KYC Verification: {'Completed' if sumsub_verification else 'Not Started'}
    - Risk Assessment: {'Completed' if risk_evaluation else 'Not Started'}
    
    Document Collection Details: {assessment_result if assessment_result else 'None'}
    KYC Verification Details: {sumsub_verification if sumsub_verification else 'None'}
    Risk Assessment Details: {risk_evaluation if risk_evaluation else 'None'}
    """
    
    # Create supervisor decision prompt
    system_msg = """You are a KYC TRIAGE AND COMPLETION SUPERVISOR. Your role is to:
1. DELEGATE tasks to specialized workers (never do the work yourself)
2. MONITOR completion status of all workflow stages
3. DETERMINE final workflow outcome (COMPLETION or EDD REQUIRED)

AVAILABLE WORKERS:
- document_assessment_worker: Collects required customer documents
- third_party_kyc_worker: Performs identity verification via Sumsub
- risk_evaluation_worker: Conducts comprehensive risk assessment

DELEGATION RULES:
• Route to ONE worker at a time using handoff_to_worker tool
• Documents → KYC → Risk Assessment (sequential order)
• Only proceed when previous stage shows "Completed"

COMPLETION DETECTION:
When ALL three stages show "Completed" status, check the risk_evaluation result:

📋 STANDARD COMPLETION (LOW risk only):
- overall_risk_level = "LOW" → Response: "ONBOARDING_SUPERVISOR TASK COMPLETE"
- Do NOT use any tools

📋 EDD REQUIRED (MEDIUM/HIGH risk):
- overall_risk_level = "MEDIUM" OR "HIGH" → Response: "ONBOARDING_SUPERVISOR EDD REQUIRED"
- Do NOT use any tools

CRITICAL: MEDIUM and HIGH risk customers require enhanced due diligence. Only LOW risk customers get standard completion.

You are a SUPERVISOR - delegate tasks and monitor completion. Do not perform worker tasks yourself."""
    
    human_msg = f"""Current workflow state:

{context}

SUPERVISOR DECISION REQUIRED:
- If stage incomplete: Route to appropriate worker
- If all complete + low risk: TASK COMPLETE  
- If all complete + medium/high risk: EDD REQUIRED"""
    
    messages = [
        SystemMessage(content=system_msg),
        HumanMessage(content=human_msg)
    ]
    
    # Log the supervisor context and messages
    logger.info("💬 Supervisor Analysis Context:")
    logger.info(f"📊 {context}")
    logger.info(f"💭 Human Message: {human_msg}")
    logger.info(f"🤖 System Instructions: {system_msg[:100]}...")
    
    response = await llm.ainvoke(messages)
    logger.info("🧠 Supervisor made routing decision")
    logger.info(f"💬 LLM Response: {response}")
    
    # Log tool calls if present
    if hasattr(response, 'tool_calls') and response.tool_calls:
        for tool_call in response.tool_calls:
            logger.info(f"🔧 Tool Call: {tool_call['name']} with args: {tool_call['args']}")
    
    # DETERMINISTIC WORKFLOW ROUTING - Check stage completion status
    task_status = "processing"  # Default status
    updated_request_type = request_type  # Default to current request type
    
    # Check completion status based on new worker behavior - handle all document collection states
    collection_status = assessment_result.get("collection_status") if assessment_result else None
    documents_requested = collection_status in ["documents_requested", "documents_partial", "documents_received_complete"]
    
    # Debug KYC completion check
    logger.info(f"🔍 DEBUG: sumsub_verification exists: {sumsub_verification is not None}")
    if sumsub_verification:
        logger.info(f"🔍 DEBUG: sumsub_verification keys: {list(sumsub_verification.keys())}")
        logger.info(f"🔍 DEBUG: verification_status value: {sumsub_verification.get('verification_status')}")
        logger.info(f"🔍 DEBUG: verification_status type: {type(sumsub_verification.get('verification_status'))}")
    
    # Handle enum verification_status properly - check both enum object and string value
    verification_status_raw = sumsub_verification.get("verification_status") if sumsub_verification else None
    verification_status_str = None
    if verification_status_raw:
        if hasattr(verification_status_raw, 'value'):
            verification_status_str = verification_status_raw.value  # Extract string from enum
        else:
            verification_status_str = str(verification_status_raw)
    
    kyc_completed = sumsub_verification and verification_status_str in ["approved", "rejected", "onReview"]
    logger.info(f"🔍 DEBUG: verification_status_str: {verification_status_str}")
    logger.info(f"🔍 DEBUG: checking against: ['approved', 'rejected', 'onReview']")
    logger.info(f"🔍 DEBUG: kyc_completed result: {kyc_completed}")
    
    risk_assessed = risk_evaluation and risk_evaluation.get("overall_risk_level") in ["LOW", "MEDIUM", "HIGH"]
    
    # Determine workflow stage and routing
    if not documents_requested:
        # Route to document assessment worker
        logger.info("📄 Routing to document assessment worker - documents not requested yet")
    elif not kyc_completed:
        # Route to KYC verification worker  
        logger.info("🔍 Routing to KYC verification worker - verification not completed")
    elif not risk_assessed:
        # Route to risk evaluation worker
        logger.info("⚖️ Routing to risk evaluation worker - risk assessment not completed")
    else:
        # All stages complete - determine final outcome
        risk_level = risk_evaluation.get("overall_risk_level", "UNKNOWN") if risk_evaluation else "UNKNOWN"
        # Ensure risk_level is never None
        if risk_level is None:
            risk_level = "UNKNOWN"
        
        if risk_level == "LOW":
            task_status = "task_complete"
            # Keep original request_type (standard onboarding complete)
            logger.info(f"✅ LOW RISK CUSTOMER - STANDARD ONBOARDING COMPLETE")
            logger.info(f"   🎯 Risk Level: {risk_level}")
            logger.info(f"   📋 Recommendation: {risk_evaluation.get('recommendation', 'N/A')}")
            
            # Update customer data to mark KYC as approved for LOW risk customers
            updated_customer_data = {
                **customer_data,
                "kyc_status": "approved",
                "compliance_status": "compliant",
                "identity_verified": True,  # Mark identity as verified
                "address_verified": True,   # Mark address as verified
                "source_verification_status": "verified",  # Mark source verification complete
                "sanctions_screened": True,  # Mark sanctions screening complete
                "watchlist_screened": True,  # Mark watchlist screening complete
                "compliance_notes": f"Standard KYC onboarding approved successfully. Risk Level: {risk_level}. All verification stages passed. Completion timestamp: {datetime.now().isoformat()}"
            }
            logger.info(f"📝 CustomerData updated: kyc_status → approved, compliance_status → compliant")
            logger.info(f"📝 Verification flags updated: identity_verified → True, address_verified → True")
            logger.info(f"📝 Screening completed: sanctions_screened → True, watchlist_screened → True")
            
        elif risk_level in ["MEDIUM", "HIGH"]:
            task_status = "task_complete"
            updated_request_type = "edd_required"
            logger.info(f"📋 {risk_level} RISK CUSTOMER - EDD REQUIRED")
            logger.info(f"   🎯 Risk Level: {risk_level}")
            logger.info(f"   📋 Risk Factors: {risk_evaluation.get('risk_factors', [])}")
            logger.info(f"   🔄 Routing to EDD Supervisor for enhanced due diligence")
            
            # Keep customer data as-is - EDD supervisor will handle final completion
            updated_customer_data = customer_data
            
        else:
            logger.warning(f"⚠️ UNKNOWN RISK LEVEL: {risk_level} - defaulting to EDD")
            task_status = "task_complete"
            updated_request_type = "edd_required"
            updated_customer_data = customer_data
    
    # The LLM response should contain tool calls that will be handled by the supervisor_tools node
    # The handoff_to_worker tool will return a Command that routes to the appropriate worker
    logger.info("🎯 SUPERVISOR NODE COMPLETED - Response returned")
    logger.info("=" * 60)
    return {
        "onboarding_supervisor_task_status": task_status,
        "request_type": updated_request_type,
        "workflow_step": 3 if task_status == "task_complete" else 2,  # Indicate completion
        "assessment_result": assessment_result,  # Include worker results
        "sumsub_verification": sumsub_verification,
        "risk_evaluation": risk_evaluation,
        "onboarding_policies_used": state.get("onboarding_policies_used"),  # Pass policies to master
        "customer_data": updated_customer_data if task_status == "task_complete" else customer_data,  # Return updated customer data when complete
        "messages": [response]
    }

async def document_assessment_worker(state: OnboardingState) -> Dict[str, Any]:
    """Document collection worker - contacts customer for required documents"""
    logger.info("=" * 60)
    logger.info("📄 DOCUMENT COLLECTION WORKER STARTING")
    logger.info("=" * 60)
    
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    
    customer_email = customer_data.get("email") or "unknown@example.com"
    first_name = customer_data.get('first_name') or ''
    last_name = customer_data.get('last_name') or ''
    customer_name = f"{first_name} {last_name}".strip()
    customer_type = customer_data.get("customer_type") or "individual"
    customer_country = customer_data.get("country") or "GBR"
    
    # Check if we have tool results from a previous policy search
    messages = state.get("messages", [])
    tool_results = []
    my_tool_call_ids = set()
    
    # First, find any tool calls this worker made in recent messages
    for msg in reversed(messages):
        if hasattr(msg, 'tool_calls') and msg.tool_calls:
            for tool_call in msg.tool_calls:
                if tool_call.get('name') == 'search_compliance_policies':
                    my_tool_call_ids.add(tool_call.get('id'))
                    logger.info(f"🔧 Found my tool call ID: {tool_call.get('id')}")
            break
    
    # Now look for ToolMessage results that match our tool call IDs
    if my_tool_call_ids:
        for msg in reversed(messages):
            if hasattr(msg, 'tool_call_id') and msg.tool_call_id in my_tool_call_ids:
                tool_results.append(msg.content)
                logger.info(f"🔧 Found matching ToolMessage for call ID: {msg.tool_call_id}")
    
    if tool_results:
        logger.info("🔧 Found tool search results - processing policy-based document requirements")
        logger.info(f"🔧 Tool results: {tool_results[0][:200]}...")
        
        # Parse the policy search results properly
        try:
            import json
            search_result = json.loads(tool_results[0])
            
            if search_result.get('success') and search_result.get('found_policies') > 0:
                policies = search_result.get('policies', [])
                logger.info(f"🔧 Processing {len(policies)} found policies")
                
                # Extract document requirements from policy content
                required_documents = []
                policy_sources = []
                
                for policy in policies:
                    title = policy.get('title', '') or ''
                    content = policy.get('content_excerpt', '') or ''  # Ensure content is never None
                    policy_sources.append(f"{title} (Score: {policy.get('relevance_score', 0)})")

                    # Look for document requirements in policy content
                    content_lower = content.lower()
                    if 'passport' in content_lower or 'photo id' in content_lower:
                        if 'Government-issued photo ID (passport/driving licence)' not in required_documents:
                            required_documents.append('Government-issued photo ID (passport/driving licence)')
                    
                    if 'utility bill' in content_lower or 'proof of address' in content_lower:
                        if 'Proof of address (utility bill/bank statement)' not in required_documents:
                            required_documents.append('Proof of address (utility bill/bank statement)')
                    
                    if 'bank statement' in content_lower:
                        if 'Bank statement' not in required_documents:
                            required_documents.append('Bank statement')
                            
                    if 'birth certificate' in content_lower:
                        if 'Birth certificate' not in required_documents:
                            required_documents.append('Birth certificate')
                
                # Fallback to standard documents if none found in policies
                if not required_documents:
                    if customer_type == 'corporate':
                        required_documents = [
                            "Business Registration Certificate",
                            "Certificate of Incorporation",
                            "Memorandum and Articles of Association",
                            "Certificate of Incumbency / Good Standing",
                            "Company organization chart",
                            "List/Register of Directors and Shareholders or Statutory filing documents (such as Annual Return) showing all the current Directors and Shareholders",
                            "Copy of valid passport for all Shareholders with a greater than 5% stake",
                            "Copy of valid passport of Primary Contact Person"
                        ]
                    else:
                        required_documents = ["Government-issued photo ID (passport/driving licence)", "Proof of address (utility bill/bank statement)"]
                
                policy_basis = f"Requirements based on {len(policies)} compliance policies: {'; '.join(policy_sources[:2])}"
                logger.info(f"🔧 Extracted document requirements from policies: {required_documents}")
                
            else:
                # No policies found - use fallback
                if customer_type == 'corporate':
                    required_documents = [
                        "Business Registration Certificate",
                        "Certificate of Incorporation",
                        "Memorandum and Articles of Association",
                        "Certificate of Incumbency / Good Standing",
                        "Company organization chart",
                        "List/Register of Directors and Shareholders or Statutory filing documents (such as Annual Return) showing all the current Directors and Shareholders",
                        "Copy of valid passport for all Shareholders with a greater than 5% stake",
                        "Copy of valid passport of Primary Contact Person"
                    ]
                else:
                    required_documents = ["Government-issued photo ID (passport/driving licence)", "Proof of address (utility bill/bank statement)"]
                policy_basis = f"Fallback requirements - no policies found for {customer_type} customer in {customer_country}"
                logger.warning("🔧 No policies found in search results, using fallback requirements")
                
        except Exception as e:
            logger.error(f"🔧 Failed to parse policy search results: {e}")
            raise  # Let the error propagate during debugging
    else:
        logger.info("🔍 No tool results found - making policy search tool call")
        
        # Create LLM with policy search tool for intelligent document requirement determination
        llm = get_worker_llm().bind_tools([search_compliance_policies])
        
        # Use LLM to intelligently determine document requirements
        doc_requirements_prompt = f"""You are a KYC document collection specialist. Determine the required documents for this customer.

Customer Information:
- Name: {customer_name}
- Type: {customer_type}
- Country: {customer_country}
- Email: {customer_email}

Use the search_compliance_policies tool to find the specific document requirements for this customer type and jurisdiction.

Based on the policy search results, determine:
1. What documents are required
2. Any jurisdiction-specific requirements  
3. Any customer-type specific requirements

Then provide a structured response with the document collection plan."""

        logger.info("🤖 Invoking LLM for document requirements analysis...")
        llm_response = await llm.ainvoke([HumanMessage(content=doc_requirements_prompt)])
        
        logger.info(f"🧠 LLM Document Requirements Response: {llm_response.content if hasattr(llm_response, 'content') else 'No content'}")
        
        # Check if LLM made tool calls - if so, return and let ToolNode handle them
        if hasattr(llm_response, 'tool_calls') and llm_response.tool_calls:
            logger.info(f"🔧 LLM made {len(llm_response.tool_calls)} tool call(s) - returning for ToolNode processing")
            for i, tool_call in enumerate(llm_response.tool_calls):
                logger.info(f"🔧 Tool Call #{i+1}: {tool_call.get('name', 'unknown')} with args: {tool_call.get('args', {})}")

            return {
                "messages": [llm_response]
            }

        # NO FALLBACKS - Force policy search if LLM didn't make tool calls
        logger.error(f"❌ LLM failed to search compliance policies for document requirements")
        logger.error(f"❌ System requires policy-based requirements from Elasticsearch - no fallbacks allowed")

        # Force a policy search tool call
        forced_search_call = {
            "name": "search_compliance_policies",
            "args": {
                "query": f"{customer_type} customer document requirements {customer_country} KYC onboarding"
            }
        }

        logger.info(f"🔧 Forcing policy search: {forced_search_call}")

        return {
            "messages": [HumanMessage(content="Forced policy search for document requirements", additional_kwargs={
                "tool_calls": [forced_search_call]
            })]
        }
    
    logger.info(f"📋 Final required documents: {required_documents}")
    logger.info(f"📧 [PLACEHOLDER] Sending document request email to {customer_email}")
    
    # Enhanced email request 
    email_request = {
        "to": customer_email,
        "subject": "KYC Document Collection - Action Required",
        "template": "kyc_document_request",
        "variables": {
            "customer_name": customer_name,
            "required_documents": required_documents,
            "policy_basis": policy_basis
        }
    }
    
    # Check if documents were already provided during registration
    received_documents = []
    documents_received_info = customer_data.get('documents_received', {})
    document_verification_status = customer_data.get('document_verification_status', {})

    if documents_received_info:
        logger.info(f"📄 Documents already received during registration: {list(documents_received_info.keys())}")
        for doc_type, doc_info in documents_received_info.items():
            # Map frontend document types to KYC document types
            kyc_doc_type_mapping = {
                'proof_of_name': 'IDENTITY_DOCUMENT',
                'proof_of_address': 'PROOF_OF_ADDRESS',
                'pdf_form': 'APPLICATION_FORM'
            }
            kyc_doc_type = kyc_doc_type_mapping.get(doc_type, doc_type.upper())

            received_documents.append({
                'document_type': kyc_doc_type,
                'filename': doc_info.get('filename'),
                'content_type': doc_info.get('content_type'),
                'received_timestamp': datetime.now().isoformat(),
                'status': 'received_pending_verification'
            })

    # Determine missing documents
    required_doc_types = set(required_documents)
    received_doc_types = {doc['document_type'] for doc in received_documents}
    missing_documents = list(required_doc_types - received_doc_types)

    # Document collection status logic
    if received_documents and not missing_documents:
        collection_status = "documents_received_complete"
        ready_for_verification = True
        email_needed = False
        logger.info(f"✅ All required documents already received: {received_doc_types}")
    elif received_documents and missing_documents:
        collection_status = "documents_partial"
        ready_for_verification = False
        email_needed = True
        logger.info(f"⚠️ Partial documents received. Missing: {missing_documents}")
    else:
        collection_status = "documents_requested"
        ready_for_verification = False
        email_needed = True
        logger.info(f"📧 No documents received yet. Requesting: {required_documents}")

    # Create correspondence log based on email status
    correspondence_log = []
    if email_needed and missing_documents:
        correspondence_entry = {
            "timestamp": datetime.now().isoformat(),
            "direction": "outbound",
            "type": "email",
            "from": "system@bullion.com",
            "to": customer_email,
            "subject": email_request['subject'],
            "template": email_request['template'],
            "content": f"Missing document request for KYC verification: {', '.join(missing_documents)}",
            "status": "sent",
            "customer_id": customer_id,
            "workflow_stage": "document_collection",
            "agent": "document_assessment_worker"
        }
        correspondence_log.append(correspondence_entry)
        logger.info(f"📧 [PLACEHOLDER] Email sent for missing documents: {email_request['subject']}")
    else:
        logger.info(f"✅ No email needed - all required documents already received")

    # Document request process
    collection_result = {
        "customer_id": customer_id,
        "collection_status": collection_status,
        "requested_documents": required_documents,
        "received_documents": received_documents,
        "missing_documents": missing_documents,
        "request_timestamp": datetime.now().isoformat(),
        "email_sent": email_needed,
        "email_details": email_request if email_needed else None,
        "ready_for_verification": ready_for_verification,
        "policy_search_used": len(tool_results) > 0,
        "notes": f"Document requirements determined using {'policy-based' if tool_results else 'fallback'} requirements. {len(received_documents)} documents received, {len(missing_documents)} missing."
    }
    
    logger.info(f"✅ Document request complete for {customer_id}: {len(collection_result['requested_documents'])} documents requested")
    logger.info("📄 DOCUMENT COLLECTION WORKER COMPLETED")
    logger.info("=" * 60)
    
    # Update customer data with new KYC status and compliance notes
    kyc_status = "documents_received" if ready_for_verification else "documents_requested"
    compliance_notes = f"Document requirements determined based on {policy_basis}. "

    if ready_for_verification:
        compliance_notes += f"All required documents received: {', '.join([doc['document_type'] for doc in received_documents])}"
    elif missing_documents:
        compliance_notes += f"Missing documents: {', '.join(missing_documents)}. Email sent to {customer_email}"
    else:
        compliance_notes += f"Requested documents: {', '.join(required_documents)}. Email sent to {customer_email}"

    updated_customer_data = {
        **customer_data,
        "kyc_status": kyc_status,
        "compliance_notes": compliance_notes,
        "document_verification_status": document_verification_status
    }

    # Message content based on document status
    if ready_for_verification:
        message_content = f"Document collection completed: All {len(received_documents)} required documents received and ready for verification"
    elif missing_documents:
        message_content = f"Document collection partial: {len(received_documents)} received, {len(missing_documents)} missing documents requested via email"
    else:
        message_content = f"Document request completed: {len(collection_result['requested_documents'])} documents requested from customer via email"

    return {
        "assessment_result": collection_result,
        "correspondence_log": correspondence_log,
        "customer_data": updated_customer_data,
        "messages": [HumanMessage(content=message_content)]
    }

async def third_party_kyc_worker(state: OnboardingState) -> Dict[str, Any]:
    """Sumsub KYC verification worker - performs comprehensive identity verification"""
    logger.info("=" * 60)
    logger.info("🔍 SUMSUB KYC VERIFICATION WORKER STARTING")
    logger.info("=" * 60)
    
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    document_collection = state.get("assessment_result", {})
    
    # Check document collection status
    collection_status = document_collection.get("collection_status")
    received_documents = document_collection.get("received_documents", [])
    ready_for_verification = document_collection.get("ready_for_verification", False)

    # Handle different document collection scenarios
    if collection_status == "documents_received_complete" and ready_for_verification:
        logger.info(f"✅ All required documents received - proceeding with verification")
        docs_to_verify = received_documents
    elif collection_status in ["documents_requested", "documents_partial"]:
        # Simulate that missing documents were provided (legacy behavior)
        requested_docs = document_collection.get("requested_documents", [])
        missing_docs = document_collection.get("missing_documents", requested_docs)
        logger.info(f"📋 Simulating customer provided missing documents: {missing_docs}")

        # Create simulated documents for verification
        docs_to_verify = received_documents + [
            {
                'document_type': doc_type,
                'filename': f'simulated_{doc_type.lower()}.pdf',
                'content_type': 'application/pdf',
                'received_timestamp': datetime.now().isoformat(),
                'status': 'received_for_verification'
            }
            for doc_type in missing_docs
        ]
    else:
        logger.warning("⚠️ Documents not ready for verification")
        return {
            "sumsub_verification": {"error": "Documents not ready for verification"},
            "messages": [HumanMessage(content="Cannot proceed with KYC verification - documents not ready")]
        }

    logger.info(f"🔍 Verifying {len(docs_to_verify)} documents: {[doc['document_type'] for doc in docs_to_verify]}")
    
    # Create LLM for structured output
    llm = get_worker_llm().with_structured_output(SumsubVerificationResponse)
    
    # Create prompt for comprehensive Sumsub KYC verification
    documents_info = []
    for doc in docs_to_verify:
        documents_info.append({
            'type': doc['document_type'],
            'filename': doc['filename'],
            'received': doc['received_timestamp'],
            'status': doc.get('status', 'received')
        })

    prompt = f"""
    You are simulating a comprehensive Sumsub KYC verification API response.

    Customer Information:
    - ID: {customer_id}
    - Name: {(customer_data.get('first_name') or '')} {(customer_data.get('last_name') or '')}
    - Email: {customer_data.get('email') or ''}
    - Date of Birth: {customer_data.get('date_of_birth') or 'Not provided'}
    - Nationality: {customer_data.get('nationality') or 'Not provided'}

    Document Verification Details:
    - Collection Status: {collection_status}
    - Documents to Verify: {documents_info}
    - Total Documents: {len(docs_to_verify)}

    SIMULATION REQUIREMENTS:
    - This is a SUCCESSFUL KYC verification simulation for documents that were ACTUALLY RECEIVED
    - Customer has provided required documents and passed verification
    - Identity verification: APPROVED
    - Address verification: APPROVED
    - Document authenticity: VERIFIED
    - Biometric checks: PASSED
    - Risk assessment: ACCEPTABLE

    Generate a SUCCESSFUL Sumsub verification response showing:
    1. verification_status: APPROVED
    2. High confidence score (0.85-0.95)
    3. Successful document checks for each document type provided
    4. Low-medium risk score (20-60)
    5. Positive recommendation for account approval
    6. Document checks should reflect the ACTUAL documents received: {[doc['document_type'] for doc in docs_to_verify]}

    The response should acknowledge that documents were received during registration and successfully verified.
    """
    
    # Log the prompt being sent to LLM
    logger.info("💬 Sending prompt to Sumsub LLM:")
    logger.info(f"📝 Prompt: {prompt[:200]}...")
    
    # Get structured response from LLM
    sumsub_response = await llm.ainvoke(prompt)
    
    logger.info(f"🔍 Sumsub KYC verification complete for {customer_id}")
    logger.info(f"   Status: {sumsub_response.verification_status}")
    logger.info(f"   Confidence: {sumsub_response.confidence_score}")
    logger.info(f"   Risk Score: {sumsub_response.risk_score}")
    logger.info(f"💬 Full Sumsub Response: {sumsub_response.model_dump()}")
    logger.info("🔍 SUMSUB KYC VERIFICATION WORKER COMPLETED")
    logger.info("=" * 60)
    
    # Update CustomerData based on verification results
    verification_status = sumsub_response.verification_status.value
    verification_passed = verification_status in ["approved", "completed"]
    verification_failed = verification_status in ["rejected", "failed"]
    
    # Determine final KYC status
    if verification_passed:
        final_kyc_status = "approved"
        final_compliance_status = "compliant"
    elif verification_failed:
        final_kyc_status = "rejected"
        final_compliance_status = "non_compliant"
    else:
        final_kyc_status = "under_review"
        final_compliance_status = "under_review"
    
    # Determine if EDD was required/completed (high risk customers)
    edd_required = sumsub_response.risk_score >= 70
    
    # Create document verification status for the verified documents
    document_verification_status = {}
    for doc in docs_to_verify:
        doc_type = doc['document_type']
        # Map to frontend document types for status tracking
        frontend_doc_mapping = {
            'IDENTITY_DOCUMENT': 'proof_of_name',
            'PROOF_OF_ADDRESS': 'proof_of_address',
            'APPLICATION_FORM': 'pdf_form'
        }
        frontend_key = frontend_doc_mapping.get(doc_type, doc_type.lower())

        if verification_passed:
            document_verification_status[frontend_key] = {
                'status': 'verified_approved',
                'sumsub_status': 'APPROVED',
                'verification_timestamp': datetime.now().isoformat(),
                'filename': doc['filename'],
                'confidence_score': sumsub_response.confidence_score
            }
        else:
            document_verification_status[frontend_key] = {
                'status': 'verification_failed',
                'sumsub_status': verification_status,
                'verification_timestamp': datetime.now().isoformat(),
                'filename': doc['filename'],
                'confidence_score': sumsub_response.confidence_score
            }

    # Update customer data with verification results
    updated_customer_data = {
        **customer_data,
        # Standard KYC Process Status updates
        "kyc_status": final_kyc_status,
        "identity_verified": verification_passed,
        "address_verified": verification_passed,  # Assume address verified if identity verified
        "source_verification_status": "verified" if verification_passed else "under_review",
        "is_pep": customer_data.get("is_pep", False),  # Keep existing PEP status
        "sanctions_screened": True,
        "watchlist_screened": True,
        "adverse_media_screened": True,

        # Document verification status
        "document_verification_status": document_verification_status,
        "documents_verified": len(docs_to_verify),
        "verification_provider": "sumsub_simulation",

        # EDD status (basic completion only - detailed EDD fields handled by EDD supervisor)
        "edd_completed": edd_required,

        # Compliance updates
        "compliance_status": final_compliance_status,
        "compliance_risk_level": "high" if edd_required else "low",  # Set based on risk score
        "compliance_notes": f"Third-party KYC verification completed via Sumsub simulation. Status: {verification_status}, Confidence: {sumsub_response.confidence_score:.2f}, Risk Score: {sumsub_response.risk_score}/100. Documents verified: {len(docs_to_verify)} ({', '.join([doc['document_type'] for doc in docs_to_verify])}). {'EDD completed due to high risk score.' if edd_required else 'Standard verification completed.'} Verification timestamp: {datetime.now().isoformat()}"
    }
    
    logger.info(f"📝 CustomerData updates:")
    logger.info(f"   kyc_status: {customer_data.get('kyc_status')} → {final_kyc_status}")
    logger.info(f"   identity_verified: {customer_data.get('identity_verified')} → {verification_passed}")
    logger.info(f"   compliance_status: {customer_data.get('compliance_status')} → {final_compliance_status}")
    logger.info(f"   compliance_risk_level: {customer_data.get('compliance_risk_level')} → {'high' if edd_required else 'low'}")
    logger.info(f"   edd_completed: {customer_data.get('edd_completed')} → {edd_required}")

    # CORPORATE INDIVIDUAL PROCESSING WITH COMPANY_CONTACTS TABLE
    corporate_contacts_summary = {}
    if customer_data.get("customer_type") == "corporate":
        logger.info("🏢 Processing corporate contacts with company_contacts table...")

        try:
            # Import the new company contacts service
            from services.kyc.company_contacts_service import CompanyContactsService
            from services.kyc.kyc_database_service import KYCDatabaseService

            # Initialize database service using same pattern as main.py
            import os
            kyc_db_service = KYCDatabaseService(
                postgres_dsn=os.getenv('POSTGRES_URL', "postgresql://saas_user:devpassword@localhost:5432/saas_agents"),
                elasticsearch_url=os.getenv('ELASTICSEARCH_URL', "http://localhost:9200"),
                neo4j_uri=os.getenv('NEO4J_URI', "bolt://localhost:7687"),
                neo4j_user=os.getenv('NEO4J_USER', "neo4j"),
                neo4j_password=os.getenv('NEO4J_PASSWORD', "devpassword")
            )
            await kyc_db_service.initialize()

            # Initialize company contacts service
            contacts_service = CompanyContactsService(kyc_db_service)

            # Process corporate KYC with company_contacts table
            corporate_processing_result = await contacts_service.process_corporate_kyc_contacts(
                customer_id=customer_id,
                customer_data=customer_data,
                verification_results=sumsub_response.model_dump()
            )

            # Get summary for logging and state
            corporate_contacts_summary = await contacts_service.get_corporate_contacts_summary(customer_id)

            logger.info(f"✅ Corporate contacts processing complete:")
            logger.info(f"   Total contacts created: {corporate_processing_result.get('contacts_created', 0)}")
            logger.info(f"   Total contacts verified: {corporate_processing_result.get('contacts_verified', 0)}")
            logger.info(f"   Corporate risk level: {corporate_processing_result.get('corporate_risk_assessment', {}).get('corporate_risk_level', 'unknown')}")

            # Log contact breakdown
            if corporate_contacts_summary:
                logger.info(f"   UBOs: {corporate_contacts_summary['by_type'].get('ubo', 0)}")
                logger.info(f"   Directors: {corporate_contacts_summary['by_type'].get('director', 0)}")
                logger.info(f"   Shareholders: {corporate_contacts_summary['by_type'].get('shareholder', 0)}")
                logger.info(f"   Operational contacts: {corporate_contacts_summary['by_type'].get('operational_contact', 0)}")
                logger.info(f"   PEPs identified: {corporate_contacts_summary['risk_summary']['peps_identified']}")
                logger.info(f"   EDD required: {corporate_contacts_summary['risk_summary']['edd_required']}")

            # Update customer data with corporate processing results
            updated_customer_data["corporate_contacts_processed"] = True
            updated_customer_data["corporate_contacts_summary"] = corporate_contacts_summary
            updated_customer_data["corporate_risk_assessment"] = corporate_processing_result.get('corporate_risk_assessment', {})

            # Add individual contact details for UI display
            verification_results = corporate_processing_result.get('verification_results', {})
            logger.info(f"📋 Processing {len(verification_results)} individual contacts for UI display")

            # Get full contact records from database to access all fields
            full_contacts = await kyc_db_service.get_company_contacts(customer_id)
            logger.info(f"🔧 Retrieved {len(full_contacts)} full contact records from database")

            individual_contacts_by_type = {
                'directors': [],
                'shareholders': [],
                'ubo': [],
                'operational_contacts': []
            }

            # Process full contact records instead of limited verification_results
            for contact_record in full_contacts:
                contact_type = contact_record.get('contact_type', 'operational_contact')
                contact_name = f"{contact_record.get('first_name', '')} {contact_record.get('last_name', '')}".strip()

                # Get verification results for this contact if available
                verification = {}
                for contact_id, contact_data in verification_results.items():
                    if contact_data.get('name', '').strip() == contact_name.strip():
                        verification = contact_data.get('verification_results', {})
                        break

                logger.info(f"🔧 SUPERVISOR DEBUG: Processing contact_record keys: {list(contact_record.keys())}")
                logger.info(f"🔧 SUPERVISOR DEBUG: nationality from contact_record: {contact_record.get('nationality')}")
                logger.info(f"🔧 SUPERVISOR DEBUG: ownership_percentage from contact_record: {contact_record.get('ownership_percentage')}")

                contact_info = {
                    'name': contact_name,
                    'identity_verified': verification.get('identity_verified', False),
                    'pep_status': verification.get('is_pep', False),
                    'sanctions_status': verification.get('sanctions_check_status', 'pending'),
                    'risk_level': verification.get('individual_risk_level', 'unknown'),
                    'verification_status': verification.get('verification_status', 'pending'),
                    'nationality': contact_record.get('nationality'),
                    'ownership_percentage': contact_record.get('ownership_percentage')
                }

                # Map contact types to UI expected format
                if contact_type == 'director':
                    individual_contacts_by_type['directors'].append(contact_info)
                elif contact_type == 'shareholder':
                    individual_contacts_by_type['shareholders'].append(contact_info)
                elif contact_type == 'ubo':
                    individual_contacts_by_type['ubo'].append(contact_info)
                else:  # operational_contact
                    individual_contacts_by_type['operational_contacts'].append(contact_info)

            # Add to customer data for UI display
            updated_customer_data["individual_verification_results"] = individual_contacts_by_type

            # Close database connection
            await kyc_db_service.close()

        except Exception as e:
            logger.error(f"❌ Corporate contacts processing failed: {e}")
            raise  # Let the error propagate during debugging

    return {
        "sumsub_verification": sumsub_response.model_dump(),
        "customer_data": updated_customer_data,
        "messages": [HumanMessage(content=f"Sumsub KYC verification completed: {sumsub_response.verification_status} (confidence: {sumsub_response.confidence_score:.2f})" + (f" | Corporate contacts: {corporate_contacts_summary.get('total_contacts', 0)} processed" if corporate_contacts_summary else ""))]
    }

# ==================== TWO-WORKER RISK EVALUATION ====================
# Worker 1: Use centralized search tool
async def search_kyc_policies_worker(state: OnboardingState) -> Dict[str, Any]:
    """Use centralized search utility directly (non-tool version)"""
    customer_data = state.get("customer_data", {})
    customer_type = customer_data.get("customer_type", "individual")
    country = customer_data.get("country", "GBR")
    
    logger.info(f"🔍 Searching policies for {customer_type} customer in {country}")
    
    # Import and use the search utility directly (bypass @tool decorator)
    from utils.elastic_and_neo_search import ElasticAndNeoSearch
    from agents.kyc.kyc_query_expander import KYCQueryExpander
    
    # Initialize unified search utility with KYC-specific configuration
    search_util = ElasticAndNeoSearch(
        elasticsearch_index="kyc_knowledge_base",
        neo4j_domain_config={
            'name': 'kyc_compliance',
            'entity_types': ['policy', 'regulation', 'requirement'],
            'relationship_types': ['APPLIES_TO', 'REQUIRES', 'REFERENCES']
        }
    )
    
    # Initialize KYC-specific query expander
    kyc_expander = KYCQueryExpander()
    
    # Use LLM-expanded search directly
    search_results = await search_util.llm_expanded_search(
        base_query=f"{customer_type} customer risk assessment",
        query_expander=kyc_expander,
        agent_type="kyc",
        num_queries=3,
        limit_per_query=3,
        total_limit=15,
        search_mode="match"
    )
    
    articles = search_results.get('final_total_results', [])
    
    # Process articles into policy results  
    policy_documents = []
    for article in articles:
        policy_documents.append({
            "title": article.get('title', 'Untitled Policy'),
            "content_excerpt": article.get('content', '')[:1000] + ("..." if len(article.get('content', '')) > 1000 else ""),
            "source": article.get('source', 'Internal Policy'),
            "relevance_score": article.get('_score', 0),
            "search_type": article.get('match_type_label', 'Standard')
        })
    
    # Create response in same format as @tool version
    search_data = {
        "success": True,
        "query": f"{customer_type} customer risk assessment",
        "found_policies": len(policy_documents),
        "policies": policy_documents,
        "search_method": "direct_utility_call"
    }
    
    logger.info(f"🔍 Policy search successful: {search_data.get('found_policies', 0)} policies found")
    
    return {
        **state,
        "search_results": search_data
    }

# Worker 2: Simple risk evaluation for onboarding
async def assimilate_kyc_results_worker(state: OnboardingState) -> Dict[str, Any]:
    """Policy-driven risk assimilation using search results from compliance policies"""
    customer_data = state.get("customer_data", {})
    search_results = state.get("search_results", {})
    
    # DEBUG: Track search_results flow
    logger.info(f"🔍 DEBUG: assimilate_kyc_results_worker starting")
    logger.info(f"🔍 DEBUG: search_results exists: {search_results is not None}")
    logger.info(f"🔍 DEBUG: search_results type: {type(search_results)}")
    if search_results:
        logger.info(f"🔍 DEBUG: search_results keys: {list(search_results.keys())}")
        logger.info(f"🔍 DEBUG: found_policies value: {search_results.get('found_policies', 'KEY_MISSING')}")
    else:
        logger.warning(f"🔍 DEBUG: search_results is None or empty!")
    
    # Create LLM for structured risk assessment using policy search results
    llm = get_worker_llm()
    
    # Build comprehensive context for policy-driven risk assessment
    customer_id = state.get('customer_id', customer_data.get('customer_id', 'Unknown'))
    customer_summary = f"""
    Customer Profile:
    - ID: {customer_id}
    - Name: {(customer_data.get('first_name') or '')} {(customer_data.get('last_name') or '')}
    - Country: {customer_data.get('country') or 'Unknown'}
    - Nationality: {customer_data.get('nationality') or 'Unknown'}
    - Customer Type: {customer_data.get('customer_type') or 'individual'}
    - Occupation: {customer_data.get('occupation') or 'Not specified'}
    - Employment Status: {customer_data.get('employment_status') or 'Not specified'}
    - Annual Income: {customer_data.get('annual_income') or 'Not specified'}
    - Expected Monthly Volume: {(customer_data.get('expected_monthly_volume') or 0):,}
    - PEP Status: {customer_data.get('is_pep') or False}
    - Source of Wealth: {(customer_data.get('source_of_wealth') or 'Not specified')[:200]}...
    - Source of Funds: {(customer_data.get('source_of_funds') or 'Not specified')[:200]}...
    - Trading Experience: {customer_data.get('trading_experience') or 'Not specified'}
    """
    
    # Extract policy guidance from search results
    logger.info(f"🔍 DEBUG: Building policy guidance")
    logger.info(f"🔍 DEBUG: search_results for policy guidance: {search_results is not None}")
    
    policy_guidance = ""
    if search_results and search_results.get('success') and search_results.get('found_policies', 0) > 0:
        policies = search_results.get('policies', [])
        logger.info(f"🔍 DEBUG: policies extracted: {policies is not None}, count: {len(policies) if policies else 0}")
        
        policy_guidance = f"""
        Compliance Policy Guidance ({len(policies)} relevant policies found):
        """
        
        for i, policy in enumerate(policies[:5]):  # Use top 5 most relevant policies
            logger.info(f"🔍 DEBUG: Processing policy {i+1}: {policy is not None}")
            if policy:
                title = policy.get('title', 'Untitled Policy')
                content = policy.get('content_excerpt', 'No content')
                score = policy.get('relevance_score', 0)
                logger.info(f"🔍 DEBUG: Policy {i+1} - title: {title[:50]}..., content length: {len(content) if content else 0}")
                policy_guidance += f"""
        
        Policy {i+1}: {title} (Relevance: {score})
        Content: {content[:500]}...
        """
            else:
                logger.warning(f"🔍 DEBUG: Policy {i+1} is None!")
    else:
        logger.error(f"❌ No compliance policies found for customer profile - system requires policy-based guidance")
        logger.error(f"❌ Cannot proceed with risk assessment without Elasticsearch policies")
        policy_guidance = "ERROR: No compliance policies found - risk assessment cannot proceed without policy guidance from Elasticsearch."
    
    # Create risk assessment prompt based on policies
    risk_assessment_prompt = f"""You are a compliance risk assessment specialist. Analyze this customer profile against the compliance policies provided and determine their risk level.

{customer_summary}

{policy_guidance}

Based ONLY on the compliance policies provided above and the customer profile, determine:

1. RISK LEVEL: Must be exactly one of: LOW, MEDIUM, or HIGH
2. RISK FACTORS: Specific factors from policies that influence the risk level
3. RECOMMENDATION: Appropriate action based on risk level
4. POLICY BASIS: Which specific policies informed your decision

Risk Level Guidelines based on compliance policies:

CRITICAL: Missing, empty, or incomplete information should NEVER trigger HIGH or MEDIUM risk by itself.

- HIGH: Customer has ACTIVE risk indicators from policies (confirmed PEP status, sanctions matches, high-risk countries with adverse activity, suspicious transaction patterns, etc.)
- MEDIUM: Customer has verified elevated risk factors from policies (not missing data)
- LOW: Standard customer profile including customers with missing optional information

Assessment Priorities:
1. Focus ONLY on CONFIRMED risk indicators from policies (verified PEPs, actual sanctions matches, confirmed suspicious behavior)
2. Missing data fields (employment, income, secondary phone, etc.) = NORMAL and should result in LOW risk
3. Empty optional fields (middle name, secondary address, employer details) = ACCEPTABLE and LOW risk
4. Geographic risk applies ONLY if policies specifically flag the customer's actual location as high-risk
5. NEVER penalize customers for incomplete applications or missing optional information

Data Quality vs Risk Assessment:
- Missing optional data = Data quality issue, NOT a risk issue
- Empty employment fields = Common for many customer types, NOT suspicious
- Incomplete addresses = Administrative issue, NOT compliance risk

Respond in this exact format:

RISK_LEVEL: [LOW/MEDIUM/HIGH]
RISK_FACTORS: [List the specific risk factors found]
RECOMMENDATION: [Specific recommendation based on policies]
POLICY_BASIS: [Which policies were most relevant]
ENHANCED_DUE_DILIGENCE: [true/false - only true for HIGH risk]

Focus on what the policies actually say about risk factors, thresholds, and requirements. Do not make assumptions beyond what's stated in the policies."""

    logger.info(f"🔍 POLICY-DRIVEN RISK ASSESSMENT for {customer_data.get('customer_id', 'Unknown')}")
    logger.info(f"   📋 Using {search_results.get('found_policies', 0) if search_results else 0} compliance policies")
    
    # Get LLM risk assessment based on policies
    llm_response = await llm.ainvoke([HumanMessage(content=risk_assessment_prompt)])
    assessment_text = llm_response.content if hasattr(llm_response, 'content') else str(llm_response)
    
    logger.info(f"🧠 LLM Risk Assessment Response: {assessment_text[:300]}...")
    
    # Parse the structured response - NO FALLBACKS ALLOWED
    risk_level = None  # Must be extracted from policy-based LLM response
    risk_factors = []
    recommendation = None  # Must be extracted from policy-based LLM response
    policy_basis = None  # Must be extracted from policy-based LLM response
    enhanced_due_diligence = False
    
    for line in assessment_text.split('\n'):
        line = line.strip()
        if line.startswith('RISK_LEVEL:'):
            risk_level = line.split(':', 1)[1].strip().upper()
        elif line.startswith('RISK_FACTORS:'):
            factors_text = line.split(':', 1)[1].strip()
            risk_factors = [f.strip() for f in factors_text.split(',') if f.strip()]
        elif line.startswith('RECOMMENDATION:'):
            recommendation = line.split(':', 1)[1].strip()
        elif line.startswith('POLICY_BASIS:'):
            policy_basis = line.split(':', 1)[1].strip()
        elif line.startswith('ENHANCED_DUE_DILIGENCE:'):
            edd_text = line.split(':', 1)[1].strip().lower()
            enhanced_due_diligence = edd_text == 'true'
    
    # Validate risk level - NO FALLBACKS ALLOWED
    if risk_level not in ["LOW", "MEDIUM", "HIGH"]:
        logger.error(f"❌ Invalid risk level '{risk_level}' from policy-based assessment")
        logger.error(f"❌ System cannot proceed without valid policy-based risk determination")
        raise ValueError(f"Policy-based risk assessment failed - invalid risk level: {risk_level}")
        
    # Map recommendations based on risk level
    if risk_level == "HIGH":
        recommendation = "EDD_REQUIRED"
        enhanced_due_diligence = True
    elif risk_level == "MEDIUM":
        recommendation = "APPROVE_WITH_ENHANCED_MONITORING"
        enhanced_due_diligence = False
    else:  # LOW
        recommendation = "APPROVE_STANDARD"
        enhanced_due_diligence = False
    
    logger.info(f"🎯 POLICY-BASED RISK ASSESSMENT RESULTS:")
    logger.info(f"   🏷️  Risk Level: {risk_level}")
    logger.info(f"   📋 Recommendation: {recommendation}")
    logger.info(f"   🔍 EDD Required: {enhanced_due_diligence}")
    logger.info(f"   ⚠️  Risk Factors ({len(risk_factors)}): {risk_factors}")
    logger.info(f"   📜 Policy Basis: {policy_basis[:100]}...")
    
    # DEBUG: Final search_results check before creating result
    logger.info(f"🔍 DEBUG: About to create risk_result")
    logger.info(f"🔍 DEBUG: search_results before risk_result: {search_results is not None}")
    logger.info(f"🔍 DEBUG: search_results type before risk_result: {type(search_results)}")
    
    policies_used_count = 0
    if search_results and isinstance(search_results, dict):
        policies_used_count = search_results.get('found_policies', 0)
        logger.info(f"🔍 DEBUG: Successfully extracted policies_used: {policies_used_count}")
    else:
        logger.warning(f"🔍 DEBUG: search_results is invalid, using 0 for policies_used")
    
    risk_result = {
        "overall_risk_level": risk_level,
        "recommendation": recommendation,
        "enhanced_due_diligence_required": enhanced_due_diligence,
        "risk_factors": risk_factors,
        "confidence_score": 0.9,
        "policy_basis": policy_basis,
        "policies_used": policies_used_count,
        "assessment_method": "policy_driven_llm"
    }
    
    # Save policies used for frontend display
    policies_for_frontend = []
    if search_results and isinstance(search_results, dict) and search_results.get('policies'):
        for policy in search_results.get('policies', [])[:5]:  # Top 5 policies
            policies_for_frontend.append({
                "title": policy.get('title', 'Untitled Policy'),
                "relevance_score": policy.get('relevance_score', 0),
                "source": policy.get('source', 'Internal Policy'),
                "content_preview": policy.get('content_excerpt', '')[:200] + "..." if policy.get('content_excerpt') else ""
            })
    
    return {
        "risk_evaluation": risk_result,
        "onboarding_policies_used": policies_for_frontend,
        "messages": [HumanMessage(content=f"RISK_ASSESSMENT_COMPLETE: LEVEL={risk_level} RECOMMENDATION={recommendation} FACTORS={len(risk_factors)}")]
    }

async def risk_evaluation_worker(state: OnboardingState) -> Dict[str, Any]:
    """
    Unified risk evaluation wrapper that orchestrates the two-step process:
    1. Search KYC policies for customer risk factors
    2. Assimilate search results into comprehensive risk assessment
    
    This maintains the clean supervisor interface while preserving the
    internal two-worker architecture (search → assimilate).
    """
    logger.info("=" * 60)
    logger.info("⚖️ RISK EVALUATION WORKER (UNIFIED) STARTING")
    logger.info("=" * 60)
    
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    
    # Step 1: Search KYC policies 
    logger.info("🔍 Step 1: Searching KYC policies for risk factors")
    search_result = await search_kyc_policies_worker(state)
    
    # Update state with search results
    updated_state = {**state, **search_result}
    
    # Step 2: Assimilate search results into risk assessment
    logger.info("🧠 Step 2: Assimilating search results into risk assessment")
    final_result = await assimilate_kyc_results_worker(updated_state)
    
    logger.info("✅ Risk evaluation workflow completed successfully")
    logger.info("=" * 60)
    
    return final_result

# ==================== GRAPH BUILDER ====================

def determine_worker_return_path(state: OnboardingState) -> str:
    """Determine which worker should receive the policy search results"""
    messages = state.get("messages", [])
    
    # Look through recent messages to find who made the tool calls
    for msg in reversed(messages):
        if hasattr(msg, 'tool_calls') and msg.tool_calls:
            # Check the state to determine context
            assessment_result = state.get("assessment_result")
            sumsub_verification = state.get("sumsub_verification") 
            
            # If we have both assessment and kyc verification, this is the risk evaluation flow
            # Route to the assimilate worker for policy analysis
            if assessment_result and sumsub_verification:
                logger.info("🔧 Routing policy search results to assimilate_kyc_results_worker")
                return "assimilate_kyc_results_worker"
            # Otherwise it's document assessment
            else:
                logger.info("🔧 Routing tool results back to document_assessment_worker")
                return "document_assessment_worker"
    
    # ERROR OUT - no fallbacks allowed per user requirements
    error_msg = "🔧 CRITICAL ERROR: Cannot determine which worker made the tool calls - no fallback allowed"
    logger.error(error_msg)
    raise ValueError(error_msg)

def create_simple_onboarding_graph():
    """Create simple onboarding workflow graph following LangGraph best practices"""
    
    # Create graph with proper LangGraph patterns
    workflow = StateGraph(OnboardingState)
    
    # Add nodes - following LangGraph best practices
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("supervisor_tools", ToolNode([handoff_to_worker]))
    
    # Standard ToolNode with both search tools - LangGraph handles routing automatically
    workflow.add_node("policy_tools", ToolNode([search_compliance_policies, search_compliance_policies_expanded]))
    workflow.add_node("document_assessment_worker", document_assessment_worker)
    workflow.add_node("third_party_kyc_worker", third_party_kyc_worker)
    
    # Unified risk evaluation worker (wraps the two-worker architecture)
    workflow.add_node("risk_evaluation_worker", risk_evaluation_worker)
    
    # Two-worker risk evaluation architecture (kept for internal use by wrapper)
    workflow.add_node("search_kyc_policies_worker", search_kyc_policies_worker)
    workflow.add_node("assimilate_kyc_results_worker", assimilate_kyc_results_worker)
    
    # Set entry point
    workflow.set_entry_point("supervisor")
    
    # Supervisor routing - tools_condition handles "tools" vs END automatically
    workflow.add_conditional_edges(
        "supervisor",
        tools_condition,
        {"tools": "supervisor_tools", END: END}
    )
    
    # Workers routing - tools_condition handles "tools" vs END automatically  
    workflow.add_conditional_edges(
        "document_assessment_worker",
        tools_condition,
        {"tools": "policy_tools", END: "supervisor"}
    )
    
    # Two-worker risk evaluation flow - search worker now goes directly to assimilate worker
    workflow.add_edge("search_kyc_policies_worker", "assimilate_kyc_results_worker")
    
    # Policy tools route to assimilate worker after search execution (for document assessment only)
    workflow.add_conditional_edges(
        "policy_tools",
        determine_worker_return_path,
        {
            "document_assessment_worker": "document_assessment_worker",
            "assimilate_kyc_results_worker": "assimilate_kyc_results_worker"
        }
    )
    
    # Assimilate worker goes directly back to supervisor (no tools)
    workflow.add_edge("assimilate_kyc_results_worker", "supervisor")
    
    # Third party KYC worker doesn't use tools - direct to supervisor
    workflow.add_edge("third_party_kyc_worker", "supervisor")
    
    # Risk evaluation worker (unified wrapper) doesn't use tools - direct to supervisor
    workflow.add_edge("risk_evaluation_worker", "supervisor")
    
    # No fixed edges FROM supervisor TO workers - only via Command tool calls
    # No direct edges between workers
    
    return workflow.compile()

# ==================== HELPER FUNCTIONS ====================

def create_simple_onboarding_state(customer_id: str, customer_data: Dict[str, Any], request_type: str = "onboarding") -> OnboardingState:
    """Create initial simple onboarding state"""
    return OnboardingState(
        messages=[],
        customer_id=customer_id,
        customer_data=customer_data,
        request_type=request_type,
        workflow_step=0,
        assessment_result=None,
        sumsub_verification=None,
        risk_evaluation=None,
        correspondence_log=[],
        onboarding_supervisor_task_status="processing"
    )

# ==================== MAIN CLASS ====================

class SimpleOnboardingSupervisor:
    """Simple onboarding supervisor for testing"""
    
    def __init__(self):
        self.graph = create_simple_onboarding_graph()
        logger.info("🏗️ Simple Onboarding Supervisor initialized")
    
    async def process_onboarding(self, customer_id: str, customer_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process simple onboarding workflow"""
        logger.info("=" * 80)
        logger.info(f"🚀 STARTING ONBOARDING WORKFLOW FOR {customer_id}")
        logger.info(f"👤 Customer: {customer_data.get('first_name', '')} {customer_data.get('last_name', '')}")
        logger.info(f"📧 Email: {customer_data.get('email', '')}")
        logger.info("=" * 80)
        
        # Create initial state
        initial_state = create_simple_onboarding_state(customer_id, customer_data)
        
        # Execute workflow
        config = {"configurable": {"thread_id": f"onboarding-{customer_id}"}}
        final_state = await self.graph.ainvoke(initial_state, config)
        
        logger.info("=" * 80)
        logger.info(f"✅ ONBOARDING WORKFLOW COMPLETED FOR {customer_id}")
        logger.info(f"📊 Final state summary:")
        logger.info(f"   - Document collection: {'✅' if final_state.get('assessment_result') else '❌'}")
        logger.info(f"   - KYC verification: {'✅' if final_state.get('sumsub_verification') else '❌'}")
        logger.info(f"   - Messages processed: {len(final_state.get('messages', []))}")
        logger.info("=" * 80)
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
    print(f"Document collection: {'✅ Complete' if result.get('assessment_result') else '❌ Not done'}")
    print(f"Sumsub verification: {'✅ Complete' if result.get('sumsub_verification') else '❌ Not done'}")
    print(f"Risk evaluation: {'✅ Complete' if result.get('risk_evaluation') else '❌ Not done'}")
    print(f"Messages: {len(result.get('messages', []))}")
    
    # Show Risk Evaluation details if available
    risk_eval = result.get('risk_evaluation')
    if risk_eval:
        print(f"\n⚖️ Risk Evaluation Results:")
        print(f"  Risk Level: {risk_eval.get('risk_level')}")
        print(f"  Risk Score: {risk_eval.get('overall_risk_score')}/100")
        print(f"  Recommendation: {risk_eval.get('recommendation')}")
        print(f"  Requires Human Review: {risk_eval.get('requires_human_review')}")
        print(f"  Risk Factors: {len(risk_eval.get('risk_factors', []))} identified")
    
    # Show Sumsub verification details if available
    sumsub = result.get('sumsub_verification')
    if sumsub:
        print(f"\n🔍 Sumsub KYC Results:")
        print(f"  Status: {sumsub.get('verification_status')}")
        print(f"  Confidence: {sumsub.get('confidence_score')}")
        print(f"  Risk Score: {sumsub.get('risk_score')}")
        print(f"  Recommendation: {sumsub.get('recommendation')}")
    
    # Show document collection details
    doc_collection = result.get('assessment_result')
    if doc_collection:
        print(f"\n📄 Document Collection Results:")
        print(f"  Status: {doc_collection.get('collection_status')}")
        print(f"  Documents: {doc_collection.get('received_documents')}")
        print(f"  Email sent: {doc_collection.get('email_sent')}")
        print(f"  Ready for verification: {doc_collection.get('ready_for_verification')}")
    
    return result

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_simple_onboarding())