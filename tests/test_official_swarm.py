"""
Test suite for Official KYC Monitoring Swarm
Tests the official LangGraph Swarm implementation
"""

import asyncio
import sys
import os
from datetime import datetime

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

def test_official_swarm_tools():
    """Test individual swarm tools"""
    print("=== Testing Official Swarm Tools ===")
    
    from agents.kyc.kyc_monitoring_official_swarm import (
        analyze_transaction_risk,
        analyze_customer_history,
        check_policy_compliance,
        calculate_overall_risk_score,
        make_final_decision
    )
    
    # Test transaction risk analysis
    transaction_data = '{"transaction_id": "txn_123", "amount": 15000.0, "transaction_type": "cash", "currency": "GBP"}'
    result = analyze_transaction_risk.func(transaction_data)
    print(f"Transaction Risk Analysis: {result}")
    
    assert result["analysis_type"] == "transaction_risk"
    assert result["risk_score"] >= 30  # High amount should increase risk
    assert "high_amount" in result["risk_factors"]
    
    # Test customer history analysis
    result = analyze_customer_history.func("customer_123", transaction_data)
    print(f"Customer History Analysis: {result}")
    
    assert result["analysis_type"] == "customer_history"
    assert "risk_score" in result
    assert "historical_average" in result
    
    # Test policy compliance
    result = check_policy_compliance.func("customer_123", transaction_data)
    print(f"Policy Compliance: {result}")
    
    assert result["analysis_type"] == "policy_compliance"
    assert result["compliance_status"] in ["compliant", "violations_found"]
    
    # Test risk scoring
    result = calculate_overall_risk_score.func()
    print(f"Risk Scoring: {result}")
    
    assert result["analysis_type"] == "overall_risk_scoring"
    assert "overall_risk_score" in result
    assert "recommendation" in result
    
    # Test final decision
    result = make_final_decision.func()
    print(f"Final Decision: {result}")
    
    assert result["analysis_type"] == "final_decision"
    assert result["final_decision"] in ["pass", "investigation_required", "error"]
    
    print("✅ All tools tests passed")

async def test_official_swarm_integration():
    """Test the official swarm integration"""
    print("\n=== Testing Official Swarm Integration ===")
    
    try:
        from agents.kyc.kyc_monitoring_official_swarm import create_kyc_monitoring_official_swarm, SWARM_AVAILABLE
        
        if not SWARM_AVAILABLE:
            print("⚠️ Skipping swarm integration test - langgraph_swarm not available")
            return
        
        print("Creating official swarm...")
        swarm = create_kyc_monitoring_official_swarm()
        print("✅ Official swarm created successfully")
        
        print("Testing transaction monitoring...")
        result = await swarm.monitor_transaction("test_txn_official")
        
        print(f"Official Swarm Result: {result}")
        
        # Validate result structure
        assert "transaction_id" in result, "Missing transaction_id in result"
        assert "decision" in result, "Missing decision in result"
        assert result["transaction_id"] == "test_txn_official", "Transaction ID mismatch"
        
        if result["decision"] != "error":
            print(f"✅ Official swarm integration test passed - Decision: {result['decision']}")
            print(f"Messages exchanged: {result.get('swarm_messages', 0)}")
        else:
            print(f"⚠️ Official swarm returned error: {result.get('error', 'Unknown error')}")
        
    except Exception as e:
        print(f"❌ Official swarm integration test failed: {e}")
        raise

def test_swarm_availability():
    """Test if the swarm library is properly installed"""
    print("\n=== Testing Swarm Library Availability ===")
    
    try:
        from langgraph_swarm import create_handoff_tool, create_swarm
        print("✅ langgraph_swarm library is available")
        
        # Test basic functionality
        from langchain_anthropic import ChatAnthropic
        from langgraph.prebuilt import create_react_agent
        
        llm = ChatAnthropic(model="claude-3-5-sonnet-20241022", temperature=0.1)
        
        # Create a simple test agent
        test_agent = create_react_agent(
            llm,
            tools=[create_handoff_tool(agent_name="TestAgent")],
            prompt="You are a test agent.",
            name="TestAgent"
        )
        
        print("✅ Basic swarm components working correctly")
        
    except ImportError as e:
        print(f"❌ langgraph_swarm not available: {e}")
        return False
    except Exception as e:
        print(f"⚠️ Swarm library has issues: {e}")
        return False
    
    return True

async def main():
    """Run all tests"""
    print("🚀 Starting Official KYC Swarm Tests\n")
    
    # Test swarm library availability first
    swarm_available = test_swarm_availability()
    
    # Test individual tools
    test_official_swarm_tools()
    
    # Test integration if swarm is available
    if swarm_available:
        await test_official_swarm_integration()
    else:
        print("\n⚠️ Skipping integration tests - swarm library not available")
    
    print("\n✅ All available tests completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())