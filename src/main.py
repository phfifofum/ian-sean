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
from datetime import datetime
import uuid
import time

from fastapi import FastAPI, HTTPException, BackgroundTasks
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
    
    # Audit Fields - EXACT MATCH to database
    created_at: Optional[str] = Field(default=None, description="Created timestamp")
    updated_at: Optional[str] = Field(default=None, description="Updated timestamp")
    created_by: Optional[str] = Field(default=None, description="Created by user")
    updated_by: Optional[str] = Field(default=None, description="Updated by user")
    last_modified_by: Optional[str] = Field(default=None, description="Last modified by UUID")

    # Soft Delete - EXACT MATCH to database
    deleted_at: Optional[str] = Field(default=None, description="Deleted timestamp")
    deleted_by: Optional[str] = Field(default=None, description="Deleted by UUID")    

class CustomerDataOld(BaseModel):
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
    annual_income_range: Optional[str] = Field(default=None, description="Annual income range")
    net_worth_range: Optional[str] = Field(default=None, description="Net worth range")
    source_of_wealth: Optional[str] = Field(default=None, description="Source of wealth description")
    source_of_funds: Optional[str] = Field(default=None, description="Source of funds description")
    
    # Trading Profile - EXACT MATCH to database
    trading_experience: Optional[str] = Field(default=None, description="Trading experience: novice, intermediate, experienced, professional")
    investment_objectives: Optional[str] = Field(default=None, description="Investment objectives description")
    storage_preferences: Optional[str] = Field(default=None, description="Storage preferences: allocated, unallocated, home_delivery, vault_storage")
    risk_tolerance: Optional[str] = Field(default=None, description="Risk tolerance: low, medium, high")
    expected_trading_frequency: Optional[int] = Field(default=None, description="Expected trading frequency (times per month)")
    expected_monthly_volume: Optional[float] = Field(default=None, description="Expected monthly trading volume")
    
    # Account Management - EXACT MATCH to database
    account_status: str = Field(default="pending", description="Account status: pending, active, inactive, suspended, closed, rejected")
    account_tier: str = Field(default="standard", description="Account tier: standard, premium, vip")
    relationship_start_date: Optional[str] = Field(default=None, description="Relationship start date")
    relationship_end_date: Optional[str] = Field(default=None, description="Relationship end date")
    
    # Financial Limits - EXACT MATCH to database
    annual_trading_limit: Optional[float] = Field(default=None, description="Annual trading limit")
    single_transaction_limit: Optional[float] = Field(default=None, description="Single transaction limit")
    credit_limit: float = Field(default=0, description="Credit limit")
    
    # KYC Process Status - EXACT MATCH to database
    kyc_status: str = Field(default="pending", description="KYC status: pending, initiated, in_progress, pending_documents, under_review, additional_info_required, approved, rejected, expired")
    kyc_started_at: Optional[str] = Field(default=None, description="KYC started timestamp")
    kyc_completed_at: Optional[str] = Field(default=None, description="KYC completed timestamp")
    kyc_approved_by: Optional[str] = Field(default=None, description="KYC approved by user")
    kyc_rejected_by: Optional[str] = Field(default=None, description="KYC rejected by user")
    kyc_rejection_reason: Optional[str] = Field(default=None, description="KYC rejection reason")
    kyc_notes: Optional[str] = Field(default=None, description="KYC notes")
    verification_level: str = Field(default="standard", description="Verification level: basic, standard, enhanced, high_risk")
    
    # Risk Assessment - EXACT MATCH to database
    risk_score: Optional[int] = Field(default=None, description="Risk score (0-100)")
    risk_level: str = Field(default="medium", description="Risk level: low, medium, high, very_high")
    risk_factors: Optional[List[str]] = Field(default=None, description="Risk factors list")
    risk_assessment_date: Optional[str] = Field(default=None, description="Risk assessment date")
    risk_assessment_notes: Optional[str] = Field(default=None, description="Risk assessment notes")
    
    # Identity Verification - EXACT MATCH to database
    identity_verified: bool = Field(default=False, description="Identity verified status")
    identity_verification_status: str = Field(default="pending", description="Identity verification status")
    identity_verification_method: Optional[str] = Field(default=None, description="Identity verification method")
    identity_documents: Optional[List[dict]] = Field(default=None, description="Identity documents metadata")
    identity_verification_date: Optional[str] = Field(default=None, description="Identity verification date")
    identity_verified_by: Optional[str] = Field(default=None, description="Identity verified by user")
    identity_verification_score: Optional[int] = Field(default=None, description="Identity verification score (0-100)")
    
    # Address Verification - EXACT MATCH to database
    address_verified: bool = Field(default=False, description="Address verified status")
    address_verification_status: str = Field(default="pending", description="Address verification status")
    address_verification_method: Optional[str] = Field(default=None, description="Address verification method")
    address_documents: Optional[List[dict]] = Field(default=None, description="Address documents metadata")
    address_verification_date: Optional[str] = Field(default=None, description="Address verification date")
    
    # Source of Wealth/Funds Verification - EXACT MATCH to database
    source_verification_status: str = Field(default="pending", description="Source verification status")
    source_documentation_received: Optional[List[dict]] = Field(default=None, description="Source documentation received")
    source_verification_date: Optional[str] = Field(default=None, description="Source verification date")
    
    # PEP (Politically Exposed Person) Status - EXACT MATCH to database
    is_pep: bool = Field(default=False, description="Is politically exposed person")
    pep_category: Optional[str] = Field(default=None, description="PEP category if applicable")
    pep_position: Optional[str] = Field(default=None, description="PEP position if applicable")
    pep_country: Optional[str] = Field(default=None, description="PEP country if applicable")
    pep_screening_status: str = Field(default="pending", description="PEP screening status")
    pep_screening_result: Optional[str] = Field(default=None, description="PEP screening result")
    pep_matches: Optional[List[dict]] = Field(default=None, description="PEP matches")
    pep_screening_date: Optional[str] = Field(default=None, description="PEP screening date")
    pep_verification_date: Optional[str] = Field(default=None, description="PEP verification date")
    pep_notes: Optional[str] = Field(default=None, description="PEP notes")
    
    # Sanctions & Watchlist Screening - EXACT MATCH to database
    sanctions_screened: bool = Field(default=False, description="Sanctions screened status")
    sanctions_screening_status: str = Field(default="pending", description="Sanctions screening status")
    sanctions_screening_result: Optional[str] = Field(default=None, description="Sanctions screening result")
    sanctions_screening_date: Optional[str] = Field(default=None, description="Sanctions screening date")
    sanctions_match_found: bool = Field(default=False, description="Sanctions match found")
    sanctions_matches: Optional[List[dict]] = Field(default=None, description="Sanctions matches")
    
    watchlist_screened: bool = Field(default=False, description="Watchlist screened status")
    adverse_media_screening_status: str = Field(default="pending", description="Adverse media screening status")
    adverse_media_screening_result: Optional[str] = Field(default=None, description="Adverse media screening result")
    adverse_media_matches: Optional[List[dict]] = Field(default=None, description="Adverse media matches")
    adverse_media_screening_date: Optional[str] = Field(default=None, description="Adverse media screening date")
    
    # Enhanced Due Diligence (EDD) - EXACT MATCH to database
    edd_required: bool = Field(default=False, description="EDD required status")
    edd_completed: bool = Field(default=False, description="EDD completed status")
    edd_reason: Optional[str] = Field(default=None, description="EDD reason")
    edd_status: Optional[str] = Field(default=None, description="EDD status")
    edd_completion_date: Optional[str] = Field(default=None, description="EDD completion date")
    edd_triggers: Optional[List[str]] = Field(default=None, description="EDD triggers")
    edd_documents: Optional[List[dict]] = Field(default=None, description="EDD documents")
    edd_findings: Optional[str] = Field(default=None, description="EDD findings")
    edd_notes: Optional[str] = Field(default=None, description="EDD notes")
    
    # Third-Party Verification Services - EXACT MATCH to database
    sumsub_applicant_id: Optional[str] = Field(default=None, description="SumSub applicant ID")
    sumsub_check_ids: Optional[List[str]] = Field(default=None, description="SumSub check IDs")
    sumsub_status: Optional[str] = Field(default=None, description="SumSub status")
    sumsub_result: Optional[str] = Field(default=None, description="SumSub result")
    sumsub_review_status: Optional[str] = Field(default=None, description="SumSub review status")
    sumsub_rejection_labels: Optional[List[str]] = Field(default=None, description="SumSub rejection labels")
    sumsub_verification_level: Optional[str] = Field(default=None, description="SumSub verification level")
    sumsub_webhook_received: Optional[str] = Field(default=None, description="SumSub webhook received timestamp")
    sumsub_last_sync: Optional[str] = Field(default=None, description="SumSub last sync timestamp")
    sumsub_webhook_data: Optional[dict] = Field(default=None, description="SumSub webhook data")
    
    # Trading Limits and Restrictions - EXACT MATCH to database
    trading_limits_applied: bool = Field(default=False, description="Trading limits applied")
    restricted_products: Optional[List[str]] = Field(default=None, description="Restricted products")
    restricted_countries: Optional[List[str]] = Field(default=None, description="Restricted countries")
    
    # Monitoring and Review - EXACT MATCH to database
    periodic_review_required: bool = Field(default=True, description="Periodic review required")
    next_review_date: Optional[str] = Field(default=None, description="Next review date")
    last_review_date: Optional[str] = Field(default=None, description="Last review date")
    review_frequency_months: int = Field(default=12, description="Review frequency in months")
    
    # Document Management - EXACT MATCH to database
    document_folder_path: Optional[str] = Field(default=None, description="Document folder path")
    encrypted_document_refs: Optional[List[dict]] = Field(default=None, description="Encrypted document references")
    document_retention_date: Optional[str] = Field(default=None, description="Document retention date")
    uploaded_documents: Optional[List[dict]] = Field(default=None, description="Uploaded documents metadata")
    document_verification_status: Optional[dict] = Field(default=None, description="Document verification status")
    missing_documents: Optional[List[str]] = Field(default=None, description="Missing documents list")
    
    # Communication Preferences & History - EXACT MATCH to database
    communication_method: str = Field(default="email", description="Communication method: email, phone, whatsapp, post")
    marketing_consent: bool = Field(default=False, description="Marketing consent")
    price_alert_consent: bool = Field(default=True, description="Price alert consent")
    communication_history: Optional[List[dict]] = Field(default=None, description="Communication history")
    last_contact_date: Optional[str] = Field(default=None, description="Last contact date")
    
    # Customer Response Management - EXACT MATCH to database
    customer_notified: bool = Field(default=False, description="Customer notified status")
    notification_date: Optional[str] = Field(default=None, description="Notification date")
    customer_response_required: bool = Field(default=False, description="Customer response required")
    customer_response_deadline: Optional[str] = Field(default=None, description="Customer response deadline")
    customer_response_received: bool = Field(default=False, description="Customer response received")
    
    # Compliance & Regulatory - EXACT MATCH to database
    compliance_status: str = Field(default="pending", description="Compliance status: pending, compliant, non_compliant, under_review")
    compliance_notes: Optional[str] = Field(default=None, description="Compliance notes")
    aml_status: str = Field(default="pending", description="AML status: pending, cleared, flagged, under_investigation")
    cdd_completed: bool = Field(default=False, description="CDD completed status")
    cdd_completion_date: Optional[str] = Field(default=None, description="CDD completion date")
    regulatory_requirements: Optional[List[str]] = Field(default=None, description="Regulatory requirements")
    internal_risk_notes: Optional[str] = Field(default=None, description="Internal risk notes")
    special_handling_instructions: Optional[str] = Field(default=None, description="Special handling instructions")
    
    # Regulatory Reporting - EXACT MATCH to database
    regulatory_reporting_required: bool = Field(default=False, description="Regulatory reporting required")
    sar_filed: bool = Field(default=False, description="SAR filed status")
    sar_filing_date: Optional[str] = Field(default=None, description="SAR filing date")
    other_regulatory_filings: Optional[List[dict]] = Field(default=None, description="Other regulatory filings")
    
    # Agent & Workflow Information - EXACT MATCH to database
    assigned_agent_id: Optional[str] = Field(default=None, description="Assigned agent UUID")
    workflow_state: Optional[str] = Field(default=None, description="Workflow state")
    workflow_history: Optional[List[dict]] = Field(default=None, description="Workflow history")
    current_workflow_step: Optional[str] = Field(default=None, description="Current workflow step")
    workflow_notes: Optional[str] = Field(default=None, description="Workflow notes")
    pending_approval_by: Optional[str] = Field(default=None, description="Pending approval by user")
    approved_by: Optional[str] = Field(default=None, description="Approved by user")
    approval_date: Optional[str] = Field(default=None, description="Approval date")
    approval_notes: Optional[str] = Field(default=None, description="Approval notes")
    rejection_date: Optional[str] = Field(default=None, description="Rejection date")
    
    # System Integration - EXACT MATCH to database
    external_kyc_reference: Optional[str] = Field(default=None, description="External KYC reference")
    third_party_risk_scores: Optional[dict] = Field(default=None, description="Third party risk scores")
    status_change_history: Optional[List[dict]] = Field(default=None, description="Status change history")
    
    # System & Metadata - EXACT MATCH to database
    data_source: str = Field(default="manual_entry", description="Data source")
    ip_address: Optional[str] = Field(default=None, description="IP address")
    user_agent: Optional[str] = Field(default=None, description="User agent")
    referral_source: Optional[str] = Field(default=None, description="Referral source")
    utm_parameters: Optional[dict] = Field(default=None, description="UTM parameters")
    
    # Audit Fields - EXACT MATCH to database
    created_at: Optional[str] = Field(default=None, description="Created timestamp")
    updated_at: Optional[str] = Field(default=None, description="Updated timestamp")
    created_by: Optional[str] = Field(default=None, description="Created by user")
    updated_by: Optional[str] = Field(default=None, description="Updated by user")
    last_modified_by: Optional[str] = Field(default=None, description="Last modified by UUID")
    version: int = Field(default=1, description="Version number")
    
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
                "kyc": "/api/agents/kyc"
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

