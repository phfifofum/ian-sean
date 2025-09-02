#!/usr/bin/env python3
"""
Simplified Investigation Supervisor Unit Test
===========================================

Tests the new simplified investigation supervisor with 4 workers:
1. EDD guidance (new customers)
2. Evidence collection (direct PostgreSQL)
3. Assimilation (LLM analysis)
4. SAR preparation (draft SAR)
"""

import asyncio
import sys
import uuid
from datetime import datetime
sys.path.append('/Users/ian/s2s-agent/saas-agents/src')

async def test_simplified_investigation_supervisor():
    """Test the simplified investigation supervisor workflow"""
    
    print("🧪 SIMPLIFIED INVESTIGATION SUPERVISOR UNIT TEST")
    print("=" * 60)
    
    try:
        from agents.kyc.kyc_investigation_supervisor import (
            run_simplified_investigation,
            create_simple_investigation_state,
            check_transaction_history
        )
        
        # Test 1: NEW CUSTOMER PATH (no transactions) - should get EDD guidance
        print("\n🔍 Test 1: NEW CUSTOMER - EDD Guidance Path")
        print("-" * 40)
        
        new_customer_id = str(uuid.uuid4())  # Random UUID that won't exist in DB
        new_customer_data = {
            "id": new_customer_id,
            "first_name": "New",
            "last_name": "Customer", 
            "email": "new@example.com",
            "customer_type": "individual"
        }
        new_investigation_triggers = ["high_risk_jurisdiction", "new_customer_screening"]
        
        print(f"📋 Testing new customer: {new_customer_id}")
        
        # Check transaction history (should be False)
        has_transactions = await check_transaction_history(new_customer_id)
        print(f"✅ Transaction history check: {has_transactions} (expected: False)")
        
        # Run investigation workflow for new customer
        print("🚀 Running investigation workflow for NEW customer...")
        new_result = await run_simplified_investigation(
            customer_id=new_customer_id,
            customer_data=new_customer_data,
            investigation_triggers=new_investigation_triggers
        )
        
        print(f"✅ NEW CUSTOMER Result:")
        print(f"   Task Status: {new_result.get('investigation_supervisor_task_status')}")
        print(f"   Final Recommendation: {new_result.get('final_recommendation')}")
        print(f"   EDD Guidance: {'✅' if new_result.get('edd_guidance') else '❌'}")
        print(f"   Evidence Collection: {'✅' if new_result.get('evidence_collection') else '❌'}")
        
        # Test 2: EXISTING CUSTOMER PATH (has transactions) - should get Evidence → Assimilation → SAR
        print("\n🔍 Test 2: EXISTING CUSTOMER - Full Investigation Path")
        print("-" * 40)
        
        existing_customer_id = "3523a806-bc2c-44eb-b02c-653cb6ef3e77"  # Known customer with transactions
        existing_customer_data = {
            "id": existing_customer_id,
            "first_name": "Existing", 
            "last_name": "Customer",
            "email": "existing@example.com",
            "customer_type": "individual"
        }
        existing_investigation_triggers = ["high_amount_transaction", "suspicious_pattern"]
        
        print(f"📋 Testing existing customer: {existing_customer_id}")
        
        # Check transaction history (should be True)
        has_transactions = await check_transaction_history(existing_customer_id)
        print(f"✅ Transaction history check: {has_transactions} (expected: True)")
        
        # Run investigation workflow for existing customer
        print("🚀 Running investigation workflow for EXISTING customer...")
        existing_result = await run_simplified_investigation(
            customer_id=existing_customer_id,
            customer_data=existing_customer_data,
            investigation_triggers=existing_investigation_triggers
        )
        
        print(f"✅ EXISTING CUSTOMER Result:")
        print(f"   Task Status: {existing_result.get('investigation_supervisor_task_status')}")
        print(f"   Final Recommendation: {existing_result.get('final_recommendation')}")
        print(f"   Evidence Collection: {'✅' if existing_result.get('evidence_collection') else '❌'}")
        print(f"   Assimilation: {'✅' if existing_result.get('assimilation') else '❌'}")
        print(f"   SAR Preparation: {'✅' if existing_result.get('sar_preparation') else '❌'}")
        print(f"   EDD Guidance: {'✅' if existing_result.get('edd_guidance') else '❌'}")
        
        # Test 3: Evidence Collection Detail Analysis
        if existing_result.get('evidence_collection'):
            print("\n🔍 Test 3: Evidence Collection Analysis")
            print("-" * 40)
            
            evidence = existing_result['evidence_collection']
            customer_profile = evidence.get('customer_profile', {})
            transaction_summary = evidence.get('transaction_summary', {})
            
            print(f"✅ Evidence Collection Details:")
            print(f"   Customer Name: {customer_profile.get('name', 'Unknown')}")
            print(f"   Customer Number: {customer_profile.get('customer_number', 'Unknown')}")
            print(f"   Risk Level: {customer_profile.get('risk_level', 'Unknown')}")
            print(f"   Total Transactions: {transaction_summary.get('total_transactions', 0)}")
            print(f"   Total Volume: ${transaction_summary.get('total_volume', 0):,.2f}")
            print(f"   Risk Indicators: {transaction_summary.get('risk_indicators', [])}")
            print(f"   Payment Methods: {transaction_summary.get('payment_methods', [])}")
            print(f"   Evidence Quality: {evidence.get('evidence_quality', 'unknown')}")
        
        # Test 4: Assimilation Analysis
        if existing_result.get('assimilation'):
            print("\n🔍 Test 4: Assimilation Analysis")  
            print("-" * 40)
            
            assimilation = existing_result['assimilation']
            print(f"✅ Assimilation Results:")
            print(f"   Analysis Quality: {assimilation.get('analysis_quality', 'unknown')}")
            print(f"   Evidence Analyzed: {assimilation.get('evidence_analyzed', 0)} transactions")
            print(f"   Risk Indicators Found: {assimilation.get('risk_indicators_found', 0)}")
            print(f"   SAR Recommendation: {assimilation.get('sar_recommendation', 'unknown')}")
            print(f"   Analysis Preview: {assimilation.get('analysis_content', 'No content')[:200]}...")
        
        # Test 5: SAR Preparation Analysis
        if existing_result.get('sar_preparation'):
            print("\n🔍 Test 5: SAR Preparation Analysis")
            print("-" * 40)
            
            sar = existing_result['sar_preparation']
            print(f"✅ SAR Preparation Results:")
            print(f"   Document Status: {sar.get('document_status', 'unknown')}")
            print(f"   Customer Name: {sar.get('customer_name', 'Unknown')}")
            print(f"   Suspicious Volume: ${sar.get('total_suspicious_volume', 0):,.2f}")
            print(f"   Risk Indicators Count: {sar.get('risk_indicators_count', 0)}")
            print(f"   Priority: {sar.get('priority', 'unknown')}")
            print(f"   Requires Review: {sar.get('requires_review', False)}")
            print(f"   SAR Content Preview: {sar.get('sar_content', 'No content')[:200]}...")
        
        # Test 6: Workflow Routing Validation
        print("\n🔍 Test 6: Workflow Routing Validation")
        print("-" * 40)
        
        print("✅ NEW Customer Path Validation:")
        print(f"   ✅ No transactions → EDD guidance only: {'PASS' if new_result.get('edd_guidance') and not new_result.get('evidence_collection') else 'FAIL'}")
        print(f"   ✅ Final recommendation is EDD required: {'PASS' if new_result.get('final_recommendation') == 'enhanced_due_diligence_required' else 'FAIL'}")
        
        print("\n✅ EXISTING Customer Path Validation:")
        print(f"   ✅ Has transactions → Evidence collection: {'PASS' if existing_result.get('evidence_collection') else 'FAIL'}")
        print(f"   ✅ Evidence → Assimilation: {'PASS' if existing_result.get('assimilation') else 'FAIL'}")
        print(f"   ✅ Assimilation → SAR preparation: {'PASS' if existing_result.get('sar_preparation') else 'FAIL'}")
        print(f"   ✅ No EDD guidance for existing customer: {'PASS' if not existing_result.get('edd_guidance') else 'FAIL'}")
        print(f"   ✅ Final recommendation includes SAR: {'PASS' if 'sar' in existing_result.get('final_recommendation', '').lower() else 'FAIL'}")
        
        print("\n✅ SIMPLIFIED INVESTIGATION SUPERVISOR UNIT TEST COMPLETED")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"❌ Unit test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_individual_workers():
    """Test individual workers in isolation"""
    print("\n🧪 INDIVIDUAL WORKER TESTS")
    print("=" * 40)
    
    try:
        from agents.kyc.kyc_investigation_supervisor import (
            evidence_collection_worker,
            assimilation_worker,
            sar_preparation_worker,
            edd_guidance_worker,
            create_simple_investigation_state
        )
        
        # Test Evidence Collection Worker
        print("🔍 Testing Evidence Collection Worker...")
        test_customer_id = "3523a806-bc2c-44eb-b02c-653cb6ef3e77"
        evidence_state = create_simple_investigation_state(
            customer_id=test_customer_id,
            customer_data={"id": test_customer_id, "first_name": "Test", "last_name": "Customer"},
            investigation_triggers=["high_amount_transaction"]
        )
        
        evidence_result = await evidence_collection_worker(evidence_state)
        evidence_collection = evidence_result.get('evidence_collection', {})
        
        print(f"   ✅ Evidence worker result:")
        print(f"      Transactions: {evidence_collection.get('transaction_summary', {}).get('total_transactions', 0)}")
        print(f"      Volume: ${evidence_collection.get('transaction_summary', {}).get('total_volume', 0):,.2f}")
        print(f"      Quality: {evidence_collection.get('evidence_quality', 'unknown')}")
        
        # Test Assimilation Worker (using evidence from previous step)
        if evidence_collection and evidence_collection.get('evidence_quality') != 'failed':
            print("\n🧠 Testing Assimilation Worker...")
            assimilation_state = {**evidence_state, 'evidence_collection': evidence_collection}
            assimilation_result = await assimilation_worker(assimilation_state)
            assimilation_data = assimilation_result.get('assimilation', {})
            
            print(f"   ✅ Assimilation worker result:")
            print(f"      Quality: {assimilation_data.get('analysis_quality', 'unknown')}")
            print(f"      SAR recommendation: {assimilation_data.get('sar_recommendation', 'unknown')}")
            print(f"      Risk indicators: {assimilation_data.get('risk_indicators_found', 0)}")
            
            # Test SAR Preparation Worker (using evidence + assimilation)
            if assimilation_data and assimilation_data.get('analysis_quality') != 'failed':
                print("\n📋 Testing SAR Preparation Worker...")
                sar_state = {**assimilation_state, 'assimilation': assimilation_data}
                sar_result = await sar_preparation_worker(sar_state)
                sar_data = sar_result.get('sar_preparation', {})
                
                print(f"   ✅ SAR preparation worker result:")
                print(f"      Status: {sar_data.get('document_status', 'unknown')}")
                print(f"      Priority: {sar_data.get('priority', 'unknown')}")
                print(f"      Requires review: {sar_data.get('requires_review', False)}")
        
        # Test EDD Guidance Worker
        print("\n📖 Testing EDD Guidance Worker...")
        edd_state = create_simple_investigation_state(
            customer_id=str(uuid.uuid4()),
            customer_data={"first_name": "New", "last_name": "Customer"},
            investigation_triggers=["new_customer_screening"]
        )
        
        edd_result = await edd_guidance_worker(edd_state)
        edd_data = edd_result.get('edd_guidance', {})
        
        print(f"   ✅ EDD guidance worker result:")
        print(f"      Customer type: {edd_data.get('customer_type', 'unknown')}")
        print(f"      EDD level: {edd_data.get('edd_level', 'unknown')}")
        print(f"      Requires approval: {edd_data.get('requires_senior_approval', False)}")
        print(f"      Next review: {edd_data.get('next_review_days', 0)} days")
        
        print("\n✅ INDIVIDUAL WORKER TESTS COMPLETED")
        
    except Exception as e:
        print(f"❌ Individual worker tests failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    async def run_all_tests():
        success = await test_simplified_investigation_supervisor()
        await test_individual_workers()
        return success
    
    asyncio.run(run_all_tests())