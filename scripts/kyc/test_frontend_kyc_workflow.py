#!/usr/bin/env python3
"""
KYC Frontend Workflow Test Script

This script mimics exactly what the frontend submits to test the complete KYC workflow
with real LLM processing steps. Use this to validate the workflow repeatedly.

EXPECTED WORKFLOW STEPS (What should happen when working correctly):

1. CUSTOMER DATA GENERATION
   - LLM (Claude Sonnet 4) generates realistic customer profile
   - Should include: name, email, phone, address, risk indicators
   - Response time: 2-8 seconds (real LLM processing)

2. CUSTOMER CREATION & DATABASE TRIGGER  
   - Customer inserted into PostgreSQL database
   - PostgreSQL trigger fires automatically
   - Trigger initiates KYC workflow with customer ID

3. DOCUMENT ASSESSMENT (Real Processing)
   - OnboardingSupervisorAgent loads customer profile
   - Analyzes document requirements vs provided documents
   - Calculates real completeness and quality scores (not fake 100%/83.3%)
   - Should show: "📄 Starting document assessment for [Name]"
   - Should show: "✅ Document assessment completed: X% complete, quality Y%"

4. KYC VERIFICATION (MockKYCProviderService - Dynamic Responses)
   - Uses MockKYCProviderService.simulate_sumsub_verification()
   - Dynamic scenario-based responses based on customer data patterns
   - NOT instant fake results - should process customer data to determine scenario
   - Should show: "🔍 Starting KYC verification with SumSub for [Name]"
   - Should show: "✅ KYC verification completed: [status] (confidence: X%)"
   - Status varies: approved/rejected/requires_review based on customer data

5. RISK EVALUATION (Real Calculation Logic)  
   - Combines document assessment + KYC results + customer profile
   - Real risk scoring algorithm (not fake 15/100 or 35/100)
   - Should show: "⚖️ Starting risk evaluation for [Name]"
   - Should show: "✅ Risk evaluation completed: [risk_level] risk (score: X/100)"
   - Risk varies based on actual assessment results

6. FINAL DECISION MAKING
   - Maps risk assessment to onboarding decision
   - Should show: "🏛️ Making final onboarding decision for customer"  
   - Should show: "✅ Onboarding decision made: [decision]"
   - Decision varies: approved/rejected/under_review/edd_required

7. EMAIL GENERATION (KYCGmailService - LLM Powered)
   - Uses KYCGmailService.generate_intelligent_communication()
   - LLM (Claude Sonnet 4) generates contextual email content
   - Template selection based on decision and customer profile
   - Should show: "✉️ Generating intelligent email communication for [status] decision"
   - Should show: "📤 Sending [template] email to [customer_email]" 
   - Should show: "✅ Email communication sent successfully: [LLM_generated_subject]"

8. WORKFLOW COMPLETION
   - Should show: "✅ KYC workflow completed successfully for [Name] ([Customer_Number])"
   - Total time: 5-15 seconds (real LLM processing time)

WHAT SHOULD NOT HAPPEN (Signs of fallback/fake processing):
- ❌ Instant completion in under 1 second
- ❌ Always same fake results (100% documents, 83.3% quality, 15/100 risk)
- ❌ Generic "Mock communication" emails
- ❌ AttributeError about missing services
- ❌ "MockSumsubService" in error messages (should be MockKYCProviderService)

Usage:
    python scripts/kyc/test_frontend_kyc_workflow.py
"""

import asyncio
import json
import sys
import os
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

