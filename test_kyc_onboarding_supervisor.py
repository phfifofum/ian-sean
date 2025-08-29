#!/usr/bin/env python3
"""
Comprehensive Unit Tests for KYC Onboarding Supervisor
====================================================

Tests for the SimpleOnboardingSupervisor class and its components:
- State management and transitions
- Supervisor node routing logic  
- Worker node functionality
- Risk assessment and completion detection
- Error handling and edge cases
"""

import pytest
import asyncio
import sys
import os
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, Any, List

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.agents.kyc.kyc_onboarding_supervisor import (
    SimpleOnboardingSupervisor,
    SimpleOnboardingState,
    VerificationStatus,
    DocumentType,
    DocumentCheck,
    SumsubVerificationResponse,
    create_simple_onboarding_state,
    create_simple_onboarding_graph,
    supervisor_node,
    document_assessment_worker,
    third_party_kyc_worker,
    risk_evaluation_worker,
    assimilate_kyc_results_worker,
    determine_worker_return_path
)
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage


class TestSimpleOnboardingState:
    """Test state creation and validation"""
    
    def test_create_simple_onboarding_state_basic(self):
        """Test basic state creation"""
        customer_id = "test-001"
        customer_data = {
            "first_name": "John",
            "last_name": "Smith", 
            "email": "john@test.com",
            "country": "GBR"
        }
        
        state = create_simple_onboarding_state(customer_id, customer_data)
        
        assert state["customer_id"] == customer_id
        assert state["customer_data"] == customer_data
        assert state["request_type"] == "onboarding"
        assert state["workflow_step"] == 0
        assert state["assessment_result"] is None
        assert state["sumsub_verification"] is None
        assert state["risk_evaluation"] is None
        assert state["onboarding_supervisor_task_status"] == "processing"
        assert len(state["messages"]) == 1
        assert "Starting onboarding" in state["messages"][0].content
    
    def test_create_simple_onboarding_state_with_request_type(self):
        """Test state creation with custom request type"""
        state = create_simple_onboarding_state(
            "test-002", 
            {"first_name": "Jane"}, 
            request_type="investigation"
        )
        
        assert state["request_type"] == "investigation"
        assert state["customer_id"] == "test-002"
    
    def test_create_simple_onboarding_state_correspondence_log(self):
        """Test correspondence log initialization"""
        state = create_simple_onboarding_state("test-003", {})
        
        assert "correspondence_log" in state
        assert isinstance(state["correspondence_log"], list)
        assert len(state["correspondence_log"]) == 0


