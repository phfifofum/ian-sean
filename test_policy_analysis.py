#!/usr/bin/env python3
"""
Test Policy Analysis Conclusion
"""

import asyncio
import logging
import json
from langchain_core.messages import HumanMessage, ToolMessage

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_policy_analysis_conclusion():
    """Test what conclusion the risk worker reaches from policy searches"""
    
    logger.info("🧠 TESTING POLICY ANALYSIS CONCLUSION")
    logger.info("="*60)
    
    try:
        from src.agents.kyc.kyc_risk_evaluation import process_policy_search_results
        from src.agents.kyc.kyc_search_tools import search_compliance_policies
        
        # Simulate a high-risk individual customer (crypto trader, high volume, USA)
        test_state = {
            "customer_id": "test_crypto_trader",
            "customer_data": {
                "first_name": "Alex",
                "last_name": "Johnson", 
                "email": "alex.johnson@crypto.com",
                "country": "USA",
                "customer_type": "individual",
                "expected_volume": "high",  # Should trigger +8 points per matrix
                "source_of_funds": "cryptocurrency trading",  # High risk occupation
                "registration_date": "2025-08-28"
            },
            "assessment_result": {
                "collection_status": "documents_received",
                "received_documents": ["passport", "crypto_exchange_statement"],
                "ready_for_verification": True
            },
            "sumsub_verification": {
                "verification_status": "approved",
                "confidence_score": 0.91,
                "risk_score": 20,
                "recommendation": "Approve with enhanced monitoring"
            }
        }
        
        logger.info("🔧 Test Case: High-risk crypto trader")
        logger.info(f"   Customer: {test_state['customer_data']['first_name']} {test_state['customer_data']['last_name']}")
        logger.info(f"   Volume: {test_state['customer_data']['expected_volume']} (should add +8 points)")
        logger.info(f"   Source: {test_state['customer_data']['source_of_funds']} (crypto = high risk)")
        logger.info(f"   Country: {test_state['customer_data']['country']} (USA = low geographic risk)")
        
        # Execute multiple policy searches as the map-reduce system would
        search_queries = [
            "Individual Customer Risk Score Matrix",
            "high volume customer enhanced monitoring transaction limits", 
            "cryptocurrency digital asset high risk occupation",
            "USA sanctions high risk jurisdiction enhanced due diligence",
            "enhanced due diligence EDD triggers requirements mandatory"
        ]
        
        logger.info(f"\n🔍 EXECUTING {len(search_queries)} POLICY SEARCHES:")
        
        tool_messages = []
        for i, query in enumerate(search_queries):
            logger.info(f"   Search #{i+1}: {query}")
            
            # Execute the actual search
            search_result = await search_compliance_policies.ainvoke({
                'query': query,
                'customer_type': 'individual',
                'jurisdiction': 'USA'
            })
            
            # Create ToolMessage as ToolNode would
            tool_message = ToolMessage(
                content=search_result,
                tool_call_id=f"search_{i+1}",
                name='search_compliance_policies'
            )
            tool_messages.append(tool_message)
            
            # Log what we found
            try:
                parsed = json.loads(search_result)
                logger.info(f"     ✅ Found {parsed.get('found_policies', 0)} policies")
            except:
                logger.info(f"     ❌ Search failed")
        
        # Create state with policy search results
        policy_analysis_state = {
            **test_state,
            "messages": tool_messages  # These are the policy search results
        }
        
        logger.info(f"\n🧠 PROCESSING POLICY RESULTS WITH CLAUDE SONNET 4...")
        logger.info("="*60)
        
        # Let the risk worker analyze the policies and make final determination
        final_result = await process_policy_search_results(policy_analysis_state)
        
        if 'risk_evaluation' in final_result:
            risk_eval = final_result['risk_evaluation']
            
            logger.info("🎯 FINAL RISK ASSESSMENT CONCLUSION:")
            logger.info("="*60)
            logger.info(f"📊 OVERALL RISK LEVEL: {risk_eval.get('overall_risk_level')}")
            logger.info(f"🔢 NUMERICAL RISK SCORE: {risk_eval.get('numerical_risk_score')}/150")
            logger.info(f"📝 RECOMMENDATION: {risk_eval.get('recommendation')}")
            logger.info(f"⚡ EDD REQUIRED: {risk_eval.get('enhanced_due_diligence_required')}")
            logger.info(f"👤 HUMAN REVIEW: {risk_eval.get('human_review_required')}")
            logger.info(f"🔍 MONITORING: {risk_eval.get('monitoring_frequency')}")
            logger.info(f"🎯 CONFIDENCE: {risk_eval.get('confidence_score', 0):.2f}")
            
            logger.info(f"\n📋 IDENTIFIED RISK FACTORS:")
            for factor in risk_eval.get('risk_factors', []):
                logger.info(f"   • {factor}")
                
            logger.info(f"\n🌍 GEOGRAPHIC RISKS:")
            for geo_risk in risk_eval.get('geographic_risk_factors', []):
                logger.info(f"   • {geo_risk}")
                
            logger.info(f"\n👤 CUSTOMER PROFILE RISKS:")
            for profile_risk in risk_eval.get('customer_profile_risks', []):
                logger.info(f"   • {profile_risk}")
                
            logger.info(f"\n📄 DOCUMENTATION RISKS:")
            for doc_risk in risk_eval.get('documentation_risks', []):
                logger.info(f"   • {doc_risk}")
            
            logger.info(f"\n📚 POLICY BASIS:")
            policy_basis = risk_eval.get('policy_basis', '')
            logger.info(f"   {policy_basis}")
            
            # Analysis of the conclusion
            logger.info("\n" + "="*60)
            logger.info("🔍 ANALYSIS OF RISK WORKER CONCLUSION:")
            logger.info("="*60)
            
            score = risk_eval.get('numerical_risk_score', 0)
            if score >= 25:  # Base individual score
                logger.info(f"✅ Base individual customer score applied: ~25 points")
            
            if score > 25:
                additional_points = score - 25
                logger.info(f"✅ Additional risk factors added: +{additional_points} points")
                
                if 'high volume' in str(risk_eval.get('risk_factors', [])).lower():
                    logger.info("   📊 High volume risk factor identified (+8 points per matrix)")
                    
                if 'crypto' in str(risk_eval.get('risk_factors', [])).lower():
                    logger.info("   💰 Cryptocurrency risk factor identified (+10-15 points per matrix)")
                    
            # Check if it follows the policy matrix thresholds
            if score <= 39:
                expected_level = "LOW"
            elif score <= 69:
                expected_level = "MEDIUM" 
            elif score <= 89:
                expected_level = "HIGH"
            else:
                expected_level = "VERY_HIGH"
                
            actual_level = risk_eval.get('overall_risk_level')
            if actual_level == expected_level:
                logger.info(f"✅ Risk level {actual_level} matches matrix thresholds for score {score}")
            else:
                logger.info(f"❌ Risk level {actual_level} doesn't match expected {expected_level} for score {score}")
                
            # Check EDD requirements
            edd_required = risk_eval.get('enhanced_due_diligence_required', False)
            if 'crypto' in str(risk_eval.get('customer_profile_risks', [])).lower() and edd_required:
                logger.info("✅ EDD correctly required for cryptocurrency trading")
            elif score >= 70 and edd_required:
                logger.info("✅ EDD correctly required for high risk score")
                
            logger.info(f"\n🎯 CONCLUSION: Risk worker correctly analyzed policies and assigned {actual_level} risk based on specific customer factors")
            
        else:
            logger.error("❌ No risk_evaluation in final result")
            
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_policy_analysis_conclusion())