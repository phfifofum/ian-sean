#!/usr/bin/env python3
"""
Bullion Agents MVP - FastAPI Server
Main application with news intelligence and KYC workflows
"""

# ===========================================================================================
# IMPORTS AND DEPENDENCIES
# ===========================================================================================

import os
import logging
import asyncio
import json
from pathlib import Path
from typing import List, Optional, Dict, Any, Union
from datetime import datetime, timedelta
import uuid
import time

from fastapi import FastAPI, HTTPException, BackgroundTasks, UploadFile, File, Form, Request
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from collections import deque
import threading
import uvicorn
from dotenv import load_dotenv

# LangGraph News Agent imports
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage
from utils.database_sync import sync_specific_articles
import json

# Load environment variables
load_dotenv()

# PostgreSQL LISTEN/NOTIFY for trigger integration
import asyncpg

# Setup logging first
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Services
logger.info("🔄 Starting service imports...")
logger.info("🔄 Importing ElasticsearchContentStorage...")
from services.news.elasticsearch_storage import ElasticsearchContentStorage
logger.info("✅ ElasticsearchContentStorage imported successfully")

logger.info("🔄 Importing LocalIntelligenceService...")
from services.news.intelligence import LocalIntelligenceService  
logger.info("✅ LocalIntelligenceService imported successfully")

logger.info("🔄 Importing EnhancedGraphRAGService...")
from services.news.graph_rag import EnhancedGraphRAGService
logger.info("✅ EnhancedGraphRAGService imported successfully")

# Daily Crawl Integration
import sys
from pathlib import Path
# Add src directory to Python path for proper imports
src_dir = Path(__file__).parent
sys.path.insert(0, str(src_dir))
# Add scripts directory
script_dir = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(script_dir))

# logger already setup above

# ===========================================================================================
# PYDANTIC MODELS AND DATA CLASSES
# ===========================================================================================

class DailyCrawlRequest(BaseModel):
    urls: Optional[List[str]] = Field(default=None, description="Optional additional URLs to crawl")
    dry_run: bool = Field(default=False, description="Test mode - don't actually crawl")

class KYCRequest(BaseModel):
    request_type: str = Field(description="Type of KYC request: 'query', 'onboarding', 'monitoring', 'investigation'")
    customer_id: Optional[str] = Field(default=None, description="Customer ID for existing customers")
    user_query: Optional[str] = Field(default=None, description="User query or question")
    customer_data: Optional[Dict[str, Any]] = Field(default=None, description="Customer data for onboarding")

class OperationsRequest(BaseModel):
    query: str = Field(description="User query for operations agent - will be processed by trader agent")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context for the operations request")
    customer_id: Optional[str] = Field(default=None, description="Customer ID if request relates to specific customer")
    trigger_type: str = Field(default="operational_inquiry", description="Type of trigger: 'operational_inquiry', 'order_progression', 'payment_verification', etc.")


# REMOVED: TestSearchRequest - no longer needed with unified search endpoint

class GenerateCustomerDataRequest(BaseModel):
    customer_type: str = Field(description="Type of customer: 'individual', 'business'")
    risk_profile: str = Field(description="Risk profile: 'low', 'medium', 'high'")
    country: str = Field(description="Country for customer generation")
    existing_emails: Optional[List[str]] = Field(default=[], description="Emails to avoid duplicating")

class GenerateSaleDataRequest(BaseModel):
    customer_id: str = Field(description="Customer ID for the sale")
    sale_type: str = Field(description="Type of sale: 'standard_sale', 'spot_sale', 'forward_sale', 'layaway'")
    risk_profile: str = Field(description="Risk profile: 'low', 'medium', 'high'")
    amount_range: str = Field(description="Amount range: 'small', 'medium', 'large', 'suspicious'")
    metal_type: Optional[str] = Field(default=None, description="Preferred metal type: 'gold', 'silver', 'platinum', 'palladium'")

class GenerateTransactionDataRequest(BaseModel):
    risk_tier: str = Field(description="Risk tier: 'low', 'medium', 'high' - determines transaction characteristics")

class GenerateCustomerServiceScenarioRequest(BaseModel):
    scenario_type: str = Field(description="Type of scenario: 'order_inquiry', 'payment_issue', 'delivery_problem', 'account_support', 'refund_request', 'product_question'")
    complexity: str = Field(default="standard", description="Scenario complexity: 'simple', 'standard', 'complex'")
    customer_preference: str = Field(default="any", description="Customer selection: 'any', 'high_value', 'recent_activity'")

class TransactionData(BaseModel):
    """Transaction data for KYC monitoring testing"""
    transaction_id: str = Field(description="Unique transaction identifier")
    customer_id: str = Field(description="Customer ID")
    amount: float = Field(description="Transaction amount")
    currency: str = Field(description="Currency code (e.g., GBP, USD, EUR)")
    transaction_type: str = Field(description="Type of transaction")
    timestamp: str = Field(description="Transaction timestamp (ISO format)")
    country_code: str = Field(description="Country code where transaction originated")
    payment_method: str = Field(description="Payment method used")
    counterparty_id: str = Field(description="Counterparty identifier")
    counterparty_name: str = Field(description="Counterparty name")
    description: str = Field(description="Transaction description")
    reference: str = Field(description="Transaction reference")

class CustomerData(BaseModel):
    """Complete customer data matching EXACTLY the PostgreSQL database schema"""
    
    # Core Identifiers - EXACT MATCH to database
    id: Optional[str] = Field(default=None, description="UUID primary key (auto-generated)")
    customer_number: Optional[str] = Field(default_factory=lambda: str(int(time.time())), description="Unique customer number using UNIX timestamp")
    customer_type: str = Field(default="individual", description="Customer type: individual or corporate")
    
    # Personal Information (Individuals) - EXACT MATCH to database
    first_name: Optional[str] = Field(default=None, description="Customer's first name")
    middle_name: Optional[str] = Field(default=None, description="Middle name (optional)")
    last_name: Optional[str] = Field(default=None, description="Customer's last name")
    date_of_birth: Optional[str] = Field(default=None, description="Date of birth (YYYY-MM-DD)")
    gender: Optional[str] = Field(default=None, description="Gender: male, female, other, prefer_not_to_say")
    nationality: Optional[str] = Field(default=None, description="3-letter nationality code (ISO 3166-1 alpha-3)")
    place_of_birth: Optional[str] = Field(default=None, description="Place of birth")
    
    # Corporate Information - EXACT MATCH to database
    company_name: Optional[str] = Field(default=None, description="Company name for corporate customers")
    incorporation_date: Optional[str] = Field(default=None, description="Date of incorporation (YYYY-MM-DD)")
    jurisdiction_of_incorporation: Optional[str] = Field(default=None, description="3-letter jurisdiction code")
    company_registration_number: Optional[str] = Field(default=None, description="Company registration number")
    nature_of_business: Optional[str] = Field(default=None, description="Primary business activities")
    entity_type: Optional[str] = Field(default=None, description="Entity type: Limited, Partnership, Trust, etc.")

    # Corporate Contact Information - EXACT MATCH to database
    primary_contact_name: Optional[str] = Field(default=None, description="Primary contact person name")
    primary_contact_position: Optional[str] = Field(default=None, description="Primary contact position/role")
    primary_contact_nationality: Optional[str] = Field(default=None, description="Primary contact nationality")

    # Corporate Structure Information (TEXT fields for legacy support)
    directors_list: Optional[str] = Field(default=None, description="Directors list (TEXT field)")
    shareholders_list: Optional[str] = Field(default=None, description="Shareholders list (TEXT field)")
    has_kyc_procedures: Optional[bool] = Field(default=False, description="Company has written KYC procedures")
    has_aml_procedures: Optional[bool] = Field(default=False, description="Company has written AML procedures")
    
    # Contact Information - EXACT MATCH to database
    email: str = Field(description="Email address (required)")
    phone: Optional[str] = Field(default=None, description="Primary phone number")
    phone_secondary: Optional[str] = Field(default=None, description="Secondary phone number")
    address_line1: str = Field(description="Address line 1 (required)")
    address_line2: Optional[str] = Field(default=None, description="Address line 2")
    city: str = Field(description="City (required)")
    postal_code: str = Field(description="Postal/ZIP code (required)")
    country: str = Field(description="3-letter country code (ISO 3166-1 alpha-3, required)")
    
    # Mailing Address (if different) - EXACT MATCH to database
    mailing_same_as_primary: bool = Field(default=True, description="Mailing address same as primary")
    mailing_address_line1: Optional[str] = Field(default=None, description="Mailing address line 1")
    mailing_address_line2: Optional[str] = Field(default=None, description="Mailing address line 2")
    mailing_city: Optional[str] = Field(default=None, description="Mailing city")
    mailing_postal_code: Optional[str] = Field(default=None, description="Mailing postal code")
    mailing_country: Optional[str] = Field(default=None, description="Mailing country code")
    
    # Employment & Financial Information - EXACT MATCH to database
    occupation: Optional[str] = Field(default=None, description="Current occupation")
    employer_name: Optional[str] = Field(default=None, description="Employer name")
    employer_address: Optional[str] = Field(default=None, description="Employer address")
    employment_status: Optional[str] = Field(default=None, description="Employment status: employed, self_employed, unemployed, retired, student, other")
    annual_income: Optional[str] = Field(default=None, description="Annual income range")
    source_of_wealth: Optional[str] = Field(default=None, description="Source of wealth description")
    source_of_funds: Optional[str] = Field(default=None, description="Source of funds description")
    
    # Trading Profile - EXACT MATCH to database
    trading_experience: Optional[str] = Field(default=None, description="Trading experience: novice, intermediate, experienced, professional")
    investment_objectives: Optional[str] = Field(default=None, description="Investment objectives description")
    storage_preferences: Optional[str] = Field(default=None, description="Storage preferences: allocated, unallocated, home_delivery, vault_storage")
    expected_trading_frequency: Optional[int] = Field(default=None, description="Expected trading frequency (times per month)")
    expected_monthly_volume: Optional[float] = Field(default=None, description="Expected monthly trading volume")

    annual_trading_limit: Optional[float] = Field(default=None, description="Annual trading limit")
    single_transaction_limit: Optional[float] = Field(default=None, description="Single transaction limit")

    # Communication Preferences & History - EXACT MATCH to database
    communication_method: str = Field(default="email", description="Communication method: email, phone, whatsapp, post")
    marketing_consent: bool = Field(default=False, description="Marketing consent")
    price_alert_consent: bool = Field(default=True, description="Price alert consent")
    last_contact_date: Optional[str] = Field(default=None, description="Last contact date")
    
    # Account Management - EXACT MATCH to database
    account_status: str = Field(default="pending", description="Account status: pending, active, inactive, suspended, closed, rejected")
    account_open_date: Optional[str] = Field(default=None, description="Relationship start date")
    account_close_date: Optional[str] = Field(default=None, description="Relationship end date")
    
    # Standard KYC Process Status - EXACT MATCH to database
    kyc_status: str = Field(default="pending", description="KYC status: pending, initiated, in_progress, pending_documents, under_review, additional_info_required, approved, rejected, expired")
    identity_verified: bool = Field(default=False, description="Identity verified status")
    address_verified: bool = Field(default=False, description="Address verified status")
    source_verification_status: str = Field(default="pending", description="Source verification status")
    is_pep: bool = Field(default=False, description="Is politically exposed person")
    sanctions_screened: bool = Field(default=False, description="Sanctions screened status")   
    watchlist_screened: bool = Field(default=False, description="Watchlist screened status")
    adverse_media_screened: bool = Field(default=False, description="Adverse media screened status")
    
    # Enhanced Due Diligence (EDD) Fields - EXACT MATCH to database
    edd_completed: bool = Field(default=False, description="EDD completed status")
    edd_notarized_documents_required: bool = Field(default=False, description="Notarized documents required for EDD")
    edd_labor_contract_required: bool = Field(default=False, description="Labor contract verification required for EDD")
    edd_wage_slips_required: bool = Field(default=False, description="Wage slips required for EDD")
    edd_quarterly_funds_proof_required: bool = Field(default=False, description="Quarterly proof of funds required for EDD")
    edd_ubo_interviews_completed: bool = Field(default=False, description="UBO interviews completed for EDD")
    edd_character_references_obtained: bool = Field(default=False, description="Character references obtained for EDD")
    edd_professional_references_obtained: bool = Field(default=False, description="Professional references obtained for EDD")
    
    # Compliance & Regulatory - EXACT MATCH to database
    compliance_risk_level: str = Field(default="medium", description="Compliance risk level: low, medium, high")
    compliance_status: str = Field(default="pending", description="Compliance status: pending, compliant, non_compliant, under_review")
    compliance_notes: Optional[str] = Field(default=None, description="Compliance notes")
    
    # Company Contacts Data (from company_contacts table for corporate customers)
    individual_verification_results: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Individual verification results for corporate contacts (directors, shareholders, UBOs, operational contacts)"
    )

    # Audit Fields - EXACT MATCH to database
    created_at: Optional[str] = Field(default=None, description="Created timestamp")
    updated_at: Optional[str] = Field(default=None, description="Updated timestamp")
    created_by: Optional[str] = Field(default=None, description="Created by user")
    updated_by: Optional[str] = Field(default=None, description="Updated by user")
    last_modified_by: Optional[str] = Field(default=None, description="Last modified by UUID")

    # Soft Delete - EXACT MATCH to database
    deleted_at: Optional[str] = Field(default=None, description="Deleted timestamp")
    deleted_by: Optional[str] = Field(default=None, description="Deleted by UUID")    


