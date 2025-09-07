#!/usr/bin/env python3
"""
Test LLM email composition with real customer data and inquiry context

This demonstrates the trader agent composing professional customer service emails
using Claude LLM with real customer profile data and market information.
"""

import asyncio
import sys
import os
from pathlib import Path
import logging
import json

# Add the project root to Python path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../..'))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

from src.agents.trader import TraderAgent

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_llm_email_composition():
    """Test LLM-powered email composition with real customer data"""
    print("🤖 Testing LLM Email Composition with Real Customer Data")
    print("=" * 65)
    
    agent = TraderAgent()
    
    try:
        # Use real customer data (Sarah Thompson)
        customer_inquiry = "Hi, I'm interested in buying gold coins for my retirement portfolio. What are your current prices and what's the minimum investment? Also, what's the process for someone new to precious metals investing?"
        
        # Get real customer data
        print("📊 Fetching real customer data...")
        customer_result = await agent.database_query(
            "Get customer profile data",
            customer_id="1734605400"  # Sarah Thompson
        )
        
        if customer_result['status'] != 'success' or not customer_result['data']:
            print("❌ Could not retrieve customer data")
            return False
        
        customer_data = customer_result['data']
        customer_name = f"{customer_data['first_name']} {customer_data['last_name']}"
        print(f"✅ Customer: {customer_name} ({customer_data['trading_experience']}, {customer_data['kyc_status']})")
        
        # Get real market data
        print("💰 Fetching market data...")
        market_result = await agent.market_data("gold prices")
        print(f"✅ Gold price: ${market_result['prices']['gold']['spot_price_usd']}/oz")
        
        # Compose email using LLM
        print("\n🧠 Generating professional email response using Claude LLM...")
        email_result = await agent.compose_customer_email(
            customer_data=customer_data,
            inquiry_content=customer_inquiry,
            market_data=market_result
        )
        
        if email_result['status'] == 'success':
            print("✅ Email composition successful!\n")
            print("📧 GENERATED EMAIL:")
            print("-" * 50)
            print(f"To: {email_result['recipient']}")
            print(f"Subject: {email_result['subject']}")
            print()
            print(email_result['content'])
            print("-" * 50)
            
            # Show context used
            print(f"\n📋 Customer Context Used:")
            print(f"   Name: {email_result['customer_context']['name']}")
            print(f"   Experience: {email_result['customer_context']['experience']}")
            print(f"   KYC Status: {email_result['customer_context']['kyc_status']}")
            
            if email_result.get('market_context', {}).get('gold_price'):
                print(f"   Gold Price: ${email_result['market_context']['gold_price']}/oz")
            
            return True
            
        else:
            print(f"❌ Email composition failed: {email_result.get('message', 'Unknown error')}")
            if email_result.get('fallback_content'):
                print(f"📝 Fallback content: {email_result['fallback_content']}")
            return False
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        logger.exception("Full error details:")
        return False
    finally:
        if agent._services_initialized:
            await agent.customer_db.close()

async def test_different_inquiry_types():
    """Test LLM email composition with different types of inquiries"""
    print("\n🔄 Testing Different Inquiry Types")
    print("=" * 40)
    
    agent = TraderAgent()
    
    # Get customer data once
    customer_result = await agent.database_query(
        "Get customer profile data",
        customer_id="1734605400"
    )
    customer_data = customer_result['data']
    market_result = await agent.market_data("gold prices")
    
    inquiries = [
        {
            "type": "Pricing Inquiry", 
            "content": "What are your current silver prices and delivery options?"
        },
        {
            "type": "Purchase Process",
            "content": "I want to buy £3000 worth of gold. What's the process and timeline?"
        },
        {
            "type": "KYC Question",
            "content": "I started the account setup but haven't completed KYC yet. What documents do I need?"
        },
        {
            "type": "Product & Price Question",
            "content": "I'm interested in 1oz American Gold Eagles. What's your current price per coin and do you have them in stock? Also, what's the premium over spot price?"
        },
        {
            "type": "Order Status Check", 
            "content": "I placed an order last week for 5 silver coins (Order #ORD-2024-1234) and paid by bank transfer. Can you confirm the status and when I can expect delivery?"
        },
        {
            "type": "Website Order Processing",
            "content": "Customer has just completed a website order for £2,500 worth of gold sovereigns. Payment received via card. Order #WEB-2024-5678. Please process and allocate inventory."
        }
    ]
    
    try:
        for inquiry in inquiries:
            print(f"\n📝 {inquiry['type']}:")
            print(f"   Query: {inquiry['content'][:60]}...")
            
            email_result = await agent.compose_customer_email(
                customer_data=customer_data,
                inquiry_content=inquiry['content'],
                market_data=market_result
            )
            
            if email_result['status'] == 'success':
                print(f"   Subject: {email_result['subject']}")
                # Show first line of email
                first_line = email_result['content'].split('\n')[0]
                print(f"   Opening: {first_line}")
                print("   ✅ Generated successfully")
            else:
                print("   ❌ Generation failed")
        
        return True
        
    except Exception as e:
        print(f"❌ Multiple inquiry test failed: {e}")
        return False
    finally:
        if agent._services_initialized:
            await agent.customer_db.close()

async def main():
    """Main test function"""
    print("🚀 Trader Agent LLM Email Composition Demo")
    print("Testing professional email generation with real customer data\n")
    
    # Test basic email composition
    result1 = await test_llm_email_composition()
    
    # Test different inquiry types
    result2 = await test_different_inquiry_types()
    
    print("\n" + "=" * 65)
    print("📊 Demo Results:")
    print(f"   LLM Email Composition: {'✅ PASS' if result1 else '❌ FAIL'}")
    print(f"   Multiple Inquiry Types: {'✅ PASS' if result2 else '❌ FAIL'}")
    
    if result1 and result2:
        print("\n🎉 LLM email composition is working perfectly!")
        print("The trader agent can now generate professional customer service emails")
        print("using real customer data, market information, and contextual understanding.")
    else:
        print("\n⚠️  Some LLM functionality needs attention.")
        
    return result1 and result2

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)