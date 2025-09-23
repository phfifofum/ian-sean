"""
Customer Database Service for PostgreSQL Operations

This service handles all database operations for the comprehensive customers table
that combines customer profile and KYC data. Provides CRUD operations, search,
and update capabilities for the customer onboarding and KYC workflow system.

Usage:
    customer_db = CustomerDatabaseService()
    await customer_db.create_customer(customer_data)
    customer = await customer_db.get_customer_by_id(customer_id)
    await customer_db.update_kyc_status(customer_id, "approved")
"""

import asyncio
import os
import uuid
import logging
from datetime import datetime, date
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass, asdict
from enum import Enum
import json

try:
    import asyncpg
    from asyncpg.pool import Pool
except ImportError:
    asyncpg = None
    Pool = None

logger = logging.getLogger(__name__)


class CustomerStatus(str, Enum):
    """Customer account status options"""
    PENDING = "pending"
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    CLOSED = "closed"
    REJECTED = "rejected"

class KYCStatus(str, Enum):
    """KYC verification status options"""
    PENDING = "pending"
    INITIATED = "initiated"
    IN_PROGRESS = "in_progress"
    PENDING_DOCUMENTS = "pending_documents"
    UNDER_REVIEW = "under_review"
    ADDITIONAL_INFO_REQUIRED = "additional_info_required"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"

