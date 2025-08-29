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

class SimpleOnboardingState(TypedDict):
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

async def supervisor_node(state: SimpleOnboardingState) -> Dict[str, Any]:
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
3. DETERMINE final workflow outcome (COMPLETION or INVESTIGATION)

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

📋 STANDARD COMPLETION (LOW or MEDIUM risk):
- overall_risk_level = "LOW" OR "MEDIUM" → Response: "ONBOARDING_SUPERVISOR TASK COMPLETE"
- Do NOT use any tools

⚠️ INVESTIGATION REQUIRED (HIGH risk only):
- overall_risk_level = "HIGH" → Response: "ONBOARDING_SUPERVISOR INVESTIGATION REQUIRED"
- Do NOT use any tools

CRITICAL: Only HIGH risk customers require investigation. LOW and MEDIUM risk customers get standard completion.

You are a SUPERVISOR - delegate tasks and monitor completion. Do not perform worker tasks yourself."""
    
    human_msg = f"""Current workflow state:

{context}

SUPERVISOR DECISION REQUIRED:
- If stage incomplete: Route to appropriate worker
- If all complete + normal risk: TASK COMPLETE  
- If all complete + high risk: INVESTIGATION REQUIRED"""
    
    messages = [
        SystemMessage(content=system_msg),
        HumanMessage(content=human_msg)
    ]
    
    # Log the supervisor context and messages
    logger.info("💬 Supervisor Analysis Context:")
    logger.info(f"📊 {context}")
    logger.info(f"💭 Human Message: {human_msg}")
    logger.info(f"🤖 System Instructions: {system_msg[:100]}...")
    
    try:
        response = await llm.ainvoke(messages)
        logger.info("🧠 Supervisor made routing decision")
        logger.info(f"💬 LLM Response: {response}")
        
        # Log tool calls if present
        if hasattr(response, 'tool_calls') and response.tool_calls:
            for tool_call in response.tool_calls:
                logger.info(f"🔧 Tool Call: {tool_call['name']} with args: {tool_call['args']}")
        
        # DETERMINISTIC RISK-BASED ROUTING - Parse risk evaluation directly
        task_status = "processing"  # Default status
        updated_request_type = request_type  # Default to current request type
        
        # Check if all stages are complete first
        all_stages_complete = (
            assessment_result and 
            sumsub_verification and 
            risk_evaluation
        )
        
        if all_stages_complete:
            # Parse risk level directly from risk_evaluation state
            risk_level = risk_evaluation.get("overall_risk_level", "UNKNOWN")
            
            if risk_level == "HIGH":
                task_status = "task_complete"
                updated_request_type = "investigation"
                logger.info("🚨 HIGH RISK CUSTOMER DETECTED - TRIGGERING INVESTIGATION")
                logger.info(f"   🎯 Risk Level: {risk_level}")
                logger.info(f"   📋 Risk Factors: {risk_evaluation.get('risk_factors', [])}")
            elif risk_level in ["LOW", "MEDIUM"]:
                task_status = "task_complete"
                # Keep original request_type (no investigation needed)
                logger.info(f"✅ {risk_level} RISK CUSTOMER - STANDARD ONBOARDING COMPLETE")
                logger.info(f"   🎯 Risk Level: {risk_level}")
                logger.info(f"   📋 Recommendation: {risk_evaluation.get('recommendation', 'N/A')}")
            else:
                logger.warning(f"⚠️ UNKNOWN RISK LEVEL: {risk_level} - defaulting to investigation")
                task_status = "task_complete"
                updated_request_type = "investigation"
        else:
            # Not all stages complete - check LLM response for routing
            if hasattr(response, 'content') and isinstance(response.content, str):
                if "ONBOARDING_SUPERVISOR TASK COMPLETE" in response.content:
                    task_status = "task_complete"
                    logger.info("✅ Detected onboarding supervisor task completion via LLM")
                elif "ONBOARDING_SUPERVISOR INVESTIGATION REQUIRED" in response.content:
                    task_status = "task_complete"  # Task complete, but requires investigation
                    updated_request_type = "investigation"
                    logger.info("🚨 Detected onboarding supervisor requires investigation via LLM")
        
        # The LLM response should contain tool calls that will be handled by the supervisor_tools node
        # The handoff_to_worker tool will return a Command that routes to the appropriate worker
        logger.info("🎯 SUPERVISOR NODE COMPLETED - Response returned")
        logger.info("=" * 60)
        return {
            "onboarding_supervisor_task_status": task_status,
            "request_type": updated_request_type,
            "messages": [response]
        }
        
    except Exception as e:
        logger.error(f"❌ Supervisor decision failed: {e}")
        
        # Fallback logic - basic state checking
        if not assessment_result:
            logger.info("🔄 Fallback: Routing to document collection")
            return {
                "onboarding_supervisor_task_status": "failed",
                "request_type": request_type,
                "messages": [HumanMessage(content="Routing to document_assessment_worker for document collection")]
            }
        elif not sumsub_verification and assessment_result.get("ready_for_verification"):
            logger.info("🔄 Fallback: Routing to KYC verification")
            return {
                "onboarding_supervisor_task_status": "failed",
                "request_type": request_type,
                "messages": [HumanMessage(content="Routing to third_party_kyc_worker for KYC verification")]
            }
        else:
            logger.info("🔄 Fallback: Workflow complete")
            return {
                "onboarding_supervisor_task_status": "task_complete",
                "request_type": request_type,  # Keep original request_type in fallback
                "messages": [HumanMessage(content="KYC onboarding workflow completed")]
            }

async def document_assessment_worker(state: SimpleOnboardingState) -> Dict[str, Any]:
    """Document collection worker - contacts customer for required documents"""
    logger.info("=" * 60)
    logger.info("📄 DOCUMENT COLLECTION WORKER STARTING")
    logger.info("=" * 60)
    
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    
    customer_email = customer_data.get("email", "unknown@example.com")
    customer_name = f"{customer_data.get('first_name', '')} {customer_data.get('last_name', '')}".strip()
    customer_type = customer_data.get("customer_type", "individual")
    customer_country = customer_data.get("country", "GBR")
    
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
                    title = policy.get('title', '')
                    content = policy.get('content_excerpt', '')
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
                    required_documents = ["Government-issued photo ID (passport/driving licence)", "Proof of address (utility bill/bank statement)"]
                
                policy_basis = f"Requirements based on {len(policies)} compliance policies: {'; '.join(policy_sources[:2])}"
                logger.info(f"🔧 Extracted document requirements from policies: {required_documents}")
                
            else:
                # No policies found - use fallback
                required_documents = ["Government-issued photo ID (passport/driving licence)", "Proof of address (utility bill/bank statement)"]
                policy_basis = f"Fallback requirements - no policies found for {customer_type} customer in {customer_country}"
                logger.warning("🔧 No policies found in search results, using fallback requirements")
                
        except Exception as e:
            logger.error(f"🔧 Failed to parse policy search results: {e}")
            required_documents = ["Government-issued photo ID (passport/driving licence)", "Proof of address (utility bill/bank statement)"]
            policy_basis = f"Error parsing policy results for {customer_type} customer in {customer_country}"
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
        
        # No tool calls made - use fallback
        required_documents = ["Government-issued photo ID (passport/driving licence)", "Proof of address (utility bill/bank statement)"]
        policy_basis = f"Fallback requirements for {customer_type} customer in {customer_country}"
    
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
    
    logger.info(f"📧 [PLACEHOLDER] Email sent: {email_request['subject']}")
    
    # Log correspondence to state
    correspondence_entry = {
        "timestamp": datetime.now().isoformat(),
        "direction": "outbound",
        "type": "email",
        "from": "system@bullion.com",
        "to": customer_email,
        "subject": email_request['subject'],
        "template": email_request['template'],
        "content": f"Document request for KYC verification: {', '.join(required_documents)}",
        "status": "sent",
        "customer_id": customer_id,
        "workflow_stage": "document_collection",
        "agent": "document_assessment_worker"
    }
    
    # Simulate document collection process
    collection_result = {
        "customer_id": customer_id,
        "collection_status": "documents_received",
        "requested_documents": ["photo_id", "proof_of_address"],
        "received_documents": ["passport", "utility_bill"],
        "collection_timestamp": datetime.now().isoformat(),
        "email_sent": True,
        "email_details": email_request,
        "ready_for_verification": True,
        "policy_search_used": len(tool_results) > 0,
        "notes": f"Document collection completed for {customer_name} using {'policy-based' if tool_results else 'fallback'} requirements"
    }
    
    logger.info(f"✅ Document collection complete for {customer_id}: {len(collection_result['received_documents'])} documents received")
    logger.info("📄 DOCUMENT COLLECTION WORKER COMPLETED")
    logger.info("=" * 60)
    
    return {
        "assessment_result": collection_result,
        "correspondence_log": [correspondence_entry],
        "messages": [HumanMessage(content=f"Document collection completed: {len(collection_result['received_documents'])} documents received and ready for verification")]
    }

async def third_party_kyc_worker(state: SimpleOnboardingState) -> Dict[str, Any]:
    """Sumsub KYC verification worker - performs comprehensive identity verification"""
    logger.info("=" * 60)
    logger.info("🔍 SUMSUB KYC VERIFICATION WORKER STARTING")
    logger.info("=" * 60)
    
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    document_collection = state.get("assessment_result", {})
    
    # Check if documents are ready for verification
    if not document_collection.get("ready_for_verification", False):
        logger.warning("⚠️ Documents not ready for verification")
        return {
            "sumsub_verification": {"error": "Documents not collected yet"},
            "messages": [HumanMessage(content="Cannot proceed with KYC verification - documents not collected")]
        }
    
    # Create LLM for structured output
    llm = get_worker_llm().with_structured_output(SumsubVerificationResponse)
    
    # Create prompt for comprehensive Sumsub KYC verification
    received_docs = document_collection.get("received_documents", [])
    prompt = f"""
    You are simulating a comprehensive Sumsub KYC verification API response.
    
    Customer Information:
    - ID: {customer_id}
    - Name: {customer_data.get('first_name', '')} {customer_data.get('last_name', '')}
    - Email: {customer_data.get('email', '')}
    - Date of Birth: {customer_data.get('date_of_birth', 'Not provided')}
    - Nationality: {customer_data.get('nationality', 'Not provided')}
    
    Document Collection Results:
    - Collection Status: {document_collection.get('collection_status', 'unknown')}
    - Received Documents: {received_docs}
    - Collection Timestamp: {document_collection.get('collection_timestamp', 'unknown')}
    
    Perform comprehensive KYC verification including:
    1. Photographic ID verification (face matching, document authenticity)
    2. Biometric analysis and liveness detection
    3. Document fraud detection (security features, tampering)
    4. Identity cross-referencing and database checks
    5. Risk assessment based on provided information
    
    Generate a realistic Sumsub verification response with detailed document checks,
    confidence scores, and appropriate recommendations based on the customer data and documents received.
    
    Consider the document types received: {received_docs}
    """
    
    try:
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
        
        return {
            "sumsub_verification": sumsub_response.model_dump(),
            "messages": [HumanMessage(content=f"Sumsub KYC verification completed: {sumsub_response.verification_status} (confidence: {sumsub_response.confidence_score:.2f})")]
        }
        
    except Exception as e:
        logger.error(f"❌ Sumsub KYC verification failed: {e}")
        
        # Fallback response in case of LLM failure
        fallback_response = SumsubVerificationResponse(
            applicant_id=f"sumsub_{customer_id}",
            verification_status=VerificationStatus.PENDING,
            confidence_score=0.0,
            document_checks=[],
            risk_score=100,
            processing_time_seconds=5,
            additional_notes=f"Sumsub API simulation failed: {str(e)}",
            recommendation="Technical issue - manual review required"
        )
        
        return {
            "sumsub_verification": fallback_response.model_dump(),
            "messages": [HumanMessage(content=f"Sumsub KYC verification failed due to technical issue - manual review required")]
        }

# ==================== TWO-WORKER RISK EVALUATION ====================
# Worker 1: Use centralized search tool
async def search_kyc_policies_worker(state: SimpleOnboardingState) -> Dict[str, Any]:
    """Use centralized search utility directly (non-tool version)"""
    customer_data = state.get("customer_data", {})
    customer_type = customer_data.get("customer_type", "individual")
    country = customer_data.get("country", "GBR")
    
    logger.info(f"🔍 Searching policies for {customer_type} customer in {country}")
    
    try:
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
        
        if search_results.get('success', False):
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
        else:
            search_data = {"success": False, "found_policies": 0, "policies": [], "error": "Search utility returned no results"}
        
        logger.info(f"🔍 Policy search successful: {search_data.get('found_policies', 0)} policies found")
        
        return {
            **state,
            "search_results": search_data
        }
        
    except Exception as e:
        logger.error(f"🔍 Policy search failed: {e}")
        
        # Fallback empty results
        fallback_data = {"success": False, "found_policies": 0, "policies": [], "error": str(e)}
        
        return {
            **state,
            "search_results": fallback_data
        }

# Worker 2: Simple risk evaluation for onboarding
async def assimilate_kyc_results_worker(state: SimpleOnboardingState) -> Dict[str, Any]:
    """Policy-driven risk assimilation using search results from compliance policies"""
    customer_data = state.get("customer_data", {})
    search_results = state.get("search_results", {})
    
    # Create LLM for structured risk assessment using policy search results
    llm = get_worker_llm()
    
    # Build comprehensive context for policy-driven risk assessment
    customer_id = state.get('customer_id', customer_data.get('customer_id', 'Unknown'))
    customer_summary = f"""
    Customer Profile:
    - ID: {customer_id}
    - Name: {customer_data.get('first_name', '')} {customer_data.get('last_name', '')}
    - Country: {customer_data.get('country', 'Unknown')}
    - Nationality: {customer_data.get('nationality', 'Unknown')}
    - Customer Type: {customer_data.get('customer_type', 'individual')}
    - Occupation: {customer_data.get('occupation', 'Not specified')}
    - Employment Status: {customer_data.get('employment_status', 'Not specified')}
    - Annual Income Range: {customer_data.get('annual_income_range', 'Not specified')}
    - Net Worth Range: {customer_data.get('net_worth_range', 'Not specified')}
    - Expected Monthly Volume: {customer_data.get('expected_monthly_volume', 0):,}
    - PEP Status: {customer_data.get('is_pep', False)}
    - PEP Category: {customer_data.get('pep_category', 'None')}
    - Source of Wealth: {customer_data.get('source_of_wealth', 'Not specified')[:200]}...
    - Source of Funds: {customer_data.get('source_of_funds', 'Not specified')[:200]}...
    - Risk Tolerance: {customer_data.get('risk_tolerance', 'Not specified')}
    - Trading Experience: {customer_data.get('trading_experience', 'Not specified')}
    """
    
    # Extract policy guidance from search results
    policy_guidance = ""
    if search_results and search_results.get('success') and search_results.get('found_policies', 0) > 0:
        policies = search_results.get('policies', [])
        policy_guidance = f"""
        Compliance Policy Guidance ({len(policies)} relevant policies found):
        """
        
        for i, policy in enumerate(policies[:5]):  # Use top 5 most relevant policies
            title = policy.get('title', 'Untitled Policy')
            content = policy.get('content_excerpt', 'No content')
            score = policy.get('relevance_score', 0)
            policy_guidance += f"""
        
        Policy {i+1}: {title} (Relevance: {score})
        Content: {content[:500]}...
        """
    else:
        policy_guidance = "No specific compliance policies found for this customer profile."
    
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
- HIGH: Customer triggers any high-risk criteria mentioned in the policies (investigation required)
- MEDIUM: Customer has elevated risk factors but not high-risk triggers (enhanced monitoring)
- LOW: Standard customer profile with no significant risk factors (standard processing)

Respond in this exact format:

RISK_LEVEL: [LOW/MEDIUM/HIGH]
RISK_FACTORS: [List the specific risk factors found]
RECOMMENDATION: [Specific recommendation based on policies]
POLICY_BASIS: [Which policies were most relevant]
ENHANCED_DUE_DILIGENCE: [true/false - only true for HIGH risk]

Focus on what the policies actually say about risk factors, thresholds, and requirements. Do not make assumptions beyond what's stated in the policies."""

    try:
        logger.info(f"🔍 POLICY-DRIVEN RISK ASSESSMENT for {customer_data.get('customer_id', 'Unknown')}")
        logger.info(f"   📋 Using {search_results.get('found_policies', 0)} compliance policies")
        
        # Get LLM risk assessment based on policies
        llm_response = await llm.ainvoke([HumanMessage(content=risk_assessment_prompt)])
        assessment_text = llm_response.content if hasattr(llm_response, 'content') else str(llm_response)
        
        logger.info(f"🧠 LLM Risk Assessment Response: {assessment_text[:300]}...")
        
        # Parse the structured response
        risk_level = "MEDIUM"  # Default fallback
        risk_factors = []
        recommendation = "APPROVE_WITH_MONITORING"
        policy_basis = "Fallback assessment"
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
        
        # Validate risk level
        if risk_level not in ["LOW", "MEDIUM", "HIGH"]:
            logger.warning(f"⚠️ Invalid risk level '{risk_level}' - defaulting to MEDIUM")
            risk_level = "MEDIUM"
            
        # Map recommendations based on risk level
        if risk_level == "HIGH":
            recommendation = "INVESTIGATION_REQUIRED"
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
        
        risk_result = {
            "overall_risk_level": risk_level,
            "recommendation": recommendation,
            "enhanced_due_diligence_required": enhanced_due_diligence,
            "risk_factors": risk_factors,
            "confidence_score": 0.9,
            "policy_basis": policy_basis,
            "policies_used": search_results.get('found_policies', 0),
            "assessment_method": "policy_driven_llm"
        }
        
        return {
            "risk_evaluation": risk_result,
            "messages": [HumanMessage(content=f"RISK_ASSESSMENT_COMPLETE: LEVEL={risk_level} RECOMMENDATION={recommendation} FACTORS={len(risk_factors)}")]
        }
        
    except Exception as e:
        logger.error(f"❌ Policy-driven risk assessment failed: {e}")
        
        # Fallback to basic assessment if LLM fails
        fallback_result = {
            "overall_risk_level": "MEDIUM",
            "recommendation": "MANUAL_REVIEW_REQUIRED",
            "enhanced_due_diligence_required": False,
            "risk_factors": ["Risk assessment system error - manual review required"],
            "confidence_score": 0.3,
            "policy_basis": f"Fallback assessment due to system error: {str(e)}",
            "policies_used": search_results.get('found_policies', 0),
            "assessment_method": "fallback_error"
        }
        
        return {
            "risk_evaluation": fallback_result,
            "messages": [HumanMessage(content="RISK_ASSESSMENT_COMPLETE: LEVEL=MEDIUM RECOMMENDATION=MANUAL_REVIEW_REQUIRED FACTORS=1")]
        }