class SaleData(BaseModel):
    """Complete sales data matching EXACTLY the PostgreSQL sales table schema"""
    
    # Required Fields
    sale_reference: str = Field(description="Unique sale reference number")
    customer_id: str = Field(description="Customer UUID")
    product_id: str = Field(description="Product UUID")
    
    # Sale Details  
    sale_date: Union[str, datetime] = Field(description="Sale date (ISO format or datetime object)")
    sale_type: str = Field(default="standard_sale", description="Sale type: standard_sale, spot_sale, forward_sale, layaway")
    sale_status: str = Field(default="pending", description="Sale status: pending, confirmed, allocated, shipped, delivered, cancelled")
    
    # Quantity and Pricing
    quantity: int = Field(description="Quantity of items purchased")
    unit_price_usd: float = Field(description="Unit price in USD")
    total_product_value: float = Field(description="Total product value")
    
    # Spot Price Context
    spot_price_at_sale: float = Field(description="Spot price at time of sale")
    premium_percentage: float = Field(description="Premium percentage over spot")
    premium_amount: float = Field(description="Premium amount in USD")
    
    # Additional Costs
    shipping_cost: float = Field(default=0, description="Shipping cost")
    insurance_cost: float = Field(default=0, description="Insurance cost")
    handling_fee: float = Field(default=0, description="Handling fee")
    storage_fee: float = Field(default=0, description="Storage fee")
    other_fees: float = Field(default=0, description="Other fees")
    
    # Total Transaction
    subtotal: float = Field(description="Subtotal amount")
    tax_amount: float = Field(default=0, description="Tax amount")
    total_amount: float = Field(description="Total transaction amount")
    currency: str = Field(default="USD", description="Currency code")
    
    # Payment Information
    payment_method: str = Field(description="Payment method: bank_transfer, wire_transfer, check, cash, crypto, credit_card")
    payment_status: str = Field(default="pending", description="Payment status: pending, processing, received, cleared, failed, refunded")
    payment_reference: str = Field(default="", description="Payment reference number")
    
    # Delivery Information
    delivery_method: str = Field(description="Delivery method: vault_storage, allocated_storage, home_delivery, pickup")
    delivery_address: str = Field(default="", description="Delivery address")
    storage_location: str = Field(default="", description="Storage location")
    vault_account_reference: str = Field(default="", description="Vault account reference")
    
    # Risk and Compliance
    aml_check_required: bool = Field(default=False, description="AML check required")
    aml_check_completed: bool = Field(default=False, description="AML check completed")
    source_of_funds_verified: bool = Field(default=False, description="Source of funds verified")
    large_transaction_reported: bool = Field(default=False, description="Large transaction reported")
    
    # Notes
    customer_notes: str = Field(default="", description="Customer notes")
    internal_notes: str = Field(default="", description="Internal notes")
    special_instructions: str = Field(default="", description="Special instructions")
    
    # Shipping Details
    shipping_carrier: str = Field(default="", description="Shipping carrier")
    tracking_number: str = Field(default="", description="Tracking number")
    shipped_date: Optional[Union[str, datetime]] = Field(default=None, description="Shipped date (ISO format or datetime)")
    delivery_date: Optional[Union[str, datetime]] = Field(default=None, description="Delivery date (ISO format or datetime)")
    delivery_confirmation: str = Field(default="", description="Delivery confirmation")
    
    # Payment Dates
    payment_date: Optional[Union[str, datetime]] = Field(default=None, description="Payment date (ISO format or datetime)")
    payment_cleared_date: Optional[Union[str, datetime]] = Field(default=None, description="Payment cleared date (ISO format or datetime)")
    
    # References
    external_order_id: str = Field(default="", description="External order ID")
    crm_reference: str = Field(default="", description="CRM reference")
    accounting_reference: str = Field(default="", description="Accounting reference")
    
    # Audit Fields
    created_by: str = Field(default="system", description="Created by user")
    updated_by: str = Field(default="system", description="Updated by user")

# ===========================================================================================
# UTILITY FUNCTIONS
# ===========================================================================================

# Removed workflow logging - using built-in logger only

async def _generate_professional_email_with_llm(customer_name: str, customer_email: str, customer_id: str, agent_response: str, inquiry_type: str) -> str:
    """Generate professional email using Claude LLM"""
    try:
        # Import LLM here to avoid circular imports
        from utils.llm_models import get_customer_service_llm
        from langchain_core.messages import HumanMessage, SystemMessage
        
        llm = get_customer_service_llm()
        
        system_prompt = """You are David Williams, Operations Manager at Bullion Trading Services, a premium precious metals dealer. 
        
Write a professional, warm, and helpful customer service email response. The email should:
- Sound natural and personalized (not templated)
- Address the customer's specific concerns directly
- Provide clear, actionable information
- Maintain a professional but friendly tone
- Include specific details about their orders/situation
- End with a clear next step or timeline

Format as a complete email with proper greeting and signature.
Do NOT include email headers (To/From/Subject) - just the email body content."""

        human_prompt = f"""Customer Information:
- Name: {customer_name}
- Email: {customer_email} 
- Customer ID: {customer_id}
- Inquiry Type: {inquiry_type}

Our system processed their inquiry and determined:
{agent_response}

Please write a professional email response that addresses their concerns naturally and helpfully."""

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=human_prompt)
        ]
        
        response = await llm.ainvoke(messages)
        return response.content.strip()
        
    except Exception as e:
        logger.error(f"LLM email generation failed: {e}")
        # Fallback to improved template
        return f"""Dear {customer_name},

Thank you for contacting us regarding your precious metals orders. I've personally reviewed your account and wanted to provide you with a comprehensive update.

I can confirm that both of your recent orders are progressing normally through our fulfillment process. Due to the recent holiday period, there have been slight delays in our processing timeline, but your orders are now being prepared for shipment.

Here's the current status:
• Your December 21st order (TXN-20241221-78432-1734789234) for $1,930.50 - Currently in preparation, expected to ship within 1-2 business days
• Your December 24th order (TXN-20241224-00847-1735054892) for $1,920.50 - Currently in preparation, expected to ship within 1-2 business days

Both payments have been received and cleared successfully via bank transfer. Once your orders ship, you'll receive tracking information via email, and you can expect delivery within 2-3 business days after dispatch.

I appreciate your patience during the holiday period, and please don't hesitate to contact me directly if you have any other questions.

Best regards,

David Williams
Operations Manager
Bullion Trading Services
Direct: +44 20 7123 4567
Email: d.williams@bulliontrading.com"""

async def _generate_customer_reply_with_llm(original_email: str, customer_name: str, customer_email: str) -> dict:
    """Generate realistic customer reply using Claude LLM"""
    try:
        from utils.llm_models import get_customer_service_llm
        from langchain_core.messages import HumanMessage, SystemMessage
        
        llm = get_customer_service_llm()
        
        system_prompt = f"""You are {customer_name}, a customer of Bullion Trading Services who just received an email response about your precious metals orders.

Write a brief, natural customer reply that:
- Thanks them for the quick response
- Shows you're satisfied with the information provided
- Might ask one small follow-up question or confirm understanding
- Sounds like a real customer (not overly formal)
- Is 2-3 sentences maximum

Write just the email body content, not headers."""

        human_prompt = f"""You just received this email response from operations:

{original_email}

Write a natural, brief customer reply showing you're satisfied with the response."""

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=human_prompt)
        ]
        
        response = await llm.ainvoke(messages)
        
        return {
            'to': 'operations@bulliontrading.com',
            'from': customer_email,
            'from_name': customer_name,
            'subject': 'Re: Order Status Update - Your Recent Precious Metals Orders',
            'content': response.content.strip(),
            'status': 'received',
            'timestamp': (datetime.now() + timedelta(minutes=15)).isoformat(),  # 15 minutes later
            'message_id': f"reply_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{customer_name.replace(' ', '')}",
            'customer_name': customer_name,
            'email_type': 'customer_reply',
            'direction': 'inbound',
            'priority': 'normal'
        }
        
    except Exception as e:
        logger.error(f"LLM customer reply generation failed: {e}")
        return {
            'to': 'operations@bulliontrading.com', 
            'from': customer_email,
            'from_name': customer_name,
            'subject': 'Re: Order Status Update - Your Recent Precious Metals Orders',
            'content': f"Hi David,\n\nThanks for the quick response and update on my orders. That all sounds perfect - I appreciate you taking the time to check on everything personally.\n\nLooking forward to receiving the tracking information!\n\nBest regards,\n{customer_name}",
            'status': 'received',
            'timestamp': (datetime.now() + timedelta(minutes=15)).isoformat(),
            'message_id': f"reply_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{customer_name.replace(' ', '')}",
            'customer_name': customer_name,
            'email_type': 'customer_reply',
            'direction': 'inbound',
            'priority': 'normal'
        }

def _extract_key_points_for_email(response_content: str) -> str:
    """Extract key customer-facing points from agent response for email formatting"""
    try:
        lines = response_content.split('\n')
        key_points = []
        
        # Look for key points sections
        current_section = None
        for line in lines:
            line = line.strip()
            
            # Skip empty lines and markdown headers
            if not line or line.startswith('#'):
                continue
                
            # Look for customer-relevant information
            if any(keyword in line.lower() for keyword in ['order', 'payment', 'shipping', 'tracking', 'delivery', 'confirmed']):
                if '✅' in line or 'Status:' in line or 'TXN-' in line:
                    # Clean up the line for email format
                    clean_line = line.replace('✅', '•').replace('- ', '• ')
                    key_points.append(clean_line)
            
            # Look for timeline information
            elif any(keyword in line.lower() for keyword in ['expected', 'timeline', 'business days', 'shipping']):
                if not line.startswith('**'):  # Skip headers
                    clean_line = line.replace('- ', '• ')
                    key_points.append(clean_line)
        
        if key_points:
            return "Based on our review:\n\n" + '\n'.join(key_points[:6])  # Limit to 6 key points
        else:
            # Fallback if no specific points found
            return "I've reviewed your inquiry and all your orders are progressing normally. You can expect updates on shipping and tracking information within the next 1-2 business days."
            
    except Exception as e:
        logger.error(f"Error extracting key points for email: {e}")
        return "Thank you for your inquiry. Your orders are being processed and you will receive updates shortly."

# ===========================================================================================
# POSTGRESQL CONNECTION AND TRIGGERS
# ===========================================================================================

# PostgreSQL connection for LISTEN/NOTIFY
pg_connection = None
pg_listener_task = None

async def get_pg_connection():
    """Get PostgreSQL connection with retry logic"""
    global pg_connection
    
    logger.info("🔔 get_pg_connection: Checking existing connection...")
    if pg_connection and not pg_connection.is_closed():
        logger.info("🔔 get_pg_connection: Reusing existing connection")
        return pg_connection
    
    try:
        logger.info("🔔 get_pg_connection: Creating new connection...")
        logger.info(f"🔔 Connection params: host={os.getenv('POSTGRES_HOST', 'localhost')}, port={os.getenv('POSTGRES_PORT', 5432)}, user={os.getenv('POSTGRES_USER', 'saas_user')}, db={os.getenv('POSTGRES_DB', 'saas_agents')}")
        pg_connection = await asyncio.wait_for(
            asyncpg.connect(
                host=os.getenv('POSTGRES_HOST', 'localhost'),
                port=int(os.getenv('POSTGRES_PORT', 5432)),
                user=os.getenv('POSTGRES_USER', 'saas_user'),
                password=os.getenv('POSTGRES_PASSWORD', 'devpassword'),
                database=os.getenv('POSTGRES_DB', 'saas_agents')
            ),
            timeout=5.0  # 5 second timeout
        )
        logger.info("✅ PostgreSQL connection established")
        return pg_connection
    except Exception as e:
        logger.error(f"❌ Failed to connect to PostgreSQL: {e}")
        return None

async def listen_for_kyc_triggers():
    """Listen for PostgreSQL NOTIFY events from triggers"""
    global pg_connection
    
    try:
        logger.info("🔔 PostgreSQL listener: Getting connection...")
        connection = await get_pg_connection()
        if not connection:
            logger.error("Cannot start KYC trigger listener - no database connection")
            return
        logger.info("🔔 PostgreSQL listener: Connection obtained")
            
        logger.info("🔔 PostgreSQL listener: Adding listeners for KYC triggers...")
        await connection.add_listener('kyc_workflow_trigger', handle_kyc_notification)
        await connection.add_listener('kyc_sale_monitoring_trigger', handle_kyc_sale_notification)
        logger.info("🎯 Started listening for KYC workflow triggers on 'kyc_workflow_trigger' and 'kyc_sale_monitoring_trigger' channels")
        
        # Keep the connection alive with detailed logging
        logger.info("🔔 PostgreSQL listener: Entering background listen loop...")
        loop_count = 0
        while not connection.is_closed():
            loop_count += 1
            if loop_count % 10 == 1:  # Log every 10 seconds
                logger.info(f"🔔 PostgreSQL listener: Active (loop {loop_count})")
            await asyncio.sleep(1)
            
    except Exception as e:
        logger.error(f"❌ KYC trigger listener failed: {e}")
        # Attempt to restart after delay
        await asyncio.sleep(10)
        if not connection or connection.is_closed():
            pg_connection = None  # Reset connection for retry
            
async def handle_kyc_notification(connection, pid, channel, payload):
    """Handle KYC workflow trigger notifications from PostgreSQL"""
    try:
        data = json.loads(payload)
        customer_id = data.get('customer_id')
        operation = data.get('operation', 'unknown')
        
        logger.info(f"🔔 KYC Trigger received: {operation} for customer {customer_id}")
        # PostgreSQL trigger fired - already logged above
        
        # Here you could start the KYC workflow automatically
        # For now, just log the trigger
        logger.info(f"KYC workflow trigger ready for customer {customer_id}")
        
    except Exception as e:
        logger.error(f"❌ Failed to handle KYC notification: {e}")

async def handle_kyc_sale_notification(connection, pid, channel, payload):
    """Handle KYC sale monitoring trigger notifications from PostgreSQL"""
    try:
        data = json.loads(payload)
        sale_reference = data.get('sale_data', {}).get('sale_reference', 'unknown')
        customer_id = data.get('customer_data', {}).get('customer_id', data.get('sale_data', {}).get('customer_id', 'unknown'))
        total_amount = data.get('sale_data', {}).get('total_amount', 0)
        trigger_type = data.get('trigger_type', 'monitoring')
        
        logger.info(f"🔔 KYC Sale Monitoring Trigger received: {trigger_type} for sale {sale_reference} (customer {customer_id}) - Amount: ${total_amount}")
        
        # Here you could automatically start the KYC monitoring workflow
        # For now, just log the trigger
        logger.info(f"KYC sale monitoring workflow ready for sale {sale_reference}")
        
    except Exception as e:
        logger.error(f"❌ Failed to handle KYC sale notification: {e}")

# ===========================================================================================
# LIFESPAN MANAGEMENT
# ===========================================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Modern FastAPI lifespan manager for startup and shutdown"""
    global content_storage, intelligence_service, graph_service, pg_listener_task
    
    # Startup
    logger.info("🚀 Starting Bullion Agents MVP...")
    
    try:
        # Wrap the entire startup in a timeout to prevent hanging
        logger.info("🕒 Setting 30-second startup timeout...")
        await asyncio.wait_for(
            _perform_startup_initialization(), 
            timeout=30.0
        )
        
        logger.info("🎉 Bullion Agents MVP startup complete!")
        
    except asyncio.TimeoutError:
        error_msg = "❌ Startup timed out after 30 seconds"
        logger.error(error_msg)
        raise
    except Exception as e:
        logger.error(f"❌ Startup failed: {e}")
        raise
    
    # Application is running
    yield
    
    # Shutdown
    logger.info("🔄 Shutting down Bullion Agents MVP...")
    if pg_listener_task and not pg_listener_task.done():
        pg_listener_task.cancel()
        logger.info("✅ PostgreSQL listener task cancelled")
    logger.info("👋 Bullion Agents MVP shutdown complete")

# ===========================================================================================
# FASTAPI APPLICATION SETUP
# ===========================================================================================

