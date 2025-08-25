#!/usr/bin/env python3
"""
Quick test to verify the triage supervisor workflow is running properly
"""

import asyncio
import sys
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from agents.kyc.kyc_onboarding_supervisor import OnboardingSupervisorAgent
from agents.kyc.kyc_state_schemas import KYCAgentState, RequestType, WorkflowStatus

async def test_triage_supervisor():
    print("🧪 Testing Triage Supervisor Workflow")
    print("=" * 50)
    
    # Create test state
    test_state = KYCAgentState(
        request_type=RequestType.ONBOARDING,
        customer_database_id="test_customer_123",
        workflow_status=WorkflowStatus.INITIATED,
        context_data={}
    )
    
    print(f"Initial state: {test_state.get('workflow_status', 'unknown')}")
    
    try:
        # Initialize supervisor 
        print("🚀 Initializing triage supervisor...")
        supervisor = OnboardingSupervisorAgent()
        
        print("🎯 Running workflow through triage supervisor...")
        # Run the workflow with required configuration
        config = {"configurable": {"thread_id": "test-thread-123"}}
        result = await supervisor.workflow.ainvoke(test_state, config)
        
        print(f"Final workflow status: {result.get('workflow_status', 'unknown')}")
        print(f"Current agent: {result.get('current_agent', 'unknown')}")
        print(f"Workflow path: {result.get('workflow_path', [])}")
        
        # Check if triage stages were executed
        workflow_path = result.get('workflow_path', [])
        messages = result.get('messages', [])
        
        print(f"\n📋 Workflow Execution Details:")
        print(f"- Stages executed: {len(workflow_path)}")
        print(f"- Workflow path: {workflow_path}")
        print(f"- Messages: {len(messages)}")
        
        if 'supervisor_triage' in workflow_path:
            print("✅ Supervisor triage node was executed")
        else:
            print("❌ Supervisor triage node was NOT executed")
            
        if len(workflow_path) > 1:
            print("✅ Multiple workflow stages were executed")
        else:
            print("❌ Only one stage executed - workflow may have completed too early")
            
        return result
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        print("Full traceback:")
        traceback.print_exc()
        return None

if __name__ == "__main__":
    result = asyncio.run(test_triage_supervisor())
    if result:
        print("🎉 Test completed successfully")
    else:
        print("💥 Test failed")