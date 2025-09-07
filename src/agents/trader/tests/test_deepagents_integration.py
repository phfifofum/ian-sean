"""
DeepAgents integration tests for TraderAgent
Tests the actual DeepAgent creation and workflow execution
"""

import pytest
import asyncio
import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch
import sys
import os

# Add the project root to Python path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../..'))

from src.agents.trader import TraderAgent


@pytest.mark.asyncio 
class TestDeepAgentsIntegration:
    """Test actual DeepAgents integration"""

    async def test_agent_creation_with_deepagents(self):
        """Test that we can create a DeepAgent successfully"""
        with tempfile.TemporaryDirectory() as temp_dir:
            agent = TraderAgent(base_path=temp_dir)
            
            # This should work now that we fixed the tools configuration
            deep_agent = await agent.create_agent()
            
            # Verify the agent was created
            assert deep_agent is not None
            
            # The DeepAgent should have our configuration
            # Note: We can't easily inspect internal config without DeepAgents API docs,
            # but creation success indicates proper configuration

    async def test_customer_interaction_workflow_structure(self):
        """Test the customer interaction workflow setup"""
        with tempfile.TemporaryDirectory() as temp_dir:
            agent = TraderAgent(base_path=temp_dir)
            
            # Test trigger context for email inquiry
            trigger_context = {
                "trigger_type": "email_inquiry", 
                "customer_id": "CU12345",
                "content": "I want to buy gold coins",
                "metadata": {
                    "email": "customer@example.com",
                    "timestamp": "2024-12-07T10:30:00Z"
                }
            }
            
            try:
                # This will fail because we haven't implemented the real database/email tools
                # But it should fail at the tool execution stage, not at the setup stage
                result = await agent.process_customer_interaction(trigger_context)
                pytest.fail("Should have failed due to NotImplementedError in tools")
                
            except NotImplementedError as e:
                # This is expected - our tools raise NotImplementedError
                assert "no mock" in str(e).lower() or "must be implemented" in str(e).lower()
                
            # Verify session was created
            sessions = list(Path(temp_dir).glob("session_*"))
            assert len(sessions) >= 1
            
            # Verify session structure
            session_dir = sessions[0]
            assert (session_dir / "sops").exists()
            assert (session_dir / "drafts").exists()
            assert (session_dir / "specialist_results").exists()
            assert (session_dir / "original_inquiry.txt").exists()
            
            # Check original inquiry was saved
            with open(session_dir / "original_inquiry.txt") as f:
                saved_context = json.loads(f.read())
                assert saved_context["customer_id"] == "CU12345"
                assert saved_context["trigger_type"] == "email_inquiry"

    async def test_specialist_determination_accuracy(self):
        """Test that specialist determination works correctly"""
        agent = TraderAgent()
        
        # Test various scenarios
        scenarios = [
            {
                "context": {
                    "trigger_type": "email_inquiry",
                    "customer_id": "CU123",
                    "content": "What are your gold prices?"
                },
                "expected_specialists": ["database_specialist", "email_specialist", "market_specialist"]
            },
            {
                "context": {
                    "trigger_type": "order_processing", 
                    "customer_id": "CU123",
                    "order_value": 50000,
                    "content": "Process my large gold order"
                },
                "expected_specialists": [
                    "database_specialist", "kyc_specialist", "market_specialist", 
                    "escalation_specialist", "fulfillment_specialist"
                ]
            },
            {
                "context": {
                    "trigger_type": "legal_threat",
                    "customer_id": "CU123", 
                    "content": "I'm going to sue you!"
                },
                "expected_specialists": ["database_specialist", "escalation_specialist"]
            }
        ]
        
        for scenario in scenarios:
            specialists = await agent._determine_required_specialists(
                scenario["context"], None
            )
            
            for expected in scenario["expected_specialists"]:
                assert expected in specialists, \
                    f"Expected {expected} for {scenario['context']['trigger_type']}"

    def test_sop_path_configuration(self):
        """Test that SOP paths are correctly configured"""
        agent = TraderAgent()
        
        # Check that SOP directory exists
        sop_dir = Path(__file__).parent.parent / "sop"
        assert sop_dir.exists(), "SOP directory should exist"
        
        # Check that SOPs are present
        sop_files = list(sop_dir.glob("*.md"))
        assert len(sop_files) > 0, "Should have SOP files"
        
        # Check for expected SOPs
        sop_names = [f.name for f in sop_files]
        expected_sops = [
            "01_email_inquiry_response.md",
            "02_order_processing.md", 
            "07_customer_service_escalation.md"
        ]
        
        for expected in expected_sops:
            assert expected in sop_names, f"Should have {expected}"

    async def test_tools_not_implemented_properly(self):
        """Test that tools properly raise NotImplementedError (no mock data)"""
        agent = TraderAgent()
        
        # All tools should raise NotImplementedError
        with pytest.raises(NotImplementedError):
            await agent.database_query("test query")
            
        with pytest.raises(NotImplementedError):
            await agent.send_email("test@example.com", "Subject", "Content")
            
        with pytest.raises(NotImplementedError):
            await agent.market_data("gold prices")
            
        with pytest.raises(NotImplementedError):
            await agent.kyc_check("CU123")
            
        with pytest.raises(NotImplementedError):
            await agent.inventory_allocate("GOLD_1OZ", 5, "CU123")
            
        with pytest.raises(NotImplementedError):
            await agent.escalation_notify("high", "complaint", {})


if __name__ == "__main__":
    # Run the integration tests
    async def run_tests():
        test_integration = TestDeepAgentsIntegration()
        
        await test_integration.test_agent_creation_with_deepagents()
        print("✅ DeepAgent creation test passed")
        
        await test_integration.test_customer_interaction_workflow_structure()
        print("✅ Customer interaction workflow structure test passed")
        
        await test_integration.test_specialist_determination_accuracy()
        print("✅ Specialist determination test passed")
        
        test_integration.test_sop_path_configuration()
        print("✅ SOP path configuration test passed")
        
        await test_integration.test_tools_not_implemented_properly()
        print("✅ Tools NotImplementedError test passed")
        
        print("\n🎉 All DeepAgents integration tests passed!")
    
    asyncio.run(run_tests())