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
from langchain_core.tools import tool, InjectedToolCallId
from pydantic import BaseModel, Field
from enum import Enum
from utils.llm_models import get_supervisor_llm, get_worker_llm
from langgraph.graph import StateGraph, END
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

@tool
async def search_compliance_policies(
    query: str, 
    customer_type: str = "individual",
    jurisdiction: str = "GBR"
) -> Dict[str, Any]:
    """Search AML/KYC policies and regulations for compliance guidance using unified search utility"""
    try:
        from utils.elastic_and_neo_search import ElasticAndNeoSearch
        
        # Enhanced query for compliance documents
        compliance_query = f"{query} {customer_type} {jurisdiction} AML KYC compliance requirements"
        
        logger.info("=" * 60)
        logger.info("🔍 POLICY SEARCH STARTING (Using Unified Search Utility)")
        logger.info(f"🔍 Original query: {query}")
        logger.info(f"🔍 Customer type: {customer_type}")
        logger.info(f"🔍 Jurisdiction: {jurisdiction}")
        logger.info(f"🔍 Enhanced query: {compliance_query}")
        
        # Initialize unified search utility with KYC-specific configuration
        search_util = ElasticAndNeoSearch(
            elasticsearch_index=['kyc_knowledge_base'],
            neo4j_domain_config={
                'name': 'kyc_compliance',
                'entity_types': ['policy', 'regulation', 'requirement'],
                'relationship_types': ['APPLIES_TO', 'REQUIRES', 'REFERENCES']
            }
        )
        
        # Perform search using unified utility
        search_results = await search_util.db_search(
            query=compliance_query,
            agent_type="kyc",
            limit=5,
            search_mode="term",
            sort_by="relevance"
        )
        
        logger.info(f"🔍 Unified search returned: {search_results.get('success', False)}")
        logger.info(f"🔍 Total results found: {len(search_results.get('final_total_results', []))}")
        
        if search_results.get('success') and search_results.get('final_total_results'):
            articles = search_results['final_total_results']
            policies = []
            
            logger.info("🔍 PROCESSING UNIFIED SEARCH RESULTS:")
            for i, article in enumerate(articles):
                logger.info(f"🔍 Article #{i+1}:")
                logger.info(f"   📋 Title: {article.get('title', 'No title')}")
                logger.info(f"   📊 Score: {article.get('relevance_score', 0)}")
                logger.info(f"   🏷️ Source: {article.get('source', 'No source')}")
                logger.info(f"   📝 Content preview: {str(article.get('content', ''))[:100]}...")
                
                policy = {
                    "title": article.get("title", "Unknown Policy"),
                    "content_excerpt": article.get('summary', article.get('content', '')[:300]),
                    "source": article.get("source", "Internal Policy"),
                    "relevance_score": article.get('relevance_score', 0),
                    "full_content_preview": str(article.get('content', ''))[:500],
                    "document_type": article.get("document_type", "policy"),
                    "category": article.get("category", "compliance"),
                    "url": article.get("url", ""),
                    "published_date": article.get("published_date", ""),
                    "topics": article.get("topics", []),
                    "discovery_method": article.get("discovery_method", "elasticsearch")
                }
                policies.append(policy)
            
            policy_summary = {
                "success": True,
                "found_policies": len(policies),
                "policies": policies,
                "compliance_guidance": f"Found {len(policies)} relevant compliance policies for {query}",
                "search_metadata": {
                    "original_query": query,
                    "enhanced_query": compliance_query,
                    "search_utility": "unified_elastic_neo",
                    "elasticsearch_count": search_results.get('summary', {}).get('elasticsearch_count', 0),
                    "graph_count": search_results.get('summary', {}).get('graph_count', 0),
                    "duplicates_removed": search_results.get('summary', {}).get('duplicates_count', 0),
                    "total_unique_results": len(policies)
                }
            }
            
            logger.info(f"✅ Successfully processed {len(policies)} policy results using unified search")
        else:
            logger.warning("⚠️ NO SEARCH RESULTS FOUND FROM UNIFIED SEARCH")
            policy_summary = {
                "success": True,
                "found_policies": 0,
                "policies": [],
                "compliance_guidance": f"No specific policies found for {query}",
                "search_metadata": {
                    "original_query": query,
                    "enhanced_query": compliance_query,
                    "search_utility": "unified_elastic_neo",
                    "error": search_results.get('error', 'No results returned')
                }
            }
        
        logger.info(f"📋 POLICY SEARCH COMPLETE: Found {policy_summary['found_policies']} policies")
        logger.info("=" * 60)
        return policy_summary
        
    except Exception as e:
        logger.error(f"❌ POLICY SEARCH FAILED: {e}")
        import traceback
        logger.error(f"❌ Full traceback: {traceback.format_exc()}")
        return {
            "success": False,
            "error": str(e),
            "found_policies": 0,
            "policies": [],
            "compliance_guidance": "Policy search service unavailable",
            "search_metadata": {
                "original_query": query,
                "enhanced_query": f"{query} {customer_type} {jurisdiction} AML KYC compliance requirements",
                "search_utility": "unified_elastic_neo",
                "error_details": traceback.format_exc()
            }
        }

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
When ALL three stages show "Completed" status:

