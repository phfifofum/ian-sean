"""
KYC Risk Evaluation Worker with LLM-based Analysis
=================================================

This module implements the new LLM-based risk evaluation worker that uses 
Claude Sonnet 4 with map-reduce analysis of Risk Score Matrix policies.

Replaces hardcoded risk scoring with intelligent policy analysis.
"""

import logging
from typing import Dict, Any, List
from datetime import datetime
import json

from pydantic import BaseModel, Field
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from utils.llm_models import get_worker_llm
from .kyc_search_tools import search_compliance_policies

logger = logging.getLogger(__name__)

# ==================== PYDANTIC SCHEMAS ====================

class RiskAssessmentResult(BaseModel):
    """LLM-generated comprehensive risk assessment result - NO SCORE CALCULATION"""
    overall_risk_level: str = Field(description="Overall risk level: LOW, MEDIUM, HIGH, or VERY_HIGH based on policy thresholds")
    risk_factors: List[str] = Field(description="List of identified risk factors from policies")
    geographic_risk_factors: List[str] = Field(description="Geographic/jurisdiction risk factors from policies")
    customer_profile_risks: List[str] = Field(description="Customer profile specific risks from policies")
    documentation_risks: List[str] = Field(description="Documentation and verification risks from policies")
    enhanced_due_diligence_required: bool = Field(description="Whether EDD is required based on policy triggers")
    recommendation: str = Field(description="Final recommendation: APPROVE, APPROVE_WITH_MONITORING, ENHANCED_DUE_DILIGENCE, or DECLINE")
    human_review_required: bool = Field(description="Whether human review is needed based on policy requirements")
    monitoring_frequency: str = Field(description="Required monitoring: STANDARD, ENHANCED, QUARTERLY, MONTHLY")
    policy_basis: str = Field(description="Summary of policy basis for assessment")
    confidence_score: float = Field(description="Confidence in assessment 0.0-1.0")

# ==================== NEW RISK EVALUATION WORKER ====================

