"""
Basic tests for TraderAgent instantiation and DeepAgents integration
"""

import pytest
import asyncio
from pathlib import Path
import sys
import os

# Add the project root to Python path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../..'))

from src.agents.trader import TraderAgent


class TestTraderAgentBasic:
    """Test basic TraderAgent functionality"""
    
    def test_trader_agent_instantiation(self):
        """Test that TraderAgent can be instantiated with default settings"""
        agent = TraderAgent()
        
        assert agent is not None
        assert isinstance(agent.base_path, Path)
        assert agent.base_path.exists()
        
        # Check master tools are empty (orchestration only)
        assert agent.master_tools == []
        
        # Check subagent tools are properly categorized
        assert "database" in agent.subagent_tools
        assert "email" in agent.subagent_tools
        assert "market" in agent.subagent_tools
        assert "kyc" in agent.subagent_tools
        assert "inventory" in agent.subagent_tools
        assert "escalation" in agent.subagent_tools
    
    def test_master_instructions_content(self):
        """Test that master instructions focus on orchestration"""
        agent = TraderAgent()
        instructions = agent.master_instructions
        
        # Should emphasize orchestration role
        assert "orchestration" in instructions.lower()
        assert "built-in tools only" in instructions.lower()
        assert "write_todos" in instructions
        assert "read_file" in instructions
        
        # Should NOT do direct work
        assert "do not" in instructions.lower()
        assert "delegate to" in instructions.lower()
    
    def test_subagent_templates_structure(self):
        """Test that subagent templates are properly structured"""
        agent = TraderAgent()
        templates = agent.subagent_templates
        
        # Check all expected specialists exist
        expected_specialists = [
            "database_specialist",
            "email_specialist", 
            "market_specialist",
            "kyc_specialist",
            "fulfillment_specialist",
            "escalation_specialist"
        ]
        
        for specialist in expected_specialists:
            assert specialist in templates
            template = templates[specialist]
            
            # Each template should have required fields
            assert "name" in template
            assert "description" in template
            assert "prompt" in template
            assert "tools" in template
            
            # Tools should include built-in file operations
            assert any("read_file" in str(tool) or tool == "read_file" for tool in template["tools"])
    
    def test_deepagents_import_handling(self):
        """Test that DeepAgents import is handled properly"""
        agent = TraderAgent()
        
        # This should either work (if deepagents installed) or raise NotImplementedError
        try:
            result = asyncio.run(agent.create_agent())
            # If successful, should return a configured agent
            assert result is not None
        except NotImplementedError as e:
            # If DeepAgents not available, should give clear error
            assert "deepagents" in str(e).lower()
        except Exception as e:
            # Any other error indicates a configuration problem
            pytest.fail(f"Unexpected error creating agent: {e}")


@pytest.mark.asyncio
class TestTraderAgentAsync:
    """Test async functionality"""
    
    async def test_determine_required_specialists(self):
        """Test specialist determination logic"""
        agent = TraderAgent()
        
        # Test customer inquiry requiring database specialist
        trigger_context = {
            "customer_id": "CU12345",
            "trigger_type": "email_inquiry",
            "content": "I want to check my account balance"
        }
        
        specialists = await agent._determine_required_specialists(trigger_context, None)
        
        # Should require database and email specialists
        assert "database_specialist" in specialists
        assert "email_specialist" in specialists
    
    async def test_large_order_specialist_requirements(self):
        """Test that large orders trigger appropriate specialists"""
        agent = TraderAgent()
        
        # Large order scenario
        trigger_context = {
            "customer_id": "CU12345",
            "trigger_type": "order_processing", 
            "order_value": 50000,
            "content": "I want to buy $50k worth of gold"
        }
        
        specialists = await agent._determine_required_specialists(trigger_context, None)
        
        # Should require multiple specialists for large order
        assert "database_specialist" in specialists  # Customer data
        assert "kyc_specialist" in specialists       # KYC verification 
        assert "market_specialist" in specialists    # Pricing info
        assert "escalation_specialist" in specialists # Management notification
        assert "fulfillment_specialist" in specialists # Order processing


if __name__ == "__main__":
    # Run basic tests
    test_basic = TestTraderAgentBasic()
    test_basic.test_trader_agent_instantiation()
    test_basic.test_master_instructions_content()
    test_basic.test_subagent_templates_structure()
    test_basic.test_deepagents_import_handling()
    
    print("✅ Basic trader agent tests completed")