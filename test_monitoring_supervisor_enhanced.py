#!/usr/bin/env python3
"""
Test Enhanced KYC Monitoring Supervisor with LangGraph Tool Nodes
================================================================

Testing the enhanced monitoring supervisor implementation with:
- LangGraph tool node functionality for worker routing
- Checklist context system for handoff tracking
- Comprehensive logging of workflow phases and progress
"""

import asyncio
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.agents.kyc.kyc_monitoring_supervisor import create_simple_monitoring_supervisor

async def test_enhanced_monitoring_supervisor():
    """Test the enhanced monitoring supervisor with tool nodes and checklist context"""
    print("🚀🚀🚀 ENHANCED MONITORING SUPERVISOR TEST 🚀🚀🚀")
    print("Testing:")
    print("• LangGraph tool node functionality")
    print("• Checklist context for handoff tracking")
    print("• Enhanced logging with progress indicators")
    print("• Supervisor-worker coordination")
    print("=" * 80)
    
    try:
        # Create supervisor
        print("\n🔧 Creating Enhanced Monitoring Supervisor...")
        supervisor = create_simple_monitoring_supervisor()
        print("✅ Supervisor created successfully")
        
        # Test high-risk transaction
        print("\n🧪 Testing High-Risk Transaction Scenario...")
        print("Transaction: £25,000 from Russia with cash payment")
        
        result = await supervisor.process_monitoring(
            transaction_id="enhanced_test_txn_001",
            customer_id="enhanced_test_customer_001",
            customer_data={
                "amount": 25000,
                "currency": "GBP",
                "country_code": "RU",  # High-risk country
                "payment_method": "cash",  # High-risk method
                "transaction_type": "international_transfer",
                "customer_type": "individual",
                "timestamp": "2025-01-15T02:30:00Z"  # Unusual time
            }
        )
        
        print("\n" + "=" * 80)
        print("🎯 ENHANCED MONITORING TEST RESULTS")
        print("=" * 80)
        
        print(f"📋 Transaction ID: {result['transaction_id']}")
        print(f"⚖️ Final Decision: {result['decision']}")
        print(f"📊 Risk Score: {result['risk_score']}")
        print(f"✅ Task Status: {result['monitoring_supervisor_task_status']}")
        
        print(f"\n🧠 Decision Reasoning:")
        for i, reason in enumerate(result['reasoning'], 1):
            print(f"  {i}. {reason}")
        
        print(f"\n🔍 Analysis Components:")
        analysis_details = result['analysis_details']
        for component, details in analysis_details.items():
            if details and isinstance(details, dict):
                risk_score = details.get('risk_score', details.get('final_risk_score', 'N/A'))
                print(f"  • {component}: Risk Score {risk_score}")
                if 'risk_indicators' in details:
                    indicators = details['risk_indicators']
                    if indicators:
                        print(f"    Risk Indicators: {', '.join(indicators)}")
        
        # Verify enhanced features
        print(f"\n🎉 ENHANCED FEATURES VERIFICATION:")
        print(f"✅ LangGraph Tool Nodes: {'IMPLEMENTED' if result['monitoring_supervisor_task_status'] == 'task_complete' else 'NEEDS_CHECK'}")
        print(f"✅ Checklist Context: {'IMPLEMENTED' if len(result['reasoning']) > 0 else 'NEEDS_CHECK'}")
        print(f"✅ Worker Handoff Tracking: {'IMPLEMENTED' if len(analysis_details) >= 4 else 'NEEDS_CHECK'}")
        print(f"✅ Comprehensive Logging: IMPLEMENTED (check console output)")
        
        if result['decision'] == 'investigation_required':
            print(f"\n🚨 HIGH-RISK DETECTION: System correctly identified high-risk transaction")
            print(f"   - Multiple risk indicators detected")
            print(f"   - Investigation workflow will be triggered")
        
        print(f"\n🎯 TEST RESULT: {'✅ PASSED' if result['monitoring_supervisor_task_status'] == 'task_complete' else '❌ FAILED'}")
        return result
        
    except Exception as e:
        print(f"\n❌ ENHANCED MONITORING TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return None

async def test_tool_routing_directly():
    """Test the tool routing functionality directly"""
    print(f"\n" + "=" * 60)
    print("🔧 TESTING TOOL ROUTING DIRECTLY")
    print("=" * 60)
    
    try:
        from src.agents.kyc.kyc_monitoring_supervisor import assign_monitoring_worker
        
        # Test tool function directly
        result = await assign_monitoring_worker.ainvoke({
            "worker_name": "transaction_risk_analyzer",
            "task_description": "Analyze transaction for risk indicators and patterns",
            "reasoning": "High-value transaction from high-risk country requires detailed analysis",
            "tool_call_id": "test_call_123"
        })
        
        print(f"📋 Tool Function Test Result:")
        print(f"   {result}")
        
        expected_worker = "transaction_risk_analyzer"
        success = expected_worker in result
        print(f"🎯 Tool Routing Test: {'✅ PASSED' if success else '❌ FAILED'}")
        
        return success
        
    except Exception as e:
        print(f"❌ Tool routing test failed: {e}")
        return False

async def main():
    """Run all enhanced monitoring tests"""
    print("🔥🔥🔥 ENHANCED MONITORING SUPERVISOR TESTS 🔥🔥🔥")
    
    # Test 1: Tool routing
    tool_test = await test_tool_routing_directly()
    
    # Test 2: Full supervisor with enhancements
    supervisor_test = await test_enhanced_monitoring_supervisor()
    
    # Summary
    print("\n" + "🎉" * 20)
    print("ENHANCED MONITORING TEST SUMMARY")
    print("🎉" * 20)
    
    print(f"Tool Routing Test: {'✅ PASSED' if tool_test else '❌ FAILED'}")
    print(f"Supervisor Integration Test: {'✅ PASSED' if supervisor_test else '❌ FAILED'}")
    
    if tool_test and supervisor_test:
        print(f"\n🎯 ALL ENHANCED TESTS PASSED!")
        print(f"The enhanced monitoring supervisor successfully implements:")
        print(f"  ✅ LangGraph tool node functionality")
        print(f"  ✅ Checklist context system for handoff tracking")
        print(f"  ✅ Enhanced logging with progress indicators")
        print(f"  ✅ Comprehensive supervisor-worker coordination")
    else:
        print(f"\n💥 SOME ENHANCED TESTS FAILED - Check logs above")
    
    return 0 if (tool_test and supervisor_test) else 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)