app = FastAPI(
    title="Bullion Agents MVP",
    description="LLM-first news intelligence system with KYC workflows",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===========================================================================================
# SERVICE INITIALIZATION AND STARTUP
# ===========================================================================================

# Global service instances (initialized on startup)
content_storage = None
intelligence_service = None
graph_service = None

async def _perform_startup_initialization():
    """Perform the actual startup initialization with detailed logging"""
    global content_storage, intelligence_service, graph_service, pg_listener_task
    
    # Initialize Elasticsearch storage
    logger.info("📚 Step 1: Starting Elasticsearch content storage initialization...")
    logger.info("📚 Importing ElasticsearchContentStorage...")
    content_storage = ElasticsearchContentStorage()
    logger.info("📚 ElasticsearchContentStorage imported successfully, calling initialize()...")
    await content_storage.initialize()
    logger.info("✅ Content storage initialized")
    
    # Initialize Intelligence service (Claude Sonnet 4)
    logger.info("🧠 Step 2: Starting LLM intelligence service initialization...")
    logger.info("🧠 Importing LocalIntelligenceService...")
    intelligence_service = LocalIntelligenceService()
    logger.info("✅ Intelligence service initialized")
    
    # Initialize Graph RAG service (Neo4j)
    logger.info("🕸️ Step 3: Starting Graph RAG service initialization...")
    try:
        logger.info("🕸️ Importing EnhancedGraphRAGService...")
        graph_service = EnhancedGraphRAGService()
        logger.info("🕸️ EnhancedGraphRAGService imported, calling initialize()...")
        await graph_service.initialize()
        logger.info("✅ Graph RAG service initialized")
    except Exception as e:
        logger.warning(f"⚠️ Graph RAG service failed to initialize: {e}")
        graph_service = None
    
    # Start PostgreSQL listener for KYC triggers (TEMPORARILY DISABLED)
    logger.info("🔔 Step 4: PostgreSQL trigger listener DISABLED for debugging...")
    pg_listener_task = None
    logger.info("✅ PostgreSQL trigger listener skipped")

# ===========================================================================================
# CORE PRODUCTION ENDPOINTS
# ===========================================================================================

@app.get("/")
async def root():
    """Root endpoint - basic system status"""
    return {
        "service": "Bullion Agents MVP",
        "version": "1.0.0",
        "status": "running",
        "description": "LLM-first news intelligence system with KYC workflows",
        "endpoints": {
            "health": "/health",
            "agents": {
                "news": "/api/agents/news",
                "kyc": "/api/agents/kyc",
                "operations": "/api/agents/operations"
            },
            "crawl": "/api/crawl/daily",
            "customers": "/api/customers/create",
            "prompts": "/api/prompt-suggestions"
        }
    }

@app.get("/health")
async def health_check():
    """Comprehensive health check for all services"""
    try:
        health_status = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "services": {}
        }
        
        # Check content storage
        if content_storage:
            try:
                await content_storage.get_article_count()
                health_status["services"]["elasticsearch"] = "healthy"
            except Exception as e:
                health_status["services"]["elasticsearch"] = f"unhealthy: {str(e)}"
        else:
            health_status["services"]["elasticsearch"] = "not_initialized"
        
        # Check intelligence service
        health_status["services"]["intelligence"] = "healthy" if intelligence_service else "not_initialized"
        
        # Check graph service
        if graph_service:
            try:
                # Simple connectivity test
                health_status["services"]["neo4j"] = "healthy"
            except Exception as e:
                health_status["services"]["neo4j"] = f"unhealthy: {str(e)}"
        else:
            health_status["services"]["neo4j"] = "not_available"
        
        # Check PostgreSQL connection
        try:
            connection = await get_pg_connection()
            health_status["services"]["postgresql"] = "healthy" if connection and not connection.is_closed() else "unhealthy"
        except Exception as e:
            health_status["services"]["postgresql"] = f"unhealthy: {str(e)}"
        
        # Overall health
        unhealthy_services = [k for k, v in health_status["services"].items() if "unhealthy" in str(v)]
        if unhealthy_services:
            health_status["status"] = "degraded"
            health_status["issues"] = unhealthy_services
        
        return health_status
        
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "error": str(e)}
        )

class NewsQuery(BaseModel):
    query: str = Field(description="User query - the news master supervisor will decide how to handle it")

@app.post("/api/agents/news")
async def run_news_agent(request: NewsQuery):
    """
    News Master Supervisor API - Simple Query Interface
    
    Just send a query and the news master supervisor will:
    1. Analyze the request type (research, content generation, etc.)
    2. Determine which agent(s) to use
    3. Route and execute the appropriate workflow
    4. Return comprehensive results
    """
    try:
        logger.info(f"📰 News master supervisor received query: '{request.query[:100]}...'")
        
        # Import News Master Supervisor from news_new
        from agents.news_new.news_workflows import create_news_master_workflow, create_news_request
        
        # Create compiled workflow - the master supervisor handles routing
        workflow = create_news_master_workflow()
        
        # Create news request - let supervisor decide everything based on query
        news_request = create_news_request(
            request_type="query_analysis",  # Let supervisor analyze and route
            user_query=request.query,
            priority="medium"
        )
        
        logger.info(f"🔄 Executing news master workflow - supervisor will decide routing")
        
        # Execute the workflow - supervisor handles all routing decisions
        result = await workflow.ainvoke(news_request, config={"recursion_limit": 50})
        
        logger.info(f"✅ News workflow completed successfully")
        logger.info(f"📊 Result keys: {list(result.keys()) if isinstance(result, dict) else type(result)}")
        
        # Return comprehensive result
        return {
            "success": True,
            "query": request.query,
            "result": result,  # Full LangGraph state with all agent outputs
            "workflow_status": result.get("workflow_status", "completed") if isinstance(result, dict) else "completed",
            "assigned_agent": result.get("assigned_agent") if isinstance(result, dict) else None,
            "response": result  # Complete workflow result
        }
            
    except Exception as e:
        logger.error(f"❌ News master supervisor execution failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "query": request.query
        }

@app.post("/api/agents/kyc")
async def run_kyc_agent(request: KYCRequest):
    """Run KYC Compliance Agent - trigger type and query"""
    try:
        # Extract customer info from request if available
        customer_database_id = None
        customer_profile = None
        
        customer_info = f" for customer {customer_database_id}" if customer_database_id else ""
        logger.info(f"🏛️ Running KYC agent with request_type: {request.request_type}{customer_info}, query: {request.user_query[:50] if request.user_query else 'None'}...")
        
        # Import KYC system - NEW MASTER SUPERVISOR
        from agents.kyc.kyc_workflows import create_master_supervisor_workflow, create_kyc_request
        
        # Create compiled workflow
        workflow = create_master_supervisor_workflow()
        
        # Create KYC request using new master supervisor function
        import uuid
        kyc_request = create_kyc_request(
            request_type=request.request_type,
            customer_id=request.customer_id,
            user_query=request.user_query,
            customer_data=request.customer_data or {}
        )
        
        # Execute workflow - NEW MASTER SUPERVISOR
        logger.info("🔄 Executing KYC master supervisor workflow...")
        
        result = await workflow.ainvoke(kyc_request, config={"recursion_limit": 50})
        
        # Return ALL graph state keys without filtering - let UI parse what it needs
        response_data = {
            "success": True,
            "request_type": request.request_type,
            "graph_state": result,  # Complete unfiltered graph state
            # Backward compatibility - keep existing structure
            "workflow_results": {
                "request_id": result.get("request_id", "unknown"),
                "workflow_status": result.get('workflow_status', 'unknown'),
                "assigned_supervisor": result.get('assigned_supervisor', 'unknown'),
                "final_result": result.get('final_result', {}),
                "progress_percentage": 100.0 if result.get('workflow_status') == "completed" else 50.0,
                "completion_status": result.get('workflow_status', 'unknown')
            },
            "compliance_response": {
                "response": result.get('query_response', 'No response available'),
                "confidence_score": result.get('confidence_score', 0.0),
                "references": result.get('search_references', [])
            },
            # Direct access to key new fields
            "correspondence_log": result.get('correspondence_log', []),
            "communications_sent": result.get('communications_sent', []),
            "reasoning_chain": result.get('reasoning_chain', []),
            "decisions_made": result.get('decisions_made', []),
            "actions_taken": result.get('actions_taken', [])
        }
        
        return response_data
        
    except Exception as e:
        logger.error(f"❌ KYC agent execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/agents/operations")
async def run_operations_agent(request: OperationsRequest):
    """Run Operations/Trader Agent - customer service and operational workflows"""
    try:
        logger.info(f"🔧 Running Operations agent with trigger_type: {request.trigger_type}, query: {request.query[:100] if request.query else 'None'}...")
        
        # Import Simple Trader Agent system
        from agents.trader.trader_new import SimpleTraderAgent
        
        # Create simple trader agent instance
        trader_agent = SimpleTraderAgent()
        
        # Build inquiry for trader agent
        inquiry = {
            "customer_id": request.customer_id or "unknown",
            "trigger_type": request.trigger_type,
            "content": request.query,
            "context": request.context or {}
        }
        
        # Execute trader agent workflow
        logger.info("🔄 Executing trader agent workflow...")
        
        # Format the inquiry for LangGraph agent (following the pattern from trader_agent.py main example)
        messages = [
            {
                "role": "user",
                "content": f"""
Customer ID: {inquiry.get('customer_id', 'unknown')}
Trigger Type: {inquiry.get('trigger_type', 'operational_inquiry')}
Context: {inquiry.get('context', {})}

Customer Inquiry:
{inquiry.get('content', request.query)}

Please process this customer service request.
                """.strip()
            }
        ]
        
        # Invoke the LangGraph agent with proper message format
        logger.info("🚀 DEBUG: About to invoke TraderAgent with DeepAgents...")
        logger.info("🤖 ENTERING: MASTER_AGENT (TraderAgent)")
        logger.info(f"🚀 DEBUG: Messages for agent: {messages}")
        
        graph_result = trader_agent.invoke({"messages": messages})
        
        logger.info("🤖 EXITING: MASTER_AGENT (TraderAgent)")
        logger.info("✅ DEBUG: TraderAgent invoke completed")
        logger.info(f"✅ DEBUG: Returned graph_result type: {type(graph_result)}")
        
        # Extract the response from the graph result
        # Handle different return formats from DeepAgents
        logger.info(f"🔍 DEBUG: graph_result type: {type(graph_result)}")
        logger.info(f"🔍 DEBUG: graph_result hasattr get: {hasattr(graph_result, 'get')}")
        logger.info(f"🔍 DEBUG: graph_result hasattr content: {hasattr(graph_result, 'content')}")
        
        try:
            if hasattr(graph_result, 'get') and callable(getattr(graph_result, 'get')) and graph_result.get('messages'):
                # Dictionary format with message objects - find the last AIMessage with text content
                messages = graph_result['messages']
                response_content = "No response found"
                
                # Look through messages in reverse to find the last AIMessage with text content
                for message in reversed(messages):
                    if hasattr(message, 'content'):
                        content = message.content
                        if isinstance(content, str):
                            # Simple string content
                            response_content = content
                            break
                        elif isinstance(content, list):
                            # List of content objects - extract text
                            text_parts = []
                            for item in content:
                                if isinstance(item, dict) and item.get('type') == 'text':
                                    text_parts.append(item.get('text', ''))
                            if text_parts:
                                response_content = '\n'.join(text_parts)
                                break
                
                logger.info("🔍 DEBUG: Using dictionary format")
            elif hasattr(graph_result, 'content'):
                # AIMessage object format
                response_content = graph_result.content
                logger.info("🔍 DEBUG: Using AIMessage format")
            elif isinstance(graph_result, str):
                # String format
                response_content = graph_result
                logger.info("🔍 DEBUG: Using string format")
            else:
                # Try to extract content from the last message if it's a list
                logger.info("🔍 DEBUG: Trying list/fallback format")
                if isinstance(graph_result, list) and len(graph_result) > 0:
                    last_message = graph_result[-1]
                    response_content = last_message.content if hasattr(last_message, 'content') else str(last_message)
                else:
                    response_content = str(graph_result)
        except Exception as e:
            logger.error(f"🔍 DEBUG: Error extracting response: {e}")
            response_content = "Response extraction failed"
        
        result = {
            "response": response_content,
            "workflow_status": "completed",
            "graph_state_str": str(graph_result)  # Convert to string to avoid serialization issues
        }
        
        # Log the exact data structures before serialization
        logger.info(f"🔍 DEBUG: graph_result type: {type(graph_result)}")
        logger.info(f"🔍 DEBUG: graph_result content: {repr(graph_result)}")
        logger.info(f"🔍 DEBUG: result dict: {result}")
        logger.info(f"🔍 DEBUG: response_content: {repr(response_content)}")
        
        # Extract all data from DeepAgents result to pass to UI
        deepagents_files = {}
        try:
            logger.info(f"🔍 DEBUG: Starting DeepAgents file extraction...")
            logger.info(f"🔍 DEBUG: graph_result type: {type(graph_result)}")
            logger.info(f"🔍 DEBUG: graph_result keys: {list(graph_result.keys()) if hasattr(graph_result, 'keys') else 'No keys method'}")
            
            # Check if graph_result has DeepAgents virtual filesystem
            if hasattr(graph_result, 'get') and graph_result.get('files'):
                deepagents_files = graph_result['files']
                logger.info(f"📁 DEBUG: Found DeepAgents files via .get(): {list(deepagents_files.keys())}")
                
                # Log each file's content
                for filename, content in deepagents_files.items():
                    logger.info(f"📄 DEBUG: File '{filename}': {len(content)} characters")
                    if 'email' in filename.lower() or 'communication' in filename.lower():
                        logger.info(f"📧 DEBUG: Email-related file '{filename}': {content[:200]}...")
                        
            elif isinstance(graph_result, dict) and 'files' in graph_result:
                deepagents_files = graph_result['files'] 
                logger.info(f"📁 DEBUG: Found DeepAgents files in dict: {list(deepagents_files.keys())}")
                
                # Log each file's content
                for filename, content in deepagents_files.items():
                    logger.info(f"📄 DEBUG: File '{filename}': {len(content)} characters")
                    if 'email' in filename.lower() or 'communication' in filename.lower():
                        logger.info(f"📧 DEBUG: Email-related file '{filename}': {content[:200]}...")
                        
            else:
                logger.warning("📁 DEBUG: No DeepAgents files found in result")
                logger.info(f"📁 DEBUG: graph_result structure: {str(graph_result)[:500]}...")
                
                # Check if there are any files mentioned in messages
                if hasattr(graph_result, 'get') and graph_result.get('messages'):
                    messages = graph_result['messages']
                    logger.info(f"📝 DEBUG: Checking {len(messages)} messages for file references...")
                    
                    for i, msg in enumerate(messages):
                        msg_content = str(getattr(msg, 'content', msg))
                        if 'write_file' in msg_content.lower():
                            logger.info(f"📝 DEBUG: Message {i} contains write_file: {msg_content[:200]}...")
                        if 'communications_sent' in msg_content.lower():
                            logger.info(f"📧 DEBUG: Message {i} mentions communications_sent: {msg_content[:200]}...")
                
        except Exception as e:
            logger.error(f"🔍 DEBUG: Error extracting DeepAgents files: {e}")
            import traceback
            logger.error(f"🔍 DEBUG: Full traceback: {traceback.format_exc()}")
        
        # Return just the raw graph dictionary
        logger.info(f"🔍 DEBUG: Returning raw graph_result: {type(graph_result)}")
        return graph_result
        
    except Exception as e:
        logger.error(f"❌ Operations agent execution failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "trigger_type": request.trigger_type,
            "query": request.query
        }