async def search_kyc_policies(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Worker 1: Generate targeted policy searches based on customer risk profile
    
    Single responsibility: Analyze customer profile and create targeted search queries
    for the Risk Score Matrix policies using Claude Sonnet 4.
    """
    logger.info("=" * 60)
    logger.info("🔍 SEARCH KYC POLICIES WORKER STARTING")
    logger.info("=" * 60)
    
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    document_collection = state.get("assessment_result", {})
    sumsub_verification = state.get("sumsub_verification", {})
    
    logger.info(f"🔍 Generating policy searches for customer {customer_id}")
    
    try:
        # Step 1: Determine customer type for appropriate risk matrix
        customer_type = customer_data.get("customer_type", "individual").lower()
        jurisdiction = customer_data.get("country", "GBR")
        
        logger.info(f"📋 Customer Type: {customer_type}")
        logger.info(f"🌍 Jurisdiction: {jurisdiction}")
        
        # Step 2: Use search utility directly - no tool calls needed
        from utils.elastic_and_neo_search import ElasticAndNeoSearch
        import json
        
        # Step 3: Prepare comprehensive customer profile for search strategy
        customer_profile = f"""
CUSTOMER PROFILE FOR POLICY SEARCH STRATEGY:

Basic Information:
- Customer ID: {customer_id}
- Name: {customer_data.get('first_name', '')} {customer_data.get('last_name', '')}
- Customer Type: {customer_type}
- Country/Jurisdiction: {jurisdiction}
- Email: {customer_data.get('email', '')}
- Registration Date: {customer_data.get('registration_date', '')}

Document Collection Results:
- Collection Status: {document_collection.get('collection_status', 'unknown')}
- Documents Received: {document_collection.get('received_documents', [])}
- Ready for Verification: {document_collection.get('ready_for_verification', False)}

KYC Verification Results:
- Verification Status: {sumsub_verification.get('verification_status', 'unknown')}
- Confidence Score: {sumsub_verification.get('confidence_score', 0)}
- Risk Score: {sumsub_verification.get('risk_score', 0)}

Expected Business Relationship:
- Expected Transaction Volume: {customer_data.get('expected_volume', 'Not specified')}
- Business Purpose: {customer_data.get('business_purpose', 'Precious metals trading')}
- Source of Funds: {customer_data.get('source_of_funds', 'Not specified')}
"""

        # Step 3: Create base search query based on customer profile
        # Determine the most relevant search query for this customer
        key_risk_factors = []
        if customer_data.get('expected_volume') == 'high':
            key_risk_factors.append('high volume')
        if 'crypto' in str(customer_data.get('source_of_funds', '')).lower():
            key_risk_factors.append('cryptocurrency')
        if customer_data.get('email', '').endswith(('.io', '.me', '.to')):
            key_risk_factors.append('offshore email')
        
        # Create comprehensive base query
        base_query = f"{determine_customer_risk_matrix(customer_type)} {' '.join(key_risk_factors)}"
        
        logger.info(f"🔍 Base search query: '{base_query}'")
        logger.info("🤖 Using LLM-expanded search to find comprehensive policy coverage...")
        
        # Step 4: Initialize search utility
        search_util = ElasticAndNeoSearch(
            elasticsearch_index="kyc_knowledge_base",
            neo4j_domain_config={
                'name': 'kyc_compliance',
                'entity_types': ['policy', 'regulation', 'requirement'],
                'relationship_types': ['APPLIES_TO', 'REQUIRES', 'REFERENCES']
            }
        )
        
        # Step 5: Execute LLM-expanded search with KYC expander
        from .kyc_query_expander import KYCQueryExpander
        kyc_expander = KYCQueryExpander()
        
        search_results = await search_util.llm_expanded_search(
            base_query=base_query,
            query_expander=kyc_expander,  # INJECT KYC domain expander
            agent_type="kyc",
            num_queries=5,
            limit_per_query=3,
            total_limit=15,
            search_mode="match"
        )
        
        if search_results.get('success', False):
            articles = search_results.get('final_total_results', [])
            stats = search_results.get('map_reduce_stats', {})
            
            logger.info(f"✅ LLM-expanded search successful!")
            logger.info(f"   🔢 Queries generated: {stats.get('total_queries', 0)}")
            logger.info(f"   ✅ Successful searches: {stats.get('successful_queries', 0)}")
            logger.info(f"   📊 Total articles found: {stats.get('total_articles_found', 0)}")
            logger.info(f"   ❌ Duplicates removed: {stats.get('duplicates_removed', 0)}")
            logger.info(f"   📋 Final unique results: {len(articles)}")
            
            # Log all 11 articles in detail
            logger.info(f"📚 DUMPING ALL {len(articles)} UNIQUE ARTICLES:")
            for i, article in enumerate(articles):
                logger.info(f"   📄 Article #{i+1}: {article.get('title', 'No title')}")
                logger.info(f"      📊 Score: {article.get('_score', 0):.2f}")
                logger.info(f"      🏢 Source: {article.get('source', 'Unknown')}")
                logger.info(f"      🔍 Match: {article.get('match_type_label', 'Standard')}")
                logger.info(f"      📝 Content length: {len(article.get('content', ''))} chars")
            
            # Convert articles to policy format for assimilate worker
            policies = [
                {
                    "title": article.get('title', 'Untitled Policy'),
                    "content_excerpt": article.get('content', '')[:1000] + ("..." if len(article.get('content', '')) > 1000 else ""),
                    "source": article.get('source', 'Internal Policy'),
                    "relevance_score": article.get('_score', 0)
                }
                for article in articles
            ]
            
            logger.info("🔍 SEARCH KYC POLICIES WORKER COMPLETED")
            logger.info("=" * 60)
            
            # Return policies directly in state for assimilate worker
            # IMPORTANT: Preserve the original state and add search results
            return {
                **state,  # Preserve all original state including customer_data
                "search_results": {
                    "success": True,
                    "query": base_query,
                    "expansion_stats": stats,
                    "found_policies": len(policies),
                    "policies": policies
                }
            }
            
        else:
            logger.error(f"❌ LLM-expanded search failed: {search_results.get('error', 'Unknown error')}")
            raise Exception(f"Policy search failed: {search_results.get('error', 'Unknown error')}")
        
    except Exception as e:
        logger.error(f"❌ Search generation failed: {e}")
        raise  # Let the error bubble up - no fallback for search generation

# ==================== POLICY ANALYSIS PROCESSOR ====================

async def assimilate_kyc_results(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Worker 2: Analyze policy search results and generate final risk assessment
    
    Single responsibility: Take policy search results from ToolMessages and use Claude Sonnet 4
    to perform comprehensive risk analysis with structured output.
    """
    logger.info("=" * 60)
    logger.info("🧠 ASSIMILATE KYC RESULTS WORKER STARTING")
    logger.info("=" * 60)
    
    customer_id = state.get("customer_id")
    customer_data = state.get("customer_data", {})
    messages = state.get("messages", [])
    
    logger.info(f"🧠 Analyzing policy search results for customer {customer_id}")
    
    # Log customer data to debug interpretation issues
    logger.info("📋 CUSTOMER DATA RECEIVED:")
    logger.info(f"   🆔 Customer ID: {customer_id}")
    logger.info(f"   🏢 Customer Type: {customer_data.get('customer_type', 'NOT SET')}")
    logger.info(f"   🌍 Country: {customer_data.get('country', 'NOT SET')}")
    logger.info(f"   📧 Email: {customer_data.get('email', 'NOT SET')}")
    logger.info(f"   💰 Expected Volume: {customer_data.get('expected_volume', 'NOT SET')}")
    logger.info(f"   💼 Source of Funds: {customer_data.get('source_of_funds', 'NOT SET')}")
    logger.info(f"   👤 Name: {customer_data.get('first_name', '')} {customer_data.get('last_name', '')}")
    
    try:
        # Step 1: Get policy search results directly from state
        search_results = state.get('search_results')
        
        if not search_results or not search_results.get('success'):
            logger.error("❌ No policy search results found in state - this should not happen")
            raise Exception("No policy search results available for analysis")
        
        policies = search_results.get('policies', [])
        logger.info(f"📋 Found {len(policies)} policies from search worker")
        
        # Step 1.1: Log exactly what policies were received
        logger.info(f"📊 TOTAL POLICIES FROM SEARCH WORKER: {len(policies)}")
        
        # Step 1.5: Log detailed policy information being passed to LLM
        logger.info("🔍 POLICY DATA BEING PASSED TO LLM FOR ANALYSIS:")
        for i, policy in enumerate(policies[:5]):  # Show first 5 policies
            logger.info(f"   📄 Policy #{i+1}:")
            logger.info(f"      📋 Title: {policy.get('title', 'No title')}")
            logger.info(f"      📊 Score: {policy.get('relevance_score', 0):.2f}")
            logger.info(f"      🏢 Source: {policy.get('source', 'Unknown')}")
            content_preview = policy.get('content_excerpt', '')[:200] + "..." if len(policy.get('content_excerpt', '')) > 200 else policy.get('content_excerpt', '')
            logger.info(f"      📝 Content: {content_preview}")
                    
        if len(policies) > 5:
            logger.info(f"      ... and {len(policies) - 5} more policies")
        
        logger.info("🔍 END OF POLICY DATA - NOW SENDING TO CLAUDE SONNET 4")
        
        # Step 2: Prepare customer context for analysis
        customer_type = customer_data.get("customer_type", "individual")
        jurisdiction = customer_data.get("country", "Unknown")
        
        logger.info("🔍 CUSTOMER CONTEXT FOR ANALYSIS:")
        logger.info(f"   🏢 Using Customer Type: {customer_type}")
        logger.info(f"   🌍 Using Jurisdiction: {jurisdiction}")
        logger.info(f"   💰 Using Expected Volume: {customer_data.get('expected_volume', 'Not specified')}")
        logger.info(f"   💼 Using Source of Funds: {customer_data.get('source_of_funds', 'Not specified')}")
        logger.info(f"   📧 Using Email Domain: {customer_data.get('email', '').split('@')[-1] if customer_data.get('email') else 'Unknown'}")
        
        # Step 3: Create comprehensive analysis prompt - NO HARDCODED CALCULATIONS
        policy_analysis_prompt = f"""You are a KYC risk assessment specialist. Process the customer against the Risk Score Matrix policies found in the search results and determine the overall risk level.

CUSTOMER INFORMATION:
- ID: {customer_id}
- Type: {customer_type}
- Jurisdiction: {jurisdiction}
- Name: {customer_data.get('first_name', '')} {customer_data.get('last_name', '')}
- Expected Volume: {customer_data.get('expected_volume', 'Not specified')}
- Source of Funds: {customer_data.get('source_of_funds', 'Not specified')}
- Email Domain: {customer_data.get('email', '').split('@')[-1] if customer_data.get('email') else 'Unknown'}

POLICY SEARCH RESULTS FROM DATABASE:
{json.dumps(policies, indent=2)}

INSTRUCTIONS:
1. FIND THE APPLICABLE RISK MATRIX: Look for the "{determine_customer_risk_matrix(customer_type)}" in the search results

2. PROCESS THE POLICY SCORING RULES: The policies contain specific scoring rules and thresholds - use these to determine risk factors:
   - Find the base score for this customer type
   - Identify which risk factors apply based on customer profile
   - Note what the policies say about jurisdictional risk 
   - Check occupation-based risk categories
   - Review volume thresholds
   - Check behavioral/technical risk indicators

3. APPLY POLICY THRESHOLDS: The policies specify risk level classifications - use these exact thresholds to determine:
   - LOW: Based on policy threshold ranges
   - MEDIUM: Based on policy threshold ranges  
   - HIGH: Based on policy threshold ranges
   - VERY_HIGH: Based on policy threshold ranges

4. CHECK EDD TRIGGERS: Review if any Enhanced Due Diligence triggers from the policies apply regardless of score

5. SET REQUIREMENTS: Use the policy guidance for monitoring frequency, EDD requirements, human review needs

IMPORTANT: Use the exact scoring rules and thresholds found in the policy documents. The policies contain the numerical framework - process this information to determine the correct risk classification."""

        logger.info("🤖 Invoking Claude Sonnet 4 with structured output for final risk assessment...")
        
        # Step 4: Generate structured risk assessment
        analysis_llm = get_worker_llm()
        llm_with_structure = analysis_llm.with_structured_output(RiskAssessmentResult)
        
        final_assessment = await llm_with_structure.ainvoke([
            SystemMessage(content="You are a KYC risk assessment specialist. Calculate precise risk scores using Risk Score Matrix policies. Show your step-by-step calculations."),
            HumanMessage(content=policy_analysis_prompt)
        ])
        
        # Step 4.5: Assign numerical score based on risk level (no LLM calculation)
        numerical_score = _assign_numerical_score(final_assessment.overall_risk_level)
        
        # Step 4.6: Log what Claude Sonnet 4 returned
        logger.info("🤖 CLAUDE SONNET 4 STRUCTURED OUTPUT RECEIVED:")
        logger.info(f"   📊 Risk Level: {final_assessment.overall_risk_level}")
        logger.info(f"   📝 Recommendation: {final_assessment.recommendation}")
        logger.info(f"   📚 Policy Basis (preview): {final_assessment.policy_basis[:150]}...")
        logger.info(f"   🎯 Confidence: {final_assessment.confidence_score:.2f}")
        logger.info(f"   🔍 Risk Factors Count: {len(final_assessment.risk_factors)}")
        logger.info(f"   ⚡ EDD Required: {final_assessment.enhanced_due_diligence_required}")
        
        logger.info(f"🔢 NUMERICAL SCORE ASSIGNED: {numerical_score}/150 (based on {final_assessment.overall_risk_level} level)")
        
        # Step 5: Create final result with assigned numerical score
        final_result = final_assessment.model_dump()
        final_result["numerical_risk_score"] = numerical_score  # Add calculated score
        
        # Step 6: Log final results
        logger.info("✅ FINAL RISK ASSESSMENT COMPLETED")
        logger.info(f"   📊 Risk Level: {final_assessment.overall_risk_level}")
        logger.info(f"   🔢 Risk Score: {numerical_score}/150 (system-assigned)")
        logger.info(f"   📝 Recommendation: {final_assessment.recommendation}")
        logger.info(f"   ⚡ EDD Required: {final_assessment.enhanced_due_diligence_required}")
        logger.info(f"   🎯 Confidence: {final_assessment.confidence_score:.2f}")
        logger.info("🧠 ASSIMILATE KYC RESULTS WORKER COMPLETED")
        logger.info("=" * 60)
        
        return {
            "risk_evaluation": final_result,
            "messages": [HumanMessage(content=f"Risk assessment completed: {final_assessment.overall_risk_level} risk ({numerical_score}/150) - {final_assessment.recommendation}")]
        }
        
    except Exception as e:
        logger.error(f"❌ Risk analysis failed: {e}")
        raise  # Let the error bubble up - no fallback for analysis

# ==================== HELPER FUNCTIONS ====================

def _assign_numerical_score(risk_level: str) -> int:
    """
    Assign numerical score based on risk level classification
    
    This function assigns consistent numerical scores based on the risk level
    determined by Claude's policy analysis. No calculation involved - just mapping.
    """
    risk_level_upper = risk_level.upper().strip()
    
    # Map risk levels to numerical scores based on policy thresholds
    if risk_level_upper == "LOW":
        return 25  # Mid-point of LOW range (0-39)
    elif risk_level_upper == "MEDIUM":
        return 55  # Mid-point of MEDIUM range (40-69)
    elif risk_level_upper == "HIGH":
        return 80  # Mid-point of HIGH range (70-89)
    elif risk_level_upper == "VERY_HIGH":
        return 100  # Mid-point of VERY_HIGH range (90+)
    else:
        logger.warning(f"Unknown risk level: {risk_level}, defaulting to MEDIUM")
        return 55  # Default to MEDIUM if unknown

def determine_customer_risk_matrix(customer_type: str) -> str:
    """Determine which Risk Score Matrix applies to the customer"""
    customer_type_lower = customer_type.lower()
    
    if customer_type_lower in ['individual', 'person', 'personal']:
        return "Individual Customer Risk Score Matrix"
    elif customer_type_lower in ['company', 'corporate', 'corporation', 'business', 'llc', 'ltd']:
        return "Company Customer Risk Score Matrix"
    elif customer_type_lower in ['trust', 'foundation', 'settlement']:
        return "Trust Customer Risk Score Matrix"
    elif customer_type_lower in ['offshore', 'ibc', 'spv', 'special_purpose']:
        return "Offshore Entity Risk Score Matrix"
    else:
        # Default to individual for unknown types
        logger.warning(f"Unknown customer type: {customer_type}, defaulting to Individual matrix")
        return "Individual Customer Risk Score Matrix"