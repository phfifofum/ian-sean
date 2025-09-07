#!/usr/bin/env python3
"""
Test runner for Trader Agent tests

Usage:
    python src/agents/trader/tests/run_tests.py
    
Or with pytest:
    pytest src/agents/trader/tests/ -v
"""

import sys
import os
import asyncio
from pathlib import Path

# Add the project root to Python path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../..'))

def run_basic_tests():
    """Run basic trader agent tests"""
    print("🧪 Running basic trader agent tests...")
    os.system(f"cd {Path(__file__).parent.parent.parent.parent.parent} && python src/agents/trader/tests/test_trader_agent_basic.py")

def run_integration_tests():
    """Run DeepAgents integration tests"""
    print("\n🧪 Running DeepAgents integration tests...")
    os.system(f"cd {Path(__file__).parent.parent.parent.parent.parent} && python src/agents/trader/tests/test_deepagents_integration.py")

def run_all_with_pytest():
    """Run all tests with pytest for detailed output"""
    print("\n🧪 Running all tests with pytest...")
    test_dir = Path(__file__).parent
    project_root = test_dir.parent.parent.parent.parent
    
    os.system(f"cd {project_root} && python -m pytest {test_dir} -v --tb=short")

def main():
    """Main test runner"""
    print("🚀 Trader Agent Test Suite")
    print("=" * 50)
    
    if len(sys.argv) > 1 and sys.argv[1] == "--pytest":
        run_all_with_pytest()
    else:
        run_basic_tests()
        run_integration_tests()
        
        print("\n✅ All trader agent tests completed!")
        print("\nTo run with detailed pytest output:")
        print("python src/agents/trader/tests/run_tests.py --pytest")

if __name__ == "__main__":
    main()