@app.post("/api/agents/news")
async def run_news_agent(
    query: str,
    agent_type: str,  # "comprehensive", "linkedin_short", "linkedin_long"
    days_back: int = 2,
    style: str = "professional"
):
    """
    Run news intelligence agents for content generation and analysis
    
    Available Agent Types:
    - comprehensive: Professional broadcast-style news reports with sources
    - linkedin_short: Short-form LinkedIn posts (1-2 paragraphs)
    - linkedin_long: Long-form LinkedIn articles (multiple sections)
    
    Parameters:
    - query: Search query or content request
    - agent_type: Type of news agent to run
    - days_back: Days to look back for articles (default: 2)
    - style: Writing style for LinkedIn agents (default: "professional")
    """
    try:
        logger.info(f"📰 Running {agent_type} news agent with query: '{query}', days_back: {days_back}, style: {style}")
        
        if agent_type == "comprehensive":
            from agents.news.comprehensive_news_agent import ComprehensiveNewsAgent
            agent = ComprehensiveNewsAgent(content_storage, intelligence_service, graph_service)
            result = await agent.generate_news_report(query)
            
        elif agent_type == "linkedin_short":
            from agents.news.linkedin_short_form_agent import LinkedInShortFormAgent
            agent = LinkedInShortFormAgent(intelligence_service)
            result = await agent.generate_short_post_from_search(query, content_storage, style, days_back)
            
        elif agent_type == "linkedin_long":
            from agents.news.linkedin_long_form_agent import LinkedInLongFormAgent
            agent = LinkedInLongFormAgent(intelligence_service)
            result = await agent.generate_article_from_search(query, content_storage, style=style, days_back=days_back)
            
        else:
            raise HTTPException(
                status_code=400, 
                detail=f"Unknown news agent type: '{agent_type}'. Available types: comprehensive, linkedin_short, linkedin_long"
            )
        
        # Debug logging for LinkedIn agent
        if agent_type == "linkedin_long":
            print(f"🔍 DEBUG: LinkedIn agent result keys: {list(result.keys()) if isinstance(result, dict) else 'Not a dict'}")
            if isinstance(result, dict) and 'sections' in result:
                print(f"🔍 DEBUG: sections type: {type(result['sections'])}")
                print(f"🔍 DEBUG: sections content: {result['sections']}")
        
        # Return standardized response
        return {
            "success": result.get("success", False),
            "agent_type": agent_type,
            "query": query,
            "days_back": days_back,
            "style": style,
            "result": result
        }
            
    except Exception as e:
        logger.error(f"❌ News agent execution failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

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

@app.post("/api/customers/create")
async def create_customer(request: CustomerData):
    """Create a new customer in the database and trigger KYC workflow"""
    try:
        customer_name = f"{request.first_name or ''} {request.last_name or ''}".strip() or request.company_name or "Unknown"
        logger.info(f"👤 Starting customer creation process")
        logger.info(f"   └─ Customer Name: {customer_name}")
        logger.info(f"   └─ Customer Type: {request.customer_type}")
        logger.info(f"   └─ Email: {request.email}")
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
                
                logger.info(f"📋 Creating KYC request with customer data...")
                kyc_request = create_kyc_request(
                    request_type="onboarding",
                    customer_id=created_customer.get('customer_number'),
                    user_query="New customer onboarding - complete KYC assessment",
                    customer_data=created_customer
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
                    "next_steps": ["KYC assessment completed", "Review results in the workflow panel", "Customer onboarding complete"]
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
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Prompt suggestions failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "suggestions": [],
            "count": 0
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
            
            # Get existing customers and products
            customers_result = await db_service.postgres_pool.fetch("SELECT id FROM customers LIMIT 10")
            products_result = await db_service.postgres_pool.fetch("SELECT id FROM products LIMIT 10")
            
            if customers_result:
                existing_customer_id = str(random.choice(customers_result)["id"])
                logger.info(f"🎯 Selected existing customer: {existing_customer_id}")
            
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
        
        # Generate UUIDs as fallback or if no existing data
        import uuid
        final_customer_id = existing_customer_id or request.customer_id or str(uuid.uuid4())
        final_product_id = existing_product_id or str(uuid.uuid4())
        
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
        
        # Create comprehensive sale generation prompt
        prompt = f"""Generate a complete, realistic precious metals sale for KYC/AML monitoring with ALL required fields populated.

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

QUANTITY AND PRICING (based on {request.amount_range} range):
- small: $1,000-$5,000 total
- medium: $15,000-$50,000 total  
- large: $500,000-$2,000,000 total (EXTREME HIGH-VALUE TRANSACTIONS)
- suspicious: $3,000,000+ total (EXTREMELY SUSPICIOUS - potential money laundering)

Calculate realistic:
- Quantity (ounces for gold/silver, smaller amounts for platinum/palladium)
- Unit price in USD (current market rates: Gold ~$2000/oz, Silver ~$25/oz)
- Spot price at sale (slightly varied from unit price)
- Premium percentage (typically 2-8% over spot)
- All costs and fees (shipping, insurance, handling based on amount/delivery)

PAYMENT AND DELIVERY:
- Low risk: bank_transfer, credit_card, check
- Medium risk: wire_transfer, bank_transfer
- High risk: cryptocurrency, cash, multiple_wire_transfers, offshore_account
- Payment method MUST match risk profile extremeness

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
