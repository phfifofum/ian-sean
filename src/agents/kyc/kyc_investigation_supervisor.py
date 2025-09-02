"""
Simplified KYC Investigation Supervisor

NEW customers: EDD guidance only
EXISTING customers: Evidence collection → LLM assimilation → SAR preparation
"""

from typing import Dict, List, Any, Optional, TypedDict, Annotated
from datetime import datetime, timedelta
import logging
import operator
import os
import json
import uuid
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage
from utils.llm_models import get_supervisor_llm, get_worker_llm
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.types import Command

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ==================== STATE DEFINITION ====================

class SimpleInvestigationState(TypedDict):
    """Simplified investigation state with only essential fields"""
    messages: Annotated[List[BaseMessage], add_messages]
    customer_id: str
    customer_data: Dict[str, Any]
    investigation_triggers: List[str]
    current_stage: str
    
    # Worker completion tracking
    evidence_collection: Optional[Dict[str, Any]]
    assimilation: Optional[Dict[str, Any]]
    sar_preparation: Optional[Dict[str, Any]]
    edd_guidance: Optional[Dict[str, Any]]
    
    # Final results
    investigation_supervisor_task_status: Optional[str]
    final_recommendation: Optional[str]

# ==================== SUPERVISOR NODE ====================

async def supervisor_node(state: SimpleInvestigationState) -> Dict[str, Any]:
    """Simplified supervisor: NEW customers → EDD, EXISTING customers → Evidence → Assimilation → SAR"""
    logger.info("=" * 60)
    logger.info("🎯 SIMPLIFIED INVESTIGATION SUPERVISOR")
    logger.info("=" * 60)
    
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    
    # Check completion status
    evidence_collection = state.get("evidence_collection")
    assimilation = state.get("assimilation") 
    sar_preparation = state.get("sar_preparation")
    edd_guidance = state.get("edd_guidance")
    
    logger.info(f"🎯 Customer: {customer_id}")
    logger.info(f"🎯 Evidence: {'✅' if evidence_collection else '❌'}")
    logger.info(f"🎯 Assimilation: {'✅' if assimilation else '❌'}")
    logger.info(f"🎯 SAR: {'✅' if sar_preparation else '❌'}")
    logger.info(f"🎯 EDD: {'✅' if edd_guidance else '❌'}")
    
    # Check if customer has transaction history
    has_transaction_history = await check_transaction_history(customer_id)
    logger.info(f"🎯 Has transactions: {has_transaction_history}")
    
    if not has_transaction_history:
        # NEW CUSTOMER PATH: EDD guidance only
        if not edd_guidance:
            logger.info("🎯 NEW CUSTOMER: Routing to EDD guidance")
            return {"messages": [HumanMessage(content="New customer - providing EDD guidance")]}
        else:
            logger.info("🎯 NEW CUSTOMER: Investigation complete")
            return {
                "investigation_supervisor_task_status": "task_complete",
                "final_recommendation": "enhanced_due_diligence_required",
                "messages": [HumanMessage(content="Investigation complete: EDD required for new customer")]
            }
    else:
        # EXISTING CUSTOMER PATH: Evidence → Assimilation → SAR
        if not evidence_collection:
            logger.info("🎯 EXISTING CUSTOMER: Step 1 - Evidence collection")
            return {"messages": [HumanMessage(content="Collecting customer evidence from database")]}
        elif not assimilation:
            logger.info("🎯 EXISTING CUSTOMER: Step 2 - LLM assimilation")  
            return {"messages": [HumanMessage(content="Assimilating evidence using LLM analysis")]}
        elif not sar_preparation:
            logger.info("🎯 EXISTING CUSTOMER: Step 3 - SAR preparation")
            return {"messages": [HumanMessage(content="Preparing Suspicious Activity Report")]}
        else:
            logger.info("🎯 EXISTING CUSTOMER: Investigation complete")
            return {
                "investigation_supervisor_task_status": "task_complete", 
                "final_recommendation": "investigation_complete_with_sar",
                "messages": [HumanMessage(content="Investigation complete: Evidence analyzed and SAR prepared")]
            }

async def check_transaction_history(customer_id: str) -> bool:
    """Check if customer has transaction history in PostgreSQL"""
    try:
        import asyncpg
        db_url = os.getenv("DATABASE_URL", "postgresql://saas_user:devpassword@localhost:5432/saas_agents")
        conn = await asyncpg.connect(db_url)
        
        customer_uuid = uuid.UUID(customer_id) if isinstance(customer_id, str) else customer_id
        sales_count = await conn.fetchval("SELECT COUNT(*) FROM sales WHERE customer_id = $1", customer_uuid)
        
        await conn.close()
        return sales_count > 0
        
    except Exception as e:
        logger.error(f"❌ Transaction history check failed: {e}")
        return False

