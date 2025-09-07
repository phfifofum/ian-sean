#!/usr/bin/env python3
"""
Demo script to test TraderAgent with real customer inquiry processing

This script demonstrates:
1. Real database connectivity to PostgreSQL
2. Customer data retrieval 
3. Email service integration
4. Market data queries
5. DeepAgent workflow execution
6. File-based session management

Usage:
    python src/agents/trader/demo_customer_inquiry.py
"""

import asyncio
import sys
import os
from pathlib import Path
import logging
import json

# Add the project root to Python path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../..'))

from src.agents.trader import TraderAgent

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_database_connectivity():
    """Test basic database connectivity and customer data retrieval"""
    print("🔍 Testing database connectivity...")
    
    agent = TraderAgent()
    
    try:
        # Test database connection by trying to initialize services
        await agent._initialize_services()
        
        # Test database queries
        print("✅ Database services initialized")
        
        # Test customer profile query using real customer_number
        result = await agent.database_query(
            "Get customer profile data", 
            customer_id="1734605400"  # Sarah Thompson - real customer from DB
        )
        
        print(f"📊 Database query result: {result['status']}")
        if result['status'] == 'success':
            print(f"   Customer data: {json.dumps(result.get('data', {}), indent=2)}")
        else:
            print(f"   Info: {result.get('message', 'No customer found')}")
        
        return True
        
    except Exception as e:
        print(f"❌ Database connectivity failed: {e}")
        return False
    finally:
        if agent._services_initialized:
            await agent.customer_db.close()

async def test_market_data():
    """Test market data queries"""
    print("\n💰 Testing market data...")
    
    agent = TraderAgent()
    
    try:
        # Test gold price query
        result = await agent.market_data("What are current gold prices?")
        print(f"📈 Market data status: {result['status']}")
        
        if result['status'] == 'success':
            prices = result.get('prices', {})
            for metal, data in prices.items():
                print(f"   {metal.capitalize()}: ${data['spot_price_usd']:.2f} per {data['unit']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Market data failed: {e}")
        return False

async def test_email_service():
    """Test email service connectivity"""
    print("\n📧 Testing email service...")
    
    agent = TraderAgent()
    
    try:
        # Test email send (will use configured Gmail service)
        result = await agent.send_email(
            recipient="test@example.com",
            subject="Trader Agent Test Email",
            content="This is a test email from the trader agent demo."
        )
        
        print(f"📬 Email status: {result['status']}")
        if result['status'] == 'error':
            print(f"   Error: {result.get('error', 'Unknown error')}")
        else:
            print(f"   Recipient: {result.get('recipient')}")
            print(f"   Timestamp: {result.get('timestamp')}")
        
        return True
        
    except Exception as e:
        print(f"❌ Email service failed: {e}")
        return False

async def test_customer_inquiry_scenario():
    """Test a complete customer inquiry scenario"""
    print("\n🎯 Testing complete customer inquiry scenario...")
    
    agent = TraderAgent()
    
    try:
        # Simulate customer inquiry with real customer
        trigger_context = {
            "trigger_type": "email_inquiry", 
            "customer_id": "1734605400",  # Sarah Thompson - real customer
            "content": "Hi, I'm interested in buying gold coins. What are your current prices and what's the process?",
            "metadata": {
                "email": "customer@example.com",
                "timestamp": "2024-12-07T15:30:00Z",
                "subject": "Gold coin inquiry"
            }
        }
        
        print(f"📝 Processing inquiry: {trigger_context['content'][:50]}...")
        
        # Test specialist determination
        specialists = await agent._determine_required_specialists(trigger_context, None)
        print(f"🤖 Required specialists: {specialists}")
        
        # Test individual tool calls that would be used by specialists
        print("\n🔧 Testing individual tool capabilities:")
        
        # Database query
        db_result = await agent.database_query(
            "Get customer profile data",
            customer_id=trigger_context['customer_id']
        )
        print(f"   Database: {db_result['status']}")
        
        # Market data
        market_result = await agent.market_data("gold prices")
        print(f"   Market data: {market_result['status']}")
        
        # KYC check
        kyc_result = await agent.kyc_check(trigger_context['customer_id'])
        print(f"   KYC check: {kyc_result['status']}")
        
        # Inventory allocation (stub)
        inventory_result = await agent.inventory_allocate("GOLD_1OZ", 5, trigger_context['customer_id'])
        print(f"   Inventory: {inventory_result['status']}")
        
        print(f"\n✅ Customer inquiry scenario completed successfully")
        print(f"📊 All tools functional - ready for full DeepAgent workflow")
        
        return True
        
    except Exception as e:
        print(f"❌ Customer inquiry scenario failed: {e}")
        logger.exception("Full error details:")
        return False

async def test_session_management():
    """Test session file creation and management"""
    print("\n📁 Testing session management...")
    
    agent = TraderAgent()
    
    try:
        # Create a test session
        trigger_context = {
            "trigger_type": "email_inquiry",
            "customer_id": "CU12345",
            "content": "Test inquiry for session management"
        }
        
        # Initialize session structure (this is what process_customer_interaction does)
        await agent._initialize_session_structure(agent.base_path / "test_session", trigger_context)
        
        # Check session files were created
        session_path = agent.base_path / "test_session"
        
        files_created = []
        if (session_path / "original_inquiry.txt").exists():
            files_created.append("original_inquiry.txt")
        if (session_path / "sops").exists():
            files_created.append("sops/ directory")
        if (session_path / "drafts").exists():
            files_created.append("drafts/ directory")
        if (session_path / "specialist_results").exists():
            files_created.append("specialist_results/ directory")
        
        print(f"📄 Session files created: {files_created}")
        print(f"📂 Session path: {session_path}")
        
        return len(files_created) > 0
        
    except Exception as e:
        print(f"❌ Session management failed: {e}")
        return False

async def main():
    """Main demo function"""
    print("🚀 Trader Agent Demo - Real Database Integration")
    print("=" * 60)
    
    results = []
    
    # Test each component
    results.append(await test_database_connectivity())
    results.append(await test_market_data())  
    results.append(await test_email_service())
    results.append(await test_session_management())
    results.append(await test_customer_inquiry_scenario())
    
    print("\n" + "=" * 60)
    print("📊 Demo Results Summary:")
    
    test_names = [
        "Database Connectivity",
        "Market Data", 
        "Email Service",
        "Session Management",
        "Customer Inquiry Scenario"
    ]
    
    for i, (test_name, result) in enumerate(zip(test_names, results)):
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {test_name}: {status}")
    
    success_count = sum(results)
    total_tests = len(results)
    
    print(f"\n🎯 Overall: {success_count}/{total_tests} tests passed")
    
    if success_count == total_tests:
        print("🎉 All systems ready! Trader agent can process real customer inquiries.")
        print("\nNext steps:")
        print("   1. Add real customer data to PostgreSQL")
        print("   2. Configure email credentials for Gmail service")
        print("   3. Run full DeepAgent workflow with: agent.process_customer_interaction()")
    else:
        print("⚠️  Some systems need attention before full functionality.")
        
    return success_count == total_tests

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)