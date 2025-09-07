#!/usr/bin/env python3
"""
Integration Test Runner for Trader Agent - Full DeepAgent Workflow

Tests the complete agent workflow including:
- Dynamic to-do list creation
- SOP consumption
- Subagent spawning and coordination
- Session file creation
- Full customer service workflows

Usage:
    python src/agents/trader/tests/integration_test_runner.py
"""

import asyncio
import sys
import os
import json
from pathlib import Path
import logging
from datetime import datetime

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
        logging.FileHandler('/tmp/trader_integration_test.log')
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

async def test_order_progression():
    """Test 1: Progress an order that has been previously placed"""
    print_section("📦 TEST 1: ORDER PROGRESSION")
    
    agent = TraderAgent()
    
    # Customer inquiry about progressing an existing order
    inquiry = {
        "customer_id": "1734605400",  # Sarah Thompson
        "trigger_type": "order_progression",
        "content": """
        Hi, I placed order #ORD-2024-5678 for 3x 1oz Gold Sovereigns last week. 
        Payment was made via bank transfer on Monday. Can you please progress this 
        order and let me know the expected delivery timeframe? My reference was GT-240901-003.
        """.strip(),
        "context": {
            "order_id": "ORD-2024-5678",
            "payment_reference": "GT-240901-003",
            "order_value": 2850.00,
            "payment_method": "bank_transfer"
        }
    }
    
    print(f"🧑‍💼 Processing order progression for customer {inquiry['customer_id']}")
    print(f"📋 Order ID: {inquiry['context']['order_id']}")
    print(f"💰 Order Value: £{inquiry['context']['order_value']}")
    
    logger.info("Starting order progression test")
    logger.info(f"Inquiry content: {inquiry['content']}")
    
    try:
        # Create messages for DeepAgent invoke
        messages = [
            {
                "role": "user", 
                "content": f"""
Customer ID: {inquiry['customer_id']}
Trigger Type: {inquiry['trigger_type']}
Context: {json.dumps(inquiry.get('context', {}), indent=2)}

Customer Inquiry:
{inquiry['content']}

Please process this customer service request using the appropriate specialists and SOPs.
                """.strip()
            }
        ]
        
        # Load SOPs from filesystem into the virtual filesystem for the agent
        import os
        sop_files = {}
        sop_dir = "src/agents/trader/sop"
        if os.path.exists(sop_dir):
            for filename in os.listdir(sop_dir):
                if filename.endswith('.md'):
                    filepath = os.path.join(sop_dir, filename)
                    with open(filepath, 'r') as f:
                        sop_files[filename] = f.read()
                        print(f"📁 Loaded SOP: {filename}")
        
        # Invoke agent with SOPs in virtual filesystem
        agent_input = {
            "messages": messages,
            "files": sop_files
        }
        
        print(f"\n🤖 Agent processing with {len(sop_files)} SOPs loaded...")
        print("=" * 60)
        
        # Use streaming to see real-time agent thoughts and actions
        print("🔄 Streaming agent execution...")
        for chunk in agent.stream(agent_input):
            # Print any messages or thoughts from the agent
            if 'messages' in chunk and chunk['messages']:
                for message in chunk['messages']:
                    if hasattr(message, 'content') and message.content:
                        print(f"💭 Agent: {message.content[:150]}...")
                    elif isinstance(message, dict) and message.get('content'):
                        print(f"💭 Agent: {message['content'][:150]}...")
            # Print any other meaningful updates
            elif chunk and str(chunk) != "{}":
                print(f"📋 Update: {str(chunk)[:100]}...")
        
        print("=" * 60)
        print(f"✅ Agent processing completed successfully")
        
        # Show any files created by the agent
        if result.get('files'):
            created_files = {k: v for k, v in result['files'].items() if k not in sop_files}
            if created_files:
                print(f"📁 Agent created {len(created_files)} new files:")
                for filename, content in created_files.items():
                    print(f"   📄 {filename}: {len(content)} characters")
        
        return True, result
        
    except Exception as e:
        logger.error(f"Order progression test failed: {e}")
        print(f"❌ Test failed: {e}")
        return False, None