async def risk_evaluation_worker(state: SimpleOnboardingState) -> Dict[str, Any]:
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
    
    try:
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
        
    except Exception as e:
        logger.error(f"❌ Risk evaluation workflow failed: {e}")
        
        # Create fallback risk assessment
        fallback_assessment = {
            "overall_risk_level": "MEDIUM",
            "numerical_risk_score": 75,
            "recommendation": "MANUAL_REVIEW_REQUIRED",
            "enhanced_due_diligence_required": True,
            "human_review_required": True,
            "confidence_score": 0.3,
            "risk_factors": [
                "Technical error in risk evaluation workflow",
                "Unable to complete automated risk assessment",
                "Manual review required due to system failure"
            ],
            "policy_analysis": "Risk evaluation system encountered technical difficulties",
            "workflow_error": str(e)
        }
        
        return {
            "risk_evaluation": fallback_assessment,
            "messages": [HumanMessage(content=f"Risk evaluation completed with fallback assessment due to technical issue")]
        }

# ==================== GRAPH BUILDER ====================

def determine_worker_return_path(state: SimpleOnboardingState) -> str:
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
    workflow = StateGraph(SimpleOnboardingState)
    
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

def create_simple_onboarding_state(customer_id: str, customer_data: Dict[str, Any], request_type: str = "onboarding") -> SimpleOnboardingState:
    """Create initial simple onboarding state"""
    return SimpleOnboardingState(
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