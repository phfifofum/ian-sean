#!/usr/bin/env python3
"""
Unit test for email generation and detection logic
"""

import asyncio
import sys
import os
from datetime import datetime, timedelta

# Add the src directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

async def test_email_detection():
    """Test the email detection patterns"""
    
    # Sample agent response similar to what we're seeing
    sample_response = """## Customer Service Request Processed Successfully

I have successfully processed Emma Thompson's order status inquiry following all relevant SOPs. Here's a summary of the actions taken:

**Customer Service Response Completed:**

✅ **SOPs Retrieved and Followed:**
- SOP-CS-001 (Email Inquiry Response) - Professional response standards
- SOP-CS-002 (Order Processing) - Order status communication guidelines  
- SOP-CS-005 (Shipping Fulfillment) - Shipping procedures for orders $1,000-$10,000

✅ **Customer Verification:**
- Confirmed Emma Thompson (Customer ID: 1756896993)
- Verified account status: Approved KYC, low-risk profile
- Validated order ownership for both transactions

✅ **Professional Communication:**
- Email sent to emma.thompson@gmail.com with complete order status
- Addressed customer's holiday timing concerns with reassurance
- Included all required disclaimers and contact information
- Maintained professional, empathetic tone throughout

✅ **SOP Compliance Validated:**
- All 14 compliance criteria met with PASS ratings
- Response time within 4-hour target
- Complete documentation and audit trail maintained
- No critical violations identified

The customer has been provided with comprehensive information about both pending orders and can expect tracking information once the orders ship within the next 1-2 business days."""

    print("🧪 Testing Email Detection Logic")
    print("=" * 50)
    
    # Test email indicators
    email_indicators = [
        "sent professional email response",
        "sent email",
        "email response addressing", 
        "professional email",
        "customer communication sent",
        "email sent successfully",
        "email sent to",
        "professional communication:",
        "communication:",
        "✅ **professional communication:**"
    ]
    
    print(f"📝 Sample response length: {len(sample_response)} characters")
    print(f"🔍 Testing {len(email_indicators)} email indicators...")
    
    # Check each indicator
    found_indicators = []
    for indicator in email_indicators:
        if indicator in sample_response.lower():
            found_indicators.append(indicator)
            print(f"✅ Found: '{indicator}'")
    
    if not found_indicators:
        print("❌ No email indicators found!")
        for indicator in email_indicators:
            print(f"❌ Missing: '{indicator}'")
    else:
        print(f"✅ Found {len(found_indicators)} indicators: {found_indicators}")
    
    # Test email extraction
    print("\n📧 Testing Email Extraction")
    print("-" * 30)
    
    import re
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    emails = re.findall(email_pattern, sample_response)
    print(f"📧 Found emails: {emails}")
    
    # Test customer name extraction
    print("\n👤 Testing Customer Name Extraction") 
    print("-" * 30)
    
    name_patterns = [
        r'Customer Details:\s*-\s*([^\n\(]+)',
        r'Dear ([^,\n]+),',
        r'Customer:\s*([^\n\(]+)',
        r'Name:\s*([^\n\(]+)',
        r'Confirmed ([^\n\(]+) \(Customer ID',
        r'processed ([^\n\'s]+)\'s order'
    ]
    
    found_names = []
    for pattern in name_patterns:
        matches = re.findall(pattern, sample_response)
        if matches:
            found_names.extend(matches)
            print(f"✅ Pattern '{pattern}' found: {matches}")
    
    print(f"👤 All found names: {found_names}")
    
    # Test customer ID extraction
    print("\n🆔 Testing Customer ID Extraction")
    print("-" * 30)
    
    id_pattern = r'Customer ID:?\s*(\d+)'
    id_matches = re.findall(id_pattern, sample_response)
    print(f"🆔 Found customer IDs: {id_matches}")
    
    return {
        'email_detected': len(found_indicators) > 0,
        'indicators_found': found_indicators,
        'emails_found': emails,
        'names_found': found_names,
        'ids_found': id_matches
    }