class RiskLevel(str, Enum):
    """Risk assessment levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"

@dataclass
class Customer:
    """Customer data model matching PostgreSQL schema"""
    # Required fields
    id: Optional[str] = None
    customer_number: Optional[str] = None
    customer_type: str = "individual"
    email: str = ""
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    
    # Personal Information
    middle_name: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    nationality: Optional[str] = None
    place_of_birth: Optional[str] = None
    
    # Contact Information
    phone: Optional[str] = None
    phone_secondary: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    
    # Employment & Financial
    occupation: Optional[str] = None
    employer_name: Optional[str] = None
    employment_status: Optional[str] = None
    annual_income_range: Optional[str] = None
    net_worth_range: Optional[str] = None
    source_of_wealth: Optional[str] = None
    source_of_funds: Optional[str] = None
    
    # Trading Profile
    trading_experience: Optional[str] = None
    investment_objectives: Optional[str] = None
    risk_tolerance: Optional[str] = None
    expected_monthly_volume: Optional[float] = None
    
    # Account Status
    account_status: str = CustomerStatus.PENDING
    account_tier: str = "standard"
    
    # KYC Status
    kyc_status: str = KYCStatus.PENDING
    risk_level: str = RiskLevel.MEDIUM
    risk_score: Optional[int] = None
    
    # Verification Status
    identity_verified: bool = False
    address_verified: bool = False
    is_pep: bool = False
    
    # Timestamps
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    def __post_init__(self):
        pass

class CustomerDatabaseService:
    """PostgreSQL database service for customer operations"""
    
    def __init__(self, database_url: str = None):
        self.database_url = database_url or os.getenv('POSTGRES_URL', "postgresql://saas_user:devpassword@localhost:5432/saas_agents")
        self.pool: Optional[Pool] = None
        self._operation_semaphore = asyncio.Semaphore(3)  # Limit to 3 concurrent operations
        
    async def initialize(self) -> bool:
        """Initialize database connection pool"""
        if not asyncpg:
            logger.error("asyncpg not available - database connection required")
            raise ImportError("asyncpg is required for database operations")
            
        try:
            # Close existing pool if any
            if hasattr(self, 'pool') and self.pool and not self.pool._closed:
                await self.pool.close()
                
            self.pool = await asyncpg.create_pool(
                self.database_url,
                min_size=5,    # Higher minimum for better concurrency  
                max_size=15,   # Reasonable maximum
                command_timeout=10,  # Short timeout to fail fast
                server_settings={
                    'application_name': 'trader_agent',
                    'tcp_keepalives_idle': '600',     # Keep connections alive
                    'tcp_keepalives_interval': '30',  # Check every 30 seconds
                    'tcp_keepalives_count': '3'       # 3 failed checks before disconnect
                }
            )
            logger.info("Database connection pool initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize database pool: {e}")
            raise
    
    async def close(self):
        """Close database connection pool"""
        if self.pool and not self.pool._closed:
            await self.pool.close()
            logger.info("Database connection pool closed")
    
    async def _ensure_healthy_pool(self):
        """Ensure the connection pool is healthy and available"""
        if not self.pool or self.pool._closed:
            logger.warning("Connection pool is closed, reinitializing...")
            await self.initialize()
        return True
    
    async def _execute_with_retry(self, operation_func, max_retries: int = 2, delay: float = 0.1):
        """Execute database operation with simple retry for connection pool contention"""
        last_exception = None
        
        for attempt in range(max_retries):
            try:
                # Ensure pool is available
                if not self.pool or self.pool._closed:
                    await self.initialize()
                
                return await operation_func()
                
            except Exception as e:
                last_exception = e
                error_str = str(e).lower()
                
                # Only retry on specific connection contention errors
                if ("another operation is in progress" in error_str) and attempt < max_retries - 1:
                    logger.debug(f"Connection contention (attempt {attempt + 1}/{max_retries}), retrying...")
                    await asyncio.sleep(delay * (attempt + 1))  # Small delay for contention
                    continue
                    
                # Don't retry other errors - let them bubble up
                break
        
        # If we get here, all retries failed
        raise last_exception
    
    async def create_customer(self, customer_data: Dict[str, Any]) -> Optional[str]:
        """Create new customer record"""
        if not self.pool:
            logger.error("Database pool not initialized - cannot create customer")
            raise ConnectionError("Database connection not available")
        
        try:
            async with self.pool.acquire() as conn:
                # Generate customer ID and number
                customer_id = str(uuid.uuid4())
                
                # Use provided customer_number or generate new UNIX timestamp
                customer_number = customer_data.get('customer_number')
                if not customer_number:
                    customer_number = await self._generate_customer_number(conn)
                
                logger.info(f"Generated customer_number: {customer_number}")
                
                # Helper function to convert empty strings to None
                def clean_string_field(value):
                    if value is None or (isinstance(value, str) and value.strip() == ''):
                        return None
                    return value

                # Convert date fields if provided as strings
                def parse_date_field(date_value):
                    if not date_value or not isinstance(date_value, str) or date_value.strip() == '':
                        return None
                    try:
                        # Handle ISO format dates (from frontend)
                        if 'T' in date_value:
                            return datetime.fromisoformat(date_value.replace('Z', '+00:00'))
                        else:
                            # Handle simple YYYY-MM-DD format
                            return datetime.strptime(date_value, "%Y-%m-%d").date()
                    except (ValueError, AttributeError) as e:
                        logger.warning(f"Invalid date format '{date_value}': {e}")
                        return None

                date_of_birth = parse_date_field(customer_data.get('date_of_birth'))
                incorporation_date = parse_date_field(customer_data.get('incorporation_date'))
                account_open_date = parse_date_field(customer_data.get('account_open_date'))
                account_close_date = parse_date_field(customer_data.get('account_close_date'))
                last_contact_date = parse_date_field(customer_data.get('last_contact_date'))
                
                # Prepare data for insertion - EXACT MATCH to CustomerData schema
                insert_data = {
                    'id': customer_id,
                    'customer_number': customer_number,
                    'customer_type': customer_data.get('customer_type', 'individual'),
                    
                    # Personal Information (Individuals)
                    'first_name': customer_data.get('first_name'),
                    'middle_name': customer_data.get('middle_name'),
                    'last_name': customer_data.get('last_name'),
                    'date_of_birth': date_of_birth,
                    'gender': clean_string_field(customer_data.get('gender')),
                    'nationality': customer_data.get('nationality'),
                    'place_of_birth': customer_data.get('place_of_birth'),
                    
                    # Corporate Information
                    'company_name': customer_data.get('company_name'),
                    'incorporation_date': incorporation_date,
                    'jurisdiction_of_incorporation': customer_data.get('jurisdiction_of_incorporation'),
                    'company_registration_number': customer_data.get('company_registration_number'),
                    
                    # Contact Information
                    'email': customer_data.get('email'),
                    'phone': customer_data.get('phone'),
                    'phone_secondary': customer_data.get('phone_secondary'),
                    'address_line1': customer_data.get('address_line1') or customer_data.get('address'),
                    'address_line2': customer_data.get('address_line2'),
                    'city': customer_data.get('city'),
                    'postal_code': customer_data.get('postal_code'),
                    'country': customer_data.get('country') or customer_data.get('country_of_residence'),
                    
                    # Mailing Address
                    'mailing_same_as_primary': customer_data.get('mailing_same_as_primary', True),
                    'mailing_address_line1': customer_data.get('mailing_address_line1'),
                    'mailing_address_line2': customer_data.get('mailing_address_line2'),
                    'mailing_city': customer_data.get('mailing_city'),
                    'mailing_postal_code': customer_data.get('mailing_postal_code'),
                    'mailing_country': customer_data.get('mailing_country'),
                    
                    # Employment & Financial Information
                    'occupation': customer_data.get('occupation'),
                    'employer_name': customer_data.get('employer_name'),
                    'employer_address': customer_data.get('employer_address'),
                    'employment_status': clean_string_field(customer_data.get('employment_status')),
                    'annual_income': customer_data.get('annual_income'),
                    'source_of_wealth': customer_data.get('source_of_wealth'),
                    'source_of_funds': customer_data.get('source_of_funds'),
                    
                    # Trading Profile
                    'trading_experience': clean_string_field(customer_data.get('trading_experience')),
                    'investment_objectives': customer_data.get('investment_objectives'),
                    'storage_preferences': clean_string_field(customer_data.get('storage_preferences')),
                    'expected_trading_frequency': customer_data.get('expected_trading_frequency'),
                    'expected_monthly_volume': customer_data.get('expected_monthly_volume'),
                    'annual_trading_limit': customer_data.get('annual_trading_limit'),
                    'single_transaction_limit': customer_data.get('single_transaction_limit'),
                    
                    # Communication Preferences
                    'communication_method': customer_data.get('communication_method', 'email'),
                    'marketing_consent': customer_data.get('marketing_consent', False),
                    'price_alert_consent': customer_data.get('price_alert_consent', True),
                    'last_contact_date': last_contact_date,
                    
                    # Account Management
                    'account_status': customer_data.get('account_status', 'pending'),
                    'account_open_date': account_open_date,
                    'account_close_date': account_close_date,
                    
                    # KYC Process Status
                    'kyc_status': customer_data.get('kyc_status', 'pending'),
                    'identity_verified': customer_data.get('identity_verified', False),
                    'address_verified': customer_data.get('address_verified', False),
                    'source_verification_status': customer_data.get('source_verification_status', 'pending'),
                    'is_pep': customer_data.get('is_pep', False),
                    'sanctions_screened': customer_data.get('sanctions_screened', False),
                    'watchlist_screened': customer_data.get('watchlist_screened', False),
                    'adverse_media_screened': customer_data.get('adverse_media_screened', False),
                    'edd_completed': customer_data.get('edd_completed', False),
                    
                    # Compliance & Regulatory
                    'compliance_risk_level': customer_data.get('compliance_risk_level', 'medium'),
                    'compliance_status': customer_data.get('compliance_status', 'pending'),
                    'compliance_notes': customer_data.get('compliance_notes'),

                    # New Corporate Structure Fields
                    'nature_of_business': customer_data.get('nature_of_business'),
                    'primary_contact_name': customer_data.get('primary_contact_name'),
                    'primary_contact_position': customer_data.get('primary_contact_position'),
                    'primary_contact_nationality': customer_data.get('primary_contact_nationality'),
                    'directors_list': customer_data.get('directors_list'),
                    'shareholders_list': customer_data.get('shareholders_list'),
                    'has_kyc_procedures': customer_data.get('has_kyc_procedures'),
                    'has_aml_procedures': customer_data.get('has_aml_procedures'),
                    'entity_type': customer_data.get('entity_type'),
                    'other_countries_business_transacted': customer_data.get('other_countries_business_transacted'),

                    # Audit Fields
                    'created_by': customer_data.get('created_by', 'system'),
                    'updated_by': customer_data.get('updated_by'),
                    'last_modified_by': customer_data.get('last_modified_by')
                }
                
                # Build dynamic insert query
                columns = [k for k, v in insert_data.items() if v is not None]
                values = [insert_data[k] for k in columns]
                placeholders = [f'${i+1}' for i in range(len(values))]
                
                query = f"""
                INSERT INTO customers ({', '.join(columns)})
                VALUES ({', '.join(placeholders)})
                RETURNING id, customer_number
                """
                
                result = await conn.fetchrow(query, *values)
                
                logger.info(f"Created customer: {result['customer_number']} (ID: {result['id']})")
                return result['id']
                
        except Exception as e:
            logger.error(f"Failed to create customer: {e}")
            return None
    
    async def get_customer_by_id(self, customer_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve customer by ID using dedicated connection"""
        try:
            # Use dedicated connection to avoid pool concurrency issues
            conn = await asyncpg.connect(self.database_url)
            
            try:
                query = "SELECT * FROM customers WHERE id = $1 AND deleted_at IS NULL"
                result = await conn.fetchrow(query, customer_id)
                
                if result:
                    customer_data = dict(result)
                    # Convert JSONB fields back to Python objects
                    for field in ['risk_factors', 'identity_documents', 
                                'communication_history', 'workflow_history']:
                        if customer_data.get(field):
                            customer_data[field] = json.loads(customer_data[field]) if isinstance(customer_data[field], str) else customer_data[field]
                    
                    return customer_data
                return None
                
            finally:
                await conn.close()
                
        except Exception as e:
            logger.error(f"Failed to retrieve customer {customer_id} with dedicated connection: {e}")
            return None
    
    async def get_customer_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Retrieve customer by email address"""
        if not self.pool:
            logger.error("Database pool not initialized - cannot get customer")
            raise ConnectionError("Database connection not available")
        
        try:
            async with self.pool.acquire() as conn:
                query = "SELECT * FROM customers WHERE email = $1 AND deleted_at IS NULL"
                result = await conn.fetchrow(query, email)
                
                if result:
                    return dict(result)
                return None
                
        except Exception as e:
            logger.error(f"Failed to retrieve customer by email {email}: {e}")
            return None
    
    async def update_customer(self, customer_id: str, update_data: Dict[str, Any]) -> bool:
        """Update customer record"""
        if not self.pool:
            logger.error("Database pool not initialized - cannot update customer")
            raise ConnectionError("Database connection not available")
        
        try:
            async with self.pool.acquire() as conn:
                # Remove None values and prepare update
                clean_data = {k: v for k, v in update_data.items() if v is not None}
                
                if not clean_data:
                    return True
                
                # Convert lists to JSON strings for JSONB fields
                jsonb_fields = ['risk_factors', 'identity_documents', 
                              'communication_history', 'workflow_history', 'uploaded_documents']
                for field in jsonb_fields:
                    if field in clean_data and isinstance(clean_data[field], list):
                        clean_data[field] = json.dumps(clean_data[field])
                
                # Build dynamic update query
                set_clauses = [f"{k} = ${i+2}" for i, k in enumerate(clean_data.keys())]
                values = [customer_id] + list(clean_data.values())
                
                query = f"""
                UPDATE customers 
                SET {', '.join(set_clauses)}, updated_at = NOW()
                WHERE id = $1 AND deleted_at IS NULL
                RETURNING id
                """
                
                result = await conn.fetchrow(query, *values)
                
                if result:
                    logger.info(f"Updated customer {customer_id}")
                    return True
                else:
                    logger.warning(f"Customer {customer_id} not found for update")
                    return False
                    
        except Exception as e:
            logger.error(f"Failed to update customer {customer_id}: {e}")
            return False
    
    async def update_kyc_status(self, customer_id: str, kyc_status: str, notes: str = None) -> bool:
        """Update KYC status with timestamp and notes"""
        update_data = {
            'kyc_status': kyc_status,
            'kyc_notes': notes
        }
        
        # Set completion timestamp if approved
        if kyc_status == KYCStatus.APPROVED:
            update_data['kyc_completed_at'] = datetime.now()
        elif kyc_status == KYCStatus.IN_PROGRESS and not await self._has_kyc_started(customer_id):
            update_data['kyc_started_at'] = datetime.now()
        
        return await self.update_customer(customer_id, update_data)
    
    async def update_risk_assessment(self, customer_id: str, risk_level: str, risk_score: int, risk_factors: List[str] = None) -> bool:
        """Update risk assessment information"""
        update_data = {
            'risk_level': risk_level,
            'risk_score': risk_score,
            'risk_assessment_date': datetime.now()
        }
        
        if risk_factors:
            update_data['risk_factors'] = risk_factors
        
        return await self.update_customer(customer_id, update_data)
    
    async def update_verification_status(self, customer_id: str, verification_type: str, verified: bool, method: str = None) -> bool:
        """Update identity or address verification status"""
        update_data = {
            f'{verification_type}_verified': verified,
            f'{verification_type}_verification_date': datetime.now()
        }
        
        if method:
            update_data[f'{verification_type}_verification_method'] = method
        
        return await self.update_customer(customer_id, update_data)
    
    async def search_customers(self, filters: Dict[str, Any], limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """Search customers with filters using dedicated connection"""
        try:
            # Use a dedicated connection for this operation instead of pool
            conn = await asyncpg.connect(self.database_url)
            
            try:
                where_clauses = ["deleted_at IS NULL"]
                params = []
                param_counter = 1
                
                # Build dynamic WHERE clause
                for field, value in filters.items():
                    if value is not None:
                        if field in ['email', 'first_name', 'last_name', 'customer_number']:
                            where_clauses.append(f"{field} ILIKE ${param_counter}")
                            params.append(f"%{value}%")
                        else:
                            where_clauses.append(f"{field} = ${param_counter}")
                            params.append(value)
                        param_counter += 1
                
                # Add pagination
                params.extend([limit, offset])
                
                query = f"""
                SELECT * FROM customers 
                WHERE {' AND '.join(where_clauses)}
                ORDER BY created_at DESC
                LIMIT ${param_counter} OFFSET ${param_counter + 1}
                """
                
                results = await conn.fetch(query, *params)
                return [dict(row) for row in results]
                
            finally:
                await conn.close()  # Always close the dedicated connection
                
        except Exception as e:
            logger.error(f"Failed to search customers with dedicated connection: {e}")
            return []
    
    async def get_customers_by_kyc_status(self, kyc_status: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get customers by KYC status"""
        return await self.search_customers({'kyc_status': kyc_status}, limit=limit)
    
    async def get_customers_requiring_review(self) -> List[Dict[str, Any]]:
        """Get customers requiring periodic review"""
        if not self.pool:
            logger.error("Database pool not initialized - cannot get customer list")
            raise ConnectionError("Database connection not available")
        
        try:
            async with self.pool.acquire() as conn:
                query = """
                SELECT * FROM customers 
                WHERE periodic_review_required = TRUE 
                AND next_review_date <= CURRENT_DATE 
                AND deleted_at IS NULL
                ORDER BY next_review_date ASC
                """
                
                results = await conn.fetch(query)
                return [dict(row) for row in results]
                
        except Exception as e:
            logger.error(f"Failed to get customers requiring review: {e}")
            return []
    
    async def add_communication_log(self, customer_id: str, communication_type: str, content: str, direction: str = "outbound") -> bool:
        """Add communication log entry"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "type": communication_type,
            "direction": direction,
            "content": content
        }
        
        # Get current communication history
        customer = await self.get_customer_by_id(customer_id)
        if not customer:
            return False
        
        communication_history = customer.get('communication_history', [])
        communication_history.append(log_entry)
        
        return await self.update_customer(customer_id, {
            'communication_history': communication_history,
            'last_contact_date': datetime.now()
        })
    
    async def add_workflow_step(self, customer_id: str, step_name: str, status: str, notes: str = None) -> bool:
        """Add workflow step to history"""
        workflow_entry = {
            "timestamp": datetime.now().isoformat(),
            "step": step_name,
            "status": status,
            "notes": notes
        }
        
        # Get current workflow history
        customer = await self.get_customer_by_id(customer_id)
        if not customer:
            return False
        
        workflow_history = customer.get('workflow_history', [])
        workflow_history.append(workflow_entry)
        
        return await self.update_customer(customer_id, {
            'workflow_history': workflow_history,
            'current_workflow_step': step_name,
            'workflow_state': status
        })
    
    async def soft_delete_customer(self, customer_id: str, deleted_by: str = None) -> bool:
        """Soft delete customer record"""
        update_data = {
            'deleted_at': datetime.now(),
            'deleted_by': deleted_by,
            'account_status': CustomerStatus.CLOSED
        }
        
        return await self.update_customer(customer_id, update_data)
    
    async def _generate_customer_number(self, conn) -> str:
        """Generate UNIX timestamp-based customer number"""
        import time
        return str(int(time.time()))
    
    async def _has_kyc_started(self, customer_id: str) -> bool:
        """Check if KYC process has already started"""
        if not self.pool:
            logger.error("Database pool not initialized - cannot perform operation")
            raise ConnectionError("Database connection not available")
        
        try:
            async with self.pool.acquire() as conn:
                result = await conn.fetchval(
                    "SELECT kyc_started_at FROM customers WHERE id = $1",
                    customer_id
                )
                return result is not None
        except:
            return False

# Factory function for easy import
def create_customer_database_service(database_url: str = None) -> CustomerDatabaseService:
    """Factory function to create customer database service"""
    return CustomerDatabaseService(database_url)

# Async context manager for database operations
class CustomerDatabaseContext:
    """Async context manager for database operations"""
    
    def __init__(self, database_url: str = None):
        self.service = CustomerDatabaseService(database_url)
    
    async def __aenter__(self):
        await self.service.initialize()
        return self.service
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.service.close()