📋 STANDARD COMPLETION (normal KYC passed):
- Response: "ONBOARDING_SUPERVISOR TASK COMPLETE"
- Do NOT use any tools

⚠️ INVESTIGATION REQUIRED (high risk detected):
- Response: "ONBOARDING_SUPERVISOR INVESTIGATION REQUIRED" 
- Do NOT use any tools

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
        
        # Check if supervisor indicates task completion or investigation
        task_status = "processing"  # Default status
        updated_request_type = request_type  # Default to current request type
        
        if hasattr(response, 'content') and isinstance(response.content, str):
            if "ONBOARDING_SUPERVISOR TASK COMPLETE" in response.content:
                task_status = "task_complete"
                logger.info("✅ Detected onboarding supervisor task completion")
            elif "ONBOARDING_SUPERVISOR INVESTIGATION REQUIRED" in response.content:
                task_status = "task_complete"  # Task complete, but requires investigation
                updated_request_type = "investigation"
                logger.info("🚨 Detected onboarding supervisor requires investigation")
        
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

async def risk_evaluation_worker(state: SimpleOnboardingState) -> Dict[str, Any]:
    """Risk evaluation worker - combines all data for comprehensive risk assessment"""
    logger.info("=" * 60)
    logger.info("⚖️ RISK EVALUATION WORKER STARTING")
    logger.info("=" * 60)
    
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    document_collection = state.get("assessment_result", {})
    sumsub_verification = state.get("sumsub_verification", {})
    
    logger.info(f"📊 Starting risk evaluation for {customer_id}")
    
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
                if len(tool_results) >= 4:  # Risk worker typically makes 4 searches
                    break
    
    if tool_results:
        logger.info(f"🔧 Found {len(tool_results)} tool search results - processing policy-based risk assessment")
        for i, result in enumerate(tool_results):
            logger.info(f"🔧 Tool result #{i+1}: {result[:150]}...")
        
        # Parse the policy search results properly
        try:
            import json
            risk_factors = []
            policy_sources = []
            total_policies = 0
            
            for result in tool_results:
                search_result = json.loads(result)
                if search_result.get('success') and search_result.get('found_policies') > 0:
                    policies = search_result.get('policies', [])
                    total_policies += len(policies)
                    
                    for policy in policies:
                        title = policy.get('title', '')
                        content = policy.get('content_excerpt', '')
                        policy_sources.append(f"{title} (Score: {policy.get('relevance_score', 0)})")
                        
                        # Extract risk indicators from policy content
                        content_lower = content.lower()
                        if any(term in content_lower for term in ['high risk', 'enhanced due diligence', 'pep', 'sanctions']):
                            risk_factors.append('Enhanced Due Diligence requirements identified')
                        
                        if any(term in content_lower for term in ['jurisdiction', 'country', 'offshore']):
                            risk_factors.append('Jurisdiction-specific risk factors')
                        
                        if any(term in content_lower for term in ['aml', 'money laundering', 'suspicious']):
                            risk_factors.append('AML compliance considerations')
            
            if total_policies > 0:
                # Calculate risk score based on found policies and risk factors
                base_risk = 30  # Base risk for individual customers
                risk_adjustment = min(len(risk_factors) * 10, 40)  # Max 40 points from risk factors
                risk_score = base_risk + risk_adjustment
                
                if risk_score >= 70:
                    risk_level = "HIGH" 
                    recommendation = "Enhanced Due Diligence Required"
                elif risk_score >= 50:
                    risk_level = "MEDIUM"
                    recommendation = "APPROVE with enhanced monitoring"
                else:
                    risk_level = "LOW"
                    recommendation = "APPROVE with standard monitoring"
                
                policy_basis = f"Risk assessment based on {total_policies} compliance policies with {len(risk_factors)} risk factors identified"
                logger.info(f"🔧 Risk factors found: {risk_factors}")
                logger.info(f"🔧 Calculated risk score: {risk_score} ({risk_level})")
                
            else:
                # No policies found - use moderate risk
                risk_level = "MEDIUM"
                risk_score = 50
                recommendation = "Manual review required - insufficient policy data"
                policy_basis = f"Moderate risk assigned - no policy guidance found"
                logger.warning("🔧 No policies found in any search results")
                
        except Exception as e:
            logger.error(f"🔧 Failed to parse risk policy search results: {e}")
            risk_level = "HIGH"
            risk_score = 75
            recommendation = "Manual review required - policy analysis failed"
            policy_basis = f"High risk assigned due to policy parsing error"
    else:
        logger.info("🔍 No tool results found - making policy search tool calls")
        
        # Create LLM with policy search tool for intelligent risk assessment
        llm = get_worker_llm().bind_tools([search_compliance_policies])
        
        # Prepare comprehensive context for LLM risk assessment
        risk_assessment_prompt = f"""You are a KYC risk assessment specialist. Analyze this customer's complete onboarding data and determine their risk level.

Customer Information:
- ID: {customer_id}
- Name: {customer_data.get('first_name', '')} {customer_data.get('last_name', '')}
- Type: {customer_data.get('customer_type', 'individual')}
- Country: {customer_data.get('country', 'GBR')}
- Email: {customer_data.get('email', '')}

Document Collection Results:
- Status: {document_collection.get('collection_status', 'unknown')}
- Documents Received: {document_collection.get('received_documents', [])}
- Collection Notes: {document_collection.get('notes', 'None')}

KYC Verification Results:
- Status: {sumsub_verification.get('verification_status', 'unknown')}
- Confidence Score: {sumsub_verification.get('confidence_score', 0)}
- Risk Score: {sumsub_verification.get('risk_score', 0)}
- Additional Notes: {sumsub_verification.get('additional_notes', 'None')}

Use the search_compliance_policies tool to find:
1. Risk scoring criteria for this customer type and jurisdiction
2. Enhanced Due Diligence (EDD) triggers
3. High-risk customer indicators
4. Compliance thresholds and requirements

Based on the policy search results and the customer data above, provide a comprehensive risk assessment with:
- Overall risk level (LOW/MEDIUM/HIGH)
- Risk score (0-100)
- Specific risk factors identified
- Recommendation (APPROVE/APPROVE with restrictions/REJECT/Enhanced Due Diligence)
- Whether human review is required"""

        logger.info("🤖 Invoking LLM for policy-based risk assessment...")
        llm_response = await llm.ainvoke([HumanMessage(content=risk_assessment_prompt)])
        
        logger.info(f"🧠 LLM Risk Assessment Response: {llm_response.content if hasattr(llm_response, 'content') else 'No content'}")
        
        # Check if LLM made tool calls - if so, return and let ToolNode handle them
        if hasattr(llm_response, 'tool_calls') and llm_response.tool_calls:
            logger.info(f"🔧 LLM made {len(llm_response.tool_calls)} tool call(s) - returning for ToolNode processing")
            for i, tool_call in enumerate(llm_response.tool_calls):
                logger.info(f"🔧 Tool Call #{i+1}: {tool_call.get('name', 'unknown')} with args: {tool_call.get('args', {})}")
            
            return {
                "messages": [llm_response]
            }
        
        # No tool calls made - use fallback
        risk_level = "HIGH"
        risk_score = 75
        recommendation = "REJECT or Enhanced Due Diligence Required"
        policy_basis = "Fallback risk assessment - no policy search performed"
    
    requires_human_review = risk_score >= 50
    
    # Create comprehensive risk assessment result
    risk_assessment = {
        "customer_id": customer_id,
        "overall_risk_score": risk_score,
        "risk_level": risk_level,
        "document_assessment_score": len(document_collection.get("received_documents", [])) * 50,
        "kyc_confidence_score": sumsub_verification.get("confidence_score", 0.0),
        "kyc_risk_score": sumsub_verification.get("risk_score", 50),
        "recommendation": recommendation,
        "assessment_timestamp": datetime.now().isoformat(),
        "requires_human_review": requires_human_review,
        "requires_edd": risk_score >= 60,
        "policy_search_used": len(tool_results) > 0,
        "notes": f"Risk assessment completed using {'policy-based' if tool_results else 'fallback'} analysis - {policy_basis}"
    }
    
    logger.info(f"⚖️ Risk evaluation complete for {customer_id}")
    logger.info(f"   Risk Level: {risk_assessment['risk_level']}")
    logger.info(f"   Risk Score: {risk_assessment['overall_risk_score']}/100")
    logger.info(f"   Recommendation: {risk_assessment['recommendation']}")
    logger.info("⚖️ RISK EVALUATION WORKER COMPLETED")
    logger.info("=" * 60)
    
    return {
        "risk_evaluation": risk_assessment,
        "messages": [HumanMessage(content=f"Risk evaluation completed: {risk_assessment['risk_level']} risk ({risk_assessment['overall_risk_score']}/100) - {risk_assessment['recommendation']}")]
    }