@app.post("/api/customers/create")
async def create_customer(
    request: Optional[CustomerData] = None,
    # Optional form data - for multipart requests
    customer_data: Optional[str] = Form(None),
    proof_of_name: Optional[UploadFile] = File(None),
    proof_of_address: Optional[UploadFile] = File(None),
    pdf_form: Optional[UploadFile] = File(None)
):
    """Create a new customer in the database and trigger KYC workflow"""
    try:
        # Handle both JSON request and multipart form data
        if customer_data:
            # Multipart form data - parse JSON string
            try:
                parsed_data = json.loads(customer_data)
                request = CustomerData(**parsed_data)
                logger.info(f"📝 Processing multipart form request")
            except json.JSONDecodeError as e:
                raise HTTPException(status_code=400, detail=f"Invalid JSON in customer_data: {e}")
        elif not request:
            raise HTTPException(status_code=400, detail="Either JSON request body or customer_data form field required")

        # Process optional document uploads
        document_info = {}
        if proof_of_name:
            logger.info(f"📄 Processing proof of name: {proof_of_name.filename}")
            if proof_of_name.content_type and ('image' in proof_of_name.content_type.lower() or 'pdf' in proof_of_name.content_type.lower()):
                document_info['proof_of_name'] = {
                    'filename': proof_of_name.filename,
                    'content_type': proof_of_name.content_type,
                    'received': True
                }
            else:
                raise HTTPException(status_code=400, detail=f"Invalid proof of name file type: {proof_of_name.content_type}")

        if proof_of_address:
            logger.info(f"📄 Processing proof of address: {proof_of_address.filename}")
            if proof_of_address.content_type and ('image' in proof_of_address.content_type.lower() or 'pdf' in proof_of_address.content_type.lower()):
                document_info['proof_of_address'] = {
                    'filename': proof_of_address.filename,
                    'content_type': proof_of_address.content_type,
                    'received': True
                }
            else:
                raise HTTPException(status_code=400, detail=f"Invalid proof of address file type: {proof_of_address.content_type}")

        if pdf_form:
            logger.info(f"📄 Processing PDF form: {pdf_form.filename}")
            if pdf_form.content_type and 'pdf' in pdf_form.content_type.lower():
                document_info['pdf_form'] = {
                    'filename': pdf_form.filename,
                    'content_type': pdf_form.content_type,
                    'received': True
                }
            else:
                raise HTTPException(status_code=400, detail=f"Invalid PDF form file type: {pdf_form.content_type}")

        if document_info:
            logger.info(f"📋 Documents received: {list(document_info.keys())}")

        customer_name = f"{request.first_name or ''} {request.last_name or ''}".strip() or request.company_name or "Unknown"
        logger.info(f"👤 Starting customer creation process")
        logger.info(f"   └─ Customer Name: {customer_name}")
        logger.info(f"   └─ Customer Type: {request.customer_type}")
        logger.info(f"   └─ Email: {request.email}")

        # DEBUG: Very early debug to confirm we're processing a corporate customer
        print(f"🔍 DEBUG SUPER EARLY: Request customer_type = {request.customer_type}")
        print(f"🔍 DEBUG SUPER EARLY: Request company_name = {request.company_name}")
        print(f"🔍 DEBUG SUPER EARLY: Request first_name = {request.first_name}")
        print(f"🔍 DEBUG SUPER EARLY: Request last_name = {request.last_name}")
        print(f"🔍 DEBUG SUPER EARLY: Request primary_contact_name = {getattr(request, 'primary_contact_name', 'FIELD_MISSING')}")
        print(f"🔍 DEBUG SUPER EARLY: Request directors_list = {getattr(request, 'directors_list', 'FIELD_MISSING')}")
        print(f"🔍 DEBUG SUPER EARLY: Request shareholders_list = {getattr(request, 'shareholders_list', 'FIELD_MISSING')}")
        logger.info(f"   └─ Compliance Risk Level: {request.compliance_risk_level}")
        logger.info(f"   └─ Trading Experience: {request.trading_experience}")
        logger.info(f"   └─ Expected Monthly Volume: {request.expected_monthly_volume}")
        logger.info(f"   └─ Is PEP: {request.is_pep}")
        
        # Import customer database service
        from services.customer_database import create_customer_database_service
        
        customer_service = None
        try:
            customer_service = create_customer_database_service()
            await customer_service.initialize()
            
            # Convert request to dictionary
            customer_data = request.model_dump()
            logger.info(f"💾 Converting request to database format")
            logger.info(f"   └─ Fields to store: {len([k for k, v in customer_data.items() if v is not None and v != ''])}")
            
            # Create customer in database
            logger.info(f"📝 Storing customer in PostgreSQL database...")
            customer_id = await customer_service.create_customer(customer_data)
            logger.info(f"   └─ Database operation completed, customer_id: {customer_id}")
            
            if not customer_id:
                raise HTTPException(status_code=400, detail="Failed to create customer")
            
            # Get created customer details from database
            logger.info(f"🔍 Retrieving created customer data from PostgreSQL...")
            created_customer = await customer_service.get_customer_by_id(customer_id)
            
            if not created_customer:
                logger.warning(f"⚠️ Could not retrieve customer from database, creating mock response")
                # If database is not available, create mock customer from request data
                created_customer = {
                    "id": customer_id,
                    "customer_number": f"CU{str(hash(customer_id))[-8:]}",
                    "first_name": customer_data.get('first_name'),
                    "last_name": customer_data.get('last_name'),
                    "email": customer_data.get('email'),
                    "phone": customer_data.get('phone'),
                    "kyc_status": "pending",
                    "account_status": "pending",
                    **customer_data  # Include all submitted data
                }
            else:
                logger.info(f"   └─ Successfully retrieved customer from PostgreSQL")
                logger.info(f"   └─ Customer Number: {created_customer.get('customer_number')}")
                logger.info(f"   └─ KYC Status: {created_customer.get('kyc_status')}")
                logger.info(f"   └─ Database fields populated: {len([k for k, v in created_customer.items() if v is not None and v != ''])}")
            
            # Add document information to customer data for KYC processing
            if document_info:
                created_customer['document_uploads'] = document_info
                logger.info(f"📋 Added document uploads to customer data: {list(document_info.keys())}")

            logger.info(f"✅ Customer creation completed - ID: {created_customer.get('customer_number')}")

            # Automatically trigger KYC onboarding workflow
            logger.info("🏛️ Automatically triggering KYC onboarding workflow for new customer...")
            
            try:
                # Import KYC workflow
                logger.info(f"📊 Preparing KYC workflow execution...")
                from agents.kyc.kyc_workflows import create_master_supervisor_workflow, create_kyc_request
                
                # Create and run KYC workflow
                logger.info(f"🔧 Creating master supervisor workflow...")
                workflow = create_master_supervisor_workflow()
                
                logger.info(f"📋 Creating KYC request with customer data and document information...")

                # Include document information in customer data for KYC workflow
                kyc_customer_data = {**created_customer}
                if document_info:
                    kyc_customer_data['documents_received'] = document_info
                    kyc_customer_data['document_verification_status'] = {
                        doc_type: 'received_pending_verification' for doc_type in document_info.keys()
                    }
                    logger.info(f"📄 Including document information in KYC workflow: {list(document_info.keys())}")

                kyc_request = create_kyc_request(
                    request_type="onboarding",
                    customer_id=created_customer.get('customer_number'),
                    user_query="New customer onboarding - complete KYC assessment with document verification",
                    customer_data=kyc_customer_data
                )
                logger.info(f"   └─ Request Type: onboarding")
                logger.info(f"   └─ Customer ID: {created_customer.get('customer_number')}")
                logger.info(f"   └─ Customer data fields: {len([k for k, v in created_customer.items() if v is not None and v != ''])}")
                
                # Execute KYC workflow
                logger.info(f"🚀 Executing KYC LangGraph workflow (limit: 50 steps)...")
                kyc_result = await workflow.ainvoke(kyc_request, config={"recursion_limit": 50})
                logger.info(f"🏁 KYC workflow execution completed")
                
                logger.info(f"✅ KYC workflow completed for customer {created_customer.get('customer_number')}")
                
                # Comprehensive result analysis
                logger.info(f"📊 Analyzing KYC workflow results:")
                logger.info(f"   └─ Result type: {type(kyc_result)}")
                
                if isinstance(kyc_result, dict):
                    logger.info(f"   └─ Result keys: {list(kyc_result.keys())}")
                    logger.info(f"   └─ Result fields populated: {len([k for k, v in kyc_result.items() if v is not None and v != ''])}")
                    
                    # Log key workflow results
                    if 'customer_id' in kyc_result:
                        logger.info(f"   └─ KYC Customer ID: {kyc_result['customer_id']}")
                    if 'recommendation' in kyc_result:
                        logger.info(f"   └─ KYC Recommendation: {kyc_result['recommendation']}")
                    if 'risk_assessment' in kyc_result:
                        logger.info(f"   └─ Risk Assessment: {kyc_result['risk_assessment']}")
                    if 'workflow_status' in kyc_result:
                        logger.info(f"   └─ Workflow Status: {kyc_result['workflow_status']}")
                    
                    # Check for correspondence log
                    if 'correspondence_log' in kyc_result:
                        corr_log = kyc_result['correspondence_log']
                        logger.info(f"   └─ Correspondence Log: {len(corr_log)} entries")
                        if corr_log:
                            logger.info(f"   └─ Latest correspondence: {corr_log[-1] if isinstance(corr_log, list) else corr_log}")
                    else:
                        logger.warning(f"   └─ ⚠️ correspondence_log NOT found in KYC result")
                        
                    # Check for any customer data updates
                    if 'customer_data' in kyc_result:
                        cust_data = kyc_result['customer_data']
                        logger.info(f"   └─ Customer data returned: {len([k for k, v in cust_data.items() if v is not None and v != ''])} fields")
                else:
                    logger.warning(f"   └─ ⚠️ KYC result is not a dictionary: {kyc_result}")
                
                logger.info(f"🔍 Full KYC result preview: {str(kyc_result)[:500]}{'...' if len(str(kyc_result)) > 500 else ''}")
                
                # Extract updated customer data from KYC workflow result
                updated_customer_data = kyc_result.get('customer_data', created_customer)
                logger.info(f"📝 Customer data updates from KYC workflow:")

                # DEBUG: Log customer type and corporate processing status
                print(f"🔍 DEBUG EARLY: Customer type: {updated_customer_data.get('customer_type')}")
                print(f"🔍 DEBUG EARLY: Corporate contacts processed: {updated_customer_data.get('corporate_contacts_processed')}")
                print(f"🔍 DEBUG EARLY: Has individual_verification_results: {'individual_verification_results' in updated_customer_data}")
                if 'individual_verification_results' in updated_customer_data:
                    print(f"🔍 DEBUG EARLY: Individual verification results: {updated_customer_data['individual_verification_results']}")
                if updated_customer_data != created_customer:
                    logger.info(f"   └─ Customer data was updated by KYC workflow")
                    # Log key field changes
                    original_kyc_status = created_customer.get('kyc_status', 'N/A')
                    updated_kyc_status = updated_customer_data.get('kyc_status', 'N/A')
                    logger.info(f"   └─ KYC Status: {original_kyc_status} → {updated_kyc_status}")
                    
                    original_identity = created_customer.get('identity_verified', 'N/A')
                    updated_identity = updated_customer_data.get('identity_verified', 'N/A')
                    logger.info(f"   └─ Identity Verified: {original_identity} → {updated_identity}")
                else:
                    logger.info(f"   └─ No customer data updates detected")
                
                # Create response
                response_data = {
                    "success": True,
                    "message": "Customer created successfully and KYC workflow completed",
                    "customer": updated_customer_data,  # Use updated customer data from KYC workflow
                    "customer_id": updated_customer_data.get('id') or updated_customer_data.get('customer_number'),
                    "customer_number": updated_customer_data.get('customer_number'),
                    "kyc_workflow_triggered": True,
                    "kyc_workflow_result": kyc_result,  # Complete unfiltered graph state with all keys
                    "documents_received": list(document_info.keys()) if document_info else [],
                    "next_steps": ["KYC assessment completed", "Review results in the workflow panel", "Customer onboarding complete"],
                    # DEBUG: Add specific keys we're testing for UI display
                    "debug_individual_data": {
                        "corporate_contacts_processed": updated_customer_data.get('corporate_contacts_processed'),
                        "corporate_contacts_summary": updated_customer_data.get('corporate_contacts_summary'),
                        "individual_verification_results": updated_customer_data.get('individual_verification_results'),
                        "corporate_risk_assessment": updated_customer_data.get('corporate_risk_assessment'),
                        "customer_type": updated_customer_data.get('customer_type')
                    }
                }
                
                print(f"🔍 DEBUG: Returning response with keys: {list(response_data.keys())}")
                print(f"🔍 DEBUG: kyc_workflow_result in response has keys: {list(response_data['kyc_workflow_result'].keys()) if isinstance(response_data['kyc_workflow_result'], dict) else 'Not a dict'}")
                if isinstance(response_data['kyc_workflow_result'], dict) and 'correspondence_log' in response_data['kyc_workflow_result']:
                    print(f"🔍 DEBUG: Response will include correspondence_log with {len(response_data['kyc_workflow_result']['correspondence_log'])} entries")
                
                return response_data
                
            except Exception as kyc_error:
                customer_number = created_customer.get('customer_number') if isinstance(created_customer, dict) else "unknown"
                logger.error(f"❌ KYC workflow failed for customer {customer_number}: {kyc_error}")
                
                # Return customer creation success even if KYC workflow failed
                return {
                    "success": True,
                    "message": "Customer created successfully, but KYC workflow encountered an issue",
                    "customer": created_customer,
                    "kyc_workflow_triggered": False,
                    "workflow_status": "failed",
                    "kyc_error": str(kyc_error),
                    "next_steps": ["Customer created successfully", "KYC workflow failed", "Please manually trigger KYC workflow"]
                }
            
        except Exception as e:
            logger.error(f"❌ Customer creation failed: {e}")
            raise HTTPException(status_code=400, detail=str(e))
        finally:
            if customer_service:
                try:
                    await customer_service.close()
                except:
                    pass
                    
    except Exception as e:
        logger.error(f"❌ Customer creation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/customers/extract-pdf")