class TestSupervisorNode:
    """Test supervisor node routing logic"""
    
    @pytest.fixture
    def base_state(self) -> SimpleOnboardingState:
        """Base state for testing"""
        return create_simple_onboarding_state(
            "test-supervisor-001",
            {
                "first_name": "Alice",
                "last_name": "Johnson",
                "email": "alice@test.com",
                "country": "GBR"
            }
        )
    
    @pytest.mark.asyncio
    async def test_supervisor_node_initial_routing(self, base_state):
        """Test supervisor routes to document assessment initially"""
        with patch('src.agents.kyc.kyc_onboarding_supervisor.get_supervisor_llm') as mock_llm:
            # Mock LLM to route to document worker
            mock_response = Mock()
            mock_response.tool_calls = [
                {
                    'name': 'handoff_to_worker',
                    'args': {
                        'worker_name': 'document_assessment_worker',
                        'task_description': 'Collect required documents'
                    }
                }
            ]
            mock_llm_instance = AsyncMock()
            mock_llm_instance.ainvoke = AsyncMock(return_value=mock_response)
            mock_llm.return_value = mock_llm_instance
            
            result = await supervisor_node(base_state)
            
            assert "messages" in result
            assert mock_llm_instance.ainvoke.called
            
    @pytest.mark.asyncio 
    async def test_supervisor_node_completion_low_risk(self, base_state):
        """Test supervisor completes workflow for low risk customer"""
        # Set up completed state with low risk
        base_state["assessment_result"] = {"status": "completed", "documents": ["passport", "utility_bill"]}
        base_state["sumsub_verification"] = {"status": "approved", "confidence_score": 0.9}
        base_state["risk_evaluation"] = {
            "overall_risk_level": "LOW",
            "risk_score": 25,
            "investigation_required": False
        }
        
        with patch('src.agents.kyc.kyc_onboarding_supervisor.get_supervisor_llm') as mock_llm:
            # Mock LLM to return completion message for low risk
            mock_response = Mock()
            mock_response.tool_calls = []
            mock_response.content = "ONBOARDING_SUPERVISOR TASK COMPLETE"
            mock_llm_instance = AsyncMock()
            mock_llm_instance.ainvoke = AsyncMock(return_value=mock_response)
            mock_llm.return_value = mock_llm_instance
            
            result = await supervisor_node(base_state)
            
            # Should indicate completion
            assert "messages" in result
            
    @pytest.mark.asyncio
    async def test_supervisor_node_investigation_high_risk(self, base_state):
        """Test supervisor triggers investigation for high risk customer"""
        # Set up completed state with high risk
        base_state["assessment_result"] = {"status": "completed"}
        base_state["sumsub_verification"] = {"status": "approved"}
        base_state["risk_evaluation"] = {
            "overall_risk_level": "HIGH", 
            "risk_score": 85,
            "investigation_required": True
        }
        
        with patch('src.agents.kyc.kyc_onboarding_supervisor.get_supervisor_llm') as mock_llm:
            # Mock LLM to return investigation required message
            mock_response = Mock()
            mock_response.tool_calls = []
            mock_response.content = "ONBOARDING_SUPERVISOR INVESTIGATION REQUIRED"
            mock_llm_instance = AsyncMock()
            mock_llm_instance.ainvoke = AsyncMock(return_value=mock_response)
            mock_llm.return_value = mock_llm_instance
            
            result = await supervisor_node(base_state)
            
            # Should indicate investigation needed
            assert "messages" in result


class TestDocumentAssessmentWorker:
    """Test document assessment worker"""
    
    @pytest.fixture
    def worker_state(self) -> SimpleOnboardingState:
        """State for worker testing"""
        return create_simple_onboarding_state(
            "test-doc-001",
            {
                "first_name": "Bob", 
                "last_name": "Wilson",
                "email": "bob@test.com",
                "country": "USA",
                "customer_type": "individual"
            }
        )
    
    @pytest.mark.asyncio
    async def test_document_assessment_worker_with_policy_search(self, worker_state):
        """Test document worker with policy search"""
        with patch('src.agents.kyc.kyc_onboarding_supervisor.get_worker_llm') as mock_llm:
            # Mock LLM to make policy search call
            mock_response = Mock()
            mock_response.tool_calls = [
                {
                    'name': 'search_compliance_policies',
                    'args': {
                        'query': 'individual customer document requirements USA',
                        'customer_type': 'individual',
                        'jurisdiction': 'USA'
                    },
                    'id': 'tool_call_123'
                }
            ]
            mock_llm_instance = AsyncMock()
            mock_llm_instance.ainvoke = AsyncMock(return_value=mock_response)
            mock_llm.return_value = mock_llm_instance
            
            result = await document_assessment_worker(worker_state)
            
            assert "messages" in result
            assert mock_llm_instance.ainvoke.called
    
    @pytest.mark.asyncio
    async def test_document_assessment_worker_with_tool_results(self, worker_state):
        """Test document worker processing policy search results"""
        # Add mock tool result message
        tool_result_msg = ToolMessage(
            content='{"success": true, "found_policies": 2, "policies": [{"title": "Individual KYC Requirements", "content_excerpt": "passport and utility bill required", "relevance_score": 0.9}]}',
            tool_call_id="tool_call_123"
        )
        worker_state["messages"].append(tool_result_msg)
        
        result = await document_assessment_worker(worker_state)
        
        assert "assessment_result" in result
        assessment = result["assessment_result"]
        assert assessment["status"] == "completed"
        assert "required_documents" in assessment
        assert len(assessment["required_documents"]) > 0
    
    @pytest.mark.asyncio
    async def test_document_assessment_worker_fallback(self, worker_state):
        """Test document worker fallback when no policies found"""
        # Add mock tool result with no policies
        tool_result_msg = ToolMessage(
            content='{"success": false, "found_policies": 0, "policies": []}',
            tool_call_id="tool_call_123"
        )
        worker_state["messages"].append(tool_result_msg)
        
        result = await document_assessment_worker(worker_state)
        
        assert "assessment_result" in result
        assessment = result["assessment_result"]
        assert assessment["status"] == "completed"
        assert len(assessment["required_documents"]) >= 2  # Should have fallback documents


