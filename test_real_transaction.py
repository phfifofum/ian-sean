#!/usr/bin/env python3
"""
Test Real Low-Risk Transaction Processing
=======================================

Submit the generated low-risk transaction and monitor the complete KYC workflow
to verify that it correctly assesses as LOW risk and returns "pass" decision.

Transaction Details:
- ID: TXN-20241208-12847  
- Amount: $12,630.0
- Customer: 24aa5597-d8be-4f2a-a072-198054151068
- Product: ee4b2bcd-aafe-4783-a063-ecc07243d35e
- Type: standard_sale, low risk, medium value tier
"""

import asyncio
import json
import aiohttp
import sys

async def submit_real_transaction():
    """Submit the generated transaction and monitor KYC processing"""
    print("🧪 REAL TRANSACTION TEST: TXN-20241208-12847")
    print("=" * 60)
    
    # KYC monitoring request data
    kyc_request = {
        "request_type": "monitoring",
        "customer_id": "24aa5597-d8be-4f2a-a072-198054151068",
        "user_query": "Monitor sale transaction TXN-20241208-12847 for $12,630.00 - analyze risk and compliance",
        "customer_data": {
            "transaction_id": "TXN-20241208-12847",
            "amount": 12630.0,
            "currency": "USD",
            "payment_method": "wire_transfer",
            "transaction_type": "sale",
            "customer_type": "existing",
            "aml_check_required": False,
            "source_of_funds_verified": True,
            "large_transaction_reported": False,
            "country_code": "US",
            "timestamp": "2024-12-08T10:00:00Z"
        }
    }
    
    print("📊 TRANSACTION DETAILS:")
    print(f"   Transaction ID: {kyc_request['customer_data']['transaction_id']}")
    print(f"   Amount: ${kyc_request['customer_data']['amount']:,.2f}")
    print(f"   Customer ID: {kyc_request['customer_id']}")
    print(f"   Payment Method: {kyc_request['customer_data']['payment_method']}")
    print(f"   Expected Risk Level: LOW")
    print(f"   Expected Decision: pass")
    print()
    
    try:
        async with aiohttp.ClientSession() as session:
            print("📤 Submitting KYC monitoring request...")
            
            # Submit KYC monitoring request (mimicking frontend)
            async with session.post(
                "http://localhost:8000/api/agents/kyc",
                json=kyc_request,
                headers={"Content-Type": "application/json"}
            ) as response:
                
                if response.status == 200:
                    result = await response.json()
                    print("✅ KYC monitoring completed successfully!")
                    print(f"   Request ID: {result.get('request_id', 'N/A')}")
                    print(f"   Workflow Status: {result.get('workflow_status', 'N/A')}")
                    
                    # Debug: Print full response
                    print(f"\n🔍 DEBUG - Full Response:")
                    print(json.dumps(result, indent=2)[:500] + "...")
                    
                    # Check KYC monitoring results
                    kyc_result = result
                    
                    print("\n🎯 KYC MONITORING RESULTS:")
                    print(f"   Final Decision: {kyc_result.get('final_decision', 'N/A')}")
                    print(f"   Risk Level: {kyc_result.get('risk_level', 'N/A')}")
                    print(f"   Workflow Status: {kyc_result.get('workflow_status', 'N/A')}")
                    print(f"   Task Status: {kyc_result.get('monitoring_supervisor_task_status', 'N/A')}")
                    
                    if 'decision_reasoning' in kyc_result:
                        print(f"   Decision Reasoning:")
                        for reason in kyc_result['decision_reasoning']:
                            print(f"     • {reason}")
                    
                    # Analysis of results
                    final_decision = kyc_result.get('final_decision', '')
                    risk_level = kyc_result.get('risk_level', '')
                    
                    print(f"\n📈 RESULT ANALYSIS:")
                    if risk_level == "LOW":
                        print(f"   ✅ Risk Level: LOW (CORRECT)")
                    else:
                        print(f"   ❌ Risk Level: {risk_level} (INCORRECT - should be LOW)")
                    
                    if final_decision == "pass":
                        print(f"   ✅ Decision: pass (CORRECT)")
                    else:
                        print(f"   ❌ Decision: {final_decision} (INCORRECT - should be pass)")
                    
                    # Overall assessment
                    test_passed = (risk_level == "LOW" and final_decision == "pass")
                    print(f"\n🏆 TEST RESULT: {'✅ PASSED' if test_passed else '❌ FAILED'}")
                    
                    if not test_passed:
                        print(f"\n🔍 ISSUE IDENTIFIED:")
                        print(f"   This $12,630 low-risk transaction should:")
                        print(f"   • Be assessed as LOW risk")
                        print(f"   • Return 'pass' decision")
                        print(f"   • NOT trigger investigation")
                    
                    return test_passed
                        
                elif response.status == 500:
                    error_text = await response.text()
                    print(f"❌ Server error creating sale: {error_text}")
                    return False
                else:
                    print(f"❌ Failed to create sale: HTTP {response.status}")
                    error_text = await response.text()
                    print(f"   Error: {error_text}")
                    return False
                    
    except Exception as e:
        print(f"❌ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Run the real transaction test"""
    print("🔥 REAL LOW-RISK TRANSACTION PROCESSING TEST")
    print("Testing the complete KYC workflow with actual transaction data\n")
    
    result = await submit_real_transaction()
    
    print("\n" + "🎉" * 30)
    print("REAL TRANSACTION TEST SUMMARY")
    print("🎉" * 30)
    
    if result:
        print("✅ Low-risk transaction correctly processed")
        print("The KYC monitoring supervisor is working properly!")
    else:
        print("❌ Low-risk transaction processing failed")
        print("Check backend logs for risk escalation issues")
    
    return 0 if result else 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)