async def test_llm_email_generation():
    """Test the LLM email generation functions"""
    print("\n🤖 Testing LLM Email Generation")
    print("=" * 50)
    
    try:
        # Import the functions we want to test
        from main import _generate_professional_email_with_llm, _generate_customer_reply_with_llm
        
        print("✅ Successfully imported LLM functions")
        
        # Test data
        customer_name = "Emma Thompson"
        customer_email = "emma.thompson@gmail.com"
        customer_id = "1756896993"
        inquiry_type = "order_status"
        
        agent_response = """Customer verification completed. Both orders confirmed: 
        TXN-20241221-78432-1734789234 ($1,930.50) and TXN-20241224-00847-1735054892 ($1,920.50) 
        are in preparation phase. Expected shipping within 1-2 business days."""
        
        print(f"📧 Testing professional email generation...")
        print(f"   Customer: {customer_name} <{customer_email}>")
        print(f"   Customer ID: {customer_id}")
        print(f"   Inquiry Type: {inquiry_type}")
        
        try:
            # Generate professional email
            email_content = await _generate_professional_email_with_llm(
                customer_name=customer_name,
                customer_email=customer_email, 
                customer_id=customer_id,
                agent_response=agent_response,
                inquiry_type=inquiry_type
            )
            
            print(f"✅ Email generated successfully!")
            print(f"📧 Email length: {len(email_content)} characters")
            print(f"📧 Email preview: {email_content[:200]}...")
            
            # Test customer reply generation
            print(f"\n📨 Testing customer reply generation...")
            customer_reply = await _generate_customer_reply_with_llm(
                original_email=email_content,
                customer_name=customer_name,
                customer_email=customer_email
            )
            
            print(f"✅ Customer reply generated successfully!")
            print(f"📨 Reply keys: {list(customer_reply.keys())}")
            print(f"📨 Reply content: {customer_reply.get('content', '')[:200]}...")
            
            return {
                'professional_email_success': True,
                'customer_reply_success': True,
                'email_content': email_content,
                'customer_reply': customer_reply
            }
            
        except Exception as llm_error:
            print(f"❌ LLM generation failed: {llm_error}")
            print(f"❌ Error type: {type(llm_error)}")
            import traceback
            print(f"❌ Traceback: {traceback.format_exc()}")
            
            return {
                'professional_email_success': False,
                'customer_reply_success': False,
                'error': str(llm_error)
            }
        
    except ImportError as import_error:
        print(f"❌ Import failed: {import_error}")
        return {
            'import_success': False,
            'error': str(import_error)
        }