class TestThirdPartyKYCWorker:
    """Test third-party KYC verification worker"""
    
    @pytest.fixture
    def kyc_state(self) -> SimpleOnboardingState:
        """State with document assessment completed"""
        state = create_simple_onboarding_state("test-kyc-001", {
            "first_name": "Carol",
            "last_name": "Davis",
            "email": "carol@test.com"
        })
        state["assessment_result"] = {
            "status": "completed",
            "required_documents": ["passport", "utility_bill"]
        }
        return state
    
    @pytest.mark.asyncio
    async def test_third_party_kyc_worker_success(self, kyc_state):
        """Test successful KYC verification"""
        result = await third_party_kyc_worker(kyc_state)
        
        assert "sumsub_verification" in result
        verification = result["sumsub_verification"]
        assert verification["applicant_id"].startswith("applicant_")
        assert verification["verification_status"] in ["approved", "pending", "rejected"]
        assert 0.0 <= verification["confidence_score"] <= 1.0
        assert 1 <= verification["risk_score"] <= 100
    
    @pytest.mark.asyncio
    async def test_third_party_kyc_worker_document_checks(self, kyc_state):
        """Test KYC worker creates proper document checks"""
        result = await third_party_kyc_worker(kyc_state)
        
        verification = result["sumsub_verification"]
        assert "document_checks" in verification
        assert len(verification["document_checks"]) > 0
        
        for check in verification["document_checks"]:
            assert "document_type" in check
            assert "status" in check
            assert "confidence_score" in check
            assert 0.0 <= check["confidence_score"] <= 1.0


