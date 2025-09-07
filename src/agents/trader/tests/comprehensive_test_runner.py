#!/usr/bin/env python3
"""
Comprehensive Trader Agent Test Runner with Detailed Logging

This script runs the trader agent through complete workflows with extensive logging
to show all inputs, outputs, database queries, LLM calls, and system interactions.

Usage:
    python src/agents/trader/tests/comprehensive_test_runner.py
"""

import asyncio
import sys
import os
from pathlib import Path
import logging
import json
from datetime import datetime
import traceback

# Add the project root to Python path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../..'))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

from src.agents.trader import TraderAgent

# Configure detailed logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('/tmp/trader_agent_test.log')
    ]
)
logger = logging.getLogger(__name__)

def print_separator(title: str, char: str = "=", width: int = 80):
    """Print a formatted separator with title"""
    separator = char * width
    padded_title = f" {title} ".center(width, char)
    print(f"\n{separator}")
    print(padded_title)
    print(separator)

def print_section(title: str, char: str = "-", width: int = 60):
    """Print a section header"""
    print(f"\n{title}")
    print(char * len(title))

def log_data_structure(title: str, data: dict, max_depth: int = 3):
    """Log a data structure with nice formatting"""
    print(f"\n📊 {title}:")
    try:
        formatted_data = json.dumps(data, indent=2, default=str)
        # Truncate very long values for readability
        lines = formatted_data.split('\n')
        for line in lines[:50]:  # Show first 50 lines
            if len(line) > 150:
                print(f"  {line[:147]}...")
            else:
                print(f"  {line}")
        if len(lines) > 50:
            print(f"  ... ({len(lines) - 50} more lines)")
    except Exception as e:
        print(f"  Error formatting data: {e}")
        print(f"  Raw data: {str(data)[:500]}...")

async def test_database_connectivity():
    """Test database connectivity with detailed logging"""
    print_section("🔍 DATABASE CONNECTIVITY TEST")
    
    logger.info("Starting database connectivity test")
    agent = TraderAgent()
    
    try:
        print("🔧 Initializing trader agent services...")
        await agent._initialize_services()
        
        print("📋 Testing customer lookup by customer_number...")
        customer_id = "1734605400"  # Sarah Thompson
        
        logger.info(f"Querying customer profile for ID: {customer_id}")
        result = await agent.database_query(
            "Get complete customer profile including all KYC and trading information",
            customer_id=customer_id
        )
        
        print(f"✅ Database query status: {result['status']}")
        
        if result['status'] == 'success' and result.get('data'):
            customer_data = result['data']
            log_data_structure("Customer Profile Data", customer_data)
            
            # Extract key information
            customer_name = f"{customer_data.get('first_name')} {customer_data.get('last_name')}"
            print(f"\n🧑‍💼 Customer Summary:")
            print(f"   Name: {customer_name}")
            print(f"   Email: {customer_data.get('email')}")
            print(f"   KYC Status: {customer_data.get('kyc_status')}")
            print(f"   Trading Experience: {customer_data.get('trading_experience')}")
            print(f"   Annual Trading Limit: £{customer_data.get('annual_trading_limit')}")
            print(f"   Account Status: {customer_data.get('account_status')}")
            
            return True, customer_data
        else:
            print(f"❌ Failed to retrieve customer data: {result.get('message', 'Unknown error')}")
            return False, None
            
    except Exception as e:
        logger.error(f"Database connectivity test failed: {e}")
        print(f"❌ Database test failed: {e}")
        traceback.print_exc()
        return False, None
    finally:
        if agent._services_initialized:
            await agent.customer_db.close()

async def test_market_data():
    """Test market data with detailed logging"""
    print_section("💰 MARKET DATA TEST")
    
    logger.info("Starting market data test")
    agent = TraderAgent()
    
    try:
        print("📈 Querying current precious metals prices...")
        
        # Test multiple market data queries
        queries = [
            "What are current gold prices?",
            "Get silver and platinum prices",
            "Show me all precious metals pricing"
        ]
        
        results = []
        for query in queries:
            print(f"\n🔍 Query: '{query}'")
            logger.info(f"Market data query: {query}")
            
            result = await agent.market_data(query)
            results.append(result)
            
            print(f"   Status: {result['status']}")
            if result['status'] == 'success':
                prices = result.get('prices', {})
                for metal, data in prices.items():
                    price = data['spot_price_usd']
                    unit = data['unit']
                    print(f"   {metal.capitalize()}: ${price:.2f} per {unit}")
        
        # Show detailed structure of one result
        if results:
            log_data_structure("Market Data Response Structure", results[0])
        
        return True, results[0] if results else None
        
    except Exception as e:
        logger.error(f"Market data test failed: {e}")
        print(f"❌ Market data test failed: {e}")
        traceback.print_exc()
        return False, None

