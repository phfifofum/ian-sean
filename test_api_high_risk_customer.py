#!/usr/bin/env python3
"""
Test High-Risk Customer API Endpoint
===================================

Test the /api/customers/create endpoint with a high-risk customer
to trigger the complete KYC workflow through the REST API.
"""

import requests
import json
from datetime import datetime

def test_high_risk_customer_api():
    """Test creating a high-risk customer via the REST API"""
    
    # High-risk customer data matching the CustomerData model
    high_risk_customer = {
        # Basic Information
        "customer_type": "individual",
        "first_name": "Dmitri",
        "middle_name": "Alexandrovich", 
        "last_name": "Volkov",
        "date_of_birth": "1968-11-15",
        "gender": "male",
        "nationality": "RUS",
        "place_of_birth": "Moscow, Russia",
        
        # Contact Information
        "email": "dmitri.volkov@kremlin-invest.ru",
        "phone": "+7-495-555-0123",
        "phone_secondary": "+7-916-123-4567",
        "address_line1": "Tverskaya Street 15, Building 3",
        "address_line2": "Apartment 47",
        "city": "Moscow",
        "postal_code": "125009",
        "country": "RUS",
        
        # Employment & Financial Information
        "occupation": "Government Energy Advisor",
        "employer_name": "Ministry of Energy of the Russian Federation",
        "employment_status": "employed",
        "annual_income_range": "£2,000,000 - £5,000,000",
        "net_worth_range": "£10,000,000 - £25,000,000", 
        "source_of_wealth": "Government salary, consulting fees, energy sector investments, family inheritance",
        "source_of_funds": "Government salary and approved consulting activities with energy companies",
        
        # Trading Profile
        "trading_experience": "experienced",
        "investment_objectives": "Wealth preservation through precious metals during economic uncertainty",
        "preferred_metals": ["gold", "platinum", "palladium"],
        "storage_preferences": "vault_storage",
        "risk_tolerance": "high",
        "expected_trading_frequency": "weekly",
        "expected_monthly_volume": 1500000.0,  # £1.5M monthly
        
        # PEP Status - HIGH RISK INDICATORS
        "is_pep": True,
        "pep_category": "domestic",
        "pep_position": "Senior Government Energy Advisor",
        "pep_country": "RUS"
    }
    
    # API endpoint
    api_url = "http://localhost:8000/api/customers/create"
    
    print("\n" + "="*80)
    print("🔥 TESTING HIGH-RISK CUSTOMER API ENDPOINT")
    print("="*80)
    print(f"📡 API URL: {api_url}")
    print(f"👤 Customer: {high_risk_customer['first_name']} {high_risk_customer['last_name']}")
    print(f"🏛️ Position: {high_risk_customer['pep_position']}")
    print(f"🌍 Country: {high_risk_customer['country']} (High-risk jurisdiction)")
    print(f"👑 PEP Status: {high_risk_customer['is_pep']} ({high_risk_customer['pep_category']})")
    print(f"💰 Monthly Volume: £{high_risk_customer['expected_monthly_volume']:,}")
    print(f"💼 Occupation: {high_risk_customer['occupation']}")
    
    print("\n🎯 EXPECTED WORKFLOW:")
    print("1. API creates customer in database")
    print("2. API triggers Master Supervisor workflow")
    print("3. Master Supervisor → Onboarding Supervisor")
    print("4. Onboarding detects HIGH RISK → triggers Investigation")
    print("5. Investigation Supervisor → Full formal investigation")
    print("6. API returns complete workflow results")
    
    try:
        print(f"\n🚀 Sending POST request to {api_url}...")
        print("⏱️ This may take 5-10 minutes for complete KYC workflow processing...")
        
        # Send the POST request
        response = requests.post(
            api_url,
            json=high_risk_customer,
            headers={"Content-Type": "application/json"},
            timeout=600  # 10 minute timeout for complete workflow
        )
        
        print(f"\n📡 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            
            print("\n" + "="*80)
            print("🎯 API RESPONSE RESULTS")
            print("="*80)
            
            # Show customer creation results
            customer_result = result.get('customer', {})
            print(f"👤 Customer Created:")
            print(f"   ID: {customer_result.get('id', 'N/A')}")
            print(f"   Number: {customer_result.get('customer_number', 'N/A')}")
            print(f"   Name: {customer_result.get('first_name', '')} {customer_result.get('last_name', '')}")
            print(f"   Status: {customer_result.get('kyc_status', 'N/A')}")
            
            # Show KYC workflow results
            kyc_result = result.get('kyc_workflow', {})
            if kyc_result:
                print(f"\n🏛️ KYC Workflow Results:")
                print(f"   Workflow Status: {kyc_result.get('workflow_status', 'N/A')}")
                print(f"   Request Type: {kyc_result.get('request_type', 'N/A')}")
                print(f"   Assigned Supervisor: {kyc_result.get('assigned_supervisor', 'N/A')}")
                
                # Sub-supervisor statuses
                print(f"\n📋 Sub-Supervisor Completion:")
                print(f"   Onboarding: {kyc_result.get('onboarding_supervisor_task_status', 'N/A')}")
                print(f"   Investigation: {kyc_result.get('investigation_supervisor_task_status', 'N/A')}")
                print(f"   Monitoring: {kyc_result.get('monitoring_supervisor_task_status', 'N/A')}")
                print(f"   Communication: {kyc_result.get('communication_supervisor_task_status', 'N/A')}")
                
                # Final results
                final_result = kyc_result.get('final_result', {})
                if final_result:
                    print(f"\n🎯 Final Investigation Results:")
                    print(f"   Supervisor: {final_result.get('supervisor', 'N/A')}")
                    print(f"   Status: {final_result.get('status', 'N/A')}")
                    print(f"   Case ID: {final_result.get('case_id', 'N/A')}")
                    print(f"   Investigation Complete: {final_result.get('investigation_complete', 'N/A')}")
                    
                    if 'investigation_triggers' in final_result:
                        triggers = final_result['investigation_triggers']
                        print(f"   Investigation Triggers: {len(triggers)} triggers")
                        for trigger in triggers:
                            print(f"     • {trigger}")
            
            print(f"\n✅ HIGH-RISK CUSTOMER API TEST SUCCESSFUL!")
            print("🎉 Complete workflow executed via REST API!")
            
        else:
            print(f"\n❌ API Request Failed!")
            print(f"Status Code: {response.status_code}")
            print(f"Response: {response.text}")
            
        return response
        
    except requests.exceptions.Timeout:
        print(f"\n⏱️ REQUEST TIMEOUT (10 minutes)")
        print("The workflow may still be processing in the background.")
        print("Check the server logs for completion status.")
        
    except requests.exceptions.ConnectionError:
        print(f"\n❌ CONNECTION ERROR!")
        print("Make sure the FastAPI server is running on localhost:8000")
        print("\nTo start the server:")
        print("1. cd /Users/ian/s2s-agent/saas-agents")
        print("2. source .venv/bin/activate")
        print("3. python src/main.py")
        
    except Exception as e:
        print(f"\n❌ UNEXPECTED ERROR: {e}")
        import traceback
        traceback.print_exc()

def main():
    """Main test function"""
    print("\n🔥🔥🔥 HIGH-RISK CUSTOMER API ENDPOINT TEST 🔥🔥🔥")
    print("This tests the complete KYC workflow via REST API:")
    print("• Customer creation in database")
    print("• Automatic KYC workflow triggering")
    print("• Master supervisor routing")
    print("• High-risk detection and investigation escalation")  
    print("• Complete formal investigation with real database")
    print("• Final API response with comprehensive results")
    
    # Check if server is running
    try:
        health_response = requests.get("http://localhost:8000/health", timeout=5)
        if health_response.status_code == 200:
            print("\n✅ Server is running and healthy!")
            test_high_risk_customer_api()
        else:
            print(f"\n⚠️ Server responded with status {health_response.status_code}")
            print("Proceeding with test anyway...")
            test_high_risk_customer_api()
            
    except requests.exceptions.ConnectionError:
        print("\n❌ SERVER NOT RUNNING!")
        print("\nPlease start the FastAPI server first:")
        print("1. Open a terminal")
        print("2. cd /Users/ian/s2s-agent/saas-agents") 
        print("3. source .venv/bin/activate")
        print("4. python src/main.py")
        print("5. Wait for 'Application startup complete'")
        print("6. Then run this test in another terminal")
        return
        
    except Exception as e:
        print(f"\n⚠️ Could not check server status: {e}")
        print("Proceeding with test anyway...")
        test_high_risk_customer_api()

if __name__ == "__main__":
    main()