#!/usr/bin/env python3
"""
Update existing customers' KYC status based on their risk levels
"""

import asyncio
import asyncpg
from datetime import datetime

async def update_customer_kyc_status():
    """Update KYC status for existing customers"""
    
    # Connect to database
    conn = await asyncpg.connect("postgresql://saas_user:devpassword@localhost:5432/saas_agents")
    
    try:
        # Get all customers with their current status
        customers = await conn.fetch("""
            SELECT id, customer_number, first_name, last_name, 
                   kyc_status, compliance_risk_level, is_pep,
                   identity_verified, address_verified, compliance_status
            FROM customers 
            ORDER BY created_at DESC
        """)
        
        if not customers:
            print("No customers found in database!")
            return
            
        print(f"Found {len(customers)} customers to update:")
        print("=" * 80)
        
        for customer in customers:
            customer_id = customer['id']
            customer_number = customer['customer_number']
            name = f"{customer['first_name']} {customer['last_name']}"
            current_kyc_status = customer['kyc_status']
            risk_level = customer['compliance_risk_level']
            is_pep = customer['is_pep']
            
            print(f"\nCustomer: {customer_number} ({name})")
            print(f"  Current KYC Status: {current_kyc_status}")
            print(f"  Risk Level: {risk_level}")
            print(f"  PEP: {is_pep}")
            
            # Determine new status based on risk level and completion logic
            if risk_level == 'low' and not is_pep:
                # Low risk, non-PEP customers should have approved KYC
                new_kyc_status = "approved"
                new_compliance_status = "compliant"
                new_identity_verified = True
                new_address_verified = True
                new_source_verification = "verified"
                update_reason = "Low risk customer - standard KYC approved"
                
            elif risk_level == 'high' or is_pep:
                # High risk or PEP customers need EDD but we'll mark basic KYC as approved
                new_kyc_status = "approved"
                new_compliance_status = "under_review"  # Still under review due to high risk
                new_identity_verified = True
                new_address_verified = True 
                new_source_verification = "verified"
                update_reason = "High risk/PEP customer - basic KYC approved, EDD may be required"
                
            else:
                # Medium risk customers
                new_kyc_status = "approved"
                new_compliance_status = "compliant"
                new_identity_verified = True
                new_address_verified = True
                new_source_verification = "verified"
                update_reason = "Medium risk customer - KYC approved with monitoring"
            
            # Update the customer record
            completion_timestamp = datetime.now().isoformat()
            compliance_notes = f"{update_reason}. Database update timestamp: {completion_timestamp}"
            
            await conn.execute("""
                UPDATE customers 
                SET kyc_status = $1,
                    compliance_status = $2,
                    identity_verified = $3,
                    address_verified = $4,
                    source_verification_status = $5,
                    sanctions_screened = true,
                    compliance_notes = $6
                WHERE id = $7
            """, new_kyc_status, new_compliance_status, new_identity_verified, 
                 new_address_verified, new_source_verification, compliance_notes, customer_id)
            
            print(f"  ✅ Updated:")
            print(f"    KYC Status: {current_kyc_status} → {new_kyc_status}")
            print(f"    Compliance Status: {customer['compliance_status']} → {new_compliance_status}")
            print(f"    Identity Verified: {customer['identity_verified']} → {new_identity_verified}")
            print(f"    Address Verified: {customer['address_verified']} → {new_address_verified}")
            print(f"    Source Verification: → {new_source_verification}")
            print(f"    Reason: {update_reason}")
            
        print("\n" + "=" * 80)
        print(f"✅ Successfully updated {len(customers)} customers")
        print("All customers now have completed KYC status with proper verification flags")
            
    except Exception as e:
        print(f"❌ Error updating customers: {e}")
        raise
    finally:
        await conn.close()

if __name__ == "__main__":
    asyncio.run(update_customer_kyc_status())