# ==================== WORKER NODES ====================

async def evidence_collection_worker(state: SimpleInvestigationState) -> Dict[str, Any]:
    """Collect customer profile and transaction evidence from PostgreSQL"""
    logger.info("=" * 60)
    logger.info("🔍 EVIDENCE COLLECTION WORKER")
    logger.info("=" * 60)
    
    customer_id = state.get("customer_id")
    
    try:
        import asyncpg
        db_url = os.getenv("DATABASE_URL", "postgresql://saas_user:devpassword@localhost:5432/saas_agents")
        conn = await asyncpg.connect(db_url)
        
        customer_uuid = uuid.UUID(customer_id) if isinstance(customer_id, str) else customer_id
        
        # Collect customer profile
        logger.info("🔍 Collecting customer profile...")
        customer_query = """
            SELECT customer_number, first_name, last_name, email, phone,
                   address_line1, city, country, nationality,
                   customer_type, account_status, risk_level, risk_score,
                   identity_verification_status, sanctions_screening_result, pep_screening_result,
                   created_at
            FROM customers WHERE id = $1
        """
        customer_data = await conn.fetchrow(customer_query, customer_uuid)
        
        # Collect sales transactions
        logger.info("🔍 Collecting sales transactions...")
        sales_query = """
            SELECT s.sale_date, s.total_amount, s.payment_method, s.sale_status,
                   p.product_name, p.metal_type, s.quantity
            FROM sales s
            JOIN products p ON s.product_id = p.id  
            WHERE s.customer_id = $1
            ORDER BY s.sale_date DESC LIMIT 50
        """
        sales_data = await conn.fetch(sales_query, customer_uuid)
        
        # Collect purchase transactions
        logger.info("🔍 Collecting purchase transactions...")
        purchases_query = """
            SELECT purchase_date, total_purchase_value, payment_method, purchase_status,
                   metal_type, troy_ounces
            FROM purchases
            WHERE customer_id = $1  
            ORDER BY purchase_date DESC LIMIT 50
        """
        purchases_data = await conn.fetch(purchases_query, customer_uuid)
        
        await conn.close()
        
        # Process the evidence
        total_transactions = len(sales_data) + len(purchases_data)
        total_volume = sum([float(row['total_amount'] or 0) for row in sales_data]) + \
                      sum([float(row['total_purchase_value'] or 0) for row in purchases_data])
        
        # Identify patterns
        risk_indicators = []
        if total_volume > 1000000:
            risk_indicators.append("very_high_transaction_volume")
        if total_volume > 100000:
            risk_indicators.append("high_transaction_volume")
        if total_transactions > 20:
            risk_indicators.append("high_transaction_frequency")
            
        # Check payment methods for crypto
        payment_methods = set()
        for sale in sales_data:
            if sale['payment_method']:
                payment_methods.add(sale['payment_method'])
        for purchase in purchases_data:
            if purchase['payment_method']:
                payment_methods.add(purchase['payment_method'])
                
        if any('crypto' in pm.lower() for pm in payment_methods):
            risk_indicators.append("cryptocurrency_payments")
        
        evidence_collection = {
            "customer_profile": {
                "name": f"{customer_data['first_name']} {customer_data['last_name']}",
                "customer_number": customer_data['customer_number'],
                "email": customer_data['email'],
                "risk_level": customer_data['risk_level'],
                "risk_score": customer_data['risk_score'],
                "verification_status": customer_data['identity_verification_status'],
                "sanctions_result": customer_data['sanctions_screening_result'],
                "pep_result": customer_data['pep_screening_result']
            },
            "transaction_summary": {
                "total_transactions": total_transactions,
                "total_volume": total_volume,
                "sales_count": len(sales_data),
                "purchases_count": len(purchases_data),
                "risk_indicators": risk_indicators,
                "payment_methods": list(payment_methods)
            },
            "transaction_details": {
                "recent_sales": [
                    {
                        "date": sale['sale_date'].isoformat() if sale['sale_date'] else None,
                        "amount": float(sale['total_amount'] or 0),
                        "metal_type": sale['metal_type'],
                        "payment_method": sale['payment_method']
                    } for sale in sales_data[:10]
                ],
                "recent_purchases": [
                    {
                        "date": purchase['purchase_date'].isoformat() if purchase['purchase_date'] else None,
                        "amount": float(purchase['total_purchase_value'] or 0),
                        "metal_type": purchase['metal_type'],
                        "payment_method": purchase['payment_method']
                    } for purchase in purchases_data[:10]
                ]
            },
            "collection_timestamp": datetime.now().isoformat(),
            "evidence_quality": "high"
        }
        
        logger.info(f"✅ Evidence collected: {total_transactions} transactions, ${total_volume:,.2f} volume")
        
        return {
            "evidence_collection": evidence_collection,
            "current_stage": "assimilation",
            "messages": [HumanMessage(content=f"Evidence collected: {total_transactions} transactions (${total_volume:,.2f})")]
        }
        
    except Exception as e:
        logger.error(f"❌ Evidence collection failed: {e}")
        return {
            "evidence_collection": {"error": str(e), "evidence_quality": "failed"},
            "messages": [HumanMessage(content=f"Evidence collection failed: {e}")]
        }

