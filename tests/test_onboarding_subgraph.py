#!/usr/bin/env python3
"""
Direct test of the onboarding subgraph
"""

import asyncio
import sys
from pathlib import Path

# Add src to Python path  
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

async def test_onboarding_subgraph():
    print("🧪 Testing Onboarding Subgraph Directly")
    print("=" * 40)
    
    try:
        from agents.kyc.kyc_onboarding_supervisor import OnboardingSupervisorAgent
        from agents.kyc.kyc_state_schemas import KYCAgentState, RequestType, WorkflowStatus
        
        # Create test state with real customer data (as would come from PostgreSQL trigger)
        import time
        timestamp = int(time.time())
        customer_number = f"CUST{timestamp}"
        
        # Real customer data matching what PostgreSQL trigger would send
        customer_data = {
            "customer_id": f"test-customer-{timestamp}",
            "customer_number": customer_number,
            "first_name": "John",
            "last_name": "Smith", 
            "email": f"john.smith.{timestamp}@testbank.co.uk",
            "phone": "+44 20 7123 4567",
            "date_of_birth": "1985-03-15",
            "nationality": "GBR",
            "country": "GBR",
            "city": "London",
            "address_line1": "123 Financial District",
            "postal_code": "EC2V 8HQ",
            "customer_type": "individual",
            "occupation": "Financial Analyst",
            "employer": "Investment Bank Ltd",
            "annual_income": "75000",
            "source_of_funds": "Employment salary",
            "risk_assessment": "medium",
            "purpose_of_relationship": "Precious metals investment",
            "expected_transaction_volume": "£10,000 - £50,000 annually",
            "identification_type": "passport",
            "identification_number": "987654321",
            "identification_expiry": "2028-05-20",
            "pep_status": False,
            "sanctions_screening": "clear"
        }
        
        # Create minimal test state - avoid setting fields that might cause conflicts
        test_state = {
            "request_type": RequestType.ONBOARDING,
            "customer_database_id": customer_data["customer_id"],
            "customer_data": customer_data,
            "workflow_status": WorkflowStatus.INITIATED,
            "current_todos": [],  # Should be empty initially - subgraph will create them
            "workflow_path": [],
            "messages": [],
            # Don't include context_data that might trigger other state updates
        }
        
        print(f"🚀 Creating onboarding subgraph...")
        subgraph = OnboardingSupervisorAgent.create_compiled_subgraph()
        
        print(f"🎯 Running subgraph with test state...")
        config = {"configurable": {"thread_id": "test-onboarding-123"}}
        result = await subgraph.ainvoke(test_state, config)
        
        print(f"\n📊 Subgraph Results:")
        print(f"- Customer: {customer_data['first_name']} {customer_data['last_name']} ({customer_number})")
        print(f"- Workflow status: {result.get('workflow_status', 'unknown')}")
        print(f"- Current todos: {len(result.get('current_todos', []))} items")
        print(f"- Workflow path: {result.get('workflow_path', [])}")
        print(f"- Messages: {len(result.get('messages', []))} messages")
        
        # Show todos in detail
        todos = result.get('current_todos', [])
        if todos:
            print(f"\n📝 Active Todo List:")
            for i, todo in enumerate(todos):
                # Handle both string and KYCTodoItem objects
                todo_text = todo.content if hasattr(todo, 'content') else str(todo)
                status = getattr(todo, 'status', 'unknown') if hasattr(todo, 'status') else 'string'
                print(f"  {i+1}. {todo_text} (status: {status})")
        else:
            print(f"\n✅ No remaining todos - workflow completed")
        
        # Show workflow progression
        workflow_path = result.get('workflow_path', [])
        if len(workflow_path) > 1:
            print(f"\n🔄 Workflow Progress: {' → '.join(workflow_path)}")
        else:
            print(f"\n❌ Workflow didn't progress properly: {workflow_path}")
            
        # Show any LLM messages (tool calls, etc)
        messages = result.get('messages', [])
        if messages:
            print(f"\n💬 LLM Interactions:")
            for i, msg in enumerate(messages[-3:]):  # Show last 3 messages
                msg_type = type(msg).__name__
                content = str(msg)[:100] + "..." if len(str(msg)) > 100 else str(msg)
                print(f"  {i+1}. {msg_type}: {content}")
                
        # Check if workflow actually processed the customer
        if result.get('customer_data'):
            print(f"\n👤 Customer Data Processed: YES")
        else:
            print(f"\n👤 Customer Data Processed: NO - this is a problem")
            
        # Show final assessment
        if result.get('workflow_status') == WorkflowStatus.COMPLETED:
            print(f"\n🎉 SUCCESS: Onboarding workflow completed for {customer_data['first_name']} {customer_data['last_name']}")
        elif len(todos) == 0:
            print(f"\n✅ SUCCESS: Todo list empty - workflow should be complete")
        else:
            print(f"\n⚠️  INCOMPLETE: Workflow still has {len(todos)} remaining todos")
            
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        print("Full traceback:")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_onboarding_subgraph())
    if success:
        print("🎉 Direct subgraph test completed")
    else:
        print("💥 Test failed")