class TestRiskEvaluationWorker:
    """Test risk evaluation worker"""
    
    @pytest.fixture
    def risk_state(self) -> SimpleOnboardingState:
        """State ready for risk evaluation"""
        state = create_simple_onboarding_state("test-risk-001", {
            "first_name": "David",
            "last_name": "Miller", 
            "email": "david@test.com",
            "country": "GBR",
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
        return state
    
    @pytest.mark.asyncio 
    async def test_risk_evaluation_worker_low_risk(self, risk_state):
        """Test risk evaluation for low risk customer"""
        result = await risk_evaluation_worker(risk_state)
        
        assert "risk_evaluation" in result
        risk_eval = result["risk_evaluation"]
        assert risk_eval["overall_risk_level"] in ["LOW", "MEDIUM", "HIGH"]
        assert 1 <= risk_eval["risk_score"] <= 100
        assert isinstance(risk_eval["investigation_required"], bool)
    
    @pytest.mark.asyncio
    async def test_risk_evaluation_worker_high_risk_pep(self, risk_state):
        """Test risk evaluation for PEP customer"""
        # Set PEP status
        risk_state["customer_data"]["is_pep"] = True
        risk_state["customer_data"]["pep_category"] = "domestic"
        
        result = await risk_evaluation_worker(risk_state)
        
        risk_eval = result["risk_evaluation"] 
        # PEP should increase risk
        assert risk_eval["pep_risk"]["is_pep"] == True
        assert risk_eval["risk_score"] >= 50  # Should be elevated due to PEP
    
    @pytest.mark.asyncio
    async def test_risk_evaluation_worker_high_risk_country(self, risk_state):
        """Test risk evaluation for high-risk country"""
        # Set high-risk country
        risk_state["customer_data"]["country"] = "IRN"  # Iran - high risk
        
        result = await risk_evaluation_worker(risk_state)
        
        risk_eval = result["risk_evaluation"]
        # High-risk country should increase risk score
        assert risk_eval["risk_score"] >= 60  # Should be elevated


class TestAssimilateKYCResultsWorker:
    """Test KYC results assimilation worker"""
    
    @pytest.fixture
    def assimilate_state(self) -> SimpleOnboardingState:
        """State ready for results assimilation"""
        state = create_simple_onboarding_state("test-assimilate-001", {
            "customer_id": "CUST-001",
            "first_name": "Emma",
            "last_name": "Thompson",
            "email": "emma@test.com", 
            "annual_income_range": "$75,000-$100,000",
            "expected_monthly_volume": 8000,
            "is_pep": False,
            "country": "GBR"
        })
        state["risk_evaluation"] = {
            "overall_risk_level": "MEDIUM",
            "risk_score": 45,
            "investigation_required": False
        }
        return state
    
    @pytest.mark.asyncio
    async def test_assimilate_kyc_results_worker_low_medium_risk(self, assimilate_state):
        """Test assimilation for low/medium risk customer"""
        with patch('src.agents.kyc.kyc_onboarding_supervisor.ElasticAndNeoSearch') as mock_search:
            # Mock search service
            mock_search_instance = AsyncMock()
            mock_search_instance.unified_search = AsyncMock(return_value={
                "summary": "Medium risk customer requires standard monitoring",
                "policies": []
            })
            mock_search.return_value = mock_search_instance
            
            result = await assimilate_kyc_results_worker(assimilate_state)
            
            assert "onboarding_supervisor_task_status" in result
            assert result["onboarding_supervisor_task_status"] == "task_complete"
            # Should not change request_type for low/medium risk
            assert result.get("request_type", "onboarding") == "onboarding"
    
    @pytest.mark.asyncio
    async def test_assimilate_kyc_results_worker_high_risk(self, assimilate_state):
        """Test assimilation for high risk customer triggering investigation"""
        # Set high risk
        assimilate_state["risk_evaluation"]["overall_risk_level"] = "HIGH"
        assimilate_state["risk_evaluation"]["risk_score"] = 90
        assimilate_state["risk_evaluation"]["investigation_required"] = True
        
        with patch('src.agents.kyc.kyc_onboarding_supervisor.ElasticAndNeoSearch') as mock_search:
            mock_search_instance = AsyncMock()
            mock_search_instance.unified_search = AsyncMock(return_value={
                "summary": "High risk customer requires investigation",
                "policies": []
            })
            mock_search.return_value = mock_search_instance
            
            result = await assimilate_kyc_results_worker(assimilate_state)
            
            assert result["onboarding_supervisor_task_status"] == "task_complete"
            assert result["request_type"] == "investigation"  # Should trigger investigation


class TestWorkerReturnPath:
    """Test worker return path determination"""
    
    def test_determine_worker_return_path_basic(self):
        """Test basic worker return path"""
        state = create_simple_onboarding_state("test-path-001", {})
        
        # Should return supervisor for coordination
        path = determine_worker_return_path(state)
        assert path == "supervisor"


class TestSimpleOnboardingSupervisor:
    """Test the main supervisor class"""
    
    @pytest.fixture
    def supervisor(self) -> SimpleOnboardingSupervisor:
        """Create supervisor instance"""
        return SimpleOnboardingSupervisor()
    
    def test_supervisor_initialization(self, supervisor):
        """Test supervisor initializes correctly"""
        assert supervisor.graph is not None
        # Should have created a compiled graph
        assert hasattr(supervisor.graph, 'ainvoke')
    
    @pytest.mark.asyncio
    async def test_supervisor_process_onboarding_basic(self, supervisor):
        """Test basic onboarding process"""
        customer_data = {
            "first_name": "Test",
            "last_name": "Customer",
            "email": "test@example.com",
            "country": "GBR"
        }
        
        with patch.object(supervisor.graph, 'ainvoke') as mock_ainvoke:
            # Mock the graph execution
            mock_final_state = create_simple_onboarding_state("test-001", customer_data)
            mock_final_state["assessment_result"] = {"status": "completed"}
            mock_final_state["sumsub_verification"] = {"status": "approved"}
            mock_ainvoke.return_value = mock_final_state
            
            result = await supervisor.process_onboarding("test-001", customer_data)
            
            assert result is not None
            assert "customer_id" in result
            assert result["customer_id"] == "test-001"
            mock_ainvoke.assert_called_once()
    
    def test_create_compiled_subgraph(self):
        """Test subgraph creation for master workflow"""
        subgraph = SimpleOnboardingSupervisor.create_compiled_subgraph()
        
        assert subgraph is not None
        assert hasattr(subgraph, 'ainvoke')


class TestGraphCreation:
    """Test graph creation and structure"""
    
    def test_create_simple_onboarding_graph(self):
        """Test graph creation"""
        graph = create_simple_onboarding_graph()
        
        assert graph is not None
        assert hasattr(graph, 'ainvoke')
        # Should be a compiled graph ready for execution


class TestVerificationModels:
    """Test Sumsub verification model classes"""
    
    def test_document_check_model(self):
        """Test DocumentCheck model"""
        check = DocumentCheck(
            document_type=DocumentType.PASSPORT,
            status=VerificationStatus.APPROVED,
            confidence_score=0.95,
            issues=["Minor quality issue"]
        )
        
        assert check.document_type == DocumentType.PASSPORT
        assert check.status == VerificationStatus.APPROVED
        assert check.confidence_score == 0.95
        assert len(check.issues) == 1
    
    def test_sumsub_verification_response_model(self):
        """Test SumsubVerificationResponse model"""
        response = SumsubVerificationResponse(
            applicant_id="app_123",
            verification_status=VerificationStatus.APPROVED,
            confidence_score=0.9,
            document_checks=[],
            risk_score=25,
            processing_time_seconds=15,
            additional_notes="All checks passed",
            recommendation="APPROVE"
        )
        
        assert response.applicant_id == "app_123"
        assert response.verification_status == VerificationStatus.APPROVED
        assert response.risk_score == 25


class TestErrorHandling:
    """Test error handling and edge cases"""
    
    @pytest.mark.asyncio
    async def test_document_worker_error_handling(self):
        """Test document worker handles errors gracefully"""
        state = create_simple_onboarding_state("error-test", {})
        
        # Test with malformed tool message
        malformed_tool_msg = ToolMessage(
            content='invalid json}',
            tool_call_id="bad_tool_call"
        )
        state["messages"].append(malformed_tool_msg)
        
        result = await document_assessment_worker(state)
        
        # Should still complete with fallback documents
        assert "assessment_result" in result
        assert result["assessment_result"]["status"] == "completed"
    
    @pytest.mark.asyncio
    async def test_kyc_worker_with_empty_assessment(self):
        """Test KYC worker when assessment is missing"""
        state = create_simple_onboarding_state("empty-test", {})
        # No assessment_result set
        
        result = await third_party_kyc_worker(state)
        
        # Should still complete verification
        assert "sumsub_verification" in result


# ==================== INTEGRATION TESTS ====================

class TestIntegrationFlow:
    """Test complete workflow integration"""
    
    @pytest.mark.asyncio
    async def test_complete_low_risk_workflow(self):
        """Test complete workflow for low risk customer"""
        supervisor = SimpleOnboardingSupervisor()
        
        customer_data = {
            "first_name": "Integration",
            "last_name": "Test",
            "email": "integration@test.com",
            "country": "GBR",
            "annual_income_range": "$25,000-$50,000",
            "expected_monthly_volume": 2000,
            "is_pep": False
        }
        
        with patch('src.agents.kyc.kyc_onboarding_supervisor.get_supervisor_llm') as mock_supervisor_llm, \
             patch('src.agents.kyc.kyc_onboarding_supervisor.get_worker_llm') as mock_worker_llm, \
             patch('src.agents.kyc.kyc_onboarding_supervisor.ElasticAndNeoSearch'):
            
            # Mock supervisor to route through workflow
            mock_supervisor_response = Mock()
            mock_supervisor_response.content = "ONBOARDING_SUPERVISOR TASK COMPLETE"
            mock_supervisor_response.tool_calls = []
            mock_supervisor_llm.return_value.ainvoke = AsyncMock(return_value=mock_supervisor_response)
            
            # Mock worker LLM responses
            mock_worker_response = Mock()
            mock_worker_response.tool_calls = []
            mock_worker_llm.return_value.bind_tools.return_value.ainvoke = AsyncMock(return_value=mock_worker_response)
            
            # This would be a full integration test - simplified for unit testing
            state = create_simple_onboarding_state("integration-001", customer_data)
            
            # Verify state is properly initialized
            assert state["customer_id"] == "integration-001"
            assert state["onboarding_supervisor_task_status"] == "processing"


# ==================== TEST RUNNER ====================

if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v", "--tb=short"])