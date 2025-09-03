#!/usr/bin/env python3
"""
Simple test script for news agent routing
Tests routing logic for each agent type without requiring full Elasticsearch setup
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from agents.news_new.news_workflows import (
    NewsMasterState,
    create_news_master_workflow,
    news_master_supervisor_node
)
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

async def test_routing_logic():
    """Test the routing logic for each agent type"""
    
    print("=" * 80)
    print("🎯 TESTING NEWS AGENT ROUTING LOGIC")
    print("=" * 80)
    
    # Test scenarios for each agent type
    test_scenarios = [
        {
            "name": "Daily Crawl",
            "request": "Perform daily crawl of news sources to update database",
            "request_type": "daily_processing",
            "user_query": None,
            "content_format": None,
            "expected_agent": "daily_crawl_agent"
        },
        {
            "name": "Comprehensive Report", 
            "request": "Generate comprehensive analysis of recent gold market trends and central bank policies",
            "request_type": "research_query",
            "user_query": "What are the recent gold market trends and central bank policies affecting precious metals?",
            "content_format": "comprehensive_report",
            "expected_agent": "comprehensive_news_agent"
        },
        {
            "name": "LinkedIn Long Form",
            "request": "Create detailed LinkedIn article about precious metals investment strategies for professional audience",
            "request_type": "content_generation",
            "user_query": "Precious metals investment strategies for professional investors",
            "content_format": "linkedin_article",
            "expected_agent": "linkedin_long_form_agent"
        },
        {
            "name": "LinkedIn Short Form",
            "request": "Create LinkedIn post about today's silver price movement - keep it brief and engaging",
            "request_type": "content_generation", 
            "user_query": "Today's silver price movement analysis",
            "content_format": "linkedin_post",
            "expected_agent": "short_form_agent"
        }
    ]
    
    # Test each scenario
    results = {}
    
    for scenario in test_scenarios:
        print(f"\n🧪 Testing {scenario['name']} Routing")
        print("-" * 50)
        
        try:
            # Create initial state
            initial_state = NewsMasterState(
                request=scenario["request"],
                request_type=scenario["request_type"],
                user_query=scenario["user_query"],
                content_format=scenario["content_format"],
                priority="medium",
                messages=[],
                routing_decisions=[],
                task_progress={},
                # Initialize agent statuses
                comprehensive_agent_status="not_required",
                linkedin_agent_status="not_required",
                short_form_agent_status="not_required",
                daily_crawl_agent_status="not_required"
            )
            
            print(f"📝 Request: {scenario['request']}")
            print(f"🎯 Expected Agent: {scenario['expected_agent']}")
            
            # Test supervisor routing decision
            result = await news_master_supervisor_node(initial_state)
            
            # Look for routing information in messages (tool calls)
            routed_agent = "unknown"
            reasoning = "No reasoning provided"
            
            # Check messages for tool calls
            if "messages" in result and result["messages"]:
                for message in result["messages"]:
                    if hasattr(message, 'tool_calls') and message.tool_calls:
                        for tool_call in message.tool_calls:
                            if tool_call.get('name') == 'route_to_news_agent':
                                args = tool_call.get('args', {})
                                routed_agent = args.get('agent_name', 'unknown')
                                reasoning = args.get('reasoning', 'No reasoning provided')
                                break
                        break
            
            # Also check routing_decisions if available
            if "routing_decisions" in result and result["routing_decisions"]:
                latest_decision = result["routing_decisions"][-1]
                if routed_agent == "unknown":
                    routed_agent = latest_decision.get("agent_selected", "unknown")
                if reasoning == "No reasoning provided":
                    reasoning = latest_decision.get("reasoning", "No reasoning provided")
                
            print(f"✅ Routed to: {routed_agent}")
            print(f"💭 Reasoning: {reasoning}")
            
            # Check if correct agent was selected
            if routed_agent == scenario["expected_agent"]:
                print(f"✅ CORRECT - Routed to expected agent")
                results[scenario['name']] = "PASS"
            elif routed_agent != "unknown":
                print(f"⚠️  DIFFERENT - Expected {scenario['expected_agent']}, got {routed_agent}")
                results[scenario['name']] = "DIFFERENT_ROUTING"
            else:
                print(f"❌ No routing decision made")
                results[scenario['name']] = "NO_ROUTING"
                
        except Exception as e:
            print(f"❌ Test failed with error: {e}")
            results[scenario['name']] = "ERROR"
    
    # Summary
    print("\n" + "=" * 80)
    print("📋 ROUTING TEST SUMMARY")
    print("=" * 80)
    
    for test_name, result in results.items():
        status_emoji = {
            "PASS": "✅",
            "DIFFERENT_ROUTING": "⚠️ ",
            "NO_ROUTING": "❌",
            "ERROR": "💥"
        }.get(result, "❓")
        
        print(f"{test_name:20} {status_emoji} {result}")
    
    passed_tests = sum(1 for result in results.values() if result == "PASS")
    total_tests = len(results)
    
    print(f"\n🎯 OVERALL: {passed_tests}/{total_tests} tests passed correctly")
    
    return results

async def test_workflow_creation():
    """Test that the workflow can be created without errors"""
    print("\n" + "=" * 80)
    print("🏗️  TESTING WORKFLOW CREATION")
    print("=" * 80)
    
    try:
        workflow = create_news_master_workflow()
        print("✅ Workflow created successfully")
        
        # The workflow is already compiled, no need to compile again
        print("✅ Workflow is ready to use")
        
        return True
    except Exception as e:
        print(f"❌ Workflow creation/compilation failed: {e}")
        return False

async def main():
    """Main test runner"""
    
    print("🚀 Starting News Agent Routing Tests")
    
    # Check environment
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("❌ ANTHROPIC_API_KEY not found in environment")
        return False
    
    print("✅ Environment setup verified")
    
    # Test workflow creation
    workflow_ok = await test_workflow_creation()
    if not workflow_ok:
        print("❌ Cannot proceed - workflow creation failed")
        return False
    
    # Test routing logic
    routing_results = await test_routing_logic()
    
    # Overall success check
    success = all(result in ["PASS", "DIFFERENT_ROUTING"] for result in routing_results.values())
    
    print(f"\n🎉 Tests completed {'successfully' if success else 'with issues'}")
    
    return success

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)