async def assimilation_worker(state: SimpleInvestigationState) -> Dict[str, Any]:
    """Use LLM to assimilate and analyze collected evidence"""
    logger.info("=" * 60)
    logger.info("🧠 LLM ASSIMILATION WORKER")
    logger.info("=" * 60)
    
    evidence_collection = state.get("evidence_collection", {})
    investigation_triggers = state.get("investigation_triggers", [])
    
    # Create LLM for assimilation
    llm = get_worker_llm()
    
    # Prepare evidence for LLM analysis
    evidence_summary = json.dumps(evidence_collection, indent=2)
    
    assimilation_prompt = f"""You are a Senior AML/KYC Analyst conducting investigation assimilation.

INVESTIGATION CONTEXT:
- Investigation triggers: {investigation_triggers}
- Evidence collection status: {evidence_collection.get('evidence_quality', 'unknown')}

COLLECTED EVIDENCE:
{evidence_summary}

ASSIMILATION TASKS:
1. Analyze the customer risk profile based on all available evidence
2. Identify suspicious patterns or behaviors that warrant investigation
3. Assess the severity of potential AML/KYC violations
4. Determine if a Suspicious Activity Report (SAR) is required
5. Provide specific recommendations for next steps

Please provide a comprehensive assimilation analysis covering:
- Risk assessment summary
- Key suspicious indicators found
- Pattern analysis results  
- Regulatory compliance concerns
- SAR requirement determination
- Recommended actions

Format your response as a detailed investigation analysis."""

    try:
        logger.info("🧠 Running LLM assimilation analysis...")
        response = await llm.ainvoke([HumanMessage(content=assimilation_prompt)])
        
        assimilation_analysis = {
            "analysis_content": response.content,
            "evidence_analyzed": len(evidence_collection.get("transaction_details", {}).get("recent_sales", [])) + 
                               len(evidence_collection.get("transaction_details", {}).get("recent_purchases", [])),
            "risk_indicators_found": len(evidence_collection.get("transaction_summary", {}).get("risk_indicators", [])),
            "analysis_timestamp": datetime.now().isoformat(),
            "analysis_quality": "comprehensive",
            "sar_recommendation": "required" if any("high" in indicator for indicator in 
                                                  evidence_collection.get("transaction_summary", {}).get("risk_indicators", [])) else "consider"
        }
        
        logger.info(f"✅ Assimilation completed with {assimilation_analysis['risk_indicators_found']} risk indicators")
        
        return {
            "assimilation": assimilation_analysis,
            "current_stage": "sar_preparation",
            "messages": [HumanMessage(content=f"LLM assimilation complete: {assimilation_analysis['sar_recommendation']} SAR")]
        }
        
    except Exception as e:
        logger.error(f"❌ Assimilation failed: {e}")
        return {
            "assimilation": {"error": str(e), "analysis_quality": "failed"},
            "messages": [HumanMessage(content=f"Assimilation failed: {e}")]
        }

