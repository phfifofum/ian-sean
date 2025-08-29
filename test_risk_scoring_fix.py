#!/usr/bin/env python3
"""
Unit Test for Risk Scoring Engine Logic
=====================================

Testing the risk aggregation logic that incorrectly flagged a low-risk
transaction for investigation. The issue is that MEDIUM risk incorrectly
triggers investigation_required instead of pass.
"""

import asyncio
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.agents.kyc.kyc_monitoring_supervisor import SimpleMonitoringSupervisor

async def test_low_risk_transaction():
    """Test that a low-risk transaction should return pass, not investigation_required"""
    print("🧪 UNIT TEST: Low-Risk Transaction Assessment")
    print("=" * 60)
    
    supervisor = SimpleMonitoringSupervisor()
    
    # Simulate state from our actual low-risk transaction
    test_state = {
        "transaction_id": "TXN-20241218-00847",
        "customer_id": "12f56b50-97cf-4a56-abf5-745732d18d72",
        
        # Results from transaction risk analyzer - LOW risk, 0 indicators
        "transaction_risk_analysis": {
            "risk_level": "LOW",
            "risk_indicators": [],  # Empty = no risk indicators
            "analysis_result": "Low-risk transaction: standard amount, verified customer, wire transfer"
        },
        
        # Results from customer history analyzer - should be LOW risk for existing customer
        "customer_history_analysis": {
            "velocity_indicators": [],  # Empty = no velocity issues
            "risk_assessment": "Normal transaction pattern for established customer"
        },
        
        # Results from policy compliance checker - no violations
        "policy_compliance_check": {
            "compliance_violations": [],  # Empty = no violations
            "compliance_status": "All checks passed"
        }
    }
    
    print("📊 INPUT STATE:")
    print(f"   Transaction Risk Level: {test_state['transaction_risk_analysis']['risk_level']}")
    print(f"   Transaction Risk Indicators: {len(test_state['transaction_risk_analysis']['risk_indicators'])}")
    print(f"   Customer History Velocity Issues: {len(test_state['customer_history_analysis']['velocity_indicators'])}")
    print(f"   Policy Compliance Violations: {len(test_state['policy_compliance_check']['compliance_violations'])}")
    print()
    
    # Test the risk scoring engine worker
    try:
        result = await supervisor.risk_scoring_engine_worker(test_state)
        
        risk_results = result.get("risk_scoring_results", {})
        final_risk_level = risk_results.get("risk_level")
        recommendation = risk_results.get("recommendation")
        
        print("📈 RISK SCORING ENGINE RESULTS:")
        print(f"   Final Risk Level: {final_risk_level}")
        print(f"   Recommendation: {recommendation}")
        
        # Assertions for expected behavior
        print("\n🎯 TEST ASSERTIONS:")
        if final_risk_level == "LOW":
            print("   ✅ Risk Level: LOW (CORRECT)")
        else:
            print(f"   ❌ Risk Level: {final_risk_level} (INCORRECT - should be LOW)")
        
        if recommendation == "pass":
            print("   ✅ Recommendation: pass (CORRECT)")
        else:
            print(f"   ❌ Recommendation: {recommendation} (INCORRECT - should be pass)")
        
        # Overall test result
        test_passed = (final_risk_level == "LOW" and recommendation == "pass")
        
        print(f"\n🏆 TEST RESULT: {'✅ PASSED' if test_passed else '❌ FAILED'}")
        
        if not test_passed:
            print("\n🔍 PROBLEM ANALYSIS:")
            print("   This low-risk transaction should result in:")
            print("   • Risk Level: LOW")
            print("   • Recommendation: pass")
            print("   • No investigation required")
            print("\n   The current logic incorrectly escalates to investigation.")
        
        return test_passed
        
    except Exception as e:
        print(f"\n❌ TEST FAILED WITH EXCEPTION: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_medium_risk_transaction():
    """Test that MEDIUM risk should pass, not require investigation"""
    print("\n🧪 UNIT TEST: Medium-Risk Transaction Assessment")  
    print("=" * 60)
    
    supervisor = SimpleMonitoringSupervisor()
    
    # Simulate a medium-risk transaction (higher amount, but no violations)
    test_state = {
        "transaction_id": "TXN-MEDIUM-001",
        "customer_id": "medium-risk-customer",
        
        # Medium risk from transaction analysis
        "transaction_risk_analysis": {
            "risk_level": "MEDIUM", 
            "risk_indicators": ["higher_amount"],  # One indicator
            "analysis_result": "Medium-risk: higher amount but standard customer"
        },
        
        # No customer history issues
        "customer_history_analysis": {
            "velocity_indicators": [],
            "risk_assessment": "Normal customer pattern" 
        },
        
        # No policy violations
        "policy_compliance_check": {
            "compliance_violations": [],
            "compliance_status": "Compliant"
        }
    }
    
    print("📊 INPUT STATE:")
    print(f"   Transaction Risk Level: {test_state['transaction_risk_analysis']['risk_level']}")
    print(f"   Customer History Issues: {len(test_state['customer_history_analysis']['velocity_indicators'])}")
    print(f"   Compliance Violations: {len(test_state['policy_compliance_check']['compliance_violations'])}")
    
    try:
        result = await supervisor.risk_scoring_engine_worker(test_state)
        risk_results = result.get("risk_scoring_results", {})
        
        print(f"\n📈 RESULT: {risk_results.get('risk_level')} risk, {risk_results.get('recommendation')}")
        
        # MEDIUM risk should pass (only HIGH should require investigation)
        expected_result = (risk_results.get('risk_level') == 'MEDIUM' and 
                          risk_results.get('recommendation') == 'pass')
        
        print(f"🏆 MEDIUM RISK TEST: {'✅ PASSED' if expected_result else '❌ FAILED'}")
        return expected_result
        
    except Exception as e:
        print(f"❌ MEDIUM RISK TEST FAILED: {e}")
        return False

async def main():
    """Run all risk scoring unit tests"""
    print("🔥 RISK SCORING ENGINE UNIT TESTS")
    print("Testing qualitative risk assessment logic\n")
    
    # Test low-risk scenario
    low_risk_passed = await test_low_risk_transaction()
    
    # Test medium-risk scenario  
    medium_risk_passed = await test_medium_risk_transaction()
    
    # Summary
    print("\n" + "🎉" * 30)
    print("UNIT TEST SUMMARY")
    print("🎉" * 30)
    
    print(f"Low-Risk Transaction Test: {'✅ PASSED' if low_risk_passed else '❌ FAILED'}")
    print(f"Medium-Risk Transaction Test: {'✅ PASSED' if medium_risk_passed else '❌ FAILED'}")
    
    if not low_risk_passed or not medium_risk_passed:
        print("\n💡 RECOMMENDED FIXES:")
        print("1. Change MEDIUM risk recommendation from 'investigation_required' to 'pass'") 
        print("2. Only HIGH risk should trigger 'investigation_required'")
        print("3. Review customer history indicator logic - empty lists should not escalate risk")
        
    return 0 if (low_risk_passed and medium_risk_passed) else 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)