"""
KYC Database Service Layer with Interactive Query Optimization
Provides agent-optimized database operations for PostgreSQL, Neo4j, and Elasticsearch
"""

import asyncio
from typing import Dict, List, Any, Optional, Tuple, Union
from datetime import datetime, timedelta
import uuid
import json
import logging
from contextlib import asynccontextmanager

# Database connections
import asyncpg
from elasticsearch import AsyncElasticsearch
from neo4j import AsyncGraphDatabase

from agents.kyc.kyc_state_schemas import (
    CustomerProfile, TransactionData, KYCVerificationResult,
    CustomerType, RiskLevel, HITLRequest
)

logger = logging.getLogger(__name__)

class KYCDatabaseService:
    """
    Comprehensive database service for KYC agents
    Optimized for interactive queries and agent workflows
    """
    
    def __init__(
        self,
        postgres_dsn: str,
        elasticsearch_url: str,
        neo4j_uri: str,
        neo4j_user: str,
        neo4j_password: str
    ):
        self.postgres_dsn = postgres_dsn
        self.es_client = AsyncElasticsearch([elasticsearch_url])
        self.neo4j_driver = AsyncGraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))
        self.postgres_pool = None
        
    async def initialize(self):
        """Initialize database connections"""
        # Create PostgreSQL connection pool
        self.postgres_pool = await asyncpg.create_pool(
            self.postgres_dsn,
            min_size=5,
            max_size=20,
            command_timeout=30
        )
        
        logger.info("KYC Database Service initialized")
    
    async def close(self):
        """Close database connections"""
        if self.postgres_pool:
            await self.postgres_pool.close()
        await self.es_client.close()
        await self.neo4j_driver.close()
        
    @asynccontextmanager
    async def get_postgres_connection(self):
        """Get PostgreSQL connection from pool"""
        async with self.postgres_pool.acquire() as connection:
            yield connection
    
    # Customer Profile Operations (Optimized for Agents)
    
    async def get_customer_profile(self, customer_id: str) -> Optional[CustomerProfile]:
        """Get comprehensive customer profile for agent analysis with company_contacts support"""

        async with self.get_postgres_connection() as conn:
            # Get customer basic data from reorganized table structure
            try:
                import uuid
                uuid_obj = uuid.UUID(customer_id)
                customer_row = await conn.fetchrow(
                    "SELECT c.* FROM customers c WHERE c.id = $1",
                    uuid_obj
                )
            except (ValueError, TypeError):
                customer_row = await conn.fetchrow(
                    "SELECT c.* FROM customers c WHERE c.customer_number = $1",
                    customer_id
                )

            if not customer_row:
                return None

            # Get transaction summary for risk context
            transaction_summary = await conn.fetchrow(
                """
                SELECT COUNT(*) as transaction_count,
                       COALESCE(SUM(total_amount), 0) as total_volume,
                       MAX(sale_date) as last_transaction_date,
                       AVG(total_amount) as avg_transaction_size
                FROM sales
                WHERE customer_id = $1 AND sale_date > $2
                """,
                customer_row['id'],
                datetime.now() - timedelta(days=365)
            )

            # Get company contacts for corporate customers
            company_contacts = []
            if customer_row['customer_type'] == 'corporate':
                contact_rows = await conn.fetch(
                    """
                    SELECT contact_type, first_name, last_name, is_pep,
                           ownership_percentage, specific_role_title,
                           sanctions_check_status, verification_status, status
                    FROM company_contacts
                    WHERE customer_id = $1 AND deleted_at IS NULL AND status = 'active'
                    ORDER BY contact_type, ownership_percentage DESC NULLS LAST
                    """,
                    customer_row['id']
                )

                for contact in contact_rows:
                    company_contacts.append({
                        "contact_type": contact['contact_type'],
                        "name": f"{contact['first_name']} {contact['last_name']}",
                        "role": contact['specific_role_title'],
                        "ownership_percentage": float(contact['ownership_percentage']) if contact['ownership_percentage'] else None,
                        "is_pep": contact['is_pep'],
                        "sanctions_status": contact['sanctions_check_status'],
                        "verification_status": contact['verification_status']
                    })

            # Build customer profile with proper individual/corporate field separation
            if customer_row['customer_type'] == 'individual':
                # Individual customer - use personal fields
                name = f"{customer_row['first_name'] or ''} {customer_row['last_name'] or ''}".strip() or 'Unknown'
                pep_status = customer_row['is_pep']  # Only individuals can be PEPs
                company_info = None
                source_of_wealth = customer_row.get('source_of_wealth')
                source_of_funds = customer_row.get('source_of_income')  # Individual uses source_of_income

            else:
                # Corporate customer - use company fields
                name = customer_row['company_name'] or 'Unknown Company'
                pep_status = False  # Companies cannot be PEPs directly
                company_info = {
                    "name": customer_row['company_name'],
                    "incorporation_date": customer_row['incorporation_date'],
                    "jurisdiction": customer_row['jurisdiction_of_incorporation'],
                    "registration_number": customer_row['company_registration_number'],
                    "entity_type": customer_row['entity_type'],
                    "nature_of_business": customer_row['nature_of_business'],
                    "contacts": company_contacts
                }
                source_of_wealth = customer_row.get('source_of_wealth')
                source_of_funds = customer_row.get('source_of_funds')  # Corporate uses source_of_funds

            return CustomerProfile(
                customer_id=str(customer_row['id']),
                customer_type=CustomerType(customer_row['customer_type']),
                risk_category=RiskLevel(customer_row['compliance_risk_level'] or 'medium'),
                kyc_status=customer_row['kyc_status'] or 'pending',
                name=name,
                email=customer_row['email'],
                phone=customer_row['phone'],
                address={
                    "line1": customer_row['address_line1'],
                    "city": customer_row['city'],
                    "postal_code": customer_row['postal_code'],
                    "country": customer_row['country']
                } if customer_row['address_line1'] else None,
                company_info=company_info,
                pep_status=pep_status,
                is_pep=pep_status,
                identity_verified=customer_row.get('identity_verified', False),
                address_verified=customer_row.get('address_verified', False),
                source_verification_status=customer_row.get('source_verification_status', 'pending'),
                sanctions_matches=[] if customer_row['sanctions_screened'] else [],
                adverse_media_matches=[] if customer_row['adverse_media_screened'] else [],
                high_risk_jurisdiction=customer_row['country'] in ['AF', 'IR', 'KP'],
                declared_source_of_wealth=source_of_wealth,
                declared_source_of_funds=source_of_funds,
                investment_objectives=customer_row['investment_objectives'],
                trading_experience=customer_row['trading_experience'],
                annual_trading_limit=float(customer_row['annual_trading_limit']) if customer_row['annual_trading_limit'] else None,
                expected_monthly_volume=float(customer_row['expected_monthly_volume']) if customer_row['expected_monthly_volume'] else None,
                single_transaction_limit=float(customer_row['single_transaction_limit']) if customer_row['single_transaction_limit'] else None,
                compliance_status=customer_row.get('compliance_status', 'pending'),
                previous_sars=0,
                compliance_violations=[],
                last_review_date=None,
                next_review_due=None
            )
    
    async def get_customer_transaction_patterns(self, customer_id: str, days: int = 90) -> Dict[str, Any]:
        """Get customer transaction patterns for agent analysis"""
        
        async with self.get_postgres_connection() as conn:
            patterns = await conn.fetch(
                """
                SELECT 
                    DATE_TRUNC('week', sale_date) as week,
                    COUNT(*) as transaction_count,
                    SUM(total_amount) as weekly_volume,
                    AVG(total_amount) as avg_transaction,
                    STRING_AGG(DISTINCT delivery_method, ', ') as delivery_methods,
                    STRING_AGG(DISTINCT payment_method, ', ') as payment_methods
                FROM sales
                WHERE customer_id = $1 AND sale_date > $2
                GROUP BY DATE_TRUNC('week', sale_date)
                ORDER BY week DESC
                LIMIT 12
                """,
                uuid.UUID(customer_id) if isinstance(customer_id, str) else customer_id,
                datetime.now() - timedelta(days=days)
            )
            
            return {
                "weekly_patterns": [dict(row) for row in patterns],
                "analysis_period_days": days,
                "pattern_analysis": self._analyze_transaction_patterns([dict(row) for row in patterns])
            }
    
    async def get_similar_customers(
        self, 
        customer_profile: CustomerProfile, 
        similarity_factors: List[str] = None
    ) -> List[Dict[str, Any]]:
        """Find similar customers for comparative risk analysis"""
        
        if similarity_factors is None:
            similarity_factors = ["customer_type", "risk_category", "trading_experience"]
        
        async with self.get_postgres_connection() as conn:
            # Build dynamic query based on similarity factors
            where_conditions = []
            params = []
            param_count = 0
            
            if "customer_type" in similarity_factors:
                param_count += 1
                where_conditions.append(f"c.customer_type = ${param_count}")
                params.append(customer_profile.customer_type.value)
                
            if "risk_category" in similarity_factors:
                param_count += 1
                where_conditions.append(f"k.risk_category = ${param_count}")
                params.append(customer_profile.risk_category.value)
                
            if "trading_experience" in similarity_factors:
                param_count += 1
                where_conditions.append(f"c.trading_experience = ${param_count}")
                params.append(customer_profile.trading_experience)
            
            # Exclude the current customer
            param_count += 1
            where_conditions.append(f"c.id != ${param_count}")
            params.append(customer_profile.customer_id)
            
            where_clause = "WHERE " + " AND ".join(where_conditions) if where_conditions else ""
            
            similar_customers = await conn.fetch(
                f"""
                SELECT c.id, c.customer_number, c.first_name, c.last_name, c.company_name,
                       c.customer_type, c.trading_experience,
                       c.compliance_risk_level, c.kyc_status,
                       COUNT(s.id) as transaction_count,
                       COALESCE(AVG(s.total_amount), 0) as avg_transaction_size
                FROM customers c
                LEFT JOIN sales s ON c.id = s.customer_id AND s.sale_date > $1
                {where_clause}
                GROUP BY c.id, c.customer_number, c.first_name, c.last_name, c.company_name,
                         c.customer_type, c.trading_experience, c.compliance_risk_level, c.kyc_status
                ORDER BY transaction_count DESC
                LIMIT 10
                """,
                datetime.now() - timedelta(days=90),
                *params
            )
            
            return [
                {
                    "customer_id": str(row['id']),
                    "customer_number": row['customer_number'],
                    "name": f"{row['first_name'] or ''} {row['last_name'] or ''}".strip() or row['company_name'],
                    "similarity_score": self._calculate_similarity_score(customer_profile, dict(row)),
                    "risk_comparison": {
                        "compliance_risk_level": row['compliance_risk_level'],
                        "kyc_status": row['kyc_status']
                    },
                    "activity_comparison": {
                        "transaction_count": row['transaction_count'],
                        "avg_transaction_size": float(row['avg_transaction_size']) if row['avg_transaction_size'] else 0
                    }
                }
                for row in similar_customers
            ]
    
    # Company Contacts Management (Corporate Customers)

    async def create_company_contact(self, customer_id: str, contact_data: Dict[str, Any]) -> Optional[str]:
        """Create a new company contact for corporate customers"""

        logger.info(f"🔧 DB CREATE DEBUG: Received contact_data: {contact_data}")

        async with self.get_postgres_connection() as conn:
            try:
                # First, try to find customer by UUID, then by customer_number
                customer_uuid = None
                customer_type = None

                try:
                    # Try as UUID first
                    customer_uuid = uuid.UUID(customer_id)
                    customer_type = await conn.fetchval(
                        "SELECT customer_type FROM customers WHERE id = $1",
                        customer_uuid
                    )
                except ValueError:
                    # Not a valid UUID, try as customer_number
                    result = await conn.fetchrow(
                        "SELECT id, customer_type FROM customers WHERE customer_number = $1",
                        customer_id
                    )
                    if result:
                        customer_uuid = result['id']
                        customer_type = result['customer_type']

                if not customer_uuid or not customer_type:
                    logger.error(f"Customer not found: {customer_id}")
                    return None

                # Verify the customer is corporate type
                customer_check = customer_type

                if customer_check != 'corporate':
                    logger.error(f"Cannot add company contacts to {customer_check} customer")
                    return None

                # Generate contact ID
                contact_id = str(uuid.uuid4())

                # Prepare contact data for insertion
                insert_data = {
                    'id': contact_id,
                    'customer_id': customer_uuid,  # Use the resolved UUID
                    'contact_type': contact_data.get('contact_type'),
                    'specific_role_title': contact_data.get('specific_role_title'),
                    'first_name': contact_data.get('first_name'),
                    'last_name': contact_data.get('last_name'),
                    'date_of_birth': contact_data.get('date_of_birth'),
                    'nationality': contact_data.get('nationality'),
                    'email': contact_data.get('email'),
                    'phone': contact_data.get('phone'),
                    'ownership_percentage': contact_data.get('ownership_percentage'),
                    'is_pep': contact_data.get('is_pep', False),
                    'identity_verified': contact_data.get('identity_verified', False),
                    'created_by': contact_data.get('created_by', 'kyc_system')
                }

                # Build dynamic insert query for non-null values
                columns = [k for k, v in insert_data.items() if v is not None]
                values = [insert_data[k] for k in columns]
                placeholders = [f'${i+1}' for i in range(len(values))]

                query = f"""
                INSERT INTO company_contacts ({', '.join(columns)})
                VALUES ({', '.join(placeholders)})
                RETURNING id
                """

                result = await conn.fetchval(query, *values)
                logger.info(f"Created company contact: {contact_data.get('first_name')} {contact_data.get('last_name')} for customer {customer_id}")
                return result

            except Exception as e:
                logger.error(f"Failed to create company contact: {e}")
                return None

    async def update_company_contact_verification(
        self,
        contact_id: str,
        verification_data: Dict[str, Any]
    ) -> bool:
        """Update verification status for a company contact"""

        async with self.get_postgres_connection() as conn:
            try:
                # Build dynamic update query
                update_fields = []
                values = []
                param_count = 0

                for field, value in verification_data.items():
                    if field in ['identity_verified', 'address_verified', 'sanctions_check_status',
                                'watchlist_check_status', 'adverse_media_check_status', 'is_pep',
                                'verification_status', 'edd_required', 'individual_risk_level']:
                        param_count += 1
                        update_fields.append(f"{field} = ${param_count}")
                        values.append(value)

                if not update_fields:
                    return False

                # Add updated_at
                param_count += 1
                update_fields.append(f"updated_at = ${param_count}")
                values.append(datetime.now())

                # Add contact_id for WHERE clause (handle both string and UUID objects)
                param_count += 1
                if isinstance(contact_id, str):
                    values.append(uuid.UUID(contact_id))
                else:
                    values.append(contact_id)  # Already a UUID object

                query = f"""
                UPDATE company_contacts
                SET {', '.join(update_fields)}
                WHERE id = ${param_count}
                """

                result = await conn.execute(query, *values)
                return result != 'UPDATE 0'

            except Exception as e:
                logger.error(f"Failed to update company contact verification: {e}")
                return False

    async def get_company_contacts(self, customer_id: str) -> List[Dict[str, Any]]:
        """Get all company contacts for a corporate customer"""

        async with self.get_postgres_connection() as conn:
            try:
                # Resolve customer_id to UUID (same logic as create_company_contact)
                customer_uuid = None
                try:
                    customer_uuid = uuid.UUID(customer_id)
                except ValueError:
                    result = await conn.fetchval(
                        "SELECT id FROM customers WHERE customer_number = $1",
                        customer_id
                    )
                    if result:
                        customer_uuid = result

                if not customer_uuid:
                    logger.error(f"Customer not found: {customer_id}")
                    return []

                contacts = await conn.fetch(
                    """
                    SELECT * FROM company_contacts
                    WHERE customer_id = $1 AND deleted_at IS NULL
                    ORDER BY contact_type, ownership_percentage DESC NULLS LAST
                    """,
                    customer_uuid
                )

                result = [dict(contact) for contact in contacts]
                logger.info(f"🔧 DB RETRIEVE DEBUG: Retrieved {len(result)} contacts from database")
                for i, contact in enumerate(result):
                    logger.info(f"🔧 DB RETRIEVE DEBUG: Contact {i+1}: nationality={contact.get('nationality')}, ownership_percentage={contact.get('ownership_percentage')}, name={contact.get('first_name')} {contact.get('last_name')}")

                return result

            except Exception as e:
                logger.error(f"Failed to get company contacts: {e}")
                return []

    # Transaction/Sales Creation and Management
    
    async def create_sale(self, sale_data: Dict[str, Any]) -> Optional[str]:
        """Create new sale/transaction record"""
        
        async with self.get_postgres_connection() as conn:
            try:
                # Check for existing sale with same reference to prevent duplicates
                sale_reference = sale_data.get('sale_reference')
                if sale_reference:
                    existing_sale = await conn.fetchrow(
                        "SELECT id FROM sales WHERE sale_reference = $1", 
                        sale_reference
                    )
                    if existing_sale:
                        logger.warning(f"Sale with reference {sale_reference} already exists: {existing_sale['id']}")
                        return str(existing_sale['id'])  # Return existing sale ID instead of creating duplicate
                
                # Generate sale ID
                sale_id = str(uuid.uuid4())
                
                # Prepare data for insertion matching sales table schema
                insert_data = {
                    'id': sale_id,
                    'sale_reference': sale_data.get('sale_reference'),
                    'customer_id': sale_data.get('customer_id'),
                    'product_id': sale_data.get('product_id'),
                    'sale_date': datetime.fromisoformat(sale_data.get('sale_date', datetime.now().isoformat())),
                    'sale_type': sale_data.get('sale_type', 'standard_sale'),
                    'sale_status': sale_data.get('sale_status', 'pending'),
                    'quantity': int(sale_data.get('quantity', 1)),
                    'unit_price_usd': float(sale_data.get('unit_price_usd', 0)),
                    'total_product_value': float(sale_data.get('total_product_value', 0)),
                    'spot_price_at_sale': float(sale_data.get('spot_price_at_sale', 0)),
                    'premium_percentage': float(sale_data.get('premium_percentage', 0)),
                    'premium_amount': float(sale_data.get('premium_amount', 0)),
                    'shipping_cost': float(sale_data.get('shipping_cost', 0)),
                    'insurance_cost': float(sale_data.get('insurance_cost', 0)),
                    'handling_fee': float(sale_data.get('handling_fee', 0)),
                    'storage_fee': float(sale_data.get('storage_fee', 0)),
                    'other_fees': float(sale_data.get('other_fees', 0)),
                    'subtotal': float(sale_data.get('subtotal', 0)),
                    'tax_amount': float(sale_data.get('tax_amount', 0)),
                    'total_amount': float(sale_data.get('total_amount', 0)),
                    'currency': sale_data.get('currency', 'USD'),
                    'payment_method': sale_data.get('payment_method'),
                    'payment_status': sale_data.get('payment_status', 'pending'),
                    'payment_reference': sale_data.get('payment_reference', ''),
                    'delivery_method': sale_data.get('delivery_method'),
                    'delivery_address': sale_data.get('delivery_address', ''),
                    'storage_location': sale_data.get('storage_location', ''),
                    'vault_account_reference': sale_data.get('vault_account_reference', ''),
                    'aml_check_required': sale_data.get('aml_check_required', False),
                    'aml_check_completed': sale_data.get('aml_check_completed', False),
                    'source_of_funds_verified': sale_data.get('source_of_funds_verified', False),
                    'large_transaction_reported': sale_data.get('large_transaction_reported', False),
                    'customer_notes': sale_data.get('customer_notes', ''),
                    'internal_notes': sale_data.get('internal_notes', ''),
                    'special_instructions': sale_data.get('special_instructions', ''),
                    'external_order_id': sale_data.get('external_order_id', ''),
                    'crm_reference': sale_data.get('crm_reference', ''),
                    'accounting_reference': sale_data.get('accounting_reference', ''),
                    'created_by': sale_data.get('created_by', 'system')
                }
                
                # Build dynamic insert query
                columns = [k for k, v in insert_data.items() if v is not None and v != '']
                values = [insert_data[k] for k in columns]
                placeholders = [f'${i+1}' for i in range(len(values))]
                
                query = f"""
                INSERT INTO sales ({', '.join(columns)})
                VALUES ({', '.join(placeholders)})
                RETURNING id, sale_reference
                """
                
                result = await conn.fetchrow(query, *values)
                
                logger.info(f"Created sale: {result['sale_reference']} (ID: {result['id']})")
                return result['id']
                
            except Exception as e:
                logger.error(f"Failed to create sale: {e}")
                return None
    
    async def get_sale_by_id(self, sale_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve sale by ID"""
        
        async with self.get_postgres_connection() as conn:
            try:
                query = "SELECT * FROM sales WHERE id = $1"
                result = await conn.fetchrow(query, sale_id)
                
                if result:
                    return dict(result)
                return None
                
            except Exception as e:
                logger.error(f"Failed to retrieve sale {sale_id}: {e}")
                return None

    # Transaction Monitoring (Agent-Optimized)
    
    async def analyze_transaction_risk(
        self, 
        transaction_data: TransactionData,
        customer_profile: CustomerProfile
    ) -> Dict[str, Any]:
        """Comprehensive transaction risk analysis for agents"""
        
        async with self.get_postgres_connection() as conn:
            # Get customer transaction history
            historical_transactions = await conn.fetch(
                """
                SELECT total_amount, sale_date, payment_method, delivery_method
                FROM sales
                WHERE customer_id = $1 AND sale_date > $2
                ORDER BY sale_date DESC
                LIMIT 20
                """,
                customer_profile.customer_id,
                datetime.now() - timedelta(days=180)
            )
            
            # Analyze velocity patterns
            velocity_analysis = self._analyze_transaction_velocity(
                transaction_data, 
                [dict(row) for row in historical_transactions]
            )
            
            # Check against customer declared patterns
            pattern_consistency = self._check_pattern_consistency(
                transaction_data,
                customer_profile,
                [dict(row) for row in historical_transactions]
            )
            
            # Threshold breach analysis
            threshold_analysis = await self._analyze_threshold_breaches(
                conn, transaction_data, customer_profile
            )
            
            # Geographic risk analysis
            geographic_risk = await self._analyze_geographic_risk(conn, transaction_data)
            
            return {
                "overall_risk_score": self._calculate_transaction_risk_score(
                    velocity_analysis, pattern_consistency, threshold_analysis, geographic_risk
                ),
                "velocity_analysis": velocity_analysis,
                "pattern_consistency": pattern_consistency,
                "threshold_analysis": threshold_analysis,
                "geographic_risk": geographic_risk,
                "recommendations": self._generate_transaction_recommendations(
                    velocity_analysis, pattern_consistency, threshold_analysis
                ),
                "requires_enhanced_review": self._requires_enhanced_review(
                    velocity_analysis, pattern_consistency, threshold_analysis
                ),
                "auto_block_recommended": self._should_auto_block(
                    velocity_analysis, threshold_analysis, geographic_risk
                )
            }
    
    # Investigation Support
    
    async def build_customer_network_graph(self, customer_id: str, depth: int = 2) -> Dict[str, Any]:
        """Build customer relationship network using Neo4j"""
        
        async with self.neo4j_driver.session() as session:
            result = await session.run(
                """
                MATCH (c:Customer {id: $customer_id})
                OPTIONAL MATCH path = (c)-[*1..$depth]-(related)
                WHERE related:Customer OR related:Transaction OR related:Account
                RETURN c, path, related
                LIMIT 100
                """,
                customer_id=customer_id,
                depth=depth
            )
            
            nodes = []
            relationships = []
            
            async for record in result:
                # Process nodes and relationships
                if record["path"]:
                    for node in record["path"].nodes:
                        nodes.append({
                            "id": node.id,
                            "labels": list(node.labels),
                            "properties": dict(node)
                        })
                    
                    for rel in record["path"].relationships:
                        relationships.append({
                            "id": rel.id,
                            "type": rel.type,
                            "start_node": rel.start_node.id,
                            "end_node": rel.end_node.id,
                            "properties": dict(rel)
                        })
            
            return {
                "center_customer_id": customer_id,
                "nodes": nodes,
                "relationships": relationships,
                "network_analysis": self._analyze_customer_network(nodes, relationships),
                "risk_indicators": self._identify_network_risk_indicators(nodes, relationships)
            }
    
    async def search_compliance_history(
        self, 
        customer_id: Optional[str] = None,
        search_terms: List[str] = None,
        date_range: Tuple[datetime, datetime] = None
    ) -> List[Dict[str, Any]]:
        """Search compliance history using Elasticsearch"""
        
        # Build Elasticsearch query
        must_clauses = []
        
        if customer_id:
            must_clauses.append({"term": {"customer_id": customer_id}})
            
        if search_terms:
            must_clauses.append({
                "multi_match": {
                    "query": " ".join(search_terms),
                    "fields": ["case_title", "case_description", "resolution_summary"]
                }
            })
        
        if date_range:
            must_clauses.append({
                "range": {
                    "reported_date": {
                        "gte": date_range[0].isoformat(),
                        "lte": date_range[1].isoformat()
                    }
                }
            })
        
        query = {"bool": {"must": must_clauses}} if must_clauses else {"match_all": {}}
        
        try:
            result = await self.es_client.search(
                index="compliance_cases",
                body={
                    "query": query,
                    "sort": [{"reported_date": {"order": "desc"}}],
                    "size": 50
                }
            )
            
            return [
                {
                    "case_id": hit["_source"]["case_id"],
                    "customer_id": hit["_source"]["customer_id"],
                    "case_type": hit["_source"]["case_type"],
                    "case_title": hit["_source"]["case_title"],
                    "reported_date": hit["_source"]["reported_date"],
                    "status": hit["_source"]["status"],
                    "compliance_risk_level": hit["_source"]["compliance_risk_level"],
                    "resolution_summary": hit["_source"].get("resolution_summary", ""),
                    "relevance_score": hit["_score"]
                }
                for hit in result["hits"]["hits"]
            ]
            
        except Exception as e:
            logger.error(f"Elasticsearch compliance search failed: {e}")
            return []
    
    # Agent-Specific Optimized Queries
    
    async def get_agent_context_data(
        self, 
        customer_id: str, 
        context_type: str = "comprehensive"
    ) -> Dict[str, Any]:
        """Get comprehensive context data optimized for agent decision making"""
        
        if context_type == "comprehensive":
            # Parallel data gathering for speed
            customer_task = self.get_customer_profile(customer_id)
            patterns_task = self.get_customer_transaction_patterns(customer_id)
            similar_task = self.get_similar_customers(await customer_task) if customer_task else None
            network_task = self.build_customer_network_graph(customer_id, depth=1)
            compliance_task = self.search_compliance_history(customer_id=customer_id)
            
            # Wait for all data
            results = await asyncio.gather(
                customer_task,
                patterns_task,
                network_task,
                compliance_task,
                return_exceptions=True
            )
            
            customer_profile = results[0] if not isinstance(results[0], Exception) else None
            transaction_patterns = results[1] if not isinstance(results[1], Exception) else {}
            network_graph = results[2] if not isinstance(results[2], Exception) else {}
            compliance_history = results[3] if not isinstance(results[3], Exception) else []
            
            # Get similar customers if we have a valid profile
            similar_customers = []
            if customer_profile:
                try:
                    similar_customers = await self.get_similar_customers(customer_profile)
                except Exception as e:
                    logger.warning(f"Could not get similar customers: {e}")
            
            return {
                "customer_profile": customer_profile,
                "transaction_patterns": transaction_patterns,
                "similar_customers": similar_customers,
                "network_graph": network_graph,
                "compliance_history": compliance_history,
                "context_completeness": self._assess_context_completeness(
                    customer_profile, transaction_patterns, network_graph, compliance_history
                ),
                "agent_recommendations": self._generate_context_based_recommendations(
                    customer_profile, transaction_patterns, compliance_history
                )
            }
        
        else:
            # Lightweight context for quick decisions
            customer_profile = await self.get_customer_profile(customer_id)
            recent_transactions = await self.get_customer_transaction_patterns(customer_id, days=30)
            
            return {
                "customer_profile": customer_profile,
                "recent_activity": recent_transactions,
                "quick_risk_assessment": self._quick_risk_assessment(customer_profile, recent_transactions)
            }
    
    # Private helper methods
    
    def _analyze_transaction_patterns(self, weekly_data: List[Dict]) -> Dict[str, Any]:
        """Analyze transaction patterns for suspicious behavior"""
        if not weekly_data:
            return {"pattern_type": "insufficient_data"}
        
        volumes = [row["weekly_volume"] for row in weekly_data if row["weekly_volume"]]
        counts = [row["transaction_count"] for row in weekly_data]
        
        if not volumes:
            return {"pattern_type": "no_transactions"}
        
        avg_volume = sum(volumes) / len(volumes)
        volume_variance = sum((v - avg_volume) ** 2 for v in volumes) / len(volumes)
        
        return {
            "pattern_type": "regular" if volume_variance < (avg_volume * 0.5) else "irregular",
            "avg_weekly_volume": avg_volume,
            "volume_variance": volume_variance,
            "trend": "increasing" if volumes[0] > volumes[-1] else "decreasing" if volumes[0] < volumes[-1] else "stable",
            "suspicious_indicators": self._identify_suspicious_patterns(weekly_data)
        }
    
    def _identify_suspicious_patterns(self, weekly_data: List[Dict]) -> List[str]:
        """Identify suspicious transaction patterns"""
        indicators = []
        
        if not weekly_data:
            return indicators
        
        volumes = [row["weekly_volume"] for row in weekly_data if row["weekly_volume"]]
        
        if len(volumes) > 1:
            # Check for sudden spikes
            avg_volume = sum(volumes) / len(volumes)
            for volume in volumes[:3]:  # Check recent weeks
                if volume > avg_volume * 3:
                    indicators.append("sudden_volume_spike")
                    break
            
            # Check for structured patterns (potential structuring)
            if len(set(volumes)) < len(volumes) * 0.3:  # Too many similar amounts
                indicators.append("potential_structuring")
        
        return indicators
    
    def _calculate_similarity_score(self, profile1: CustomerProfile, profile2_dict: Dict) -> float:
        """Calculate similarity score between customers"""
        score = 0.0
        factors = 0
        
        # Customer type match
        if profile1.customer_type.value == profile2_dict.get("customer_type"):
            score += 0.3
        factors += 0.3
        
        # Risk category similarity
        risk_map = {"low": 1, "medium": 2, "high": 3, "critical": 4}
        risk1 = risk_map.get(profile1.risk_category.value, 2)
        risk2 = risk_map.get(profile2_dict.get("risk_category", "medium"), 2)
        risk_similarity = 1 - abs(risk1 - risk2) / 3
        score += risk_similarity * 0.4
        factors += 0.4
        
        # Trading experience
        if profile1.trading_experience == profile2_dict.get("trading_experience"):
            score += 0.3
        factors += 0.3
        
        return score / factors if factors > 0 else 0.0
    
    def _analyze_transaction_velocity(self, new_transaction: TransactionData, history: List[Dict]) -> Dict[str, Any]:
        """Analyze transaction velocity patterns"""
        if not history:
            return {"velocity_risk": "no_history", "risk_score": 0.5}
        
        # Calculate recent transaction frequency
        recent_transactions = [
            t for t in history 
            if datetime.fromisoformat(str(t["sale_date"])) > datetime.now() - timedelta(days=30)
        ]
        
        monthly_frequency = len(recent_transactions)
        monthly_volume = sum(float(t["total_amount"]) for t in recent_transactions)
        
        # Compare with new transaction
        velocity_risk_score = 0.0
        risk_indicators = []
        
        if monthly_frequency > 10:  # High frequency
            velocity_risk_score += 0.3
            risk_indicators.append("high_frequency")
        
        # Check against customer's declared monthly volume limit instead of arbitrary amount
        # This function would need customer context to work properly
        
        # Check for burst patterns
        daily_transactions = {}
        for t in recent_transactions:
            date = datetime.fromisoformat(str(t["sale_date"])).date()
            daily_transactions[date] = daily_transactions.get(date, 0) + 1
        
        max_daily = max(daily_transactions.values()) if daily_transactions else 0
        if max_daily > 5:
            velocity_risk_score += 0.3
            risk_indicators.append("burst_pattern")
        
        return {
            "velocity_risk": "high" if velocity_risk_score > 0.6 else "medium" if velocity_risk_score > 0.3 else "low",
            "risk_score": velocity_risk_score,
            "monthly_frequency": monthly_frequency,
            "monthly_volume": monthly_volume,
            "risk_indicators": risk_indicators
        }
    
    def _check_pattern_consistency(
        self, 
        new_transaction: TransactionData,
        customer_profile: CustomerProfile,
        history: List[Dict]
    ) -> Dict[str, Any]:
        """Check transaction consistency with customer profile and history"""
        
        consistency_score = 1.0
        inconsistencies = []
        
        # Check amount consistency
        if history:
            avg_amount = sum(float(t["total_amount"]) for t in history) / len(history)
            if new_transaction.amount > avg_amount * 5:
                consistency_score -= 0.3
                inconsistencies.append("unusual_amount")
        
        # Check payment method consistency
        if history:
            common_payment_methods = set(t["payment_method"] for t in history[-10:])
            if new_transaction.payment_method not in common_payment_methods:
                consistency_score -= 0.2
                inconsistencies.append("unusual_payment_method")
        
        # Check against customer limits
        if customer_profile.annual_trading_limit:
            if new_transaction.amount > customer_profile.annual_trading_limit * 0.5:  # Single transaction > 50% of annual limit
                consistency_score -= 0.3
                inconsistencies.append("exceeds_expected_transaction_size")
        
        return {
            "consistency_score": max(consistency_score, 0.0),
            "consistency_level": "high" if consistency_score > 0.8 else "medium" if consistency_score > 0.5 else "low",
            "inconsistencies": inconsistencies
        }
    
    async def _analyze_threshold_breaches(
        self,
        conn,
        transaction_data: TransactionData,
        customer_profile: CustomerProfile
    ) -> Dict[str, Any]:
        """Analyze regulatory and internal threshold breaches"""
        
        breaches = []
        
        # Cash transaction thresholds (€10,000 for precious metals)
        if transaction_data.cash_equivalent and transaction_data.amount > 10000:
            breaches.append({
                "threshold_type": "cash_transaction_limit",
                "threshold_value": 10000,
                "actual_value": transaction_data.amount,
                "severity": "high",
                "regulatory_requirement": "UK Money Laundering Regulations 2017"
            })
        
        # Single transaction reporting threshold (€15,000)
        if transaction_data.amount > 15000:
            breaches.append({
                "threshold_type": "single_transaction_reporting",
                "threshold_value": 15000,
                "actual_value": transaction_data.amount,
                "severity": "medium",
                "regulatory_requirement": "Occasional transaction CDD requirement"
            })
        
        # Customer-specific limits
        if customer_profile.annual_trading_limit and transaction_data.amount > customer_profile.annual_trading_limit:
            breaches.append({
                "threshold_type": "customer_limit_breach",
                "threshold_value": customer_profile.annual_trading_limit,
                "actual_value": transaction_data.amount,
                "severity": "high",
                "regulatory_requirement": "Internal risk management"
            })
        
        return {
            "breaches": breaches,
            "breach_count": len(breaches),
            "highest_severity": max([b["severity"] for b in breaches], default="none"),
            "requires_reporting": any(b["severity"] == "high" for b in breaches)
        }
    
    async def _analyze_geographic_risk(self, conn, transaction_data: TransactionData) -> Dict[str, Any]:
        """Analyze geographic risk factors"""
        
        risk_score = 0.0
        risk_factors = []
        
        # High-risk jurisdictions (simplified example)
        high_risk_countries = ["AF", "IR", "KP", "MM"]  # Afghanistan, Iran, North Korea, Myanmar
        
        if transaction_data.cross_border:
            risk_score += 0.3
            risk_factors.append("cross_border_transaction")
            
            # Check delivery location against high-risk countries
            # This would involve parsing the delivery address
            # For now, using a placeholder
            if transaction_data.delivery_address and any(country in transaction_data.delivery_address for country in high_risk_countries):
                risk_score += 0.5
                risk_factors.append("high_risk_destination")
        
        return {
            "geographic_risk_score": min(risk_score, 1.0),
            "compliance_risk_level": "high" if risk_score > 0.6 else "medium" if risk_score > 0.3 else "low",
            "risk_factors": risk_factors
        }
    
    def _calculate_transaction_risk_score(
        self, 
        velocity_analysis: Dict,
        pattern_consistency: Dict,
        threshold_analysis: Dict,
        geographic_risk: Dict
    ) -> float:
        """Calculate overall transaction risk score"""
        
        velocity_score = velocity_analysis.get("risk_score", 0.0) * 0.3
        consistency_score = (1 - pattern_consistency.get("consistency_score", 1.0)) * 0.3
        threshold_score = len(threshold_analysis.get("breaches", [])) * 0.2 if len(threshold_analysis.get("breaches", [])) <= 1 else 0.2
        geo_score = geographic_risk.get("geographic_risk_score", 0.0) * 0.2
        
        return min(velocity_score + consistency_score + threshold_score + geo_score, 1.0)
    
    def _generate_transaction_recommendations(
        self,
        velocity_analysis: Dict,
        pattern_consistency: Dict,
        threshold_analysis: Dict
    ) -> List[str]:
        """Generate recommendations based on transaction analysis"""
        
        recommendations = []
        
        if velocity_analysis.get("risk_score", 0) > 0.6:
            recommendations.append("Enhanced monitoring recommended due to high transaction velocity")
        
        if pattern_consistency.get("consistency_score", 1.0) < 0.5:
            recommendations.append("Customer interview recommended due to unusual transaction pattern")
        
        if threshold_analysis.get("breach_count", 0) > 0:
            recommendations.append("Regulatory reporting may be required due to threshold breaches")
        
        if not recommendations:
            recommendations.append("Transaction appears within normal parameters")
        
        return recommendations
    
    def _requires_enhanced_review(
        self,
        velocity_analysis: Dict,
        pattern_consistency: Dict,
        threshold_analysis: Dict
    ) -> bool:
        """Determine if transaction requires enhanced review"""
        
        return (
            velocity_analysis.get("risk_score", 0) > 0.7 or
            pattern_consistency.get("consistency_score", 1.0) < 0.4 or
            threshold_analysis.get("breach_count", 0) > 1 or
            any(b["severity"] == "high" for b in threshold_analysis.get("breaches", []))
        )
    
    def _should_auto_block(
        self,
        velocity_analysis: Dict,
        threshold_analysis: Dict,
        geographic_risk: Dict
    ) -> bool:
        """Determine if transaction should be automatically blocked"""
        
        return (
            velocity_analysis.get("risk_score", 0) > 0.9 or
            geographic_risk.get("geographic_risk_score", 0) > 0.8 or
            any(b["severity"] == "high" and "cash" in b["threshold_type"] for b in threshold_analysis.get("breaches", []))
        )
    
    def _analyze_customer_network(self, nodes: List[Dict], relationships: List[Dict]) -> Dict[str, Any]:
        """Analyze customer network for risk indicators"""
        
        return {
            "network_size": len(nodes),
            "connection_count": len(relationships),
            "network_density": len(relationships) / max(len(nodes) * (len(nodes) - 1) / 2, 1),
            "risk_analysis": "comprehensive_network_analysis_would_be_performed_here"
        }
    
    def _identify_network_risk_indicators(self, nodes: List[Dict], relationships: List[Dict]) -> List[str]:
        """Identify risk indicators from network analysis"""
        
        indicators = []
        
        if len(nodes) > 20:
            indicators.append("large_network")
        
        if len(relationships) > len(nodes) * 2:
            indicators.append("highly_connected")
        
        return indicators
    
    def _assess_context_completeness(self, profile, patterns, network, compliance) -> Dict[str, Any]:
        """Assess completeness of gathered context data"""
        
        completeness_score = 0.0
        available_data = []
        missing_data = []
        
        if profile:
            completeness_score += 0.4
            available_data.append("customer_profile")
        else:
            missing_data.append("customer_profile")
        
        if patterns:
            completeness_score += 0.3
            available_data.append("transaction_patterns")
        else:
            missing_data.append("transaction_patterns")
        
        if network:
            completeness_score += 0.2
            available_data.append("network_graph")
        else:
            missing_data.append("network_graph")
        
        if compliance:
            completeness_score += 0.1
            available_data.append("compliance_history")
        else:
            missing_data.append("compliance_history")
        
        return {
            "completeness_score": completeness_score,
            "available_data": available_data,
            "missing_data": missing_data,
            "sufficiency": "complete" if completeness_score > 0.8 else "partial" if completeness_score > 0.4 else "insufficient"
        }
    
    def _generate_context_based_recommendations(self, profile, patterns, compliance_history) -> List[str]:
        """Generate recommendations based on available context"""
        
        recommendations = []
        
        if profile and profile.risk_category == RiskLevel.HIGH:
            recommendations.append("High-risk customer requires enhanced monitoring")
        
        if patterns and patterns.get("pattern_analysis", {}).get("pattern_type") == "irregular":
            recommendations.append("Irregular transaction patterns detected - consider investigation")
        
        if compliance_history and len(compliance_history) > 0:
            recommendations.append("Previous compliance history exists - review for patterns")
        
        if not recommendations:
            recommendations.append("Customer appears to be low-risk based on available data")
        
        return recommendations
    
    def _quick_risk_assessment(self, profile, recent_transactions) -> Dict[str, Any]:
        """Quick risk assessment for lightweight context"""
        
        risk_score = 0.0
        
        if profile:
            if profile.risk_category == RiskLevel.HIGH:
                risk_score += 0.4
            elif profile.risk_category == RiskLevel.CRITICAL:
                risk_score += 0.6
            
            if profile.pep_status:
                risk_score += 0.3
            
            if profile.sanctions_matches:
                risk_score += 0.4
        
        if recent_transactions:
            transaction_count = len(recent_transactions.get("weekly_patterns", []))
            if transaction_count > 10:
                risk_score += 0.2
        
        return {
            "quick_risk_score": min(risk_score, 1.0),
            "compliance_risk_level": "high" if risk_score > 0.6 else "medium" if risk_score > 0.3 else "low",
            "primary_risk_factors": self._identify_primary_risk_factors(profile, recent_transactions)
        }
    
    def _identify_primary_risk_factors(self, profile, recent_transactions) -> List[str]:
        """Identify primary risk factors for quick assessment"""
        
        factors = []
        
        if profile:
            if profile.pep_status:
                factors.append("pep_status")
            if profile.sanctions_matches:
                factors.append("sanctions_matches")
            if profile.risk_category in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
                factors.append("high_risk_category")
        
        if recent_transactions:
            patterns = recent_transactions.get("pattern_analysis", {})
            if patterns.get("pattern_type") == "irregular":
                factors.append("irregular_patterns")
        
        return factors