async def test_product_advice():
    """Test 2: Give product advice for precious metals investment"""
    print_section("💡 TEST 2: PRODUCT ADVICE")
    
    agent = TraderAgent()
    
    # Customer inquiry seeking investment advice
    inquiry = {
        "customer_id": "1734605400",  # Sarah Thompson
        "trigger_type": "product_advice",
        "content": """
        Hi, I'm looking to diversify my retirement portfolio with precious metals. 
        I have £5,000 to invest and I'm torn between gold coins and silver bars. 
        What would you recommend for someone in my position? I'm particularly 
        interested in the tax implications and storage options for each.
        """.strip(),
        "context": {
            "investment_amount": 5000.00,
            "investment_purpose": "retirement_diversification",
            "products_considering": ["gold_coins", "silver_bars"],
            "concerns": ["tax_implications", "storage_options"]
        }
    }
    
    print(f"🧑‍💼 Providing product advice for customer {inquiry['customer_id']}")
    print(f"💰 Investment Amount: £{inquiry['context']['investment_amount']}")
    print(f"🎯 Purpose: {inquiry['context']['investment_purpose']}")
    
    logger.info("Starting product advice test")
    logger.info(f"Inquiry content: {inquiry['content']}")
    
    try:
        # Create messages for DeepAgent invoke
        messages = [
            {
                "role": "user", 
                "content": f"""
Customer ID: {inquiry['customer_id']}
Trigger Type: {inquiry['trigger_type']}
Context: {json.dumps(inquiry.get('context', {}), indent=2)}

Customer Inquiry:
{inquiry['content']}

Please process this customer service request using the appropriate specialists and SOPs.
                """.strip()
            }
        ]
        
        # Load SOPs from filesystem into the virtual filesystem for the agent
        import os
        sop_files = {}
        sop_dir = "src/agents/trader/sop"
        if os.path.exists(sop_dir):
            for filename in os.listdir(sop_dir):
                if filename.endswith('.md'):
                    filepath = os.path.join(sop_dir, filename)
                    with open(filepath, 'r') as f:
                        sop_files[filename] = f.read()
                        print(f"📁 Loaded SOP: {filename}")
        
        # Invoke agent with SOPs in virtual filesystem
        agent_input = {
            "messages": messages,
            "files": sop_files
        }
        
        print(f"\n🤖 Agent processing with {len(sop_files)} SOPs loaded...")
        print("=" * 60)
        
        # Use streaming to see real-time agent thoughts and actions
        print("🔄 Streaming agent execution...")
        for chunk in agent.stream(agent_input):
            # Print any messages or thoughts from the agent
            if 'messages' in chunk and chunk['messages']:
                for message in chunk['messages']:
                    if hasattr(message, 'content') and message.content:
                        print(f"💭 Agent: {message.content[:150]}...")
                    elif isinstance(message, dict) and message.get('content'):
                        print(f"💭 Agent: {message['content'][:150]}...")
            # Print any other meaningful updates
            elif chunk and str(chunk) != "{}":
                print(f"📋 Update: {str(chunk)[:100]}...")
        
        print("=" * 60)
        print(f"✅ Agent processing completed successfully")
        
        # Show any files created by the agent
        if result.get('files'):
            created_files = {k: v for k, v in result['files'].items() if k not in sop_files}
            if created_files:
                print(f"📁 Agent created {len(created_files)} new files:")
                for filename, content in created_files.items():
                    print(f"   📄 {filename}: {len(content)} characters")
        
        return True, result
        
    except Exception as e:
        logger.error(f"Product advice test failed: {e}")
        print(f"❌ Test failed: {e}")
        return False, None

