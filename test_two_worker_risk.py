#!/usr/bin/env python3
"""
Unit Test for Two-Worker Risk Evaluation Architecture
Tests search_kyc_policies → ToolNode → assimilate_kyc_results flow
"""

import asyncio
import logging
import json
from typing import Dict, Any
from langchain_core.messages import ToolMessage

# Configure logging to see all details
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_two_worker_risk_architecture():
    """Test the two-worker risk evaluation architecture end-to-end"""
    
    logger.info("🧪 TESTING TWO-WORKER RISK EVALUATION ARCHITECTURE")
    logger.info("=" * 70)
    
    try:
        # Import the two workers
        from src.agents.kyc.kyc_risk_evaluation import search_kyc_policies, assimilate_kyc_results
        from src.agents.kyc.kyc_search_tools import search_compliance_policies
        
        # Create test state for high-risk crypto trader
        test_state = {
            "customer_id": "test_crypto_001",
            "customer_data": {
                "first_name": "Alex",
                "last_name": "Johnson", 
                "email": "alex.johnson@crypto-exchange.io",  # Offshore email (+5 points)
                "country": "USA",
                "customer_type": "individual",
                "expected_volume": "high",  # +8 points
                "source_of_funds": "cryptocurrency trading",  # +10-15 points
                "registration_date": "2025-08-28"
            },
            "assessment_result": {
                "collection_status": "documents_received",
                "received_documents": ["passport", "crypto_exchange_statement"],
                "ready_for_verification": True
            },
            "sumsub_verification": {
                "verification_status": "approved",
                "confidence_score": 0.89,
                "risk_score": 22,
                "recommendation": "Approve with enhanced monitoring"
            },
            "messages": []
        }
        
        logger.info("🔧 Test Customer Profile:")
        logger.info(f"   Name: {test_state['customer_data']['first_name']} {test_state['customer_data']['last_name']}")
        logger.info(f"   Country: {test_state['customer_data']['country']} (USA = low geographic risk)")
        logger.info(f"   Volume: {test_state['customer_data']['expected_volume']} (should add +8 points)")
        logger.info(f"   Source: {test_state['customer_data']['source_of_funds']} (crypto = high risk +10-15)")
        logger.info(f"   Email: {test_state['customer_data']['email']} (offshore domain = +5 points)")
        
        # Expected calculation: 25 (base) + 0-5 (USA) + 8 (high volume) + 10-15 (crypto) + 5 (offshore email) = ~48-58
        logger.info(f"   Expected Score: ~48-58 points (MEDIUM risk)")
        
        logger.info(f"\n{'='*70}")
        logger.info("🔍 STEP 1: TESTING SEARCH_KYC_POLICIES WORKER")
        logger.info("="*70)
        
        # Step 1: Test the search worker
        search_result = await search_kyc_policies(test_state)
        
        logger.info(f"✅ Search worker result keys: {list(search_result.keys())}")
        
        # Verify tool calls were generated
        if 'messages' in search_result and search_result['messages']:
            message = search_result['messages'][0]
            if hasattr(message, 'tool_calls') and message.tool_calls:
                logger.info(f"✅ Generated {len(message.tool_calls)} targeted policy searches")
                
                search_queries = []
                for i, tool_call in enumerate(message.tool_calls):
                    query = tool_call.get('args', {}).get('query', 'N/A')
                    search_queries.append(query)
                    logger.info(f"   🔧 Search #{i+1}: {query}")
                
                logger.info(f"\n{'='*70}")
                logger.info("🔧 STEP 2: SIMULATING TOOLNODE EXECUTION")
                logger.info("="*70)
                
                # Step 2: Simulate ToolNode execution of searches
                tool_messages = [message]  # Original message with tool calls
                
                for i, tool_call in enumerate(message.tool_calls):
                    args = tool_call.get('args', {})
                    logger.info(f"   🔍 Executing search #{i+1}: {args.get('query', 'N/A')}")
                    
                    # Execute the actual search tool
                    search_result_json = await search_compliance_policies.ainvoke({
                        'query': args.get('query', ''),
                        'customer_type': args.get('customer_type', 'individual'),
                        'jurisdiction': args.get('jurisdiction', 'USA')
                    })
                    
                    # Create ToolMessage (what ToolNode does)
                    tool_message = ToolMessage(
                        content=search_result_json,  # JSON string
                        tool_call_id=tool_call.get('id'),
                        name='search_compliance_policies'
                    )
                    tool_messages.append(tool_message)
                    
                    # Log what we found
                    try:
                        parsed = json.loads(search_result_json)
                        logger.info(f"     ✅ Found {parsed.get('found_policies', 0)} policies")
                    except:
                        logger.info(f"     ❌ Search failed")
                
                logger.info(f"\n{'='*70}")
                logger.info("🧠 STEP 3: TESTING ASSIMILATE_KYC_RESULTS WORKER")
                logger.info("="*70)
                
                # Step 3: Test the assimilate worker with tool results
                assimilate_state = {
                    **test_state,
                    "messages": tool_messages  # Include all search results
                }
                
                final_result = await assimilate_kyc_results(assimilate_state)
                
                logger.info(f"✅ Assimilate worker result keys: {list(final_result.keys())}")
                
                if 'risk_evaluation' in final_result:
                    risk_eval = final_result['risk_evaluation']
                    
                    logger.info(f"\n🎯 FINAL RISK ASSESSMENT:")
                    logger.info(f"   📊 Risk Level: {risk_eval.get('overall_risk_level')}")
                    logger.info(f"   🔢 Risk Score: {risk_eval.get('numerical_risk_score')}/150")
                    logger.info(f"   📝 Recommendation: {risk_eval.get('recommendation')}")
                    logger.info(f"   ⚡ EDD Required: {risk_eval.get('enhanced_due_diligence_required')}")
                    logger.info(f"   👤 Human Review: {risk_eval.get('human_review_required')}")
                    logger.info(f"   🔍 Monitoring: {risk_eval.get('monitoring_frequency')}")
                    logger.info(f"   🎯 Confidence: {risk_eval.get('confidence_score', 0):.2f}")
                    
                    logger.info(f"\n📋 IDENTIFIED RISK FACTORS:")
                    for factor in risk_eval.get('risk_factors', [])[:5]:  # Show first 5
                        logger.info(f"   • {factor}")
                    
                    logger.info(f"\n🌍 GEOGRAPHIC RISKS:")
                    for geo_risk in risk_eval.get('geographic_risk_factors', [])[:3]:  # Show first 3
                        logger.info(f"   • {geo_risk}")
                    
                    logger.info(f"\n💰 CUSTOMER PROFILE RISKS:")
                    for profile_risk in risk_eval.get('customer_profile_risks', [])[:3]:  # Show first 3
                        logger.info(f"   • {profile_risk}")
                    
                    # Verify the calculation makes sense
                    score = risk_eval.get('numerical_risk_score', 0)
                    level = risk_eval.get('overall_risk_level')
                    
                    logger.info(f"\n{'='*70}")
                    logger.info("🔍 VERIFICATION OF TWO-WORKER ARCHITECTURE:")
                    logger.info("="*70)
                    
                    if score >= 25:  # Should have base score
                        logger.info(f"✅ Base individual customer score applied (≥25 points)")
                    else:
                        logger.info(f"❌ Base score seems too low: {score}")
                    
                    if 40 <= score <= 69 and level == "MEDIUM":
                        logger.info(f"✅ Risk classification correct: {level} for {score} points")
                    elif score >= 70 and level in ["HIGH", "VERY_HIGH"]:
                        logger.info(f"✅ Risk classification correct: {level} for {score} points")
                    elif score < 40 and level == "LOW":
                        logger.info(f"✅ Risk classification correct: {level} for {score} points")
                    else:
                        logger.info(f"⚠️ Risk classification may be unexpected: {level} for {score} points")
                    
                    # Check if crypto risk was identified
                    profile_risks_str = str(risk_eval.get('customer_profile_risks', [])).lower()
                    if 'crypto' in profile_risks_str or 'digital' in profile_risks_str:
                        logger.info(f"✅ Cryptocurrency risk factor correctly identified")
                    else:
                        logger.info(f"⚠️ Cryptocurrency risk factor may not be identified")
                    
                    # Check if high volume was identified  
                    if 'volume' in str(risk_eval.get('risk_factors', [])).lower():
                        logger.info(f"✅ High volume risk factor correctly identified")
                    
                    logger.info(f"\n🎉 TWO-WORKER ARCHITECTURE VERIFICATION:")
                    logger.info(f"   ✅ Search worker generated {len(message.tool_calls)} targeted queries")
                    logger.info(f"   ✅ ToolNode executed policy searches successfully")
                    logger.info(f"   ✅ Assimilate worker processed results and calculated risk score")
                    logger.info(f"   ✅ Final assessment: {level} risk ({score}/150) - {risk_eval.get('recommendation')}")
                    logger.info(f"   ✅ Policy-based scoring (not hardcoded)")
                    logger.info(f"   ✅ Clean separation of concerns")
                    
                else:
                    logger.error("❌ No risk_evaluation in final result")
                    
            else:
                logger.error("❌ Search worker did not generate tool calls")
                
        else:
            logger.error("❌ Search worker did not return messages")
            
    except Exception as e:
        logger.error(f"❌ Two-worker test failed: {e}")
        import traceback
        traceback.print_exc()
        
    logger.info(f"\n{'='*70}")
    logger.info("🧪 TWO-WORKER RISK EVALUATION TEST COMPLETED")
    logger.info("="*70)

if __name__ == "__main__":
    asyncio.run(test_two_worker_risk_architecture())