async def sar_preparation_worker(state: SimpleInvestigationState) -> Dict[str, Any]:
    """Prepare Suspicious Activity Report based on assimilation"""
    logger.info("=" * 60) 
    logger.info("📋 SAR PREPARATION WORKER")
    logger.info("=" * 60)
    
    evidence_collection = state.get("evidence_collection", {})
    assimilation = state.get("assimilation", {})
    investigation_triggers = state.get("investigation_triggers", [])
    
    # Create LLM for SAR drafting
    llm = get_worker_llm()
    
    customer_profile = evidence_collection.get("customer_profile", {})
    transaction_summary = evidence_collection.get("transaction_summary", {})
    
    sar_prompt = f"""You are a Senior Compliance Officer drafting a Suspicious Activity Report (SAR).

CUSTOMER INFORMATION:
- Name: {customer_profile.get('name', 'Unknown')}
- Customer Number: {customer_profile.get('customer_number', 'Unknown')}
- Risk Level: {customer_profile.get('risk_level', 'Unknown')}

INVESTIGATION SUMMARY:
- Triggers: {investigation_triggers}
- Total Transactions: {transaction_summary.get('total_transactions', 0)}
- Total Volume: ${transaction_summary.get('total_volume', 0):,.2f}
- Risk Indicators: {transaction_summary.get('risk_indicators', [])}

ASSIMILATION ANALYSIS:
{assimilation.get('analysis_content', 'No analysis available')}

Draft a complete Suspicious Activity Report including:

1. SUBJECT INFORMATION
   - Customer identification details
   - Account information and status

2. SUSPICIOUS ACTIVITY SUMMARY  
   - Description of suspicious patterns
   - Timeline of concerning activities
   - Financial impact assessment

3. SUPPORTING DOCUMENTATION
   - Evidence collected and analyzed
   - Transaction patterns identified
   - Risk assessment results

4. RECOMMENDED ACTIONS
   - Immediate steps required
   - Ongoing monitoring recommendations
   - Regulatory notifications needed

Please format as a professional SAR document ready for compliance review."""

    try:
        logger.info("📋 Drafting SAR document...")
        response = await llm.ainvoke([HumanMessage(content=sar_prompt)])
        
        sar_document = {
            "sar_content": response.content,
            "customer_id": state.get("customer_id"),
            "customer_name": customer_profile.get('name', 'Unknown'),
            "total_suspicious_volume": transaction_summary.get('total_volume', 0),
            "risk_indicators_count": len(transaction_summary.get('risk_indicators', [])),
            "preparation_timestamp": datetime.now().isoformat(),
            "document_status": "draft",
            "requires_review": True,
            "priority": "high" if transaction_summary.get('total_volume', 0) > 500000 else "medium"
        }
        
        logger.info(f"✅ SAR prepared for {customer_profile.get('name')} - ${transaction_summary.get('total_volume', 0):,.2f}")
        
        return {
            "sar_preparation": sar_document,
            "current_stage": "complete",
            "messages": [HumanMessage(content=f"SAR draft completed for review - Priority: {sar_document['priority']}")]
        }
        
    except Exception as e:
        logger.error(f"❌ SAR preparation failed: {e}")
        return {
            "sar_preparation": {"error": str(e), "document_status": "failed"},
            "messages": [HumanMessage(content=f"SAR preparation failed: {e}")]
        }

async def edd_guidance_worker(state: SimpleInvestigationState) -> Dict[str, Any]:
    """Provide Enhanced Due Diligence guidance for new customers"""
    logger.info("=" * 60)
    logger.info("📖 EDD GUIDANCE WORKER") 
    logger.info("=" * 60)
    
    customer_data = state.get("customer_data", {})
    investigation_triggers = state.get("investigation_triggers", [])
    
    # Create LLM for EDD guidance
    llm = get_worker_llm()
    
    edd_prompt = f"""You are a Senior KYC Specialist providing Enhanced Due Diligence guidance for a new customer.

CUSTOMER CONTEXT:
- Investigation triggers: {investigation_triggers}
- Customer data: {json.dumps(customer_data, indent=2)}

Since this is a NEW CUSTOMER with no transaction history, provide comprehensive EDD guidance covering:

1. ENHANCED DOCUMENTATION REQUIREMENTS
   - Additional identity verification needed
   - Source of wealth documentation required
   - Beneficial ownership identification (if applicable)

2. RISK ASSESSMENT PROCEDURES  
   - Enhanced background screening steps
   - Additional database checks required
   - Ongoing monitoring protocols

3. APPROVAL REQUIREMENTS
   - Senior management sign-off needed
   - Compliance committee review process
   - Documentation retention requirements

4. MONITORING FRAMEWORK
   - Transaction monitoring thresholds
   - Periodic review schedules
   - Red flag indicators to watch

5. REGULATORY CONSIDERATIONS
   - Reporting obligations
   - Record keeping requirements
   - Customer notification procedures

Please provide actionable guidance that staff can follow to ensure proper EDD compliance."""

    try:
        logger.info("📖 Generating EDD guidance...")
        response = await llm.ainvoke([HumanMessage(content=edd_prompt)])
        
        edd_guidance = {
            "guidance_content": response.content,
            "customer_type": "new_customer",
            "edd_level": "enhanced",
            "guidance_timestamp": datetime.now().isoformat(),
            "requires_senior_approval": True,
            "documentation_required": True,
            "monitoring_enhanced": True,
            "next_review_days": 30
        }
        
        logger.info("✅ EDD guidance provided for new customer")
        
        return {
            "edd_guidance": edd_guidance,
            "current_stage": "complete",
            "messages": [HumanMessage(content="Enhanced Due Diligence guidance provided for new customer")]
        }
        
    except Exception as e:
        logger.error(f"❌ EDD guidance failed: {e}")
        return {
            "edd_guidance": {"error": str(e), "guidance_quality": "failed"},
            "messages": [HumanMessage(content=f"EDD guidance failed: {e}")]
        }