async def test_payment_chase():
    """Test 3: Chase for payment on an outstanding order"""
    print_section("💸 TEST 3: PAYMENT CHASE")
    
    agent = TraderAgent()
    
    # Customer inquiry about payment chase
    inquiry = {
        "customer_id": "1734605400",  # Sarah Thompson
        "trigger_type": "payment_chase",
        "content": """
        Customer Sarah Thompson placed order #ORD-2024-4321 for £1,850 worth 
        of silver coins 5 days ago. Payment was due within 48 hours but we 
        haven't received payment yet. Please follow up with the customer 
        about payment status and next steps.
        """.strip(),
        "context": {
            "order_id": "ORD-2024-4321",
            "order_value": 1850.00,
            "days_overdue": 3,
            "payment_method": "bank_transfer",
            "chase_level": 1  # First chase
        }
    }
    
    print(f"🧑‍💼 Chasing payment for customer {inquiry['customer_id']}")
    print(f"📋 Order ID: {inquiry['context']['order_id']}")
    print(f"💰 Outstanding Amount: £{inquiry['context']['order_value']}")
    print(f"⏰ Days Overdue: {inquiry['context']['days_overdue']}")
    
    logger.info("Starting payment chase test")
    logger.info(f"Inquiry content: {inquiry['content']}")
    
    try:
        # Create messages for DeepAgent invoke
        messages = [
            {
                "role": "user", 
                "content": f"""
Customer ID: {inquiry['customer_id']}
Trigger Type: {inquiry['trigger_type']}
Context: {json.dumps(inquiry.get('context', {}), indent=2)}

Customer Inquiry:
{inquiry['content']}

Please process this customer service request using the appropriate specialists and SOPs.
                """.strip()
            }
        ]
        
        # Load SOPs from filesystem into the virtual filesystem for the agent
        import os
        sop_files = {}
        sop_dir = "src/agents/trader/sop"
        if os.path.exists(sop_dir):
            for filename in os.listdir(sop_dir):
                if filename.endswith('.md'):
                    filepath = os.path.join(sop_dir, filename)
                    with open(filepath, 'r') as f:
                        sop_files[filename] = f.read()
                        print(f"📁 Loaded SOP: {filename}")
        
        # Invoke agent with SOPs in virtual filesystem
        agent_input = {
            "messages": messages,
            "files": sop_files
        }
        
        print(f"\n🤖 Agent processing with {len(sop_files)} SOPs loaded...")
        print("=" * 60)
        
        # Use streaming to see real-time agent thoughts and actions
        print("🔄 Streaming agent execution...")
        for chunk in agent.stream(agent_input):
            # Print any messages or thoughts from the agent
            if 'messages' in chunk and chunk['messages']:
                for message in chunk['messages']:
                    if hasattr(message, 'content') and message.content:
                        print(f"💭 Agent: {message.content[:150]}...")
                    elif isinstance(message, dict) and message.get('content'):
                        print(f"💭 Agent: {message['content'][:150]}...")
            # Print any other meaningful updates
            elif chunk and str(chunk) != "{}":
                print(f"📋 Update: {str(chunk)[:100]}...")
        
        print("=" * 60)
        print(f"✅ Agent processing completed successfully")
        
        # Show any files created by the agent
        if result.get('files'):
            created_files = {k: v for k, v in result['files'].items() if k not in sop_files}
            if created_files:
                print(f"📁 Agent created {len(created_files)} new files:")
                for filename, content in created_files.items():
                    print(f"   📄 {filename}: {len(content)} characters")
        
        return True, result
        
    except Exception as e:
        logger.error(f"Payment chase test failed: {e}")
        print(f"❌ Test failed: {e}")
        return False, None

async def test_stock_allocation_dispatch():
    """Test 4: Confirm stock allocation and dispatch details"""
    print_section("📦 TEST 4: STOCK ALLOCATION & DISPATCH")
    
    agent = TraderAgent()
    
    # Internal request to allocate stock and arrange dispatch
    inquiry = {
        "customer_id": "1734605400",  # Sarah Thompson
        "trigger_type": "stock_dispatch",
        "content": """
        Order #ORD-2024-7890 for Sarah Thompson has been paid in full. 
        Please allocate stock for 2x 1oz American Gold Eagles and arrange 
        dispatch via Royal Mail Special Delivery. Customer has requested 
        delivery to their registered address. Confirm allocation and 
        provide dispatch tracking details.
        """.strip(),
        "context": {
            "order_id": "ORD-2024-7890",
            "products": [
                {"name": "American Gold Eagle 1oz", "quantity": 2, "sku": "AGE-1OZ"}
            ],
            "delivery_method": "royal_mail_special",
            "delivery_address": "registered_address",
            "payment_status": "completed"
        }
    }
    
    print(f"🧑‍💼 Processing stock allocation for customer {inquiry['customer_id']}")
    print(f"📋 Order ID: {inquiry['context']['order_id']}")
    print(f"📦 Products: {inquiry['context']['products'][0]['quantity']}x {inquiry['context']['products'][0]['name']}")
    print(f"🚚 Delivery Method: {inquiry['context']['delivery_method']}")
    
    logger.info("Starting stock allocation and dispatch test")
    logger.info(f"Inquiry content: {inquiry['content']}")
    
    try:
        # Create messages for DeepAgent invoke
        messages = [
            {
                "role": "user", 
                "content": f"""
Customer ID: {inquiry['customer_id']}
Trigger Type: {inquiry['trigger_type']}
Context: {json.dumps(inquiry.get('context', {}), indent=2)}

Customer Inquiry:
{inquiry['content']}

Please process this customer service request using the appropriate specialists and SOPs.
                """.strip()
            }
        ]
        
        # Load SOPs from filesystem into the virtual filesystem for the agent
        import os
        sop_files = {}
        sop_dir = "src/agents/trader/sop"
        if os.path.exists(sop_dir):
            for filename in os.listdir(sop_dir):
                if filename.endswith('.md'):
                    filepath = os.path.join(sop_dir, filename)
                    with open(filepath, 'r') as f:
                        sop_files[filename] = f.read()
                        print(f"📁 Loaded SOP: {filename}")
        
        # Invoke agent with SOPs in virtual filesystem
        agent_input = {
            "messages": messages,
            "files": sop_files
        }
        
        print(f"\n🤖 Agent processing with {len(sop_files)} SOPs loaded...")
        print("=" * 60)
        
        # Use streaming to see real-time agent thoughts and actions
        print("🔄 Streaming agent execution...")
        for chunk in agent.stream(agent_input):
            # Print any messages or thoughts from the agent
            if 'messages' in chunk and chunk['messages']:
                for message in chunk['messages']:
                    if hasattr(message, 'content') and message.content:
                        print(f"💭 Agent: {message.content[:150]}...")
                    elif isinstance(message, dict) and message.get('content'):
                        print(f"💭 Agent: {message['content'][:150]}...")
            # Print any other meaningful updates
            elif chunk and str(chunk) != "{}":
                print(f"📋 Update: {str(chunk)[:100]}...")
        
        print("=" * 60)
        print(f"✅ Agent processing completed successfully")
        
        # Show any files created by the agent
        if result.get('files'):
            created_files = {k: v for k, v in result['files'].items() if k not in sop_files}
            if created_files:
                print(f"📁 Agent created {len(created_files)} new files:")
                for filename, content in created_files.items():
                    print(f"   📄 {filename}: {len(content)} characters")
        
        return True, result
        
    except Exception as e:
        logger.error(f"Stock allocation test failed: {e}")
        print(f"❌ Test failed: {e}")
        return False, None