# ==================== GRAPH BUILDER ====================

def determine_worker_return_path(state: SimpleOnboardingState) -> str:
    """Determine which worker called the policy search tools and should receive the results"""
    messages = state.get("messages", [])
    
    # Look through recent messages to find who made the tool calls
    for msg in reversed(messages):
        if hasattr(msg, 'tool_calls') and msg.tool_calls:
            # Found the message with tool calls - this tells us which worker made them
            # We need to track context from previous nodes somehow
            # For now, let's use a simple heuristic based on state
            assessment_result = state.get("assessment_result")
            sumsub_verification = state.get("sumsub_verification") 
            
            # If we don't have assessment_result yet, it's likely document worker
            if not assessment_result:
                logger.info("🔧 Routing tool results back to document_assessment_worker")
                return "document_assessment_worker"
            # If we have assessment and sumsub but no risk eval, it's likely risk worker  
            elif assessment_result and sumsub_verification and not state.get("risk_evaluation"):
                logger.info("🔧 Routing tool results back to risk_evaluation_worker")
                return "risk_evaluation_worker"
    
    # Fallback to supervisor
    logger.info("🔧 Routing tool results back to supervisor (fallback)")
    return "supervisor"

def create_simple_onboarding_graph():
    """Create simple onboarding workflow graph following LangGraph best practices"""
    
    # Create graph with proper LangGraph patterns
    workflow = StateGraph(SimpleOnboardingState)
    
    # Add nodes - following LangGraph best practices
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("supervisor_tools", ToolNode([handoff_to_worker]))
    
    # Shared ToolNode using Command to route back to sender
    from langgraph.types import Command
    
    async def shared_policy_tool_node(state: SimpleOnboardingState, config=None) -> Command[str]:
        """Shared policy tool node that routes back to sender using Command"""
        logger.info("🔧 SHARED POLICY TOOL NODE ACTIVATED")
        logger.info("=" * 60)
        
        # Log ALL available information in the request
        logger.info("🔍 EXAMINING TOOL CALL REQUEST STRUCTURE:")
        logger.info(f"🔍 Config type: {type(config)}")
        logger.info(f"🔍 Config content: {config}")
        
        if config:
            logger.info(f"🔍 Config keys: {list(config.keys()) if isinstance(config, dict) else 'Not a dict'}")
            if isinstance(config, dict):
                for key, value in config.items():
                    logger.info(f"🔍   {key}: {value} (type: {type(value)})")
                    if isinstance(value, dict) and value:
                        for subkey, subvalue in value.items():
                            logger.info(f"🔍     {subkey}: {subvalue} (type: {type(subvalue)})")
        
        # Examine state messages for tool call information
        messages = state.get("messages", [])
        logger.info(f"🔍 State has {len(messages)} messages")
        
        # Find the most recent message with tool calls
        tool_call_message = None
        for i, msg in enumerate(reversed(messages)):
            logger.info(f"🔍 Message {len(messages)-1-i}: {type(msg).__name__}")
            if hasattr(msg, 'tool_calls') and msg.tool_calls:
                tool_call_message = msg
                logger.info(f"🔍 FOUND TOOL CALL MESSAGE at index {len(messages)-1-i}")
                logger.info(f"🔍 Tool calls: {msg.tool_calls}")
                for j, tool_call in enumerate(msg.tool_calls):
                    logger.info(f"🔍 Tool Call #{j+1}:")
                    logger.info(f"🔍   Type: {type(tool_call)}")
                    logger.info(f"🔍   Content: {tool_call}")
                    if isinstance(tool_call, dict):
                        for tc_key, tc_value in tool_call.items():
                            logger.info(f"🔍     {tc_key}: {tc_value}")
                break
        
        # ERROR OUT if we can't identify sender - no fallbacks allowed
        if not tool_call_message:
            error_msg = "🔧 CRITICAL ERROR: Cannot find tool call message to identify sender"
            logger.error(error_msg)
            raise ValueError(error_msg)
            
        # Try to extract sender from tool call structure itself
        sender = None
        
        # Check if config has sender information
        if config and isinstance(config, dict):
            # Look for sender in various possible config locations
            if 'sender' in config:
                sender = config['sender']
                logger.info(f"🔧 Found sender directly in config: {sender}")
            elif 'metadata' in config and isinstance(config['metadata'], dict):
                if 'sender' in config['metadata']:
                    sender = config['metadata']['sender']
                    logger.info(f"🔧 Found sender in config.metadata: {sender}")
            elif 'configurable' in config and isinstance(config['configurable'], dict):
                if 'sender' in config['configurable']:
                    sender = config['configurable']['sender']
                    logger.info(f"🔧 Found sender in config.configurable: {sender}")
        
        # If no sender found in config, try to extract from LangGraph triggers
        if not sender:
            # Extract sender from LangGraph triggers information
            langgraph_triggers = config.get('metadata', {}).get('langgraph_triggers', ())
            logger.info(f"🔍 LangGraph triggers: {langgraph_triggers}")
            
            if langgraph_triggers:
                # Look for branch:to:policy_tools in triggers
                for trigger in langgraph_triggers:
                    if trigger == 'branch:to:policy_tools':
                        logger.info(f"🔧 Found policy_tools trigger, analyzing workflow state to determine caller")
                        
                        # Only document_assessment_worker and risk_evaluation_worker route to policy_tools
                        # Check workflow state to determine which one is active
                        assessment_result = state.get("assessment_result")
                        sumsub_verification = state.get("sumsub_verification")
                        
                        if assessment_result is None:
                            # No assessment yet - must be document_assessment_worker
                            sender = "document_assessment_worker"
                            logger.info(f"🔧 Assessment not completed, sender is document worker")
                        elif sumsub_verification is not None:
                            # Assessment done, KYC done - must be risk worker
                            sender = "risk_evaluation_worker"  
                            logger.info(f"🔧 KYC completed, sender is risk worker")
                        else:
                            # Assessment done but KYC not done - shouldn't happen for policy_tools
                            error_msg = "🔧 CRITICAL ERROR: Unexpected workflow state - assessment done but calling policy tools"
                            logger.error(error_msg)
                            raise ValueError(error_msg)
                        break
            
            # If still no sender found, ERROR OUT - no fallbacks
            if not sender:
                error_msg = "🔧 CRITICAL ERROR: Cannot determine sender from LangGraph triggers or config"
                logger.error(error_msg)
                logger.error("🔧 Available config structure and triggers logged above")
                raise ValueError(error_msg)
        
        logger.info(f"🔧 CONFIRMED SENDER: {sender}")
        logger.info("=" * 60)
        
        # Execute the tools using standard ToolNode
        tool_node = ToolNode([search_compliance_policies])
        tool_result = await tool_node.ainvoke(state, config)
        
        logger.info(f"🔧 Tool execution completed, routing back to {sender}")
        
        # Use Command to route back to sender with tool results
        return Command(
            update=tool_result,
            goto=sender
        )
    
    workflow.add_node("policy_tools", shared_policy_tool_node)
    workflow.add_node("document_assessment_worker", document_assessment_worker)
    workflow.add_node("third_party_kyc_worker", third_party_kyc_worker)
    workflow.add_node("risk_evaluation_worker", risk_evaluation_worker)
    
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
    
    workflow.add_conditional_edges(
        "risk_evaluation_worker", 
        tools_condition,
        {"tools": "policy_tools", END: "supervisor"}
    )
    
    # Third party KYC worker doesn't use tools - direct to supervisor
    workflow.add_edge("third_party_kyc_worker", "supervisor")
    
    # Policy tools use Command to route back - no fixed edges needed
    # Supervisor tools use Command routing - no fixed edges needed
    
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