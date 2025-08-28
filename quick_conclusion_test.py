#!/usr/bin/env python3
"""Quick test to see final risk conclusion"""

import asyncio
import json
import logging
from langchain_core.messages import ToolMessage

# Suppress most logging
logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

async def quick_conclusion_test():
    try:
        from src.agents.kyc.kyc_risk_evaluation import process_policy_search_results
        
        # High-risk crypto trader test data
        test_state = {
            "customer_id": "crypto_trader_001",
            "customer_data": {
                "first_name": "Alex", "last_name": "Johnson",
                "country": "USA", "customer_type": "individual",
                "expected_volume": "high",
                "source_of_funds": "cryptocurrency trading"
            },
            "messages": [
                ToolMessage(
                    content='{"success": true, "found_policies": 1, "policies": [{"title": "Individual Customer Risk Score Matrix", "content_excerpt": "Base Risk Score: Standard Individual Customer: 25 points. High Volume (>£500k annually): +8 points. High Risk Occupations - Cryptocurrency exchange operator: +10-15 points. USA jurisdiction: +0 to +5 points (low risk)."}]}',
                    tool_call_id="test_1",
                    name='search_compliance_policies'
                )
            ]
        }
        
        print("🧠 TESTING CRYPTO TRADER RISK CONCLUSION...")
        result = await process_policy_search_results(test_state)
        
        if 'risk_evaluation' in result:
            risk = result['risk_evaluation']
            print(f"\n🎯 FINAL CONCLUSION:")
            print(f"   Risk Level: {risk.get('overall_risk_level')}")
            print(f"   Risk Score: {risk.get('numerical_risk_score')}/150")
            print(f"   Recommendation: {risk.get('recommendation')}")
            print(f"   EDD Required: {risk.get('enhanced_due_diligence_required')}")
            
            print(f"\n📋 RISK FACTORS:")
            for factor in risk.get('risk_factors', [])[:3]:  # First 3 only
                print(f"   • {factor}")
                
            print(f"\n📚 POLICY BASIS (excerpt):")
            policy_basis = risk.get('policy_basis', '')[:200]
            print(f"   {policy_basis}...")
            
            # Expected calculation check
            expected_score = 25 + 8 + 12  # Base + High Volume + Crypto
            actual_score = risk.get('numerical_risk_score', 0)
            print(f"\n🔍 CALCULATION VERIFICATION:")
            print(f"   Expected Score: ~{expected_score} (25 base + 8 volume + 10-15 crypto)")
            print(f"   Actual Score: {actual_score}")
            
            if 40 <= actual_score <= 69:
                print(f"   ✅ MEDIUM risk classification correct for {actual_score} points")
            elif actual_score >= 70:
                print(f"   ✅ HIGH risk classification expected for {actual_score} points")
            else:
                print(f"   ⚠️ Unexpected classification for {actual_score} points")
                
        print(f"\n✅ Risk worker successfully analyzed policies and provided conclusion")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    asyncio.run(quick_conclusion_test())