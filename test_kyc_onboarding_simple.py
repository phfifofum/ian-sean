#!/usr/bin/env python3
"""
Simple Unit Tests for KYC Onboarding Supervisor
==============================================

Basic unit tests that don't require pytest - using standard library only.
"""

import asyncio
import sys
import os
import unittest
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, Any

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

try:
    from src.agents.kyc.kyc_onboarding_supervisor import (
        SimpleOnboardingSupervisor,
        create_simple_onboarding_state,
        supervisor_node,
        document_assessment_worker,
        third_party_kyc_worker,
        risk_evaluation_worker,
        VerificationStatus,
        DocumentType
    )
    from langchain_core.messages import HumanMessage, ToolMessage
    print("✅ Successfully imported KYC onboarding supervisor components")
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)


class TestKYCOnboardingSupervisor(unittest.TestCase):
    """Test cases for KYC Onboarding Supervisor"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.test_customer_data = {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john.doe@test.com",
            "country": "GBR",
            "customer_type": "individual"
        }
        self.customer_id = "test-001"
    
    def test_state_creation(self):
        """Test creating onboarding state"""
        print("\n🧪 Testing state creation...")
        
        state = create_simple_onboarding_state(self.customer_id, self.test_customer_data)
        
        self.assertEqual(state["customer_id"], self.customer_id)
        self.assertEqual(state["customer_data"], self.test_customer_data)
        self.assertEqual(state["request_type"], "onboarding")
        self.assertEqual(state["workflow_step"], 0)
        self.assertIsNone(state["assessment_result"])
        self.assertIsNone(state["sumsub_verification"])
        self.assertIsNone(state["risk_evaluation"])
        self.assertEqual(state["onboarding_supervisor_task_status"], "processing")
        self.assertIsInstance(state["messages"], list)
        self.assertGreater(len(state["messages"]), 0)
        
        print("✅ State creation test passed")
    
    def test_state_with_custom_request_type(self):
        """Test state creation with custom request type"""
        print("\n🧪 Testing custom request type...")
        
        state = create_simple_onboarding_state(
            self.customer_id, 
            self.test_customer_data, 
            request_type="investigation"
        )
        
        self.assertEqual(state["request_type"], "investigation")
        print("✅ Custom request type test passed")
    
    def test_verification_enums(self):
        """Test verification status and document type enums"""
        print("\n🧪 Testing verification enums...")
        
        # Test VerificationStatus enum
        self.assertEqual(VerificationStatus.APPROVED, "approved")
        self.assertEqual(VerificationStatus.PENDING, "pending")
        self.assertEqual(VerificationStatus.REJECTED, "rejected")
        
        # Test DocumentType enum  
        self.assertEqual(DocumentType.PASSPORT, "PASSPORT")
        self.assertEqual(DocumentType.ID_CARD, "ID_CARD")
        self.assertEqual(DocumentType.DRIVERS_LICENSE, "DRIVERS_LICENSE")
        
        print("✅ Verification enums test passed")
    
    async def async_test_document_worker_with_tool_results(self):
        """Test document assessment worker with mock tool results"""
        print("\n🧪 Testing document worker with tool results...")
        
        state = create_simple_onboarding_state(self.customer_id, self.test_customer_data)
        
        # Add mock tool result message
        tool_result = ToolMessage(
            content='{"success": true, "found_policies": 1, "policies": [{"title": "KYC Requirements", "content_excerpt": "passport and utility bill required for individual customers", "relevance_score": 0.9}]}',
            tool_call_id="mock_tool_call"
        )
        state["messages"].append(tool_result)
        
        try:
            result = await document_assessment_worker(state)
            
            self.assertIn("assessment_result", result)
            assessment = result["assessment_result"]
            self.assertEqual(assessment["status"], "completed")
            self.assertIn("required_documents", assessment)
            self.assertIsInstance(assessment["required_documents"], list)
            self.assertGreater(len(assessment["required_documents"]), 0)
            
            print("✅ Document worker with tool results test passed")
        except Exception as e:
            print(f"❌ Document worker test failed: {e}")
            raise
    
    async def async_test_third_party_kyc_worker(self):
        """Test third-party KYC verification worker"""
        print("\n🧪 Testing KYC verification worker...")
        
        state = create_simple_onboarding_state(self.customer_id, self.test_customer_data)
        state["assessment_result"] = {
            "status": "completed",
            "required_documents": ["passport", "utility_bill"]
        }
        
        try:
            result = await third_party_kyc_worker(state)
            
            self.assertIn("sumsub_verification", result)
            verification = result["sumsub_verification"]
            
            # Check required fields
            self.assertIn("applicant_id", verification)
            self.assertIn("verification_status", verification)
            self.assertIn("confidence_score", verification)
            self.assertIn("risk_score", verification)
            
            # Verify data types and ranges
            self.assertIsInstance(verification["confidence_score"], (int, float))
            self.assertTrue(0.0 <= verification["confidence_score"] <= 1.0)
            self.assertIsInstance(verification["risk_score"], int)
            self.assertTrue(1 <= verification["risk_score"] <= 100)
            
            print("✅ KYC verification worker test passed")
        except Exception as e:
            print(f"❌ KYC verification worker test failed: {e}")
            raise
    
    async def async_test_risk_evaluation_worker(self):
        """Test risk evaluation worker"""
        print("\n🧪 Testing risk evaluation worker...")
        
        state = create_simple_onboarding_state(self.customer_id, self.test_customer_data)
        # Add required fields for risk assessment
        state["customer_data"].update({
            "annual_income_range": "$50,000-$75,000",
            "expected_monthly_volume": 5000,
            "is_pep": False
        })
        state["assessment_result"] = {"status": "completed"}
        state["sumsub_verification"] = {
            "verification_status": "approved",
            "confidence_score": 0.9,
            "risk_score": 25
        }
        
        try:
            result = await risk_evaluation_worker(state)
            
            self.assertIn("risk_evaluation", result)
            risk_eval = result["risk_evaluation"]
            
            # Check required fields
            self.assertIn("overall_risk_level", risk_eval)
            self.assertIn("risk_score", risk_eval)
            self.assertIn("investigation_required", risk_eval)
            
            # Verify data types and values
            self.assertIn(risk_eval["overall_risk_level"], ["LOW", "MEDIUM", "HIGH"])
            self.assertIsInstance(risk_eval["risk_score"], (int, float))
            self.assertTrue(1 <= risk_eval["risk_score"] <= 100)
            self.assertIsInstance(risk_eval["investigation_required"], bool)
            
            print("✅ Risk evaluation worker test passed")
        except Exception as e:
            print(f"❌ Risk evaluation worker test failed: {e}")
            raise
    
    def test_supervisor_initialization(self):
        """Test SimpleOnboardingSupervisor initialization"""
        print("\n🧪 Testing supervisor initialization...")
        
        try:
            supervisor = SimpleOnboardingSupervisor()
            
            self.assertIsNotNone(supervisor.graph)
            self.assertTrue(hasattr(supervisor.graph, 'ainvoke'))
            
            print("✅ Supervisor initialization test passed")
        except Exception as e:
            print(f"❌ Supervisor initialization test failed: {e}")
            raise
    
    def test_create_compiled_subgraph(self):
        """Test creating compiled subgraph for master workflow"""
        print("\n🧪 Testing compiled subgraph creation...")
        
        try:
            subgraph = SimpleOnboardingSupervisor.create_compiled_subgraph()
            
            self.assertIsNotNone(subgraph)
            self.assertTrue(hasattr(subgraph, 'ainvoke'))
            
            print("✅ Compiled subgraph creation test passed")
        except Exception as e:
            print(f"❌ Compiled subgraph creation test failed: {e}")
            raise


async def run_async_tests():
    """Run async test methods"""
    print("\n" + "="*60)
    print("🚀 RUNNING ASYNC TESTS")
    print("="*60)
    
    test_instance = TestKYCOnboardingSupervisor()
    test_instance.setUp()
    
    try:
        await test_instance.async_test_document_worker_with_tool_results()
        await test_instance.async_test_third_party_kyc_worker()
        await test_instance.async_test_risk_evaluation_worker()
        
        print("\n✅ All async tests passed!")
    except Exception as e:
        print(f"\n❌ Async tests failed: {e}")
        return False
    
    return True


def run_sync_tests():
    """Run synchronous test methods"""
    print("\n" + "="*60)
    print("🧪 RUNNING SYNCHRONOUS TESTS")
    print("="*60)
    
    test_instance = TestKYCOnboardingSupervisor()
    
    try:
        test_instance.test_state_creation()
        test_instance.test_state_with_custom_request_type() 
        test_instance.test_verification_enums()
        test_instance.test_supervisor_initialization()
        test_instance.test_create_compiled_subgraph()
        
        print("\n✅ All sync tests passed!")
        return True
    except Exception as e:
        print(f"\n❌ Sync tests failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Main test runner"""
    print("🔥🔥🔥 KYC ONBOARDING SUPERVISOR UNIT TESTS 🔥🔥🔥")
    print("Testing core functionality of the onboarding supervisor:")
    print("• State management and creation")
    print("• Worker node functionality")
    print("• Risk assessment logic")
    print("• Supervisor coordination")
    
    # Run sync tests
    sync_success = run_sync_tests()
    
    # Run async tests
    async_success = await run_async_tests()
    
    # Final results
    print("\n" + "="*60)
    print("📊 FINAL TEST RESULTS")
    print("="*60)
    
    if sync_success and async_success:
        print("🎉 ALL TESTS PASSED!")
        print("✅ KYC Onboarding Supervisor is working correctly")
        return 0
    else:
        print("💥 SOME TESTS FAILED!")
        print("❌ Check the error messages above for details")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)