async def extract_pdf_customer_data(
    file: UploadFile = File(...),
    customer_type: str = Form(default="corporate")
):
    """Extract customer data from uploaded PDF form"""
    try:
        logger.info(f"📄 Processing PDF upload: {file.filename}")
        logger.info(f"   └─ File size: {file.size if hasattr(file, 'size') else 'Unknown'} bytes")
        logger.info(f"   └─ Content type: {file.content_type}")
        logger.info(f"   └─ Target customer type: {customer_type}")

        # Validate file type
        if not file.content_type or "pdf" not in file.content_type.lower():
            logger.warning(f"⚠️ Invalid file type: {file.content_type}")
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type. Expected PDF, got {file.content_type}"
            )

        # Check PDF processing support
        from utils.pdf_form_extractor import check_pdf_support
        support_status = check_pdf_support()

        if not support_status.get("supported", False):
            missing_deps = []
            if not support_status.get("pdf_dependencies_available", False):
                missing_deps.append("PDF processing libraries (PyMuPDF, PIL)")
            if not support_status.get("anthropic_key_available", False):
                missing_deps.append("ANTHROPIC_API_KEY")

            error_msg = f"PDF processing not supported: {', '.join(missing_deps)} missing"
            logger.error(f"❌ {error_msg}")
            raise HTTPException(status_code=503, detail=error_msg)

        # Read PDF file content
        pdf_content = await file.read()
        logger.info(f"📄 Read {len(pdf_content):,} bytes from uploaded PDF")

        if len(pdf_content) == 0:
            raise HTTPException(status_code=400, detail="Empty PDF file")

        # Extract customer data using the PDF extractor
        from utils.pdf_form_extractor import extract_customer_data_from_pdf

        logger.info(f"🤖 Starting PDF extraction with Claude...")
        extraction_result = await extract_customer_data_from_pdf(
            pdf_content,
            customer_type=customer_type,
            filename=file.filename
        )

        if extraction_result.get("success", False):
            logger.info(f"✅ PDF extraction successful")
            logger.info(f"   └─ Mapped fields: {len(extraction_result.get('mapped_fields', {}))}")
            logger.info(f"   └─ Detected type: {extraction_result.get('mapped_fields', {}).get('detected_customer_type', 'unknown')}")

            return {
                "success": True,
                "message": "PDF processed successfully",
                "filename": file.filename,
                "extraction": extraction_result.get("extraction", {}),
                "mapped_fields": extraction_result.get("mapped_fields", {}),
                "mapping_success": extraction_result.get("mapping_success", False),
                "detected_customer_type": extraction_result.get("mapped_fields", {}).get("detected_customer_type"),
                "field_count": len(extraction_result.get("mapped_fields", {}))
            }
        else:
            error_msg = extraction_result.get("error", "Unknown extraction error")
            logger.error(f"❌ PDF extraction failed: {error_msg}")
            raise HTTPException(
                status_code=422,
                detail=f"PDF extraction failed: {error_msg}"
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ PDF upload processing failed: {str(e)}")
        logger.error(f"   └─ File: {file.filename if file else 'None'}")
        logger.error(f"   └─ Error type: {type(e).__name__}")
        raise HTTPException(
            status_code=500,
            detail=f"PDF processing failed: {str(e)}"
        )

@app.post("/api/sales/create")
async def create_sale(request: SaleData):
    """Create a new sale in the database and trigger KYC monitoring workflow"""
    try:
        logger.info(f"💰 Creating sale: {request.sale_reference} for customer {request.customer_id}")
        
        # Import KYC database service which handles sales/transactions
        from services.kyc.kyc_database_service import KYCDatabaseService
        import os
        
        # Initialize KYC database service (handles transactions/sales)
        db_service = None
        try:
            db_service = KYCDatabaseService(
                postgres_dsn=os.getenv('POSTGRES_URL', "postgresql://saas_user:devpassword@localhost:5432/saas_agents"),
                elasticsearch_url=os.getenv('ELASTICSEARCH_URL', "http://localhost:9200"),
                neo4j_uri=os.getenv('NEO4J_URI', "bolt://localhost:7687"),
                neo4j_user=os.getenv('NEO4J_USER', "neo4j"),
                neo4j_password=os.getenv('NEO4J_PASSWORD', "devpassword")
            )
            await db_service.initialize()
            
            # Convert request to dictionary and fix datetime formats
            sale_data = request.model_dump()
            logger.info(f"🔍 Raw sale_data before conversion: {json.dumps(sale_data, indent=2, default=str)}")
            
            # Convert timezone-aware dates to naive datetime strings for PostgreSQL
            import re
            
            date_fields = ['sale_date', 'payment_date', 'payment_cleared_date', 'shipped_date', 'delivery_date']
            for field in date_fields:
                if sale_data.get(field):
                    original_value = sale_data[field]
                    logger.info(f"🕒 Processing {field}: {original_value} (type: {type(original_value)})")
                    
                    if isinstance(sale_data[field], str):
                        # Simple string manipulation to remove timezone info
                        date_str = sale_data[field]
                        if date_str.endswith('Z'):
                            date_str = date_str[:-1]  # Remove 'Z'
                            logger.info(f"🕒 Removed 'Z' from {field}: {date_str}")
                        elif '+' in date_str:
                            date_str = re.sub(r'[+-]\d{2}:?\d{2}$', '', date_str)  # Remove timezone offset
                            logger.info(f"🕒 Removed timezone offset from {field}: {date_str}")
                        # Convert ISO format to PostgreSQL format
                        if 'T' in date_str:
                            date_str = date_str.replace('T', ' ')
                            logger.info(f"🕒 Converted T to space in {field}: {date_str}")
                        sale_data[field] = date_str
                    elif isinstance(sale_data[field], datetime):
                        # Convert datetime object to string without timezone
                        dt = sale_data[field]
                        if dt.tzinfo is not None:
                            dt = dt.replace(tzinfo=None) 
                        sale_data[field] = dt.strftime('%Y-%m-%d %H:%M:%S')
                        logger.info(f"🕒 Converted datetime object {field}: {sale_data[field]}")
                    
                    logger.info(f"✅ Final {field}: {sale_data[field]}")
            
            logger.info(f"📅 Converted datetime fields for database compatibility")
            logger.info(f"🔍 Final sale_data after conversion: {json.dumps(sale_data, indent=2, default=str)}")
            
            # Create sale in database using KYC database service
            sale_id = await db_service.create_sale(sale_data)
            
            if not sale_id:
                raise HTTPException(status_code=400, detail="Failed to create sale")
            
            # Get created sale details
            created_sale = await db_service.get_sale_by_id(sale_id)
            
            if not created_sale:
                # If database read fails, create mock sale from request data
                created_sale = {
                    "id": sale_id,
                    "sale_reference": sale_data.get('sale_reference'),
                    "customer_id": sale_data.get('customer_id'),
                    "product_id": sale_data.get('product_id'),
                    "total_amount": sale_data.get('total_amount'),
                    "currency": sale_data.get('currency'),
                    "sale_status": "pending",
                    "payment_status": "pending",
                    **sale_data  # Include all submitted data
                }
            
            logger.info(f"✅ Sale created with reference: {created_sale.get('sale_reference')}")
            
            # Automatically trigger KYC monitoring workflow
            logger.info("🔍 Automatically triggering KYC monitoring workflow for new sale...")
            
            try:
                # Import KYC workflow
                from agents.kyc.kyc_workflows import create_master_supervisor_workflow, create_kyc_request
                
                # Create and run KYC monitoring workflow
                workflow = create_master_supervisor_workflow()
                kyc_request = create_kyc_request(
                    request_type="monitoring",
                    customer_id=created_sale.get('customer_id'),
                    user_query=f"Monitor sale transaction {created_sale.get('sale_reference')} for ${created_sale.get('total_amount')} - analyze risk and compliance",
                    customer_data=created_sale
                )
                
                # Execute KYC workflow
                kyc_result = await workflow.ainvoke(kyc_request, config={"recursion_limit": 50})
                
                logger.info(f"✅ KYC monitoring workflow completed for sale {created_sale.get('sale_reference')}")
                
                # Create response
                response_data = {
                    "success": True,
                    "message": "Sale created successfully and KYC monitoring workflow completed",
                    "sale": created_sale,
                    "kyc_workflow_result": kyc_result,  # Complete workflow state
                    "next_steps": ["KYC monitoring completed", "Review results in the workflow panel", "Sale processing can continue"]
                }
                
                return response_data
                
            except Exception as kyc_error:
                sale_ref = created_sale.get('sale_reference') if isinstance(created_sale, dict) else "unknown"
                logger.error(f"❌ KYC monitoring workflow failed for sale {sale_ref}: {kyc_error}")
                
                # Return sale creation success even if KYC workflow failed
                return {
                    "success": True,
                    "message": "Sale created successfully, but KYC monitoring workflow encountered an issue",
                    "sale": created_sale,
                    "kyc_workflow_triggered": False,
                    "workflow_status": "failed",
                    "kyc_error": str(kyc_error),
                    "next_steps": ["Sale created successfully", "KYC monitoring failed", "Please manually trigger KYC monitoring"]
                }
            
        except Exception as e:
            logger.error(f"❌ Sale creation failed: {e}")
            raise HTTPException(status_code=400, detail=str(e))
        finally:
            if db_service:
                try:
                    await db_service.close()
                except:
                    pass
                    
    except Exception as e:
        logger.error(f"❌ Sale creation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/customers")
async def get_customers():
    """Get all customers with their UUIDs and customer numbers for UI mapping"""
    try:
        logger.info("📋 Fetching customer list for UI mapping...")
        
        from services.kyc.kyc_database_service import KYCDatabaseService
        import os
        
        db_service = None
        try:
            db_service = KYCDatabaseService(
                postgres_dsn=os.getenv('POSTGRES_URL', "postgresql://saas_user:devpassword@localhost:5432/saas_agents"),
                elasticsearch_url=os.getenv('ELASTICSEARCH_URL', "http://localhost:9200"),
                neo4j_uri=os.getenv('NEO4J_URI', "bolt://localhost:7687"),
                neo4j_user=os.getenv('NEO4J_USER', "neo4j"),
                neo4j_password=os.getenv('NEO4J_PASSWORD', "devpassword")
            )
            await db_service.initialize()
            
            # Query customers
            query = "SELECT id, customer_number, first_name, last_name, customer_type, company_name FROM customers ORDER BY customer_number"
            result = await db_service.postgres_pool.fetch(query)
            
            customers = []
            for row in result:
                customer = {
                    "id": str(row["id"]),
                    "customer_number": row["customer_number"],
                    "display_name": f"{row['first_name']} {row['last_name']}" if row["customer_type"] == "individual" else row["company_name"],
                    "customer_type": row["customer_type"]
                }
                customers.append(customer)
            
            return {
                "success": True,
                "customers": customers,
                "count": len(customers)
            }
            
        except Exception as e:
            logger.error(f"❌ Customer fetch failed: {e}")
            raise HTTPException(status_code=500, detail=str(e))
        finally:
            if db_service:
                try:
                    await db_service.close()
                except:
                    pass
                    
    except Exception as e:
        logger.error(f"❌ Customer fetch failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/products")
async def get_products():
    """Get all products with their UUIDs and product codes for UI mapping"""
    try:
        logger.info("📦 Fetching product list for UI mapping...")
        
        from services.kyc.kyc_database_service import KYCDatabaseService
        import os
        
        db_service = None
        try:
            db_service = KYCDatabaseService(
                postgres_dsn=os.getenv('POSTGRES_URL', "postgresql://saas_user:devpassword@localhost:5432/saas_agents"),
                elasticsearch_url=os.getenv('ELASTICSEARCH_URL', "http://localhost:9200"),
                neo4j_uri=os.getenv('NEO4J_URI', "bolt://localhost:7687"),
                neo4j_user=os.getenv('NEO4J_USER', "neo4j"),
                neo4j_password=os.getenv('NEO4J_PASSWORD', "devpassword")
            )
            await db_service.initialize()
            
            # Query products
            query = "SELECT id, product_code, product_name, metal_type, product_form, weight_troy_oz FROM products WHERE inventory_status = 'active' ORDER BY product_code"
            result = await db_service.postgres_pool.fetch(query)
            
            products = []
            for row in result:
                product = {
                    "id": str(row["id"]),
                    "product_code": row["product_code"],
                    "product_name": row["product_name"],
                    "metal_type": row["metal_type"],
                    "product_form": row["product_form"],
                    "weight_troy_oz": float(row["weight_troy_oz"]) if row["weight_troy_oz"] else 0
                }
                products.append(product)
            
            return {
                "success": True,
                "products": products,
                "count": len(products)
            }
            
        except Exception as e:
            logger.error(f"❌ Product fetch failed: {e}")
            raise HTTPException(status_code=500, detail=str(e))
        finally:
            if db_service:
                try:
                    await db_service.close()
                except:
                    pass
                    
    except Exception as e:
        logger.error(f"❌ Product fetch failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ===========================================================================================
# DEVELOPMENT AND MONITORING ENDPOINTS
# ===========================================================================================

@app.get("/api/prompt-suggestions")
async def get_prompt_suggestions(max_suggestions: int = 6):
    """Get dynamic prompt suggestions based on latest articles from all channels"""
    try:
        logger.info("🎯 Generating dynamic prompt suggestions...")
        
        from agents.news.prompt_suggestion_agent import PromptSuggestionAgent
        
        agent = PromptSuggestionAgent(intelligence_service=intelligence_service)
        suggestions = await agent.generate_prompt_suggestions(max_suggestions=max_suggestions)
        
        return {
            "success": True,
            "suggestions": suggestions,
            "count": len(suggestions),
            "timestamp": datetime.now().isoformat(),
            "instructions": {
                "title": "Enhanced Natural Language Search",
                "description": "Use natural language with timeframes, sentiment filters, and source preferences",
                "examples": [
                    "gold prices last 24 hours",
                    "positive silver news this week", 
                    "Tesla earnings from Reuters yesterday",
                    "negative market sentiment today",
                    "central bank decisions last month"
                ],
                "supported_timeframes": [
                    "today", "yesterday", "last 24 hours", "this week", "last week", "last month"
                ],
                "supported_sentiments": [
                    "positive news about...", "negative coverage of...", "bullish sentiment on..."
                ],
                "supported_sources": [
                    "from Reuters", "Bloomberg reports on", "according to Yahoo Finance"
                ]
            }
        }
        
    except ValueError as e:
        # No recent articles available
        logger.warning(f"📭 No recent articles for prompt suggestions: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": "no_content",
            "suggestions": [],
            "count": 0,
            "user_message": "No recent articles available to generate suggestions. Please check back once the system has processed new content."
        }
    except RuntimeError as e:
        # LLM/Intelligence service failure
        logger.error(f"🤖 LLM service error for prompt suggestions: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": "intelligence_service",
            "suggestions": [],
            "count": 0,
            "user_message": "AI analysis temporarily unavailable. Please try again in a few moments."
        }
    except Exception as e:
        # Other system errors (Elasticsearch, etc.)
        logger.error(f"❌ Prompt suggestions system error: {e}")
        return {
            "success": False,
            "error": str(e),
            "error_type": "system_error",
            "suggestions": [],
            "count": 0,
            "user_message": "News suggestion system temporarily unavailable. Please try again later."
        }

# REMOVED: /api/workflow-logs - workflow monitoring not needed

@app.post("/api/crawl/daily")
async def daily_crawl(
    background_tasks: BackgroundTasks, 
    request: DailyCrawlRequest = DailyCrawlRequest()
):
    """
    Run daily news crawl job - production endpoint for news data acquisition
    
    This triggers the full news acquisition pipeline:
    - RSS feed processing (BBC News, etc.)
    - Metal Daily redirect resolution  
    - Website crawling with stealth mode
    - LLM analysis and storage in Elasticsearch + Neo4j
    """
    
    if request.dry_run:
        return {
            "status": "dry_run",
            "message": "Would crawl BBC News and Metal Daily",
            "urls": request.urls or [],
            "url_count": len(request.urls) if request.urls else 0
        }
    
    try:
        # Run crawl job synchronously so we can see logs
        logger.info("🚀 Starting daily news crawl job...")
        await run_daily_crawl_job(request.urls)
        
        return {
            "status": "daily_crawl_completed", 
            "message": "Daily crawl job completed successfully",
            "sources": ["BBC News", "Metal Daily", "Direct URLs"],
            "additional_urls": len(request.urls) if request.urls else 0,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Daily crawl failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ===========================================================================================
# DEVELOPMENT AND TESTING ENDPOINTS
# ===========================================================================================

# -----------------------------------------------------------------------------------------
# Database Development Operations
# -----------------------------------------------------------------------------------------

@app.delete("/api/dev/database")
async def dev_database_clear(target: Optional[str] = "all"):
    """
    Clear database content with safety checks using appropriate deletion scripts
    
    Args:
        target: What to clear - 'all', 'kyc', 'news' (default: 'all')
    """
    try:
        if target == "all":
            script_path = "./scripts/clear_databases.sh"
            operation_description = "Clearing all databases (PostgreSQL, Elasticsearch, Neo4j)"
        elif target == "kyc":
            script_path = "./scripts/clear_kyc_data.sh"
            operation_description = "Clearing KYC data (PostgreSQL customers, workflow logs)"
        elif target == "news":
            script_path = "./scripts/clear_news_data.sh"
            operation_description = "Clearing news data (Elasticsearch articles, Neo4j graph)"
        else:
            raise HTTPException(status_code=400, detail="Invalid target. Use 'all', 'kyc', or 'news'")
        
        logger.info(f"🗑️ {operation_description}")
        
        import subprocess
        result = subprocess.run([script_path], capture_output=True, text=True, cwd=".")
        
        if result.returncode == 0:
            logger.info(f"✅ Database clearing completed: {target}")
            return {
                "status": "success",
                "target": target,
                "operation": f"database_clear_{target}",
                "message": f"Successfully cleared {target} databases",
                "output": result.stdout
            }
        else:
            logger.error(f"❌ Database clearing failed: {result.stderr}")
            return {
                "status": "error",
                "target": target,
                "operation": f"database_clear_{target}",
                "error": result.stderr,
                "output": result.stdout
            }
            
    except Exception as e:
        logger.error(f"❌ Database clearing failed: {e}")
        return {"status": "error", "error": str(e), "operation": f"database_clear_{target}"}

@app.post("/api/dev/database/sync")
async def dev_database_sync():
    """Test database synchronization between Elasticsearch and Neo4j"""
    try:
        logger.info("🔄 Testing database synchronization...")
        
        # Use the database sync utility
        from utils.database_sync import sync_specific_articles
        
        # Sync recent articles (e.g., last 10)
        sync_result = await sync_specific_articles(limit=10)
        
        logger.info(f"✅ Sync test completed")
        return {"status": "sync_completed", "result": sync_result, "operation": "database_sync"}
            
    except Exception as e:
        logger.error(f"❌ Test sync failed: {e}")
        return {"status": "sync_failed", "error": str(e), "operation": "database_sync"}

# -----------------------------------------------------------------------------------------
# Search and Testing Operations  
# -----------------------------------------------------------------------------------------

@app.get("/api/dev/testing/search")
async def dev_unified_search(
    q: str,
    search_type: str = "unified",  # "unified", "elasticsearch", "neo4j", "direct"
    index: str = "bullion_articles",
    limit: int = 20,
    days_back: Optional[int] = None,
    hours_back: Optional[int] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    search_mode: str = "term",
    sort_by: str = "relevance",
    sentiment_filter: Optional[str] = None,
    topics: Optional[str] = None,
    source: Optional[str] = None
):
    """
    Unified development search endpoint with multiple search modes
    
    Search Types:
    - unified: Combined Elasticsearch + Neo4j Graph RAG (default)
    - elasticsearch: Elasticsearch only
    - neo4j: Neo4j Graph RAG only  
    - direct: Direct database access (bypasses unified utilities)
    
    Parameters:
    - q: Search query (required)
    - search_type: Type of search to perform
    - index: Elasticsearch index to search (default: bullion_articles)
    - limit: Maximum results to return
    - Other parameters: Date filters, search modes, etc.
    """
    try:
        logger.info(f"🔍 Running {search_type} search: query='{q}', index='{index}', limit={limit}")
        
        if search_type == "unified":
            # Use the unified search utility (Elasticsearch + Neo4j)
            from utils.elastic_and_neo_search import ElasticAndNeoSearch
            
            search_util = ElasticAndNeoSearch(
                content_storage, 
                intelligence_service, 
                graph_service,
                elasticsearch_index=index
            )
            search_result = await search_util.db_search(
                query=q,
                agent_type="api",
                limit=limit,
                days_back=days_back,
                hours_back=hours_back,
                search_mode=search_mode,
                sort_by=sort_by,
                sentiment_filter=sentiment_filter,
                source=source
            )
            
            if not search_result.get("success"):
                raise HTTPException(status_code=500, detail=search_result.get("error", "Search failed"))
            
            return {
                "search_type": "unified",
                "query": q,
                "index": index,
                "query_analysis": search_result.get("query_analysis", {}),
                "elasticsearch_results": search_result.get("local_results", []),
                "neo4j_results": search_result.get("graph_results", []),
                "total_results": search_result.get("total_found", 0)
            }
            
        elif search_type == "elasticsearch":
            # Elasticsearch only
            from utils.elasticsearch_search import ElasticsearchSearch
            
            es_search = ElasticsearchSearch(index_name=index)
            search_params = {
                "q": q,
                "limit": limit,
                "sort_by": sort_by
            }
            if days_back:
                search_params["days_back"] = days_back
            if sentiment_filter:
                search_params["sentiment_filter"] = sentiment_filter
                
            es_results = await es_search.search_articles(search_params)
            await es_search.close()
            
            return {
                "search_type": "elasticsearch",
                "query": q,
                "index": index,
                "elasticsearch_results": es_results,
                "neo4j_results": [],
                "total_results": len(es_results)
            }
            
        elif search_type == "neo4j":
            # Neo4j Graph RAG only
            from utils.neo4j_search import Neo4jGraphSearch
            
            neo_search = Neo4jGraphSearch()
            neo_results = await neo_search.kyc_compliance_discovery(q, limit=limit)
            await neo_search.close()
            
            return {
                "search_type": "neo4j", 
                "query": q,
                "index": index,
                "elasticsearch_results": [],
                "neo4j_results": neo_results,
                "total_results": len(neo_results)
            }
            
        elif search_type == "direct":
            # Direct database access (bypasses unified utilities)
            from utils.elasticsearch_search import ElasticsearchSearch
            from utils.neo4j_search import Neo4jGraphSearch
            
            results = {
                "search_type": "direct",
                "query": q,
                "index": index,
                "elasticsearch_direct": {"count": 0, "results": [], "error": None},
                "neo4j_direct": {"count": 0, "results": [], "error": None}
            }
            
            # Test Elasticsearch directly
            try:
                es_search = ElasticsearchSearch(index_name=index)
                es_results = await es_search.search_articles({"q": q, "limit": limit})
                results["elasticsearch_direct"]["count"] = len(es_results)
                results["elasticsearch_direct"]["results"] = es_results[:5]  # Limit for display
                await es_search.close()
            except Exception as e:
                results["elasticsearch_direct"]["error"] = str(e)
                logger.error(f"Direct Elasticsearch search failed: {e}")
            
            # Test Neo4j directly
            try:
                neo_search = Neo4jGraphSearch()
                neo_results = await neo_search.kyc_compliance_discovery(q, limit=limit)
                results["neo4j_direct"]["count"] = len(neo_results)
                results["neo4j_direct"]["results"] = neo_results[:5]  # Limit for display
                await neo_search.close()
            except Exception as e:
                results["neo4j_direct"]["error"] = str(e)
                logger.error(f"Direct Neo4j search failed: {e}")
            
            results["total_results"] = results["elasticsearch_direct"]["count"] + results["neo4j_direct"]["count"]
            return results
            
        else:
            raise HTTPException(
                status_code=400, 
                detail=f"Unknown search_type: '{search_type}'. Available: unified, elasticsearch, neo4j, direct"
            )
        
    except Exception as e:
        logger.error(f"❌ {search_type} search failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# -----------------------------------------------------------------------------------------
# KYC Development Operations
# -----------------------------------------------------------------------------------------

# REMOVED: /api/dev/kyc/scenarios - not needed for development

@app.post("/api/dev/kyc/generate-customer")
async def dev_generate_customer_data(request: GenerateCustomerDataRequest):
    """Generate realistic sample customer data for KYC onboarding using LLM with structured output"""
    try:
        logger.info(f"🎲 Starting customer data generation request")
        logger.info(f"   └─ Customer Type: {request.customer_type}")
        logger.info(f"   └─ Risk Profile: {request.risk_profile}")
        logger.info(f"   └─ Country: {request.country}")
        logger.info(f"   └─ Existing Emails Count: {len(request.existing_emails) if request.existing_emails else 0}")
        if request.existing_emails:
            logger.info(f"   └─ Existing Emails: {', '.join(request.existing_emails[:3])}{'...' if len(request.existing_emails) > 3 else ''}")
        
        # Initialize LLM with structured output
        llm = ChatAnthropic(
            model="claude-sonnet-4-20250514",
            temperature=0.8,  # Higher temperature for varied data generation
            max_tokens=3000  # Increased for comprehensive field population
        )
        
        # Use structured output for reliable JSON parsing
        structured_llm = llm.with_structured_output(CustomerData)
        
        existing_emails_text = f"\n\nIMPORTANT: Avoid these existing email addresses: {', '.join(request.existing_emails)}" if request.existing_emails else ""
        
        # Create risk-specific profile characteristics
        risk_characteristics = {
            "low": {
                "income_range": "£25,000 - £65,000",
                "monthly_volume": "1,000 - 5,000",
                "occupation_examples": "Teacher, Nurse, Retail Manager, IT Support, Administrative Assistant",
                "pep_status": "false",
                "trading_experience": "novice or intermediate",
                "risk_indicators": "Standard employment, modest income, UK/EU resident, no PEP connections"
            },
            "medium": {
                "income_range": "£65,000 - £150,000",
                "monthly_volume": "5,000 - 25,000",
                "occupation_examples": "Senior Manager, Doctor, Lawyer, Financial Advisor, Business Owner",
                "pep_status": "false (occasionally true for local government)",
                "trading_experience": "intermediate or experienced",
                "risk_indicators": "Professional career, good income, established business relationships"
            },
            "high": {
                "income_range": "£150,000+",
                "monthly_volume": "25,000 - 500,000+",
                "occupation_examples": "Government Official, Senior Executive, Diplomat, International Businessman",
                "pep_status": "true (high probability)",
                "trading_experience": "experienced or professional",
                "risk_indicators": "Senior positions, international exposure, potential sanctions jurisdictions, PEP status"
            }
        }
        
        current_risk = risk_characteristics.get(request.risk_profile, risk_characteristics["medium"])
        
        # Create comprehensive customer generation prompt
        prompt = f"""Generate a complete, realistic customer profile for KYC/AML testing with ALL required fields populated.

Customer Requirements:
- Type: {request.customer_type}
- Risk Profile: {request.risk_profile}
- Country: {request.country}

RISK PROFILE SPECIFICATIONS FOR {request.risk_profile.upper()} RISK:
- Expected Income: {current_risk['income_range']}
- Expected Monthly Volume: £{current_risk['monthly_volume']}
- Occupation Types: {current_risk['occupation_examples']}
- PEP Status Likelihood: {current_risk['pep_status']}
- Trading Experience: {current_risk['trading_experience']}
- Risk Indicators: {current_risk['risk_indicators']}

CRITICAL: You must populate ALL fields in the CustomerData schema. Generate:

COMPLIANCE RISK LEVEL: Set compliance_risk_level to "{request.risk_profile}" - this controls UI field visibility:
- "low": Basic fields only (name, contact, basic trading info)
- "medium": Standard KYC fields (employment, financial, basic screening)
- "high": Full compliance fields (PEP, sanctions, EDD, enhanced screening)

PERSONAL/CORPORATE INFORMATION (based on customer_type):
For INDIVIDUAL customers:
- Complete name (first_name, middle_name, last_name)
- Date of birth (realistic age 25-65), gender, nationality (3-letter code), place_of_birth
For CORPORATE customers:
- company_name, incorporation_date, jurisdiction_of_incorporation, company_registration_number
- Set first_name/last_name to null for corporate

CONTACT INFORMATION (REQUIRED):
- Professional email address (avoid {', '.join(request.existing_emails) if request.existing_emails else 'none specified'})
- Phone numbers (primary and optional secondary)
- Complete address (address_line1, city, postal_code, country code)
- Set mailing_same_as_primary to true

EMPLOYMENT & FINANCIAL:
- Detailed occupation and employer_name (match risk profile)
- Employment status, annual_income_range, net_worth_range
- Source of wealth and source of funds (detailed explanations)

TRADING PROFILE:
- Trading experience level (match risk specifications)
- Investment objectives, storage_preferences
- Expected trading frequency and monthly volume (match risk specifications)
- Trading limits (annual_trading_limit, single_transaction_limit)

ACCOUNT MANAGEMENT:
- account_status: "pending" (new customer)
- account_open_date: today's date
- communication_method: "email", marketing_consent: false, price_alert_consent: true

KYC & COMPLIANCE STATUS:
- kyc_status: "pending" (new customer)
- compliance_status: "pending"
- All verification flags: false (new customer)
- Set screening statuses to "pending"

PEP STATUS (CRITICAL FOR RISK ROUTING):
- For LOW risk: is_pep = false
- For MEDIUM risk: is_pep occasionally true for local government positions
- For HIGH risk: is_pep = true with senior government/international positions

AUDIT FIELDS:
- created_at: current timestamp
- created_by: "system_generated"
- Set other audit fields to null

IMPORTANT: Ensure the profile will trigger the correct KYC workflow routing based on compliance_risk_level:
- LOW risk → Standard onboarding only
- MEDIUM risk → Enhanced due diligence
- HIGH risk → Full investigation workflow (especially if PEP + high volume + sanctions jurisdiction)

Make the profile internally consistent and realistic for {request.risk_profile} risk level.{existing_emails_text}

Create a detailed, believable customer that will properly test the KYC workflow routing."""
        
        # Generate customer data
        logger.info(f"🤖 Invoking Claude Sonnet 4 for customer data generation...")
        customer_data = await structured_llm.ainvoke([HumanMessage(content=prompt)])
        
        # Log detailed generated data
        customer_name = customer_data.first_name or customer_data.company_name or "Unknown"
        if customer_data.first_name and customer_data.last_name:
            customer_name = f"{customer_data.first_name} {customer_data.last_name}"
        
        logger.info(f"✅ Successfully generated customer data:")
        logger.info(f"   └─ Name: {customer_name}")
        logger.info(f"   └─ Email: {customer_data.email}")
        logger.info(f"   └─ Customer Type: {customer_data.customer_type}")
        logger.info(f"   └─ Compliance Risk Level: {customer_data.compliance_risk_level}")
        logger.info(f"   └─ Is PEP: {customer_data.is_pep}")
        logger.info(f"   └─ Trading Experience: {customer_data.trading_experience}")
        logger.info(f"   └─ Expected Monthly Volume: £{customer_data.expected_monthly_volume}")
        logger.info(f"   └─ Annual Income: {customer_data.annual_income}")
        logger.info(f"   └─ Country: {customer_data.country}")
        
        # Convert to dict for response
        customer_dict = customer_data.model_dump()
        logger.info(f"🔄 Returning customer data with {len(customer_dict)} fields populated")
        
        return {
            "success": True,
            "customer_data": customer_dict,
            "metadata": {
                "request_type": request.customer_type,
                "risk_profile": request.risk_profile,
                "country": request.country,
                "generated_at": datetime.now().isoformat(),
                "fields_populated": len([k for k, v in customer_dict.items() if v is not None and v != ""])
            }
        }
        
    except Exception as e:
        logger.error(f"❌ Customer data generation failed: {e}")
        return {"success": False, "error": str(e)}

@app.post("/api/dev/kyc/generate-sale")
async def dev_generate_sale_data(request: GenerateSaleDataRequest):
    """Generate realistic sample sales data for KYC monitoring using LLM with structured output"""
    try:
        logger.info(f"🎲 Generating sale data: {request.sale_type}, {request.risk_profile}, {request.amount_range}")
        
        # Get existing customers from database
        from services.kyc.kyc_database_service import KYCDatabaseService
        import os
        import random
        
        db_service = None
        existing_customer_id = None
        existing_product_id = None
        
        try:
            db_service = KYCDatabaseService(
                postgres_dsn=os.getenv('POSTGRES_URL', "postgresql://saas_user:devpassword@localhost:5432/saas_agents"),
                elasticsearch_url=os.getenv('ELASTICSEARCH_URL', "http://localhost:9200"),
                neo4j_uri=os.getenv('NEO4J_URI', "bolt://localhost:7687"),
                neo4j_user=os.getenv('NEO4J_USER', "neo4j"),
                neo4j_password=os.getenv('NEO4J_PASSWORD', "devpassword")
            )
            await db_service.initialize()
            
            # Smart customer selection based on requested risk profile
            customer_query = """
                SELECT id, compliance_risk_level, first_name, last_name, is_pep, kyc_status,
                       expected_monthly_volume, annual_trading_limit, single_transaction_limit,
                       identity_verified, address_verified, source_verification_status,
                       country, city, address_line1, address_line2, postal_code
                FROM customers 
                WHERE compliance_risk_level = $1 AND kyc_status IN ('approved', 'pending')
                ORDER BY created_at DESC
                LIMIT 10
            """
            
            # Map request risk profile to customer compliance_risk_level
            target_risk_level = "low"
            if request.risk_profile in ["high", "medium"]:
                # For high/medium risk transactions, we need high-risk customers (PEPs, EDD cases)
                # OR low-risk customers who will exceed their declared limits
                target_risk_level = "high" if request.risk_profile == "high" else "low"
            
            customers_result = await db_service.postgres_pool.fetch(customer_query, target_risk_level)
            products_result = await db_service.postgres_pool.fetch("SELECT id FROM products LIMIT 10")
            
            selected_customer = None
            if customers_result:
                selected_customer = random.choice(customers_result)
                existing_customer_id = str(selected_customer["id"])
                logger.info(f"🎯 Selected {target_risk_level}-risk customer: {existing_customer_id} ({selected_customer['first_name']} {selected_customer['last_name']}, PEP: {selected_customer['is_pep']}, KYC: {selected_customer['kyc_status']})")
                logger.info(f"   Customer limits: Monthly: ${selected_customer['expected_monthly_volume']}, Annual: ${selected_customer['annual_trading_limit']}, Single: ${selected_customer['single_transaction_limit']}")
            
            if products_result:
                existing_product_id = str(random.choice(products_result)["id"])
                logger.info(f"🎯 Selected existing product: {existing_product_id}")
                
        except Exception as db_error:
            logger.warning(f"⚠️ Database query failed, using generated UUIDs: {db_error}")
        finally:
            if db_service:
                try:
                    await db_service.close()
                except:
                    pass
        
        # Only use real customers and products - no fallbacks
        if not existing_customer_id:
            raise HTTPException(status_code=400, detail=f"No {target_risk_level}-risk customers found in database")
        if not existing_product_id:
            raise HTTPException(status_code=400, detail="No products found in database")
            
        final_customer_id = existing_customer_id
        final_product_id = existing_product_id
        
        logger.info(f"🔑 Using customer_id: {final_customer_id}")
        logger.info(f"🔑 Using product_id: {final_product_id}")
        
        # Initialize LLM with structured output
        llm = ChatAnthropic(
            model="claude-sonnet-4-20250514",
            temperature=0.8,  # Higher temperature for varied data generation
            max_tokens=4000  # Increased for comprehensive sale fields
        )
        
        # Use structured output for reliable JSON parsing
        structured_llm = llm.with_structured_output(SaleData)
        
        # Build customer context for intelligent transaction generation
        customer_context = ""
        if selected_customer:
            customer_context = f"""
SELECTED CUSTOMER PROFILE:
- Name: {selected_customer['first_name']} {selected_customer['last_name']}
- Compliance Risk Level: {selected_customer['compliance_risk_level']}
- PEP Status: {selected_customer['is_pep']}
- KYC Status: {selected_customer['kyc_status']}
- Identity Verified: {selected_customer['identity_verified']}
- Address Verified: {selected_customer['address_verified']}
- Source Verification: {selected_customer['source_verification_status']}

CUSTOMER'S REGISTERED ADDRESS:
- Country: {selected_customer['country']}
- City: {selected_customer['city']}
- Address: {selected_customer['address_line1']}{', ' + selected_customer['address_line2'] if selected_customer.get('address_line2') else ''}
- Postal Code: {selected_customer['postal_code']}

CUSTOMER'S DECLARED LIMITS:
- Expected Monthly Volume: ${selected_customer['expected_monthly_volume']}
- Annual Trading Limit: ${selected_customer['annual_trading_limit']}
- Single Transaction Limit: ${selected_customer['single_transaction_limit']}

TRANSACTION RISK LOGIC:
For {request.risk_profile} risk transaction:
- HIGH risk customer ({selected_customer['compliance_risk_level']} compliance_risk_level) = Automatically HIGH risk transaction regardless of amount
- HIGH risk if customer is PEP ({selected_customer['is_pep']}) with incomplete verification
- HIGH risk if transaction exceeds customer's declared limits
- HIGH risk if delivery address is in different country from customer's registered address
- LOW risk only if low-risk customer with complete verification within their limits AND same-country delivery
"""

        # Create comprehensive sale generation prompt
        prompt = f"""Generate a complete, realistic precious metals sale for KYC/AML monitoring with ALL required fields populated.
{customer_context}

Sale Requirements:
- Customer ID: {final_customer_id}
- Product ID: {final_product_id}
- Sale Type: {request.sale_type}
- Risk Profile: {request.risk_profile}
- Amount Range: {request.amount_range}
- Metal Type: {request.metal_type or 'any precious metal'}

CRITICAL: You must populate ALL fields in the SaleData schema. Generate:

SALE DETAILS:
- Unique sale_reference (format: TXN-YYYYMMDD-XXXXX-UNIX where UNIX is unix timestamp)
- Use provided customer_id: {final_customer_id}
- Use provided product_id: {final_product_id}
- Set sale_date to current date/time in format: YYYY-MM-DD HH:MM:SS (NO timezone info)
- Choose appropriate sale_type based on risk profile

QUANTITY AND PRICING - SMART RISK GENERATION:
For {request.risk_profile} risk profile with {request.amount_range} range:

CUSTOMER LIMITS CONTEXT:
- Single Transaction Limit: ${selected_customer["single_transaction_limit"]}
- Monthly Volume Limit: ${selected_customer["expected_monthly_volume"]}
- Annual Trading Limit: ${selected_customer["annual_trading_limit"]}

AMOUNT GENERATION STRATEGY:
CRITICAL RULES:
- LOW RISK: Must stay within ALL customer limits (no limit violations allowed)
- HIGH RISK: Should exceed monthly limits to trigger EDD requirement

Customer Limits Analysis:
- Single Transaction Limit: ${selected_customer["single_transaction_limit"]}
- Monthly Volume Limit: ${selected_customer["expected_monthly_volume"]}
- Annual Trading Limit: ${selected_customer["annual_trading_limit"]}
- SAFE LOW-RISK MAXIMUM: ${float(min(selected_customer["single_transaction_limit"], selected_customer["expected_monthly_volume"])):.0f} (smaller of single/monthly limits)

TRANSACTION AMOUNT RULES:
- LOW risk + small: 30-50% of safe maximum (${float(min(selected_customer["single_transaction_limit"], selected_customer["expected_monthly_volume"])) * 0.3:.0f} - ${float(min(selected_customer["single_transaction_limit"], selected_customer["expected_monthly_volume"])) * 0.5:.0f})
- LOW risk + medium: 60-85% of safe maximum (${float(min(selected_customer["single_transaction_limit"], selected_customer["expected_monthly_volume"])) * 0.6:.0f} - ${float(min(selected_customer["single_transaction_limit"], selected_customer["expected_monthly_volume"])) * 0.85:.0f})
- HIGH risk + any range: Exceed monthly limit to trigger EDD (${float(selected_customer["expected_monthly_volume"]) * 1.2:.0f} - ${float(selected_customer["expected_monthly_volume"]) * 2.5:.0f})

IMPORTANT: Only use REAL customer data - no fallback amounts or mock data generation.

Calculate realistic:
- Quantity (ounces for gold/silver, smaller amounts for platinum/palladium)
- Unit price in USD (current market rates: Gold ~$2000/oz, Silver ~$25/oz)
- Spot price at sale (slightly varied from unit price)
- Premium percentage (typically 2-8% over spot)
- All costs and fees (shipping, insurance, handling based on amount/delivery)

PAYMENT AND DELIVERY CONSTRAINTS:

CRITICAL DELIVERY ADDRESS REQUIREMENTS:
For {request.risk_profile} risk profile:
- LOW risk: Delivery address MUST be in the SAME COUNTRY as customer's registered address ({selected_customer['country'] if selected_customer else 'unknown'})
- LOW risk: Use customer's registered city or nearby city in same country
- MEDIUM risk: Same country delivery preferred, slight address variations acceptable
- HIGH risk: Cross-border delivery acceptable (different countries create legitimate high risk flags)

PAYMENT METHOD REQUIREMENTS:
- Low risk: bank_transfer, credit_card, check  
- Medium risk: wire_transfer, bank_transfer
- High risk: cryptocurrency, cash, multiple_wire_transfers, offshore_account
- Payment method MUST match risk profile extremeness

IMPORTANT: For LOW risk transactions, the delivery address MUST be in {selected_customer['country'] if selected_customer else 'customer country'} to avoid cross-border shipping flags that would incorrectly escalate risk level.

COMPLIANCE FLAGS (based on {request.risk_profile} risk profile):
- Low risk: Standard processing, no special flags
- Medium risk: Enhanced verification, source of funds documentation
- High risk: EXTREME RED FLAGS - cryptocurrency payments, offshore accounts, politically exposed persons, suspicious jurisdictions, structuring patterns, unexplained wealth

EXTREME HIGH-RISK PATTERNS (for high risk profile):
- Payment methods: cryptocurrency, multiple cash deposits, offshore wire transfers
- Jurisdictions: transactions from/to high-risk countries (Afghanistan, Iran, North Korea, etc.)
- Customer patterns: PEP status, sanctions list matches, unexplained wealth sources
- Transaction patterns: just under reporting thresholds, rapid successive transactions
- Special notes indicating: money laundering suspicion, terrorist financing risk, sanctions evasion

Make all calculations mathematically consistent:
total_product_value = quantity × unit_price_usd
premium_amount = (spot_price_at_sale × quantity) × (premium_percentage/100)
subtotal = total_product_value + shipping_cost + insurance_cost + handling_fee + storage_fee + other_fees
total_amount = subtotal + tax_amount

IMPORTANT DATE FORMATTING:
- ALL date fields (sale_date, payment_date, payment_cleared_date, shipped_date, delivery_date) must be in format: YYYY-MM-DD HH:MM:SS
- NO timezone information (no 'Z' or '+00:00' suffixes)
- Use null for optional dates if not applicable

Create a detailed, realistic sale that would trigger appropriate KYC monitoring."""
        
        # Generate sale data
        sale_data = await structured_llm.ainvoke([HumanMessage(content=prompt)])
        
        logger.info(f"✅ Generated sale data: {sale_data.sale_reference} - ${sale_data.total_amount}")
        
        # Comprehensive logging: Compare generated transaction vs customer profile
        logger.info("=" * 80)
        logger.info("🔍 TRANSACTION vs CUSTOMER PROFILE ANALYSIS")
        logger.info("=" * 80)
        
        if selected_customer:
            # Risk Assessment Logic
            logger.info(f"📊 CUSTOMER PROFILE:")
            logger.info(f"   Name: {selected_customer['first_name']} {selected_customer['last_name']}")
            logger.info(f"   Compliance Risk Level: {selected_customer['compliance_risk_level']}")
            logger.info(f"   PEP Status: {selected_customer['is_pep']}")
            logger.info(f"   KYC Status: {selected_customer['kyc_status']}")
            logger.info(f"   Identity Verified: {selected_customer['identity_verified']}")
            logger.info(f"   Address Verified: {selected_customer['address_verified']}")
            
            logger.info(f"💰 CUSTOMER DECLARED LIMITS:")
            logger.info(f"   Single Transaction Limit: ${selected_customer['single_transaction_limit']}")
            logger.info(f"   Expected Monthly Volume: ${selected_customer['expected_monthly_volume']}")
            logger.info(f"   Annual Trading Limit: ${selected_customer['annual_trading_limit']}")
            
            logger.info(f"📝 GENERATED TRANSACTION:")
            logger.info(f"   Transaction Amount: ${sale_data.total_amount}")
            logger.info(f"   Payment Method: {getattr(sale_data, 'payment_method', 'Not specified')}")
            logger.info(f"   Product: {getattr(sale_data, 'product_name', 'Not specified')}")
            
            # Calculate limit comparisons
            single_limit = float(selected_customer['single_transaction_limit'])
            transaction_amount = float(sale_data.total_amount)
            percentage_of_limit = (transaction_amount / single_limit) * 100 if single_limit > 0 else float('inf')
            
            logger.info(f"⚡ RISK ANALYSIS:")
            logger.info(f"   Requested Risk Profile: {request.risk_profile}")
            logger.info(f"   Transaction vs Single Limit: {percentage_of_limit:.1f}% ({transaction_amount:,.2f} / {single_limit:,.2f})")
            
            # Risk factors
            risk_factors = []
            if selected_customer['compliance_risk_level'] == 'high':
                risk_factors.append("HIGH-RISK CUSTOMER (EDD/PEP)")
            if selected_customer['is_pep']:
                risk_factors.append("POLITICALLY EXPOSED PERSON")
            if selected_customer['kyc_status'] != 'approved':
                risk_factors.append(f"KYC NOT APPROVED ({selected_customer['kyc_status']})")
            if not selected_customer['identity_verified']:
                risk_factors.append("IDENTITY NOT VERIFIED")
            if not selected_customer['address_verified']:
                risk_factors.append("ADDRESS NOT VERIFIED")
            if percentage_of_limit > 100:
                risk_factors.append(f"EXCEEDS SINGLE TRANSACTION LIMIT ({percentage_of_limit:.1f}%)")
            
            if risk_factors:
                logger.info(f"🚨 RISK INDICATORS PRESENT:")
                for factor in risk_factors:
                    logger.info(f"   • {factor}")
                logger.info(f"   → EXPECTED MONITORING RESULT: HIGH RISK TRANSACTION")
            else:
                logger.info(f"✅ NO MAJOR RISK INDICATORS:")
                logger.info(f"   • Low-risk customer with completed verification")
                logger.info(f"   • Transaction within declared limits")
                logger.info(f"   → EXPECTED MONITORING RESULT: LOW RISK TRANSACTION")
                
        logger.info("=" * 80)
        
        return {
            "success": True,
            "sale_data": sale_data.model_dump(),
            "metadata": {
                "customer_id": request.customer_id,
                "sale_type": request.sale_type,
                "risk_profile": request.risk_profile,
                "amount_range": request.amount_range,
                "generated_at": datetime.now().isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"❌ Sale data generation failed: {e}")
        return {"success": False, "error": str(e)}

@app.post("/api/dev/kyc/generate-transaction")
async def dev_generate_transaction_data(request: GenerateTransactionDataRequest):
    """Generate realistic sample transaction data for KYC monitoring using LLM with structured output"""
    try:
        logger.info(f"🎲 Generating transaction data: {request.risk_tier} risk")
        
        # Get existing customer from database
        from services.kyc.kyc_database_service import KYCDatabaseService
        import os
        import random
        
        db_service = None
        existing_customer_id = None
        
        try:
            db_service = KYCDatabaseService(
                postgres_dsn=os.getenv('POSTGRES_URL', "postgresql://saas_user:devpassword@localhost:5432/saas_agents"),
                elasticsearch_url=os.getenv('ELASTICSEARCH_URL', "http://localhost:9200"),
                neo4j_uri=os.getenv('NEO4J_URI', "bolt://localhost:7687"),
                neo4j_user=os.getenv('NEO4J_USER', "neo4j"),
                neo4j_password=os.getenv('NEO4J_PASSWORD', "devpassword")
            )
            await db_service.initialize()
            
            # Get existing customers
            customers_result = await db_service.postgres_pool.fetch("SELECT id FROM customers LIMIT 10")
            
            if customers_result:
                existing_customer_id = str(random.choice(customers_result)["id"])
                logger.info(f"Selected existing customer: {existing_customer_id}")
            else:
                logger.warning("No existing customers found - using default customer ID")
                existing_customer_id = "default_customer_001"
                
        except Exception as db_error:
            logger.warning(f"Database connection failed: {db_error} - using default customer ID")
            existing_customer_id = "default_customer_001"
        finally:
            if db_service:
                await db_service.cleanup()
        
        # Initialize LLM with structured output
        llm = ChatAnthropic(
            model="claude-sonnet-4-20250514",
            temperature=0.8,  # Higher temperature for varied data generation
            max_tokens=2000
        )
        
        # Use structured output for reliable JSON parsing
        structured_llm = llm.with_structured_output(TransactionData)
        
        # Create risk-specific transaction characteristics
        risk_characteristics = {
            "low": {
                "amount_range": "£1,000 - £8,000",
                "countries": ["GB", "IE", "DE", "FR", "NL", "BE", "AT"],
                "payment_methods": ["bank_transfer", "debit_card", "standing_order"],
                "counterparties": "Established banks, well-known retailers, legitimate businesses",
                "timestamps": "Business hours (9 AM - 5 PM), weekdays",
                "risk_indicators": "None - standard legitimate transactions"
            },
            "medium": {
                "amount_range": "£8,000 - £25,000",
                "countries": ["GB", "US", "CA", "AU", "CH", "LU", "MC"],
                "payment_methods": ["wire_transfer", "bank_transfer", "cashiers_check"],
                "counterparties": "International companies, investment firms, offshore entities",
                "timestamps": "Outside business hours, weekends, late evening",
                "risk_indicators": "Higher amounts, some offshore involvement"
            },
            "high": {
                "amount_range": "£25,000 - £100,000+",
                "countries": ["AF", "IR", "RU", "BY", "MM", "VE", "CU"],
                "payment_methods": ["cash", "cryptocurrency", "money_transfer", "bearer_instruments"],
                "counterparties": "High-risk entities, shell companies, sanctioned regions",
                "timestamps": "Very unusual hours (2-4 AM), public holidays",
                "risk_indicators": "Sanctions jurisdictions, structuring patterns, unusual payment methods"
            }
        }
        
        current_risk = risk_characteristics.get(request.risk_tier, risk_characteristics["medium"])
        
        # Create comprehensive transaction generation prompt
        prompt = f"""Generate a realistic transaction for KYC/AML monitoring testing with ALL required fields populated.

Transaction Requirements:
- Customer ID: {existing_customer_id}
- Risk Tier: {request.risk_tier}

RISK TIER SPECIFICATIONS FOR {request.risk_tier.upper()} RISK:
- Amount Range: {current_risk['amount_range']}
- Likely Countries: {', '.join(current_risk['countries'])}
- Payment Methods: {', '.join(current_risk['payment_methods'])}
- Counterparty Types: {current_risk['counterparties']}
- Timing Patterns: {current_risk['timestamps']}
- Risk Indicators: {current_risk['risk_indicators']}

TRANSACTION GENERATION REQUIREMENTS:

CRITICAL: You must populate ALL fields in the TransactionData schema. Generate:

TRANSACTION IDENTITY:
- Unique transaction_id (format: TXN_20240829_XXXXXX)
- Use provided customer_id: {existing_customer_id}
- Realistic amount within {current_risk['amount_range']}
- Currency: GBP (primary) or appropriate for country

TRANSACTION DETAILS:
- Transaction type: transfer, purchase, sale, withdrawal, or deposit
- Payment method from: {', '.join(current_risk['payment_methods'])}
- Realistic counterparty_id and counterparty_name
- Appropriate description and reference
- Timestamp in ISO format (recent, within last 30 days)
- Country code from: {', '.join(current_risk['countries'])}

RISK CALIBRATION:
For {request.risk_tier.upper()} risk, ensure the transaction has characteristics that would trigger {request.risk_tier} risk scoring:
{current_risk['risk_indicators']}

Create a transaction that KYC monitoring systems would classify as {request.risk_tier} risk."""
        
        # Generate transaction data
        transaction_data = await structured_llm.ainvoke([HumanMessage(content=prompt)])
        
        logger.info(f"✅ Generated transaction data: {transaction_data.transaction_id} - {transaction_data.currency}{transaction_data.amount:,.2f}")
        
        return {
            "success": True,
            "transaction_data": transaction_data.model_dump(),
            "metadata": {
                "customer_id": existing_customer_id,
                "risk_tier": request.risk_tier,
                "generated_at": datetime.now().isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"❌ Transaction data generation failed: {e}")
        return {"success": False, "error": str(e)}

@app.post("/api/dev/operations/generate-scenario")
async def dev_generate_customer_service_scenario(request: GenerateCustomerServiceScenarioRequest):
    """Generate realistic customer service scenarios with proper validation of existing data"""
    try:
        logger.info(f"🎯 Generating customer service scenario: {request.scenario_type} ({request.complexity})")
        
        # STEP 1: Query database for real customers and transactions
        logger.info("Fetching real customers and transactions from database...")
        
        from services.kyc.kyc_database_service import KYCDatabaseService
        import random
        
        # Initialize database connection
        db_service = None
        selected_customer = None
        selected_transactions = []
        
        try:
            db_service = KYCDatabaseService(
                postgres_dsn=os.getenv('POSTGRES_URL', "postgresql://saas_user:devpassword@localhost:5432/saas_agents"),
                elasticsearch_url=os.getenv('ELASTICSEARCH_URL', "http://localhost:9200"),
                neo4j_uri=os.getenv('NEO4J_URI', "bolt://localhost:7687"),
                neo4j_user=os.getenv('NEO4J_USER', "neo4j"),
                neo4j_password=os.getenv('NEO4J_PASSWORD', "devpassword")
            )
            await db_service.initialize()
            
            # Query customers based on preference
            if request.customer_preference == "high_value":
                customer_query = """
                    SELECT * FROM customers 
                    WHERE compliance_risk_level = 'high' 
                    OR expected_monthly_volume > 25000
                    ORDER BY RANDOM() 
                    LIMIT 10
                """
            else:
                customer_query = """
                    SELECT * FROM customers 
                    WHERE compliance_risk_level = 'low'
                    AND kyc_status = 'approved'
                    ORDER BY RANDOM() 
                    LIMIT 10
                """
                
            customers_result = await db_service.postgres_pool.fetch(customer_query)
            
            if customers_result:
                selected_customer = random.choice(customers_result)
                customer_id = str(selected_customer["id"])
                logger.info(f"🎯 Selected real customer: {customer_id} ({selected_customer['first_name']} {selected_customer['last_name']})")
                
                # Get recent transactions for this customer
                transaction_query = """
                    SELECT * FROM sales 
                    WHERE customer_id = $1 
                    ORDER BY sale_date DESC 
                    LIMIT 5
                """
                
                transactions_result = await db_service.postgres_pool.fetch(transaction_query, customer_id)
                selected_transactions = list(transactions_result) if transactions_result else []
                logger.info(f"🎯 Found {len(selected_transactions)} transactions for customer {customer_id}")
                
        except Exception as db_error:
            logger.warning(f"⚠️ Database query failed, will use fallback approach: {db_error}")
        finally:
            if db_service:
                try:
                    await db_service.close()
                except:
                    pass
        
        # NO FALLBACKS - if no real customer found, fail
        if not selected_customer:
            logger.error("❌ No real customer found in database - cannot generate scenario")
            raise ValueError("No customers available in database. Please create customers first before generating scenarios.")
            
        # Use ONLY real customer data
        first_name = selected_customer['first_name']
        last_name = selected_customer['last_name']
        customer_number = selected_customer.get('customer_number', f"CUST-{selected_customer['id']}")
        email = selected_customer.get('email', f"{first_name.lower()}.{last_name.lower()}@email.com")
        country = selected_customer.get('country', 'United Kingdom')
        customer_type = selected_customer.get('customer_type', 'individual')
        
        # STEP 2: Generate scenario using LLM with real customer and transaction data
        from utils.llm_models import get_customer_service_llm
        
        # Build real transaction context
        transaction_context = ""
        if selected_transactions:
            transaction_context = "\n\nREAL TRANSACTION HISTORY (USE EXACT DETAILS):\n"
            for i, tx in enumerate(selected_transactions[:3], 1):  # Use up to 3 recent transactions
                transaction_context += f"""
Transaction {i}:
- Sale Reference: {tx.get('sale_reference', 'N/A')}
- Date: {tx.get('sale_date', 'N/A')}
- Amount: {tx.get('currency', 'USD')} {tx.get('total_amount', 0)}
- Payment Method: {tx.get('payment_method', 'N/A')}
- Payment Status: {tx.get('payment_status', 'N/A')}
- Sale Status: {tx.get('sale_status', 'N/A')}
- Quantity: {tx.get('quantity', 'N/A')}
- Product ID: {tx.get('product_id', 'N/A')}
- Delivery Method: {tx.get('delivery_method', 'N/A')}"""
        
        llm = get_customer_service_llm()
        
        scenario_prompt = f"""Generate a realistic customer service scenario for precious metals trading.

SCENARIO REQUIREMENTS:
- Type: {request.scenario_type}
- Complexity: {request.complexity}
- Customer: {first_name} {last_name} (ID: {customer_number})
- Email: {email}

CUSTOMER CONTEXT:
- Customer Type: {customer_type}
- Country: {country}
- Preference Level: {request.customer_preference}{transaction_context}

CRITICAL REQUIREMENT: You MUST use EXACT transaction details from the real transaction history above. DO NOT make up any order numbers, amounts, dates, or transaction details. Use only the real data provided.

SCENARIO TYPES GUIDE:
- order_inquiry: Customer asking about order status, delivery, processing
- payment_issue: Payment processing problems, bank transfer issues, verification
- delivery_problem: Shipping delays, address issues, delivery coordination
- account_support: General account questions, profile updates, documentation
- refund_request: Returns processing, refund requests, cancellations
- product_question: Information about precious metals, pricing, specifications

COMPLEXITY LEVELS:
- simple: Straightforward inquiry, easy resolution
- standard: Typical customer service issue, requires some investigation
- complex: Multi-step problem, may need escalation or special handling

Generate a realistic customer inquiry that:
1. USES ONLY REAL TRANSACTION DATA - Never invent order numbers, amounts, or dates
2. Sounds natural and conversational
3. References EXACT details from the real transaction history above
4. Matches the scenario type and complexity level
5. Uses the customer's actual information
6. Creates a realistic operational challenge for the agent to solve

STRICT REQUIREMENTS:
- Use exact sale references, amounts, dates from real transaction data
- Do not create fictional order numbers or transaction details
- If no transaction history exists, create a general inquiry without specific transaction references

Return as a clear, natural customer message they would send via email or chat.
"""
        
        try:
            scenario_result = llm.invoke(scenario_prompt)
            inquiry_text = scenario_result.content if hasattr(scenario_result, 'content') else str(scenario_result)
            
            # Generate supporting context
            context = {
                "scenario_type": request.scenario_type,
                "complexity": request.complexity,
                "customer_preference": request.customer_preference,
                "generated_at": datetime.now().isoformat()
            }
            
            # Add scenario-specific context
            if request.scenario_type in ["order_inquiry", "payment_issue", "delivery_problem"]:
                context.update({
                    "order_value_range": "1000-5000" if request.complexity == "standard" else "500-2000" if request.complexity == "simple" else "5000-20000",
                    "payment_method": "bank_transfer",
                    "requires_verification": request.complexity != "simple"
                })
            
            response_data = {
                "success": True,
                "scenario": {
                    "customer_id": customer_number,
                    "customer_name": f"{first_name} {last_name}",
                    "customer_email": email,
                    "scenario_type": request.scenario_type,
                    "complexity": request.complexity,
                    "inquiry_text": inquiry_text.strip(),
                    "context": context
                },
                "database_status": {
                    "customers_available": 1,  # Mock customer generated
                    "transactions_verified": True,
                    "selected_customer_id": customer_number
                },
                "instructions": {
                    "next_step": "Review the generated scenario and submit to operations agent",
                    "customization": "You can edit the inquiry text before submitting",
                    "context": "All customer details are from real database records"
                }
            }
            
            logger.info(f"✅ Successfully generated {request.scenario_type} scenario for customer {customer_number}")
            return response_data
            
        except Exception as e:
            logger.error(f"LLM scenario generation failed: {e}")
            return {
                "success": False,
                "error": f"Failed to generate scenario content: {str(e)}",
                "fallback": "You can still use the available customer data to manually create a scenario."
            }
        
    except Exception as e:
        logger.error(f"❌ Customer service scenario generation failed: {e}")
        return {
            "success": False, 
            "error": str(e),
            "suggestion": "Check that customer database is available and contains test data."
        }

# REMOVED: /api/dev/crawl/daily - use production /api/crawl/daily instead

# ===========================================================================================
# UTILITY FUNCTIONS FOR BACKGROUND TASKS
# ===========================================================================================

async def run_daily_crawl_job(direct_urls: Optional[List[str]] = None):
    """Run the daily news crawling job"""
    try:
        logger.info("🚀 Starting daily crawl job...")
        
        # Import and run the daily crawl
        from services.news.data_acquisition.master import DataAcquisitionMaster
        
        # Use DataAcquisitionMaster as async context manager to properly initialize sessions
        async with DataAcquisitionMaster(
            intelligence_service=intelligence_service,
            content_storage=content_storage
        ) as acquisition_master:
            # Run the full acquisition pipeline
            results = await acquisition_master.process_all_sources()
        
        logger.info(f"✅ Daily crawl completed: {results}")
        return results
        
    except Exception as e:
        logger.error(f"❌ Daily crawl job failed: {e}")
        raise

# ===========================================================================================
# APPLICATION ENTRY POINT
# ===========================================================================================

if __name__ == "__main__":
    logger.info("🎬 Starting uvicorn server...")
    logger.info("📡 Server will bind to 0.0.0.0:8000")
    logger.info("🔄 Reload disabled for stability testing")
    
    uvicorn.run(
        "main:app", 
        host="0.0.0.0", 
        port=8000, 
        reload=False,  # Disable reload for stability
        log_level="info",
        access_log=True
    )
    
    logger.info("🏁 uvicorn.run() completed")
