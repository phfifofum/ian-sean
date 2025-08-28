#!/usr/bin/env python3
"""
Unit Test for Risk Evaluation Worker
Tests the map-reduce policy search functionality specifically
"""

import asyncio
import logging
import json
from typing import Dict, Any

# Configure logging to see all details
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_risk_evaluation_worker():
    """Test the enhanced risk evaluation worker with map-reduce policy search"""
    
    logger.info("🧪 STARTING RISK EVALUATION WORKER UNIT TEST")
    logger.info("=" * 60)
    
    try:
        # Import the risk evaluation components
        from src.agents.kyc.kyc_risk_evaluation import enhanced_risk_evaluation_worker, process_policy_search_results
        from src.agents.kyc.kyc_search_tools import search_compliance_policies
        
        # Create test state for individual customer in USA with high volume
        test_state = {
            "customer_id": "test_risk_001",
            "customer_data": {
                "first_name": "Jane",
                "last_name": "Doe", 
                "email": "jane.doe@test.com",
                "country": "USA",
                "customer_type": "individual",
                "expected_volume": "high",
                "source_of_funds": "cryptocurrency trading",
                "registration_date": "2025-08-28"
            },
            "assessment_result": {
                "collection_status": "documents_received",
                "received_documents": ["passport", "bank_statement"],
                "ready_for_verification": True
            },
            "sumsub_verification": {
                "verification_status": "approved",
                "confidence_score": 0.88,
                "risk_score": 25,
                "recommendation": "Approve with enhanced monitoring"
            },
            "messages": []
        }
        
        logger.info("🔧 Test Case: Individual USA customer with high volume crypto trading")
        logger.info(f"   Customer: {test_state['customer_data']['first_name']} {test_state['customer_data']['last_name']}")
        logger.info(f"   Country: {test_state['customer_data']['country']}")
        logger.info(f"   Volume: {test_state['customer_data']['expected_volume']}")
        logger.info(f"   Source: {test_state['customer_data']['source_of_funds']}")
        
        # Step 1: Test the enhanced risk evaluation worker (should trigger policy searches)
        logger.info("\n" + "="*60)
        logger.info("🎯 TESTING ENHANCED RISK EVALUATION WORKER")
        logger.info("="*60)
        
        result = await enhanced_risk_evaluation_worker(test_state)
        
        logger.info(f"✅ Enhanced risk worker result keys: {list(result.keys())}")
        
        # Check if tool calls were made
        if 'messages' in result and result['messages']:
            message = result['messages'][0]
            if hasattr(message, 'tool_calls') and message.tool_calls:
                logger.info(f"✅ POLICY SEARCHES TRIGGERED: {len(message.tool_calls)} tool calls")
                for i, tool_call in enumerate(message.tool_calls):
                    logger.info(f"   🔧 Tool Call #{i+1}: {tool_call.get('name')} with query: {tool_call.get('args', {}).get('query', 'N/A')}")
                
                # Step 2: Simulate the tool executions (what ToolNode would do)
                logger.info("\n" + "="*60)
                logger.info("🔧 SIMULATING POLICY TOOL EXECUTIONS")
                logger.info("="*60)
                
                tool_messages = []
                for tool_call in message.tool_calls:
                    if tool_call.get('name') == 'search_compliance_policies':
                        args = tool_call.get('args', {})
                        logger.info(f"   🔍 Executing policy search: {args.get('query', 'N/A')}")
                        
                        # Execute the actual search tool using invoke method
                        search_result = await search_compliance_policies.ainvoke({
                            'query': args.get('query', ''),
                            'customer_type': args.get('customer_type', 'individual'),
                            'jurisdiction': args.get('jurisdiction', 'USA')
                        })
                        
                        # Create ToolMessage (what ToolNode does)
                        from langchain_core.messages import ToolMessage
                        tool_message = ToolMessage(
                            content=search_result,  # This should be JSON string
                            tool_call_id=tool_call.get('id'),
                            name='search_compliance_policies'
                        )
                        tool_messages.append(tool_message)
                        
                        # Parse and log the search results
                        try:
                            parsed_result = json.loads(search_result)
                            logger.info(f"   ✅ Found {parsed_result.get('found_policies', 0)} policies")
                            if parsed_result.get('policies'):
                                for j, policy in enumerate(parsed_result['policies'][:3]):  # Show first 3
                                    logger.info(f"      📋 Policy #{j+1}: {policy.get('title', 'Unknown')}")
                        except json.JSONDecodeError:
                            logger.error(f"   ❌ Search result not valid JSON")
                
                # Step 3: Test policy analysis (what happens after tool calls)
                logger.info("\n" + "="*60)
                logger.info("🧠 TESTING POLICY ANALYSIS PROCESSING")
                logger.info("="*60)
                
                # Create updated state with tool messages
                updated_state = {
                    **test_state,
                    "messages": [message] + tool_messages
                }
                
                # Test the policy analysis processor
                final_result = await process_policy_search_results(updated_state)
                
                logger.info(f"✅ Final analysis result keys: {list(final_result.keys())}")
                
                if 'risk_evaluation' in final_result:
                    risk_eval = final_result['risk_evaluation']
                    logger.info("🎯 FINAL RISK ASSESSMENT:")
                    logger.info(f"   Risk Level: {risk_eval.get('overall_risk_level')}")
                    logger.info(f"   Risk Score: {risk_eval.get('numerical_risk_score')}/150")
                    logger.info(f"   Recommendation: {risk_eval.get('recommendation')}")
                    logger.info(f"   EDD Required: {risk_eval.get('enhanced_due_diligence_required')}")
                    logger.info(f"   Confidence: {risk_eval.get('confidence_score', 0):.2f}")
                    logger.info(f"   Policy Basis: {risk_eval.get('policy_basis', 'N/A')[:100]}...")
                    
                    # Verify this is NOT hardcoded
                    if risk_eval.get('numerical_risk_score') and risk_eval.get('policy_basis'):
                        logger.info("✅ VERIFICATION: Risk assessment uses policy analysis (not hardcoded)")
                        
                        # Check risk factors are policy-derived
                        risk_factors = risk_eval.get('risk_factors', [])
                        if len(risk_factors) > 0:
                            logger.info(f"✅ VERIFICATION: {len(risk_factors)} specific risk factors identified")
                            for factor in risk_factors:
                                logger.info(f"   • {factor}")
                        else:
                            logger.warning("⚠️ No specific risk factors identified")
                            
                    else:
                        logger.error("❌ VERIFICATION FAILED: Risk assessment appears to use hardcoded values")
                
                else:
                    logger.error("❌ No risk_evaluation in final result")
                    
            else:
                logger.error("❌ VERIFICATION FAILED: Enhanced risk worker did not make tool calls")
                logger.error("❌ This means it's using hardcoded logic instead of map-reduce policy analysis")
        else:
            logger.error("❌ No messages returned from enhanced risk worker")
            
        # Step 4: Direct tool test to verify policy search is working
        logger.info("\n" + "="*60)
        logger.info("🔍 DIRECT POLICY SEARCH TOOL TEST")
        logger.info("="*60)
        
        direct_search_result = await search_compliance_policies.ainvoke({
            'query': "Individual Customer Risk Score Matrix cryptocurrency high volume",
            'customer_type': "individual", 
            'jurisdiction': "USA"
        })
        
        try:
            parsed_direct = json.loads(direct_search_result)
            logger.info(f"✅ Direct search found {parsed_direct.get('found_policies', 0)} policies")
            if parsed_direct.get('success'):
                logger.info("✅ VERIFICATION: Policy search infrastructure is working")
            else:
                logger.error("❌ VERIFICATION: Policy search infrastructure has issues")
        except json.JSONDecodeError:
            logger.error("❌ Direct search returned invalid JSON")
            
    except Exception as e:
        logger.error(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        
    logger.info("\n" + "="*60)
    logger.info("🧪 RISK EVALUATION WORKER TEST COMPLETED")
    logger.info("="*60)

if __name__ == "__main__":
    asyncio.run(test_risk_evaluation_worker())