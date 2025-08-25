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
    sumsub_verification: Optional[Dict[str, Any]]
    risk_evaluation: Optional[Dict[str, Any]]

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
    """Search AML/KYC policies and regulations for compliance guidance"""
    try:
        from elasticsearch import AsyncElasticsearch
        
        # Enhanced query for compliance documents
        compliance_query = f"{query} {customer_type} {jurisdiction} AML KYC compliance requirements"
        
        logger.info(f"🔍 Searching compliance policies: {compliance_query}")
        
        es_client = AsyncElasticsearch([{'host': 'localhost', 'port': 9200, 'scheme': 'http'}])
        
        policy_response = await es_client.search(
            index=['internal_policies', 'kyc_knowledge_base'],
            body={
                'query': {
                    'multi_match': {
                        'query': compliance_query,
                        'fields': ['title^2', 'content'],
                        'type': 'best_fields'
                    }
                },
                'size': 5,
                'highlight': {
                    'fields': {
                        'content': {'fragment_size': 300, 'number_of_fragments': 1}
                    }
                }
            }
        )
        
        hits = policy_response.get('hits', {}).get('hits', [])
        
        if hits:
            policies = []
            for hit in hits:
                source = hit.get('_source', {})
                highlight = hit.get('highlight', {})
                score = hit.get('_score', 0)
                
                policies.append({
                    "title": source.get("title", "Unknown Policy"),
                    "content_excerpt": highlight.get('content', [source.get('content', '')[:300]])[0],
                    "source": source.get("source", "Internal Policy"),
                    "relevance_score": score
                })
            
            policy_summary = {
                "success": True,
                "found_policies": len(policies),
                "policies": policies,
                "compliance_guidance": f"Found {len(policies)} relevant compliance policies for {query}"
            }
        else:
            policy_summary = {
                "success": True,
                "found_policies": 0,
                "policies": [],
                "compliance_guidance": f"No specific policies found for {query}"
            }
        
        await es_client.close()
        logger.info(f"📋 Found {policy_summary['found_policies']} compliance policies")
        return policy_summary
        
    except Exception as e:
        logger.error(f"Policy search failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "found_policies": 0,
            "policies": [],
            "compliance_guidance": "Policy search service unavailable"
        }

# ==================== NODES ====================