# ==================== WORKFLOW CREATION ====================

def create_simplified_investigation_workflow():
    """Create the simplified investigation workflow"""
    
    # Create workflow
    workflow = StateGraph(SimpleInvestigationState)
    
    # Add nodes
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("evidence_collection_worker", evidence_collection_worker)
    workflow.add_node("assimilation_worker", assimilation_worker)
    workflow.add_node("sar_preparation_worker", sar_preparation_worker)
    workflow.add_node("edd_guidance_worker", edd_guidance_worker)
    
    # Set entry point
    workflow.set_entry_point("supervisor")
    
    # Routing logic
    def route_supervisor(state: SimpleInvestigationState) -> str:
        """Route based on supervisor task status and worker completion"""
        task_status = state.get("investigation_supervisor_task_status")
        if task_status == "task_complete":
            return END
        
        # Check worker completion status for proper routing
        evidence_collection = state.get("evidence_collection")
        assimilation = state.get("assimilation") 
        sar_preparation = state.get("sar_preparation")
        edd_guidance = state.get("edd_guidance")
        
        # Route to appropriate worker based on completion status and last message
        messages = state.get("messages", [])
        if messages:
            last_message = messages[-1].content.lower()
            
            # Route to EDD for new customers
            if "edd guidance" in last_message and not edd_guidance:
                return "edd_guidance_worker"
            # Route to evidence collection for existing customers
            elif "evidence" in last_message and not evidence_collection:
                return "evidence_collection_worker"
            # Route to assimilation if evidence is complete but assimilation is not
            elif "assimilat" in last_message and not assimilation:
                return "assimilation_worker"
            # Route to SAR preparation if assimilation is complete but SAR is not
            elif "sar" in last_message and not sar_preparation:
                return "sar_preparation_worker"
        
        return END
    
    # Add conditional edges
    workflow.add_conditional_edges("supervisor", route_supervisor)
    
    # Workers return to supervisor
    workflow.add_edge("evidence_collection_worker", "supervisor")
    workflow.add_edge("assimilation_worker", "supervisor")
    workflow.add_edge("sar_preparation_worker", "supervisor")
    workflow.add_edge("edd_guidance_worker", "supervisor")
    
    return workflow.compile()

# ==================== HELPER FUNCTIONS ====================

def create_simple_investigation_state(
    customer_id: str,
    customer_data: Dict[str, Any],
    investigation_triggers: List[str]
) -> SimpleInvestigationState:
    """Create initial investigation state"""
    return SimpleInvestigationState(
        messages=[],
        customer_id=customer_id,
        customer_data=customer_data,
        investigation_triggers=investigation_triggers,
        current_stage="investigation",
        evidence_collection=None,
        assimilation=None,
        sar_preparation=None,
        edd_guidance=None,
        investigation_supervisor_task_status=None,
        final_recommendation=None
    )

# ==================== MAIN FUNCTION ====================

async def run_simplified_investigation(
    customer_id: str,
    customer_data: Dict[str, Any],
    investigation_triggers: List[str]
) -> Dict[str, Any]:
    """Run the simplified investigation workflow"""
    
    # Create initial state
    initial_state = create_simple_investigation_state(
        customer_id=customer_id,
        customer_data=customer_data,
        investigation_triggers=investigation_triggers
    )
    
    # Create and run workflow
    workflow = create_simplified_investigation_workflow()
    
    logger.info("🚀 Starting simplified investigation workflow")
    result = await workflow.ainvoke(initial_state)
    
    return result