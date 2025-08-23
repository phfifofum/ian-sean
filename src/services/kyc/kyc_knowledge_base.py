"""
KYC Knowledge Base Service
Manages AML regulations and internal policy documents in Elasticsearch
"""

import json
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from elasticsearch import Elasticsearch
from pydantic import BaseModel

class KYCDocument(BaseModel):
    """KYC knowledge document model"""
    id: str
    title: str
    content: str
    document_type: str  # "aml_regulation", "internal_policy", "guidance", "procedure"
    category: str  # "customer_onboarding", "transaction_monitoring", "reporting", etc.
    customer_types: List[str]  # ["individual", "corporate", "high_risk", "pep"]
    jurisdiction: str  # "UK", "EU", "US", etc.
    effective_date: str
    last_updated: str
    tags: List[str]
    source_url: Optional[str] = None

class KYCKnowledgeBaseService:
    """Service for managing KYC regulatory and policy knowledge"""
    
    def __init__(self, elasticsearch_client: Elasticsearch):
        self.es = elasticsearch_client
        self.index_name = "kyc_knowledge_base"
        
    async def initialize_knowledge_base(self):
        """Initialize Elasticsearch index and populate with AML regulations and internal policies"""
        
        # Create index with proper mapping
        mapping = {
            "mappings": {
                "properties": {
                    "id": {"type": "keyword"},
                    "title": {"type": "text", "analyzer": "english"},
                    "content": {"type": "text", "analyzer": "english"},
                    "document_type": {"type": "keyword"},
                    "category": {"type": "keyword"},
                    "customer_types": {"type": "keyword"},
                    "jurisdiction": {"type": "keyword"},
                    "effective_date": {"type": "date"},
                    "last_updated": {"type": "date"},
                    "tags": {"type": "keyword"},
                    "source_url": {"type": "keyword"}
                }
            }
        }
        
        if not self.es.indices.exists(index=self.index_name):
            self.es.indices.create(index=self.index_name, body=mapping)
            
        # Populate with UK AML regulations
        await self._populate_aml_regulations()
        
        # Populate with internal company policies
        await self._populate_internal_policies()
        
    async def _populate_aml_regulations(self):
        """Populate with UK Money Laundering Regulations"""
        
        aml_documents = [
            {
                "title": "Customer Due Diligence Requirements",
                "content": """
                Under UK Money Laundering Regulations 2017, firms must conduct customer due diligence (CDD) when:
                - Establishing a business relationship
                - Carrying out an occasional transaction of €15,000 or more
                - Suspecting money laundering or terrorist financing
                - Doubting the authenticity of previously obtained customer identification data
                
                CDD measures include:
                1. Identifying the customer and verifying their identity using reliable, independent sources
                2. Identifying beneficial owners (individuals who ultimately own or control >25% of shares/voting rights)
                3. Obtaining information on the purpose and intended nature of the business relationship
                4. Conducting ongoing monitoring of the business relationship
                
                For precious metals dealers, enhanced due diligence is required for:
                - Cash transactions over €10,000
                - Customers from high-risk third countries
                - Politically exposed persons (PEPs)
                - Complex or unusually large transactions without apparent economic or lawful purpose
                """,
                "document_type": "aml_regulation",
                "category": "customer_onboarding",
                "customer_types": ["individual", "corporate"],
                "jurisdiction": "UK",
                "tags": ["cdd", "customer_identification", "beneficial_ownership", "enhanced_due_diligence"]
            },
            {
                "title": "Enhanced Due Diligence for High-Risk Customers",
                "content": """
                Enhanced Due Diligence (EDD) must be applied to high-risk business relationships including:
                
                1. Politically Exposed Persons (PEPs):
                   - Obtain senior management approval before establishing business relationship
                   - Take adequate measures to establish source of wealth and funds
                   - Conduct enhanced ongoing monitoring
                   
                2. Customers from High-Risk Third Countries:
                   - Apply additional measures proportionate to the risks
                   - Obtain additional information about the customer and beneficial owners
                   - Understand the reasons for intended or performed transactions
                   - Obtain approval of senior management
                   - Conduct enhanced monitoring
                   
                3. Complex or Unusually Large Transactions:
                   - Examine the background and purpose of transactions
                   - Increase degree and nature of monitoring
                   - Document findings and make them available to competent authorities
                   
                For precious metals transactions, particular attention should be paid to:
                - Transactions involving cash payments over €10,000
                - Purchases of investment-grade bullion by non-traditional investors
                - Rapid succession of purchases and sales
                - Requests for specific delivery arrangements to high-risk jurisdictions
                """,
                "document_type": "aml_regulation",
                "category": "enhanced_due_diligence",
                "customer_types": ["pep", "high_risk", "corporate"],
                "jurisdiction": "UK",
                "tags": ["edd", "pep", "high_risk_countries", "enhanced_monitoring", "senior_approval"]
            },
            {
                "title": "Suspicious Activity Reporting Requirements",
                "content": """
                UK firms must report to the National Crime Agency (NCA) when they:
                - Know or suspect that a person is engaged in money laundering
                - Know or suspect that a person is engaged in terrorist financing
                
                Suspicious Activity Reports (SARs) must be submitted when:
                1. Knowledge or suspicion arises during the course of business
                2. The activity relates to proceeds of criminal conduct
                3. The person is involved in money laundering or terrorist financing
                
                For precious metals dealers, suspicious indicators include:
                - Customer reluctance to provide identification or other information
                - Transactions inconsistent with customer's known business or risk profile
                - Use of cash when other payment methods would be more practical
                - Requests for transactions to be processed urgently without reasonable explanation
                - Customer shows unusual interest in security or reporting procedures
                - Transactions with no apparent economic purpose
                - Customer requests for specific precious metal products that don't match their stated investment objectives
                
                Internal reporting procedures:
                1. Immediate verbal report to Money Laundering Reporting Officer (MLRO)
                2. Written internal report within prescribed timeframe
                3. MLRO assessment and decision on external reporting
                4. SAR submission to NCA if required
                5. Consent regime considerations for ongoing transactions
                """,
                "document_type": "aml_regulation", 
                "category": "suspicious_activity_reporting",
                "customer_types": ["individual", "corporate", "high_risk"],
                "jurisdiction": "UK",
                "tags": ["sar", "suspicious_activity", "nca_reporting", "mlro", "consent_regime"]
            },
            {
                "title": "Record Keeping and Data Retention",
                "content": """
                UK Money Laundering Regulations require firms to keep records for specified periods:
                
                Customer Due Diligence Records (5 years after relationship ends):
                - Customer identification documents and verification evidence
                - Beneficial ownership information and verification
                - Account files and business correspondence
                - Results of any monitoring procedures
                
                Transaction Records (5 years after completion):
                - Details of all transactions (amount, date, parties, purpose)
                - Supporting documentation for transactions
                - Any additional information obtained through CDD or EDD
                
                For precious metals transactions, specific records must include:
                - Serial numbers or identifying marks of products
                - Storage and delivery arrangements
                - Source of funds documentation
                - Purpose of transaction documentation
                - Any suspicious activity assessments
                
                Training Records:
                - Staff AML training completion certificates
                - Training content and attendance records
                - Ongoing competency assessments
                
                System and Control Records:
                - Risk assessment documentation
                - Policies and procedures updates
                - Internal audit reports
                - Regulatory correspondence
                
                Records must be:
                - Readily available to competent authorities
                - Maintained in a format that preserves integrity
                - Protected against unauthorized access
                - Retrievable within reasonable timeframes
                """,
                "document_type": "aml_regulation",
                "category": "record_keeping",
                "customer_types": ["individual", "corporate"],
                "jurisdiction": "UK", 
                "tags": ["record_keeping", "data_retention", "transaction_records", "training_records"]
            }
        ]
        
        # Index AML regulation documents
        for doc_data in aml_documents:
            doc = KYCDocument(
                id=str(uuid.uuid4()),
                effective_date=datetime.now().isoformat(),
                last_updated=datetime.now().isoformat(),
                source_url="https://www.gov.uk/guidance/money-laundering-regulations-your-responsibilities",
                **doc_data
            )
            
            self.es.index(
                index=self.index_name,
                id=doc.id,
                body=doc.dict()
            )
            
    async def _populate_internal_policies(self):
        """Populate with internal company policy translating regulations to business processes"""
        
        internal_policy = {
            "title": "Bullion Trading KYC and AML Internal Policy",
            "content": """
            INTERNAL POLICY: KYC AND AML PROCEDURES FOR PRECIOUS METALS TRADING
            
            This policy translates UK Money Laundering Regulations into specific business processes for precious metals customers.
            
            1. CUSTOMER ONBOARDING PROCEDURES
            
            Individual Customers:
            - Standard Risk (Investment amounts <£50,000 annually):
              * Government-issued photo ID (passport/driving license) 
              * Utility bill or bank statement (within 3 months) for address verification
              * Source of funds declaration form
              * Basic risk assessment questionnaire
              * Automated Onfido verification acceptable
              * Approval: Operations Manager level
              
            - Enhanced Risk (Investment amounts £50,000-£250,000 annually):
              * Enhanced ID verification including biometric checks
              * Bank reference letter or 6 months bank statements
              * Detailed source of wealth documentation
              * Enhanced risk assessment with face-to-face or video verification
              * Approval: Compliance Manager level
              
            - High Risk (Investment amounts >£250,000 annually):
              * All Enhanced Risk requirements plus:
              * Senior management approval mandatory
              * Independent verification of source of wealth
              * Enhanced ongoing monitoring (monthly review)
              * Approval: Head of Compliance level
              
            Corporate Customers:
            - Standard Corporate:
              * Certificate of incorporation
              * Memorandum and articles of association
              * Board resolution authorizing precious metals trading
              * Beneficial ownership register (25%+ ownership)
              * Directors' identification documents
              * Latest audited financial statements
              * Approval: Senior Compliance Manager
              
            - High-Risk Corporate (Mining companies, dealers, high-value):
              * All standard requirements plus:
              * Enhanced beneficial ownership investigation (10%+ threshold)
              * Third-party due diligence reports
              * Source of funds verification for each transaction >£100,000
              * Quarterly enhanced review
              * Approval: Head of Compliance + MD approval
              
            2. TRANSACTION MONITORING PROCEDURES
            
            Automated Monitoring Thresholds:
            - Single transaction >£10,000: Enhanced verification required
            - Cumulative monthly >£25,000: Review customer profile consistency
            - Cash equivalent payments >£5,000: Manager approval required
            - Cross-border deliveries >£15,000: Enhanced documentation required
            
            Red Flag Indicators for Precious Metals:
            - Requests for immediate delivery to high-risk jurisdictions
            - Unusual interest in specific product serial numbers or origins
            - Payment methods inconsistent with customer profile
            - Rapid buy-sell patterns without clear investment rationale
            - Requests to bypass standard security procedures
            - Reluctance to provide updated KYC information
            
            3. ENHANCED DUE DILIGENCE TRIGGERS
            
            Automatic EDD Required for:
            - All PEP customers (domestic and foreign)
            - Customers from FATF high-risk jurisdictions
            - Cash transactions >£10,000
            - Complex corporate structures (>3 ownership layers)
            - Customers with adverse media mentions
            - Previous SAR filings in sector
            
            EDD Process:
            1. Enhanced customer research using World-Check and Google
            2. Additional documentation requests (tax returns, financial statements)
            3. Independent verification of source of wealth claims
            4. Senior management approval for relationship continuation
            5. Enhanced monitoring with quarterly reviews
            6. Detailed documentation of all findings and decisions
            
            4. INTERNAL ESCALATION PROCEDURES
            
            Level 1 - Operations Team:
            - Standard customer onboarding
            - Transaction processing within approved limits
            - Initial suspicious activity identification
            
            Level 2 - Compliance Manager:
            - Enhanced risk customer approval
            - EDD process oversight
            - Initial SAR assessment
            - Policy exception approvals
            
            Level 3 - Head of Compliance:
            - High-risk customer approval
            - SAR filing decisions
            - Regulatory reporting
            - Customer relationship termination decisions
            
            Level 4 - Senior Management:
            - PEP relationship approvals
            - Significant compliance matters
            - Regulatory enforcement responses
            - Board compliance reporting
            
            5. CUSTOMER COMMUNICATION PROTOCOLS
            
            Standard Communications:
            - All customer communications require compliance review
            - Use approved templates for KYC requests
            - Document all customer interactions
            - Escalate non-responsive customers after 14 days
            
            Sensitive Communications (EDD, SAR-related):
            - Senior management approval required
            - Legal review for complex cases
            - Careful documentation of all interactions
            - No disclosure of ongoing investigations
            
            6. SYSTEMS AND CONTROLS
            
            Technology Requirements:
            - Automated transaction monitoring system
            - Customer risk scoring with regular updates
            - Document management with audit trails  
            - Reporting dashboard for management oversight
            
            Staff Training:
            - Initial AML training for all new staff
            - Annual refresher training mandatory
            - Specialized training for customer-facing roles
            - Regular testing and competency assessments
            
            Audit and Review:
            - Monthly compliance metrics reporting
            - Quarterly risk assessment reviews
            - Annual independent compliance audit
            - Regular regulatory guidance updates
            
            This policy is reviewed annually or following significant regulatory changes.
            Last Updated: [Current Date]
            Next Review: [Annual Review Date]
            """,
            "document_type": "internal_policy",
            "category": "comprehensive_policy",
            "customer_types": ["individual", "corporate", "high_risk", "pep"],
            "jurisdiction": "UK",
            "tags": ["internal_policy", "onboarding_procedures", "transaction_monitoring", "edd_procedures", "escalation", "bullion_trading"]
        }
        
        # Index internal policy document
        doc = KYCDocument(
            id=str(uuid.uuid4()),
            effective_date=datetime.now().isoformat(),
            last_updated=datetime.now().isoformat(),
            source_url=None,
            **internal_policy
        )
        
        self.es.index(
            index=self.index_name,
            id=doc.id,
            body=doc.dict()
        )
        
    async def search_knowledge_base(
        self, 
        query: str, 
        document_types: Optional[List[str]] = None,
        customer_types: Optional[List[str]] = None,
        categories: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Search the KYC knowledge base with filters"""
        
        # Build search query
        must_clauses = [
            {"multi_match": {
                "query": query,
                "fields": ["title^2", "content", "tags"],
                "type": "best_fields"
            }}
        ]
        
        # Add filters
        filter_clauses = []
        if document_types:
            filter_clauses.append({"terms": {"document_type": document_types}})
        if customer_types:
            filter_clauses.append({"terms": {"customer_types": customer_types}})
        if categories:
            filter_clauses.append({"terms": {"category": categories}})
            
        search_body = {
            "query": {
                "bool": {
                    "must": must_clauses,
                    "filter": filter_clauses
                }
            },
            "highlight": {
                "fields": {
                    "content": {},
                    "title": {}
                }
            },
            "size": 10
        }
        
        result = self.es.search(index=self.index_name, body=search_body)
        
        return [
            {
                "id": hit["_id"],
                "score": hit["_score"],
                "title": hit["_source"]["title"],
                "content": hit["_source"]["content"][:500] + "...",  # Truncate for display
                "document_type": hit["_source"]["document_type"],
                "category": hit["_source"]["category"],
                "highlights": hit.get("highlight", {})
            }
            for hit in result["hits"]["hits"]
        ]
        
    async def get_policy_guidance(self, customer_type: str, scenario: str) -> str:
        """Get specific policy guidance for customer type and scenario"""
        
        search_results = await self.search_knowledge_base(
            query=scenario,
            document_types=["internal_policy"],
            customer_types=[customer_type]
        )
        
        if search_results:
            return search_results[0]["content"]
        else:
            return f"No specific guidance found for {customer_type} customers in scenario: {scenario}"
            
    async def get_regulatory_requirements(self, topic: str) -> str:
        """Get regulatory requirements for specific topic"""
        
        search_results = await self.search_knowledge_base(
            query=topic,
            document_types=["aml_regulation"]
        )
        
        if search_results:
            return "\n\n".join([result["content"] for result in search_results[:3]])
        else:
            return f"No regulatory guidance found for topic: {topic}"