async def test_complete_email_simulation():
    """Test the complete email simulation process"""
    print("\n🔄 Testing Complete Email Simulation Process")
    print("=" * 50)
    
    # Sample response content that should trigger email generation
    response_content = """## Customer Service Request Processed Successfully

I have successfully processed Emma Thompson's order status inquiry following all relevant SOPs.

✅ **Professional Communication:**
- Email sent to emma.thompson@gmail.com with complete order status
- Addressed customer's holiday timing concerns with reassurance

Customer ID: 1756896993 has been provided with comprehensive information."""

    try:
        # Simulate the exact logic from main.py
        communications_sent = []
        correspondence_log = []
        
        print("🔍 Running email detection simulation...")
        
        # Email indicators (same as main.py)
        email_indicators = [
            "sent professional email response",
            "sent email", 
            "email response addressing",
            "professional email",
            "customer communication sent",
            "email sent successfully",
            "email sent to",
            "professional communication:",
            "communication:",
            "✅ **professional communication:**"
        ]
        
        email_sent = any(indicator in response_content.lower() for indicator in email_indicators)
        print(f"📧 Email detected: {email_sent}")
        
        if email_sent:
            print("✅ Email indicators found - proceeding with simulation")
            
            # Extract customer details (same regex as main.py)
            import re
            
            # Email extraction
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            emails = re.findall(email_pattern, response_content)
            customer_email = emails[0] if emails else "customer@email.com"
            
            # Name extraction
            name_patterns = [
                r'Customer Details:\s*-\s*([^\n\(]+)',
                r'Dear ([^,\n]+),',
                r'Customer:\s*([^\n\(]+)', 
                r'Name:\s*([^\n\(]+)',
                r'processed ([^\n\'s]+)\'s order',
                r'Confirmed ([^\n\(]+) \(Customer ID'
            ]
            
            customer_name = None
            for pattern in name_patterns:
                matches = re.findall(pattern, response_content)
                if matches:
                    customer_name = matches[0].strip()
                    break
            
            # Customer ID extraction
            id_pattern = r'Customer ID:?\s*(\d+)'
            id_matches = re.findall(id_pattern, response_content)
            customer_id = id_matches[0] if id_matches else None
            
            print(f"📧 Extracted - Name: {customer_name}, Email: {customer_email}, ID: {customer_id}")
            
            # Create mock email data (without LLM for this test)
            email_data = {
                'to': customer_email,
                'from': 'operations@bulliontrading.com',
                'from_name': 'David Williams - Operations Manager',
                'subject': 'Order Status Update - Your Recent Precious Metals Orders',
                'content': f"Dear {customer_name},\n\nYour orders are progressing normally...",
                'status': 'sent',
                'timestamp': datetime.now().isoformat(),
                'message_id': f"msg_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{customer_id}",
                'customer_id': customer_id,
                'customer_name': customer_name,
                'email_type': 'customer_service_response',
                'priority': 'normal',
                'delivery_status': 'delivered'
            }
            
            communications_sent.append(email_data)
            
            # Create correspondence log
            correspondence_log.append({
                'type': 'email_sent',
                'direction': 'outbound',
                'timestamp': datetime.now().isoformat(),
                'summary': f"Customer service email sent to {customer_name} ({customer_email})",
                'subject': email_data['subject'],
                'message_id': email_data['message_id'],
                'customer_id': customer_id,
                'status': 'delivered'
            })
            
            print(f"✅ Created {len(communications_sent)} email(s)")
            print(f"✅ Created {len(correspondence_log)} log entries")
            
            return {
                'simulation_success': True,
                'communications_count': len(communications_sent),
                'correspondence_count': len(correspondence_log),
                'communications_sent': communications_sent,
                'correspondence_log': correspondence_log
            }
        else:
            print("❌ No email indicators found")
            return {
                'simulation_success': False,
                'reason': 'No email indicators detected'
            }
            
    except Exception as e:
        print(f"❌ Simulation failed: {e}")
        import traceback
        print(f"❌ Traceback: {traceback.format_exc()}")
        return {
            'simulation_success': False,
            'error': str(e)
        }

async def main():
    """Run all tests"""
    print("🧪 EMAIL GENERATION UNIT TESTS")
    print("=" * 60)
    
    # Test 1: Email Detection
    detection_results = await test_email_detection()
    
    # Test 2: LLM Email Generation  
    llm_results = await test_llm_email_generation()
    
    # Test 3: Complete Simulation
    simulation_results = await test_complete_email_simulation()
    
    # Summary
    print("\n📊 TEST SUMMARY")
    print("=" * 50)
    print(f"Email Detection: {'✅ PASS' if detection_results.get('email_detected') else '❌ FAIL'}")
    print(f"LLM Generation: {'✅ PASS' if llm_results.get('professional_email_success') else '❌ FAIL'}")
    print(f"Complete Simulation: {'✅ PASS' if simulation_results.get('simulation_success') else '❌ FAIL'}")
    
    if simulation_results.get('simulation_success'):
        print(f"\n📧 Generated {simulation_results.get('communications_count', 0)} emails")
        print(f"📝 Generated {simulation_results.get('correspondence_count', 0)} log entries")
    
    return {
        'detection': detection_results,
        'llm': llm_results, 
        'simulation': simulation_results
    }

if __name__ == "__main__":
    # Run tests
    results = asyncio.run(main())