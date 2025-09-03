#!/usr/bin/env python3
"""
Check latest customer data in database
"""

import asyncio
import asyncpg
import json
from datetime import datetime

async def check_latest_customer():
    """Check latest customer data in database"""
    
    # Connect to database
    conn = await asyncpg.connect("postgresql://saas_user:devpassword@localhost:5432/saas_agents")
    
    try:
        # Get latest customer data
        customer_data = await conn.fetchrow(
            "SELECT * FROM customers ORDER BY created_at DESC LIMIT 1"
        )
        
        if customer_data:
            customer_id = customer_data['id']
            print(f"Latest Customer {customer_id} found:")
            print("=" * 60)
            
            # Key fields to check
            key_fields = [
                'customer_number', 'first_name', 'last_name', 'email',
                'kyc_status', 'identity_verified', 'address_verified', 
                'source_verification_status', 'is_pep', 'sanctions_screened',
                'compliance_risk_level', 'compliance_status', 
                'source_of_wealth', 'source_of_funds',
                'expected_monthly_volume', 'annual_trading_limit', 'single_transaction_limit',
                'created_at'
            ]
            
            for field in key_fields:
                value = customer_data.get(field)
                if isinstance(value, datetime):
                    value = value.isoformat()
                print(f"{field:25}: {value}")
                
            print("\n" + "=" * 60)
            print("VERIFICATION STATUS SUMMARY:")
            print(f"KYC Status           : {customer_data.get('kyc_status')}")
            print(f"Identity Verified    : {customer_data.get('identity_verified')}")
            print(f"Address Verified     : {customer_data.get('address_verified')}")  
            print(f"Source Verification  : {customer_data.get('source_verification_status')}")
            print(f"Compliance Status    : {customer_data.get('compliance_status')}")
            print(f"Risk Level           : {customer_data.get('compliance_risk_level')}")
            
            print("\n" + "=" * 60)
            print("TRADING LIMITS:")
            print(f"Expected Monthly Volume : ${customer_data.get('expected_monthly_volume') or 'Not Set'}")
            print(f"Annual Trading Limit    : ${customer_data.get('annual_trading_limit') or 'Not Set'}")
            print(f"Single Transaction Limit: ${customer_data.get('single_transaction_limit') or 'Not Set'}")
            
        else:
            print("No customers found in database!")
            
    finally:
        await conn.close()

if __name__ == "__main__":
    asyncio.run(check_latest_customer())