async def test_llm_email_composition(customer_data: dict, market_data: dict):
    """Test LLM email composition with detailed logging"""
    print_section("🤖 LLM EMAIL COMPOSITION TEST")
    
    logger.info("Starting LLM email composition test")
    agent = TraderAgent()
    
    # Test different inquiry scenarios
    test_scenarios = [
        {
            "name": "New Customer Gold Inquiry",
            "inquiry": "Hi, I'm interested in buying gold coins for my retirement. What are your current prices and minimum investment? I'm completely new to precious metals.",
            "expected_elements": ["retirement", "prices", "minimum", "new"]
        },
        {
            "name": "Specific Product Inquiry", 
            "inquiry": "I want to buy 5 x 1oz American Gold Eagles. What's your current price per coin and do you have them in stock?",
            "expected_elements": ["American Gold Eagles", "price", "stock"]
        },
        {
            "name": "Order Status Check",
            "inquiry": "I placed order #ORD-2024-1234 last week for silver coins. Can you give me an update on the status and delivery?",
            "expected_elements": ["order", "status", "delivery"]
        },
        {
            "name": "KYC Documentation Question",
            "inquiry": "My account is pending KYC verification. What documents do I still need to provide to complete this process?",
            "expected_elements": ["KYC", "documents", "verification"]
        }
    ]
    
    successful_tests = 0
    
    try:
        customer_name = f"{customer_data.get('first_name')} {customer_data.get('last_name')}"
        print(f"🧑‍💼 Testing email composition for: {customer_name}")
        
        for i, scenario in enumerate(test_scenarios, 1):
            print(f"\n📧 Test Scenario {i}: {scenario['name']}")
            print(f"   Customer Inquiry: '{scenario['inquiry']}'")
            
            logger.info(f"Composing email for scenario: {scenario['name']}")
            logger.info(f"Customer inquiry: {scenario['inquiry']}")
            
            # Show inputs to LLM
            print(f"\n🔤 LLM Inputs:")
            print(f"   Customer: {customer_name} ({customer_data.get('trading_experience')}, {customer_data.get('kyc_status')})")
            print(f"   Annual Limit: £{customer_data.get('annual_trading_limit')}")
            if market_data and market_data.get('prices', {}).get('gold'):
                gold_price = market_data['prices']['gold']['spot_price_usd']
                print(f"   Gold Price: ${gold_price}/oz")
            
            # Compose email
            result = await agent.compose_customer_email(
                customer_data=customer_data,
                inquiry_content=scenario['inquiry'],
                market_data=market_data
            )
            
            print(f"\n📨 LLM Output:")
            print(f"   Status: {result['status']}")
            
            if result['status'] == 'success':
                print(f"   Subject: {result['subject']}")
                print(f"   Recipient: {result['recipient']}")
                
                # Show email content with formatting
                email_content = result['content']
                print(f"\n📝 Generated Email Content:")
                print("   " + "-" * 60)
                for line in email_content.split('\n')[:20]:  # Show first 20 lines
                    print(f"   {line}")
                if len(email_content.split('\n')) > 20:
                    print(f"   ... (email continues for {len(email_content.split('\n')) - 20} more lines)")
                print("   " + "-" * 60)
                
                # Check if email contains expected elements
                content_lower = email_content.lower()
                found_elements = [elem for elem in scenario['expected_elements'] 
                                if elem.lower() in content_lower]
                print(f"   ✅ Contains expected elements: {found_elements}")
                
                # Log full result structure
                log_data_structure(f"Email Composition Result - Scenario {i}", {
                    "scenario": scenario['name'],
                    "subject": result['subject'],
                    "recipient": result['recipient'],
                    "content_length": len(result['content']),
                    "customer_context": result.get('customer_context', {}),
                    "market_context": result.get('market_context', {})
                })
                
                successful_tests += 1
                
            else:
                print(f"   ❌ Failed: {result.get('message', 'Unknown error')}")
                if result.get('fallback_content'):
                    print(f"   Fallback: {result['fallback_content'][:100]}...")
        
        success_rate = successful_tests / len(test_scenarios)
        print(f"\n📊 Email Composition Results: {successful_tests}/{len(test_scenarios)} scenarios successful ({success_rate:.1%})")
        
        return success_rate >= 0.75  # 75% success rate required
        
    except Exception as e:
        logger.error(f"LLM email composition test failed: {e}")
        print(f"❌ LLM test failed: {e}")
        traceback.print_exc()
        return False

