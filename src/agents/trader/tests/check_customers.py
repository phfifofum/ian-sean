#!/usr/bin/env python3
"""
Check what customer data exists in the PostgreSQL database
"""

import asyncio
import sys
import os

# Add the project root to Python path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../..'))

from src.services.customer_database import CustomerDatabaseService

async def check_customers():
    """Check what customers exist in the database"""
    print("🔍 Checking customer data in PostgreSQL database...")
    
    db = CustomerDatabaseService()
    
    try:
        # Initialize database connection
        await db.initialize()
        print("✅ Database connected")
        
        # Get all customers
        customers = await db.search_customers({}, limit=10)
        
        if customers:
            print(f"\n📊 Found {len(customers)} customers:")
            for customer in customers:
                print(f"   Customer Number: {customer.get('customer_number')}")
                print(f"   Name: {customer.get('first_name', '')} {customer.get('last_name', '')}")
                print(f"   Email: {customer.get('email', 'N/A')}")
                print(f"   KYC Status: {customer.get('kyc_status', 'N/A')}")
                print(f"   Account Status: {customer.get('account_status', 'N/A')}")
                print("   ---")
        else:
            print("❌ No customers found in database")
            print("   Database is empty or has connectivity issues")
        
    except Exception as e:
        print(f"❌ Database check failed: {e}")
    finally:
        await db.close()

if __name__ == "__main__":
    asyncio.run(check_customers())