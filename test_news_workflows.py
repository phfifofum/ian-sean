#!/usr/bin/env python3
"""
Test script for news agent workflows
Tests all four news agent types: crawl, comprehensive report, LinkedIn long form, LinkedIn short form
"""

import asyncio
import argparse
import sys
from pathlib import Path

# Add src to path so we can import modules
sys.path.insert(0, str(Path(__file__).parent / "src"))

from agents.news_new.news_workflows import NewsMasterWorkflow
from agents.news_new.schemas import NewsMasterState
from services.base import LocalIntelligenceService
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

class NewsWorkflowTester:
    def __init__(self):
        self.workflow = NewsMasterWorkflow()
    
    async def test_daily_crawl(self):
        """Test daily crawl agent workflow"""
        print("=" * 80)
        print("🕷️  TESTING DAILY CRAWL AGENT WORKFLOW")
        print("=" * 80)
        
        initial_state = NewsMasterState(
            request="Perform daily crawl of news sources to update database",
            priority="high",
            messages=[],
            routing_decisions=[],
            task_progress={}
        )
        
        try:
            # Route to daily crawl agent
            result = await self.workflow.route_task_to_agent(initial_state, "daily_crawl_agent")
            print(f"✅ Daily crawl routing successful")
            return result
        except Exception as e:
            print(f"❌ Daily crawl test failed: {e}")
            return None
    
    async def test_comprehensive_report(self):
        """Test comprehensive news report generation"""
        print("=" * 80)
        print("📊 TESTING COMPREHENSIVE REPORT AGENT WORKFLOW")
        print("=" * 80)
        
        initial_state = NewsMasterState(
            request="Generate comprehensive report on recent gold market trends and precious metals news",
            priority="medium",
            messages=[],
            routing_decisions=[],
            task_progress={}
        )
        
        try:
            # Route to comprehensive news agent
            result = await self.workflow.route_task_to_agent(initial_state, "comprehensive_news_agent")
            print(f"✅ Comprehensive report routing successful")
            return result
        except Exception as e:
            print(f"❌ Comprehensive report test failed: {e}")
            return None
    
    async def test_linkedin_long_form(self):
        """Test LinkedIn long form content generation"""
        print("=" * 80)
        print("📝 TESTING LINKEDIN LONG FORM AGENT WORKFLOW")
        print("=" * 80)
        
        initial_state = NewsMasterState(
            request="Create LinkedIn long form article about central bank gold buying trends and market implications",
            priority="medium",
            messages=[],
            routing_decisions=[],
            task_progress={}
        )
        
        try:
            # Route to LinkedIn long form agent
            result = await self.workflow.route_task_to_agent(initial_state, "linkedin_long_form_agent")
            print(f"✅ LinkedIn long form routing successful")
            return result
        except Exception as e:
            print(f"❌ LinkedIn long form test failed: {e}")
            return None
    
    async def test_linkedin_short_form(self):
        """Test LinkedIn short form content generation"""
        print("=" * 80)
        print("💬 TESTING LINKEDIN SHORT FORM AGENT WORKFLOW")
        print("=" * 80)
        
        initial_state = NewsMasterState(
            request="Create LinkedIn short form post about today's silver price movement and key factors",
            priority="low",
            messages=[],
            routing_decisions=[],
            task_progress={}
        )
        
        try:
            # Route to LinkedIn short form agent
            result = await self.workflow.route_task_to_agent(initial_state, "short_form_agent")
            print(f"✅ LinkedIn short form routing successful")
            return result
        except Exception as e:
            print(f"❌ LinkedIn short form test failed: {e}")
            return None
    
    async def test_supervisor_routing(self):
        """Test supervisor routing logic"""
        print("=" * 80)
        print("🎯 TESTING NEWS MASTER SUPERVISOR ROUTING")
        print("=" * 80)
        
        initial_state = NewsMasterState(
            request="I need a comprehensive analysis of gold market trends with LinkedIn content",
            priority="high",
            messages=[],
            routing_decisions=[],
            task_progress={}
        )
        
        try:
            # Test supervisor routing decision
            result = await self.workflow.supervisor_decision(initial_state)
            print(f"✅ Supervisor routing successful")
            print(f"Routing decision: {result.get('routing_decisions', [])}")
            return result
        except Exception as e:
            print(f"❌ Supervisor routing test failed: {e}")
            return None
    
    async def run_all_tests(self):
        """Run all news workflow tests"""
        print("🚀 Starting News Agent Workflow Tests")
        print("=" * 80)
        
        # Check environment setup
        if not os.getenv("ANTHROPIC_API_KEY"):
            print("❌ ANTHROPIC_API_KEY not found in environment")
            return False
        
        print("✅ Environment setup verified")
        
        # Run individual tests
        results = {}
        
        # Test supervisor routing first
        results["supervisor"] = await self.test_supervisor_routing()
        
        # Test individual agents
        results["crawl"] = await self.test_daily_crawl()
        results["comprehensive"] = await self.test_comprehensive_report()
        results["linkedin_long"] = await self.test_linkedin_long_form()
        results["linkedin_short"] = await self.test_linkedin_short_form()
        
        # Summary
        print("=" * 80)
        print("📋 TEST SUMMARY")
        print("=" * 80)
        
        for test_name, result in results.items():
            status = "✅ PASSED" if result else "❌ FAILED"
            print(f"{test_name.upper():20} {status}")
        
        passed_tests = sum(1 for result in results.values() if result)
        total_tests = len(results)
        
        print(f"\n🎯 OVERALL: {passed_tests}/{total_tests} tests passed")
        
        return passed_tests == total_tests

async def main():
    parser = argparse.ArgumentParser(description="Test news agent workflows")
    parser.add_argument("--test", choices=["crawl", "comprehensive", "linkedin-long", "linkedin-short", "supervisor", "all"], 
                       default="all", help="Which test to run")
    
    args = parser.parse_args()
    
    tester = NewsWorkflowTester()
    
    if args.test == "crawl":
        await tester.test_daily_crawl()
    elif args.test == "comprehensive":
        await tester.test_comprehensive_report()
    elif args.test == "linkedin-long":
        await tester.test_linkedin_long_form()
    elif args.test == "linkedin-short":
        await tester.test_linkedin_short_form()
    elif args.test == "supervisor":
        await tester.test_supervisor_routing()
    elif args.test == "all":
        success = await tester.run_all_tests()
        sys.exit(0 if success else 1)

if __name__ == "__main__":
    asyncio.run(main())