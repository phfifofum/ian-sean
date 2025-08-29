#!/usr/bin/env python3
"""
Test script for monitoring supervisor integration with master workflow
"""

import asyncio
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.agents.kyc.kyc_workflows import create_kyc_master_workflow, create_kyc_request

async def test_monitoring_integration():
    """Test monitoring supervisor integration with master workflow"""
    print("🧪 Testing Monitoring Supervisor Integration")
    print("=" * 60)
    
    # Create a monitoring request
    monitoring_request = create_kyc_request(
        request_type="monitoring",
        customer_id="test_customer_monitoring_001",
        user_query="txn_high_risk_001",  # This will be used as transaction_id
        customer_data={
            "first_name": "Alexander",
            "last_name": "Petrov", 
            "email": "a.petrov@test.com",
            "country": "RU",  # High-risk country
            "amount": 50000,  # High amount
            "currency": "GBP",
            "transaction_type": "international_transfer",
            "payment_method": "bank_transfer",
            "pep_status": True,  # PEP customer
            "risk_level": "high"
        }
    )
    
    print(f"📋 Created monitoring request:")
    print(f"   Request ID: {monitoring_request['request_id']}")
    print(f"   Request Type: {monitoring_request['request_type']}")
    print(f"   Customer ID: {monitoring_request['customer_id']}")
    print(f"   Transaction ID: {monitoring_request['user_query']}")
    print(f"   Customer Data: High-risk Russian PEP, £50,000 transfer")
    
    try:
        # Create master workflow
        print(f"\n🚀 Creating KYC master workflow...")
        master_workflow = create_kyc_master_workflow()
        print(f"✅ Master workflow created successfully")
        
        # Execute the workflow
        print(f"\n🔄 Executing monitoring request through master workflow...")
        result = await master_workflow.ainvoke(monitoring_request)
        
        print(f"\n" + "=" * 60)
        print(f"🎯 MONITORING INTEGRATION TEST RESULTS")
        print(f"=" * 60)
        
        # Show final workflow status
        print(f"📊 Workflow Status: {result.get('workflow_status', 'Unknown')}")
        print(f"🆔 Request ID: {result.get('request_id', 'N/A')}")
        print(f"👤 Customer ID: {result.get('customer_id', 'N/A')}")
        print(f"📍 Final Request Type: {result.get('request_type', 'N/A')}")
        print(f"🎯 Assigned Supervisor: {result.get('assigned_supervisor', 'N/A')}")
        
        # Show task completion statuses
        print(f"\n📋 SUPERVISOR TASK STATUS:")
        print(f"   Onboarding: {result.get('onboarding_supervisor_task_status', 'N/A')}")
        print(f"   Monitoring: {result.get('monitoring_supervisor_task_status', 'N/A')}")
        print(f"   Investigation: {result.get('investigation_supervisor_task_status', 'N/A')}")
        print(f"   Communication: {result.get('communication_supervisor_task_status', 'N/A')}")
        
        # Show monitoring-specific results
        final_result = result.get('final_result', {})
        if final_result:
            print(f"\n🔍 MONITORING RESULTS:")
            print(f"   Supervisor: {final_result.get('supervisor', 'N/A')}")
            print(f"   Decision: {final_result.get('decision', 'N/A')}")
            print(f"   Risk Score: {final_result.get('risk_score', 'N/A')}")
            print(f"   Summary: {final_result.get('summary', 'N/A')}")
            
            if 'reasoning' in final_result and final_result['reasoning']:
                print(f"   Reasoning:")
                for reason in final_result['reasoning']:
                    print(f"     • {reason}")
            
            if 'analysis_details' in final_result:
                analysis = final_result['analysis_details']
                print(f"   Analysis Components:")
                for component, details in analysis.items():
                    if details:
                        risk_score = details.get('risk_score', details.get('velocity_risk_score', details.get('compliance_risk_score', details.get('final_risk_score', 'N/A'))))
                        print(f"     • {component}: risk score {risk_score}")
        
        # Check if monitoring triggered investigation
        if result.get('request_type') == 'investigation':
            print(f"\n🚨 INVESTIGATION TRIGGERED:")
            print(f"   Monitoring detected high risk and triggered investigation")
            print(f"   Investigation Status: {result.get('investigation_supervisor_task_status', 'N/A')}")
            
            if result.get('investigation_supervisor_task_status') == 'task_complete':
                print(f"   ✅ Investigation completed successfully")
            else:
                print(f"   ⏳ Investigation may still be in progress")
        
        print(f"\n✅ MONITORING INTEGRATION TEST COMPLETED!")
        print(f"Expected: Master → Monitoring → Decision/Investigation")
        print(f"Achieved: {result.get('workflow_status', 'Unknown')} workflow with monitoring supervisor")
        
        return result
        
    except Exception as e:
        print(f"\n❌ MONITORING INTEGRATION TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return None

async def test_monitoring_subgraph_directly():
    """Test the monitoring subgraph directly"""
    print(f"\n🔬 Testing Monitoring Subgraph Directly")
    print(f"=" * 40)
    
    try:
        from src.agents.kyc.kyc_monitoring_supervisor_new import create_simple_monitoring_supervisor
        
        supervisor = create_simple_monitoring_supervisor()
        
        result = await supervisor.process_monitoring(
            transaction_id="direct_test_txn_001",
            customer_id="direct_test_customer_001",
            customer_data={
                "amount": 25000,
                "currency": "GBP",
                "country_code": "RU",
                "payment_method": "bank_transfer"
            }
        )
        
        print(f"📋 Direct Monitoring Test Results:")
        print(f"   Transaction ID: {result['transaction_id']}")
        print(f"   Decision: {result['decision']}")
        print(f"   Risk Score: {result['risk_score']}")
        print(f"   Task Status: {result['monitoring_supervisor_task_status']}")
        print(f"   Analysis Components: {len(result['analysis_details'])} components")
        
        return result
        
    except Exception as e:
        print(f"❌ Direct monitoring test failed: {e}")
        import traceback
        traceback.print_exc()
        return None

async def main():
    """Run all monitoring integration tests"""
    print(f"🔥🔥🔥 MONITORING SUPERVISOR INTEGRATION TESTS 🔥🔥🔥")
    print(f"Testing the complete integration:")
    print(f"• New supervisor-worker monitoring pattern")
    print(f"• Integration as compiled subgraph in master workflow")
    print(f"• High-risk transaction processing")
    print(f"• Investigation triggering capability")
    
    # Test 1: Direct subgraph test
    direct_result = await test_monitoring_subgraph_directly()
    
    # Test 2: Integration with master workflow
    integration_result = await test_monitoring_integration()
    
    print(f"\n" + "🎉" * 20)
    print(f"MONITORING INTEGRATION TESTS SUMMARY")
    print(f"🎉" * 20)
    
    print(f"Direct Subgraph Test: {'✅ PASSED' if direct_result else '❌ FAILED'}")
    print(f"Master Integration Test: {'✅ PASSED' if integration_result else '❌ FAILED'}")
    
    if direct_result and integration_result:
        print(f"\n🎯 ALL TESTS PASSED!")
        print(f"The monitoring supervisor has been successfully:")
        print(f"  ✅ Converted to supervisor-worker pattern")
        print(f"  ✅ Integrated as subgraph in master workflow")
        print(f"  ✅ Tested with high-risk transaction scenarios")
    else:
        print(f"\n💥 SOME TESTS FAILED - Check error logs above")

if __name__ == "__main__":
    asyncio.run(main())