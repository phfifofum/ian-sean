#!/usr/bin/env python3
"""
Test the KYC Master Supervisor workflow
"""

import asyncio
import sys
import os

# Add the src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from agents.kyc.kyc_workflows import create_master_supervisor_workflow, create_kyc_request

async def test_kyc_master_workflow():
    """Test the complete KYC master supervisor workflow"""
    
    print("🧪 Testing KYC Master Supervisor Workflow")
    print("=" * 60)
    
    try:
        # Create the workflow
        workflow = create_master_supervisor_workflow()
        print("✅ Master supervisor workflow created successfully")
        
        # Create a test onboarding request
        test_request = create_kyc_request(
            request_type="onboarding",
            customer_id="test-customer-001",
            user_query="New customer onboarding for John Smith",
            customer_data={
                "first_name": "John",
                "last_name": "Smith",
                "email": "john.smith@example.com",
                "country": "GBR",
                "pep_status": False,
                "high_value_customer": False,
                "sanctions_hit": False
            }
        )
        
        print(f"✅ Created onboarding request: {test_request['request_id']}")
        print(f"   Customer: {test_request['customer_data']['first_name']} {test_request['customer_data']['last_name']}")
        print(f"   Type: {test_request['request_type']}")
        print(f"   Status: {test_request['workflow_status']}")
        
        # Test workflow execution
        print("\n🚀 Starting workflow execution...")
        
        # Execute the workflow
        result = await workflow.ainvoke(test_request)
        
        print("\n📊 Workflow Results:")
        print("=" * 40)
        print(f"Request ID: {result.get('request_id', 'Unknown')}")
        print(f"Workflow Status: {result.get('workflow_status', 'Unknown')}")
        print(f"Assigned Supervisor: {result.get('assigned_supervisor', 'None')}")
        
        # Check final result
        final_result = result.get('final_result')
        if final_result:
            print(f"Final Result Available: Yes")
            print(f"Summary: {final_result.get('summary', 'No summary')}")
            print(f"Status: {final_result.get('status', 'Unknown')}")
            
            # Check onboarding components
            components = final_result.get('components', {})
            if components:
                print("\nOnboarding Components:")
                for comp_name, comp_data in components.items():
                    if comp_data:
                        print(f"  ✅ {comp_name}: Available")
                    else:
                        print(f"  ❌ {comp_name}: Missing")
        else:
            print(f"Final Result Available: No")
        
        # Check message history
        messages = result.get('messages', [])
        if messages:
            print(f"\nMessage Count: {len(messages)}")
            print("Recent Messages:")
            for i, msg in enumerate(messages[-3:], 1):  # Show last 3 messages
                msg_content = getattr(msg, 'content', str(msg))
                print(f"  {i}. {msg_content[:100]}...")
        
        # State compatibility check
        print("\n🔍 State Compatibility Check:")
        print("=" * 40)
        
        # Check shared keys exist
        shared_keys = ['messages', 'customer_id', 'customer_data']
        for key in shared_keys:
            if key in result:
                print(f"  ✅ {key}: Present")
            else:
                print(f"  ❌ {key}: Missing")
        
        # Check onboarding result keys
        onboarding_keys = ['assessment_result', 'sumsub_verification', 'risk_evaluation', 'workflow_step']
        for key in onboarding_keys:
            if result.get(key) is not None:
                print(f"  ✅ {key}: Present")
            else:
                print(f"  ⚠️  {key}: Not set (may be normal for test)")
        
        print(f"\n✅ Test completed successfully!")
        
        return result
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    result = asyncio.run(test_kyc_master_workflow())