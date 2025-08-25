#!/usr/bin/env python3
"""
Debug the subgraph to see exactly what nodes run and what they update
"""

import asyncio
import sys
from pathlib import Path

# Add src to Python path  
sys.path.insert(0, str(Path(__file__).parent / "src"))

async def debug_subgraph():
    print("🔍 DEBUGGING: Subgraph Execution Step by Step")
    print("=" * 50)
    
    try:
        from agents.kyc.kyc_onboarding_supervisor import SimpleOnboardingSupervisor
        from agents.kyc.onboarding_state import create_simple_onboarding_state
        
        # Create test customer data
        customer_data = {
            "customer_id": "debug-customer-123",
            "first_name": "John",
            "last_name": "Smith",
            "email": "john.smith@test.com"
        }
        
        # Create ONBOARDING-SPECIFIC test state
        test_state = create_initial_onboarding_state(
            customer_id="debug-customer-123",
            customer_data=customer_data
        )
        
        print(f"🚀 Initial onboarding state:")
        print(f"  customer_id: {test_state['customer_id']}")
        print(f"  onboarding_status: {test_state['onboarding_status']}")
        print(f"  workflow_step: {test_state['workflow_step']}")
        print(f"  messages: {len(test_state['messages'])} messages")
        
        print(f"\n🎯 Creating subgraph...")
        subgraph = OnboardingSupervisorAgent.create_compiled_subgraph()
        
        print(f"\n⚡ Starting execution...")
        config = {"configurable": {"thread_id": "debug-thread"}}
        
        # Try to stream the execution to see each step
        async for chunk in subgraph.astream(test_state, config):
            node_name = list(chunk.keys())[0] if chunk else "unknown"
            print(f"\n📍 Node executed: {node_name}")
            if chunk and chunk[node_name]:
                state_update = chunk[node_name]
                print(f"  Updates:")
                for key, value in state_update.items():
                    if key == "messages":
                        print(f"    {key}: +{len(value)} messages")
                    elif key == "workflow_path":
                        print(f"    {key}: {value}")
                    elif key == "workflow_step":
                        print(f"    {key}: {value}")
                    else:
                        print(f"    {key}: {value}")
        
        print(f"\n✅ Debug completed successfully")
        return True
        
    except Exception as e:
        print(f"\n❌ Debug failed at: {e}")
        
        # Let's see exactly where it fails
        error_str = str(e)
        print(f"\n🎯 DEBUG INFO:")
        print(f"  Error type: {type(e).__name__}")
        print(f"  Error message: {error_str}")
        
        if "request_type" in error_str:
            print(f"  ❌ STILL HAVE REQUEST_TYPE ISSUE - onboarding state should not have this field!")
        elif "concurrent" in error_str.lower():
            print(f"  ⚠️  CONCURRENT UPDATE - multiple nodes updating same field")
        else:
            print(f"  ❓ OTHER ISSUE - investigating...")
        
        import traceback
        print(f"\n🔍 Full traceback:")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(debug_subgraph())
    if success:
        print("🎉 Debug completed")
    else:
        print("💥 Debug revealed the issue")