async def supervisor_node(state: SimpleOnboardingState) -> Dict[str, Any]:
    """Intelligent supervisor that uses LLM to decide workflow routing"""
    logger.info("=" * 60)
    logger.info("🎯 SUPERVISOR NODE STARTING")
    logger.info("=" * 60)
    
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    assessment_result = state.get("assessment_result")
    sumsub_verification = state.get("sumsub_verification")
    
    # Create LLM for supervisor decisions using Claude 4 Sonnet
    llm = get_supervisor_llm(tools=[handoff_to_worker])
    
    # Build context for supervisor decision
    risk_evaluation = state.get("risk_evaluation")
    context = f"""
    Customer: {customer_id} ({customer_data.get('first_name', '')} {customer_data.get('last_name', '')})
    
    Current Workflow State:
    - Document Collection: {'Completed' if assessment_result else 'Not Started'}
    - KYC Verification: {'Completed' if sumsub_verification else 'Not Started'}
    - Risk Assessment: {'Completed' if risk_evaluation else 'Not Started'}
    
    Document Collection Details: {assessment_result if assessment_result else 'None'}
    KYC Verification Details: {sumsub_verification if sumsub_verification else 'None'}
    Risk Assessment Details: {risk_evaluation if risk_evaluation else 'None'}
    """
    
    # Create supervisor decision prompt
    system_msg = """You are a KYC onboarding supervisor. Analyze the current workflow state and decide what to do next.

Available Workers:
- document_assessment_worker: Contacts customer to collect required documents (searches policies for jurisdiction-specific requirements)
- third_party_kyc_worker: Performs comprehensive identity verification using Sumsub (photographic ID verification, biometrics, fraud detection)
- risk_evaluation_worker: Performs comprehensive risk assessment with policy-based scoring (searches compliance policies for risk criteria)

Workflow Logic:
1. Documents must be collected before KYC verification can proceed
2. KYC verification must be completed before risk assessment can proceed  
3. Risk assessment is the final stage before workflow completion
4. Workers will search compliance policies as needed for their specific tasks
5. Use handoff_to_worker tool to route to the appropriate worker
6. Only route to one worker at a time

Decide the next step based on the current workflow state."""
    
    human_msg = f"""Analyze this customer's onboarding workflow and decide the next action:

{context}

What should happen next? Use the handoff_to_worker tool if routing is needed, or indicate if the workflow is complete."""
    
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
        
        # The LLM response should contain tool calls that will be handled by the supervisor_tools node
        # The handoff_to_worker tool will return a Command that routes to the appropriate worker
        logger.info("🎯 SUPERVISOR NODE COMPLETED - Response returned")
        logger.info("=" * 60)
        return {
            "messages": [response]
        }
        
    except Exception as e:
        logger.error(f"❌ Supervisor decision failed: {e}")
        
        # Fallback logic - basic state checking
        if not assessment_result:
            logger.info("🔄 Fallback: Routing to document collection")
            return {
                "messages": [HumanMessage(content="Routing to document_assessment_worker for document collection")]
            }
        elif not sumsub_verification and assessment_result.get("ready_for_verification"):
            logger.info("🔄 Fallback: Routing to KYC verification")
            return {
                "messages": [HumanMessage(content="Routing to third_party_kyc_worker for KYC verification")]
            }
        else:
            logger.info("🔄 Fallback: Workflow complete")
            return {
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

    logger.info("🔍 Using LLM to determine document requirements based on compliance policies")
    
    # Let LLM decide what to search and how to interpret results
    llm_response = await llm.ainvoke([HumanMessage(content=doc_requirements_prompt)])
    
    logger.info(f"🧠 LLM Document Requirements Response: {llm_response.content}")
    
    # Extract any tool calls made by the LLM
    if hasattr(llm_response, 'tool_calls') and llm_response.tool_calls:
        for tool_call in llm_response.tool_calls:
            logger.info(f"🔧 LLM made tool call: {tool_call['name']} with args: {tool_call['args']}")
    
    # For now, simulate the collection result based on LLM analysis
    # In a real implementation, the LLM would use the policy search results to determine exact requirements
    required_documents = ["Government-issued photo ID (passport/driving licence)", "Proof of address (utility bill/bank statement)"]
    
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
            "policy_basis": f"Requirements determined by LLM analysis for {customer_type} customer in {customer_country}"
        }
    }
    
    logger.info(f"📧 [PLACEHOLDER] Email sent: {email_request['subject']}")
    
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
        "llm_analysis": llm_response.content if 'llm_response' in locals() else "LLM analysis failed",
        "notes": f"Document collection completed for {customer_name} using LLM-determined requirements"
    }
    
    logger.info(f"✅ Document collection complete for {customer_id}: {len(collection_result['received_documents'])} documents received")
    logger.info("📄 DOCUMENT COLLECTION WORKER COMPLETED")
    logger.info("=" * 60)
    
    return {
        "assessment_result": collection_result,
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

    logger.info("🔍 Using LLM to perform policy-based risk assessment")
    
    # Let LLM decide what policies to search and how to assess risk
    llm_response = await llm.ainvoke([HumanMessage(content=risk_assessment_prompt)])
    
    logger.info(f"🧠 LLM Risk Assessment Response: {llm_response.content}")
    
    # Extract any tool calls made by the LLM
    if hasattr(llm_response, 'tool_calls') and llm_response.tool_calls:
        for tool_call in llm_response.tool_calls:
            logger.info(f"🔧 LLM made tool call: {tool_call['name']} with args: {tool_call['args']}")
    
    # Parse LLM response for structured risk assessment (simplified for now)
    # In a real implementation, we'd use structured output or better parsing
    response_content = llm_response.content if isinstance(llm_response.content, str) else str(llm_response.content)
    response_lower = response_content.lower()
    
    if 'high risk' in response_lower or 'reject' in response_lower:
        risk_level = "HIGH"
        risk_score = 75
        recommendation = "REJECT or Enhanced Due Diligence Required"
    elif 'medium risk' in response_lower or 'restrictions' in response_lower:
        risk_level = "MEDIUM"
        risk_score = 45
        recommendation = "APPROVE with restrictions"
    else:
        risk_level = "LOW"
        risk_score = 15
        recommendation = "APPROVE for standard onboarding"
        
    requires_human_review = risk_score >= 50 or 'human review' in response_lower
    
    # Create comprehensive risk assessment result
    risk_assessment = {
        "customer_id": customer_id,
        "overall_risk_score": risk_score,
        "risk_level": risk_level,
        "llm_analysis": response_content,
        "document_assessment_score": len(document_collection.get("received_documents", [])) * 50,
        "kyc_confidence_score": sumsub_verification.get("confidence_score", 0.0),
        "kyc_risk_score": sumsub_verification.get("risk_score", 50),
        "recommendation": recommendation,
        "assessment_timestamp": datetime.now().isoformat(),
        "requires_human_review": requires_human_review,
        "requires_edd": risk_score >= 60,
        "notes": f"Policy-based risk assessment completed using LLM analysis"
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

def create_simple_onboarding_graph():
    """Create simple onboarding workflow graph with Command-only routing"""
    
    # Create graph
    workflow = StateGraph(SimpleOnboardingState)
    
    # Add nodes
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("supervisor_tools", ToolNode([handoff_to_worker]))
    workflow.add_node("document_assessment_worker", document_assessment_worker)
    workflow.add_node("third_party_kyc_worker", third_party_kyc_worker)
    workflow.add_node("risk_evaluation_worker", risk_evaluation_worker)
    
    # Set entry point
    workflow.set_entry_point("supervisor")
    
    # Add edges - Supervisor uses Command tool calls to route TO workers
    workflow.add_conditional_edges(
        "supervisor",
        tools_condition,
        {
            "tools": "supervisor_tools",
            END: END
        }
    )
    
    # Workers have fixed edges back to supervisor (this is fine)
    workflow.add_edge("document_assessment_worker", "supervisor")
    workflow.add_edge("third_party_kyc_worker", "supervisor")
    workflow.add_edge("risk_evaluation_worker", "supervisor")
    
    # No fixed edges FROM supervisor TO workers - only via Command tool calls
    # No direct edges between workers
    
    return workflow.compile()

# ==================== HELPER FUNCTIONS ====================

def create_simple_onboarding_state(customer_id: str, customer_data: Dict[str, Any]) -> SimpleOnboardingState:
    """Create initial simple onboarding state"""
    return SimpleOnboardingState(
        messages=[],
        customer_id=customer_id,
        customer_data=customer_data,
        workflow_step=0,
        assessment_result=None,
        sumsub_verification=None,
        risk_evaluation=None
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