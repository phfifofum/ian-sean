#!/usr/bin/env python3
"""
Direct test of the PostgreSQL trigger handler to debug why it's not awaiting properly
"""

import asyncio
import sys
import os
import logging

# Add the src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Configure logging to match main.py
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

from agents.kyc.kyc_workflows import create_master_supervisor_workflow, create_kyc_request

async def test_trigger_handler_direct():
    """Test the trigger handler logic directly"""
    
    print("🧪 Testing PostgreSQL Trigger Handler Logic")
    print("=" * 60)
    
    # Simulate the exact request that PostgreSQL trigger sends
    trigger_request_data = {
        "trigger_type": "onboarding",
        "query": "New customer onboarding required for James Harrison (ID: CU00000057, Email: test@example.com, Country: GBR, Expected Volume: Not specified, PEP: No)",
        "customer_data": {
            "customer_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
            "customer_number": "CU00000057", 
            "customer_type": "individual",
            "first_name": "James",
            "last_name": "Harrison",
            "email": "test@example.com",
            "country": "GBR",
            "is_pep": False,
            "expected_monthly_volume": None,
            "trading_experience": "beginner",
            "kyc_status": "pending",
            "created_at": "2025-01-25T18:46:41.000Z"
        }
    }
    
    print("📝 Request data:")
    print(f"  Trigger Type: {trigger_request_data['trigger_type']}")
    print(f"  Customer: {trigger_request_data['customer_data']['first_name']} {trigger_request_data['customer_data']['last_name']}")
    print(f"  Customer Number: {trigger_request_data['customer_data']['customer_number']}")
    print(f"  Country: {trigger_request_data['customer_data']['country']}")
    print(f"  PEP Status: {trigger_request_data['customer_data']['is_pep']}")
    
    try:
        # Test 1: Create the new master supervisor workflow
        print("\n🔧 Test 1: Creating master supervisor workflow...")
        workflow = create_master_supervisor_workflow()
        print("✅ Master supervisor workflow created successfully")
        
        # Test 2: Create KYC request using new function
        print("\n🔧 Test 2: Creating KYC request with new function...")
        kyc_request = create_kyc_request(
            request_type="onboarding",
            customer_id=trigger_request_data['customer_data']['customer_number'],
            user_query=trigger_request_data['query'],
            customer_data=trigger_request_data['customer_data']
        )
        print("✅ KYC request created successfully")
        print(f"   Request ID: {kyc_request['request_id']}")
        print(f"   Request Type: {kyc_request['request_type']}")
        print(f"   Customer ID: {kyc_request['customer_id']}")
        print(f"   Workflow Status: {kyc_request['workflow_status']}")
        
        # Test 3: Execute the workflow (this is what should be happening)
        print("\n🚀 Test 3: Executing master supervisor workflow...")
        print("This is what the trigger handler SHOULD be doing but isn't...")
        
        result = await workflow.ainvoke(kyc_request)
        
        print("\n📊 Workflow Results:")
        print("=" * 40)
        print(f"Request ID: {result.get('request_id', 'Unknown')}")
        print(f"Workflow Status: {result.get('workflow_status', 'Unknown')}")
        print(f"Assigned Supervisor: {result.get('assigned_supervisor', 'None')}")
        
        # Check if we got the detailed workflow execution logs
        messages = result.get('messages', [])
        print(f"\nMessage Count: {len(messages)}")
        if messages:
            print("Recent Messages (this is what should appear in UI logs):")
            for i, msg in enumerate(messages[-5:], 1):
                msg_content = getattr(msg, 'content', str(msg))
                print(f"  {i}. {msg_content[:100]}...")
        
        # Check final result
        final_result = result.get('final_result')
        if final_result:
            print(f"\nFinal Result: {final_result.get('summary', 'No summary')}")
        
        print(f"\n✅ Master supervisor workflow executed successfully!")
        print("🔍 This shows the workflow DOES work when called correctly")
        print("❌ The trigger handler in main.py must be using old workflow/state")
        
        return result
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    result = asyncio.run(test_trigger_handler_direct())