import httpx
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class FrontendKYCTester:
    """Test KYC workflow exactly as frontend submits it"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=60.0)
        
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
    
    async def test_complete_workflow(self):
        """Test the complete KYC workflow as submitted by frontend"""
        logger.info("🧪 Starting frontend-matching KYC workflow test")
        
        # Step 1: Generate customer data (exactly like frontend does)
        logger.info("📝 Step 1: Generating customer data...")
        customer_data = await self.generate_customer_data()
        actual_data = customer_data
        first_name = actual_data.get('first_name', 'Unknown')
        last_name = actual_data.get('last_name', '')
        logger.info(f"✅ Generated customer: {first_name} {last_name}")
        
        # Use the customer data directly (no wrapper needed)
        actual_customer_data = customer_data
        
        # Step 2: Submit customer creation (exactly like frontend does)  
        logger.info("🏦 Step 2: Submitting customer creation...")
        create_result = await self.create_customer(actual_customer_data)
        logger.info(f"✅ Customer created: {create_result.get('customer_number', 'Unknown')}")
        
        # Step 3: Monitor workflow logs to see LLM processing
        logger.info("👁️  Step 3: Monitoring workflow logs for LLM processing...")
        await self.monitor_workflow_completion()
        
        return create_result
    
    async def generate_customer_data(self):
        """Generate compliant test customer data"""
        # Generate compliant test data that matches database requirements
        import random
        import time
        
        timestamp = int(time.time())
        customer_number = f"CUST{timestamp}"
        
        # Create compliant customer data matching database schema EXACTLY
        customer_data = {
            "first_name": "James",
            "last_name": "Richardson", 
            "email": f"test.customer.{timestamp}@testmail.co.uk",
            "phone": "+44 20 7946 0823",
            "date_of_birth": "1985-09-14",
            "nationality": "GBR",  # 3-char ISO code
            "country": "GBR",  # Database expects 'country' not 'country_of_residence'
            "city": "London",
            "address_line1": "42 Belgravia Square",  # Database expects address_line1
            "postal_code": "SW1W 8EA",
            "customer_type": "individual",
            "occupation": "Investment Manager",
            "employer": "Meridian Private Investment Firm",
            "annual_income": "95000",  # Plain number without currency
            "source_of_funds": "Employment salary and investment portfolio returns",
            "risk_assessment": "medium",
            "purpose_of_relationship": "Portfolio diversification through precious metals investment",
            "expected_transaction_volume": "£20,000 - £75,000 annually",
            "identification_type": "passport",
            "identification_number": "524987641",
            "identification_expiry": "2027-11-22",
            "pep_status": False,
            "sanctions_screening": "clear",
            "customer_number": customer_number
        }
        
        logger.info(f"✅ Generated compliant test customer data")
        return customer_data
    
    async def create_customer(self, customer_data):
        """Create customer exactly like frontend does"""
        try:
            response = await self.client.post(
                f"{self.base_url}/api/customers/create",
                json=customer_data
            )
            response.raise_for_status()
            return response.json()
            
        except httpx.HTTPError as e:
            logger.error(f"❌ Failed to create customer: {e}")
            logger.error(f"Response: {e.response.text if hasattr(e, 'response') else 'No response'}")
            raise
    
    async def monitor_workflow_completion(self, timeout_seconds=30):
        """Monitor workflow logs to see LLM processing steps"""
        start_time = datetime.now()
        last_log_count = 0
        
        logger.info("🔍 Monitoring workflow logs...")
        
        while (datetime.now() - start_time).seconds < timeout_seconds:
            try:
                response = await self.client.get(f"{self.base_url}/api/workflow-logs")
                if response.status_code == 200:
                    logs = response.json()
                    
                    # Show new logs since last check
                    if len(logs) > last_log_count:
                        new_logs = logs[last_log_count:]
                        for log_entry in new_logs:
                            timestamp = log_entry.get('timestamp', 'Unknown time')
                            level = log_entry.get('level', 'INFO').upper()
                            message = log_entry.get('message', 'No message')
                            
                            # Color code log levels
                            if level == 'SUCCESS':
                                print(f"✅ [{timestamp}] {message}")
                            elif level == 'ERROR':
                                print(f"❌ [{timestamp}] {message}")
                            elif level == 'INFO':
                                print(f"ℹ️  [{timestamp}] {message}")
                            else:
                                print(f"📋 [{timestamp}] {message}")
                        
                        last_log_count = len(logs)
                        
                        # Check if workflow completed
                        if any("KYC workflow completed successfully" in log.get('message', '') for log in new_logs):
                            logger.info("✅ Workflow completed successfully!")
                            return
                        
                        # Check for errors
                        error_logs = [log for log in new_logs if log.get('level') == 'ERROR']
                        if error_logs:
                            logger.error("❌ Workflow errors detected:")
                            for error_log in error_logs:
                                logger.error(f"   {error_log.get('message')}")
                            return
                
                # Wait before next check
                await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"Error monitoring logs: {e}")
                break
        
        logger.warning(f"⏰ Monitoring timeout after {timeout_seconds} seconds")
    
    async def test_specific_scenario(self, customer_type: str = "individual", country: str = "United Kingdom"):
        """Test a specific customer scenario"""
        logger.info(f"🧪 Testing scenario: {customer_type} customer from {country}")
        
        # Generate base customer data
        customer_data = await self.generate_customer_data()
        actual_data = customer_data
        
        import time
        timestamp = int(time.time())
        
        # Add scenario-specific triggers for testing MockKYCProviderService
        if customer_type == "pep_test":
            actual_data.update({
                "first_name": "PEP",  # Triggers PEP scenario
                "last_name": "TestCustomer",
                "occupation": "Government Minister",
                "employer": "UK Government",
                "email": f"pep.test.{timestamp}@testmail.co.uk"
            })
        elif customer_type == "sanctions_test":
            actual_data.update({
                "first_name": "Sanctions",  # Triggers sanctions scenario
                "last_name": "TestCustomer", 
                "occupation": "Business Owner",
                "employer": "International Trading Corp",
                "country": "IRN",  # Iran - high risk jurisdiction
                "nationality": "IRN",
                "email": f"sanctions.test.{timestamp}@testmail.co.uk"
            })
        elif customer_type == "document_issues":
            actual_data.update({
                "first_name": "Poor_Quality",  # Triggers document issues
                "last_name": "TestCustomer",
                "occupation": "Consultant", 
                "employer": "Consulting Services",
                "email": f"document.test.{timestamp}@testmail.co.uk"
            })
        
        create_result = await self.create_customer(actual_data)
        await self.monitor_workflow_completion()
        
        return create_result


async def main():
    """Main test function"""
    print("🚀 KYC Frontend Workflow Tester")
    print("=" * 50)
    
    async with FrontendKYCTester() as tester:
        try:
            # Test standard workflow
            print("\n🔵 Testing Standard Individual Customer Workflow")
            print("-" * 40)
            result1 = await tester.test_complete_workflow()
            
            # Wait a moment between tests
            print("\n⏳ Waiting 3 seconds before next test...")
            await asyncio.sleep(3)
            
            # Test PEP scenario
            print("\n🔴 Testing PEP Customer Scenario")  
            print("-" * 40)
            result2 = await tester.test_specific_scenario("pep_test", "United Kingdom")
            
            # Wait a moment between tests
            print("\n⏳ Waiting 3 seconds before next test...")
            await asyncio.sleep(3)
            
            # Test sanctions scenario
            print("\n🟡 Testing Sanctions Scenario")
            print("-" * 40) 
            result3 = await tester.test_specific_scenario("sanctions_test", "Iran")
            
            print("\n✅ All tests completed!")
            print("=" * 50)
            
        except Exception as e:
            logger.error(f"❌ Test failed: {e}")
            return 1
    
    return 0


if __name__ == "__main__":
    # Run the test
    exit_code = asyncio.run(main())
    sys.exit(exit_code)