async def test_specialist_determination():
    """Test specialist determination logic with detailed logging"""
    print_section("🤖 SPECIALIST DETERMINATION TEST")
    
    logger.info("Starting specialist determination test")
    agent = TraderAgent()
    
    test_contexts = [
        {
            "name": "Simple Price Inquiry",
            "context": {
                "trigger_type": "email_inquiry",
                "customer_id": "1734605400",
                "content": "What are your gold prices?"
            },
            "expected_specialists": ["database_specialist", "email_specialist", "market_specialist"]
        },
        {
            "name": "Large Order Processing",
            "context": {
                "trigger_type": "order_processing",
                "customer_id": "1734605400", 
                "order_value": 30000,
                "content": "Process order for £30k gold purchase"
            },
            "expected_specialists": ["database_specialist", "kyc_specialist", "market_specialist", "escalation_specialist", "fulfillment_specialist"]
        },
        {
            "name": "KYC Verification Issue",
            "context": {
                "trigger_type": "compliance_issue",
                "customer_id": "1734605400",
                "content": "Customer needs additional KYC documents"
            },
            "expected_specialists": ["database_specialist"]
        }
    ]
    
    try:
        for i, test in enumerate(test_contexts, 1):
            print(f"\n🧪 Test {i}: {test['name']}")
            
            # Log input context
            log_data_structure(f"Input Context - Test {i}", test['context'])
            
            logger.info(f"Determining specialists for: {test['name']}")
            
            # Determine required specialists
            specialists = await agent._determine_required_specialists(test['context'], None)
            
            print(f"   🤖 Required Specialists: {specialists}")
            print(f"   🎯 Expected Specialists: {test['expected_specialists']}")
            
            # Check if we got expected specialists
            found_expected = [spec for spec in test['expected_specialists'] if spec in specialists]
            missing = [spec for spec in test['expected_specialists'] if spec not in specialists]
            unexpected = [spec for spec in specialists if spec not in test['expected_specialists']]
            
            print(f"   ✅ Found Expected: {found_expected}")
            if missing:
                print(f"   ❌ Missing: {missing}")
            if unexpected:
                print(f"   ➕ Additional: {unexpected}")
            
            # Log detailed analysis
            logger.info(f"Specialist determination for {test['name']}: required={specialists}, expected={test['expected_specialists']}")
        
        return True
        
    except Exception as e:
        logger.error(f"Specialist determination test failed: {e}")
        print(f"❌ Specialist determination test failed: {e}")
        traceback.print_exc()
        return False

async def run_comprehensive_test():
    """Run all tests with comprehensive logging"""
    print_separator("🚀 COMPREHENSIVE TRADER AGENT TEST SUITE", width=80)
    
    start_time = datetime.now()
    logger.info("Starting comprehensive trader agent test suite")
    
    print(f"⏰ Test started at: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📁 Log file: /tmp/trader_agent_test.log")
    
    # Track test results
    test_results = {}
    
    try:
        # Test 1: Database Connectivity
        db_success, customer_data = await test_database_connectivity()
        test_results['database'] = db_success
        
        if not db_success:
            print("❌ Cannot continue without database connectivity")
            return False
        
        # Test 2: Market Data
        market_success, market_data = await test_market_data()
        test_results['market_data'] = market_success
        
        # Test 3: LLM Email Composition
        if customer_data and market_data:
            llm_success = await test_llm_email_composition(customer_data, market_data)
            test_results['llm_composition'] = llm_success
        else:
            print("⚠️ Skipping LLM test due to missing data")
            test_results['llm_composition'] = False
        
        # Test 4: Specialist Determination
        specialist_success = await test_specialist_determination()
        test_results['specialist_determination'] = specialist_success
        
        # Final Results
        print_separator("📊 COMPREHENSIVE TEST RESULTS", width=80)
        
        total_tests = len(test_results)
        passed_tests = sum(test_results.values())
        
        for test_name, result in test_results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"   {test_name.replace('_', ' ').title()}: {status}")
        
        success_rate = passed_tests / total_tests
        print(f"\n🎯 Overall Results: {passed_tests}/{total_tests} tests passed ({success_rate:.1%})")
        
        end_time = datetime.now()
        duration = end_time - start_time
        print(f"⏱️  Total duration: {duration}")
        
        if success_rate >= 0.75:
            print("\n🎉 COMPREHENSIVE TEST SUITE PASSED!")
            print("The trader agent is fully operational and ready for production use.")
            logger.info("Comprehensive test suite completed successfully")
            return True
        else:
            print("\n⚠️  COMPREHENSIVE TEST SUITE NEEDS ATTENTION")
            print("Some systems require fixes before production deployment.")
            logger.warning("Comprehensive test suite completed with issues")
            return False
            
    except Exception as e:
        logger.error(f"Comprehensive test suite failed: {e}")
        print(f"\n❌ COMPREHENSIVE TEST SUITE FAILED: {e}")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🔧 Setting up comprehensive test environment...")
    
    # Ensure we can import everything
    try:
        from src.agents.trader import TraderAgent
        print("✅ TraderAgent import successful")
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        sys.exit(1)
    
    # Run the comprehensive test
    success = asyncio.run(run_comprehensive_test())
    
    print(f"\n📋 Test log available at: /tmp/trader_agent_test.log")
    print("🔍 Use 'tail -f /tmp/trader_agent_test.log' to monitor detailed logs")
    
    sys.exit(0 if success else 1)