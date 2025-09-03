#!/usr/bin/env python3
"""
Check all customers' verification status
"""

import asyncio
import asyncpg
from datetime import datetime

async def check_all_customers():
    """Check all customers' verification status"""
    
    # Connect to database
    conn = await asyncpg.connect("postgresql://saas_user:devpassword@localhost:5432/saas_agents")
    
    try:
        # Get all customers
        customers = await conn.fetch("""
            SELECT customer_number, first_name, last_name, kyc_status, 
                   identity_verified, address_verified, source_verification_status,
                   compliance_status, compliance_risk_level, is_pep, created_at
            FROM customers 
            ORDER BY created_at DESC
        """)
        
        if customers:
            print(f"Found {len(customers)} customers:")
            print("=" * 120)
            print(f"{'Customer':<15} {'Name':<25} {'KYC Status':<12} {'ID Ver':<8} {'Addr Ver':<9} {'Source Ver':<12} {'Comp Status':<12} {'Risk':<6} {'PEP':<5} {'Created':<20}")
            print("=" * 120)
            
            for customer in customers:
                created_str = customer['created_at'].strftime('%Y-%m-%d %H:%M:%S') if customer['created_at'] else 'Unknown'
                
                print(f"{customer['customer_number']:<15} "
                      f"{customer['first_name']} {customer['last_name']:<24} "
                      f"{customer['kyc_status']:<12} "
                      f"{str(customer['identity_verified']):<8} "
                      f"{str(customer['address_verified']):<9} "
                      f"{customer['source_verification_status'] or 'None':<12} "
                      f"{customer['compliance_status'] or 'None':<12} "
                      f"{customer['compliance_risk_level'] or 'None':<6} "
                      f"{str(customer['is_pep']):<5} "
                      f"{created_str:<20}")
            
            print("=" * 120)
            
            # Summary statistics
            completed_kyc = sum(1 for c in customers if c['kyc_status'] == 'completed')
            pending_kyc = sum(1 for c in customers if c['kyc_status'] == 'pending')
            identity_verified = sum(1 for c in customers if c['identity_verified'])
            address_verified = sum(1 for c in customers if c['address_verified'])
            peps = sum(1 for c in customers if c['is_pep'])
            
            print(f"SUMMARY:")
            print(f"  Total Customers: {len(customers)}")
            print(f"  KYC Completed: {completed_kyc}")
            print(f"  KYC Pending: {pending_kyc}")
            print(f"  Identity Verified: {identity_verified}")
            print(f"  Address Verified: {address_verified}")  
            print(f"  PEPs: {peps}")
            
        else:
            print("No customers found in database!")
            
    finally:
        await conn.close()

if __name__ == "__main__":
    asyncio.run(check_all_customers())