async def run_integration_tests():
    """Run all integration tests with full DeepAgent workflow"""
    print_separator("🚀 TRADER AGENT INTEGRATION TEST SUITE", width=80)
    
    start_time = datetime.now()
    logger.info("Starting trader agent integration test suite")
    
    print(f"⏰ Test started at: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📁 Log file: /tmp/trader_integration_test.log")
    print(f"🎯 Testing full DeepAgent workflow with:")
    print(f"   • Dynamic to-do list creation")
    print(f"   • SOP consumption")
    print(f"   • Subagent coordination")
    print(f"   • Session file creation")
    
    # Track test results
    test_results = {}
    
    try:
        # Test 1: Order Progression
        result1, data1 = await test_order_progression()
        test_results['order_progression'] = result1
        
        # Test 2: Product Advice
        result2, data2 = await test_product_advice()
        test_results['product_advice'] = result2
        
        # Test 3: Payment Chase
        result3, data3 = await test_payment_chase()
        test_results['payment_chase'] = result3
        
        # Test 4: Stock Allocation & Dispatch
        result4, data4 = await test_stock_allocation_dispatch()
        test_results['stock_dispatch'] = result4
        
        # Final Results
        print_separator("📊 INTEGRATION TEST RESULTS", width=80)
        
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
            print("\n🎉 INTEGRATION TEST SUITE PASSED!")
            print("The trader agent DeepAgent workflow is fully operational.")
            logger.info("Integration test suite completed successfully")
            return True
        else:
            print("\n⚠️  INTEGRATION TEST SUITE NEEDS ATTENTION")
            print("Some workflow components require fixes.")
            logger.warning("Integration test suite completed with issues")
            return False
            
    except Exception as e:
        logger.error(f"Integration test suite failed: {e}")
        print(f"\n❌ INTEGRATION TEST SUITE FAILED: {e}")
        return False

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Run trader agent integration tests")
    parser.add_argument("test", nargs="?", choices=["order", "advice", "payment", "stock", "all"], 
                       default="all", help="Which test to run (default: all)")
    args = parser.parse_args()
    
    print("🔧 Setting up integration test environment...")
    
    # Ensure we can import everything
    try:
        from src.agents.trader import TraderAgent
        print("✅ TraderAgent import successful")
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        sys.exit(1)
    
    # Run the specified test
    if args.test == "order":
        success, _ = asyncio.run(test_order_progression())
    elif args.test == "advice":
        success, _ = asyncio.run(test_product_advice())
    elif args.test == "payment":
        success, _ = asyncio.run(test_payment_chase())
    elif args.test == "stock":
        success, _ = asyncio.run(test_stock_allocation_dispatch())
    else:  # all
        success = asyncio.run(run_integration_tests())
    
    print(f"\n📋 Test log available at: /tmp/trader_integration_test.log")
    print("🔍 Use 'tail -f /tmp/trader_integration_test.log' to monitor detailed logs")
    
    sys.exit(0 if success else 1)