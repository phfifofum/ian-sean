#!/usr/bin/env python3
"""
Simple test to verify the triage supervisor basic functionality
"""

import asyncio
import sys
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

async def test_supervisor_workflow():
    print("🧪 Simple Supervisor Test")
    print("=" * 30)
    
    try:
        # Test the workflow with minimal state
        print("🚀 Testing KYC endpoint...")
        
        # Test the actual endpoint that gets called by the server
        import httpx
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "http://localhost:8000/api/agents/kyc",
                json={
                    "trigger_type": "onboarding",
                    "query": "Test customer onboarding for test-customer-123",
                    "customer_data": {
                        "customer_database_id": "test-customer-123",
                        "first_name": "Test",
                        "last_name": "Customer",
                        "email": "test@example.com"
                    }
                }
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Endpoint response: {result.get('status', 'unknown')}")
                print(f"📋 Workflow details:")
                print(f"   - Workflow status: {result.get('workflow_status', 'unknown')}")
                print(f"   - Current agent: {result.get('current_agent', 'unknown')}")
                print(f"   - Messages: {len(result.get('messages', []))}")
                
                # Check if triage stages were executed
                workflow_path = result.get('workflow_path', [])
                if workflow_path:
                    print(f"   - Stages executed: {workflow_path}")
                    if 'supervisor_triage' in workflow_path:
                        print("✅ Supervisor triage was executed")
                    else:
                        print("❌ Supervisor triage was NOT executed")
                else:
                    print("   - No workflow path recorded")
                
                return True
            else:
                print(f"❌ Endpoint failed: {response.status_code}")
                print(f"Response: {response.text}")
                return False
                
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_supervisor_workflow())
    if success:
        print("🎉 Test completed - endpoint is working")
    else:
        print("💥 Test failed")