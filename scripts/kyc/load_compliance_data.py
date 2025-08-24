#!/usr/bin/env python3
"""
Load AML/KYC Compliance Data into Elasticsearch and Neo4j

This script creates compliance datasets using the universal data loader:
- Elasticsearch: kyc_knowledge_base index (consolidated)
- Neo4j: Regulation, Policy, ComplianceRule node types with proper UUIDs

Usage: python scripts/kyc/load_compliance_data.py
"""

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Dict, Any, List

# Add parent directories to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))

from dotenv import load_dotenv
from scripts.load_data_with_uuid import UniversalDataLoader

# Load environment
load_dotenv()

# Sample AML Regulations Data
AML_REGULATIONS = [
    {
        "title": "UK Money Laundering Regulations 2017 - Customer Due Diligence",
        "document_type": "aml_regulation",
        "regulation_code": "UK MLR 2017 Reg 20-28",
        "jurisdiction": "United Kingdom",
        "authority": "HM Treasury",
        "category": "customer_due_diligence",
        "source": "HM Treasury",
        "content": """Customer due diligence measures must be applied when:
        (a) establishing a business relationship;
        (b) carrying out an occasional transaction that amounts to €15,000 or more;
        (c) carrying out an occasional transaction that is a transfer of funds exceeding €1,000;
        (d) there is a suspicion of money laundering or terrorist financing;
        (e) there are doubts about the veracity or adequacy of previously obtained customer identification documents, data or information.

        Enhanced due diligence measures must be applied in situations which by their nature can present a higher risk of money laundering or terrorist financing, including:
        (a) correspondent relationships with respondent institutions from third countries;
        (b) transactions or business relationships with politically exposed persons;
        (c) transactions or business relationships with persons established in high-risk third countries.""",
        "effective_date": "2017-06-26",
        "last_updated": "2023-07-15",
        "applies_to": ["precious_metals_dealers", "financial_institutions", "trust_service_providers"],
        "compliance_requirements": [
            "Customer identification and verification",
            "Enhanced due diligence for high-risk customers",
            "Ongoing monitoring of business relationships",
            "Record keeping requirements"
        ]
    },
    {
        "title": "UK Money Laundering Regulations 2017 - Enhanced Due Diligence",
        "document_type": "aml_regulation",
        "regulation_code": "UK MLR 2017 Reg 33-37",
        "jurisdiction": "United Kingdom", 
        "authority": "HM Treasury",
        "category": "enhanced_due_diligence",
        "source": "HM Treasury",
        "content": """Enhanced customer due diligence measures include:
        (a) examining the background and purpose of complex and unusually large transactions;
        (b) increasing the degree and nature of monitoring of the business relationship;
        (c) requiring the first payment to be carried out through an account in the customer's name with a bank subject to similar CDD standards.

        For politically exposed persons (PEPs), additional measures include:
        (a) having appropriate risk management systems to determine whether the customer is a PEP;
        (b) obtaining senior management approval for establishing business relationships;
        (c) taking adequate measures to establish the source of wealth and source of funds;
        (d) conducting enhanced ongoing monitoring.""",
        "effective_date": "2017-06-26",
        "last_updated": "2023-07-15", 
        "applies_to": ["precious_metals_dealers", "financial_institutions"],
        "compliance_requirements": [
            "Senior management approval for PEP relationships",
            "Source of wealth verification",
            "Enhanced ongoing monitoring",
            "Complex transaction examination"
        ]
    },
    {
        "id": "fca_fg17_6", 
        "title": "FCA Finalised Guidance 17/6 - Anti-money laundering and counter terrorist financing",
        "regulation_code": "FCA FG17/6",
        "jurisdiction": "United Kingdom",
        "authority": "Financial Conduct Authority", 
        "category": "aml_guidance",
        "content": """Firms must have adequate systems and controls to prevent money laundering and terrorist financing. Key requirements include:
        
        Risk Assessment:
        - Firms must assess the money laundering and terrorist financing risks arising from their customers, products, delivery channels and geographic areas of operation.
        
        Policies and Procedures:
        - Firms must have appropriate policies and procedures relating to customer due diligence, reporting, record keeping, internal control, risk assessment and risk management.
        
        Training:
        - Firms must take appropriate measures so that relevant employees are made aware of the law relating to money laundering and terrorist financing.
        
        Independent Testing:
        - Firms must have an independent audit function to test the adequacy of their systems and controls.""",
        "effective_date": "2017-10-01",
        "last_updated": "2023-04-12",
        "applies_to": ["authorized_firms", "precious_metals_dealers"],
        "compliance_requirements": [
            "Risk-based approach implementation", 
            "Systems and controls maintenance",
            "Staff training programs",
            "Independent audit function"
        ]
    },
    {
        "id": "fatf_r10",
        "title": "FATF Recommendation 10 - Customer Due Diligence",
        "regulation_code": "FATF-R10",
        "jurisdiction": "International",
        "authority": "Financial Action Task Force",
        "category": "international_standards",
        "content": """Financial institutions should be required to undertake customer due diligence (CDD) measures when:
        (a) establishing business relationships;
        (b) carrying out occasional transactions above the applicable designated threshold (USD/EUR 15,000);
        (c) there is a suspicion of money laundering or terrorist financing; or
        (d) the financial institution has doubts about the veracity or adequacy of previously obtained customer identification data.

        The CDD measures to be taken are:
        (a) Identifying the customer and verifying that customer's identity using reliable, independent source documents, data or information.
        (b) Identifying the beneficial owner, and taking reasonable measures to verify the identity of the beneficial owner.
        (c) Understanding and, as appropriate, obtaining information on the purpose and intended nature of the business relationship.
        (d) Conducting ongoing due diligence on the business relationship.""",
        "effective_date": "2012-02-16",
        "last_updated": "2023-03-01",
        "applies_to": ["financial_institutions", "designated_non_financial_businesses"],
        "compliance_requirements": [
            "Customer identification and verification",
            "Beneficial ownership identification", 
            "Business relationship understanding",
            "Ongoing due diligence"
        ]
    }
]

# Sample Internal AML Policy Data  
INTERNAL_POLICIES = [
    {
        "id": "aml_001",
        "title": "Bullion Trading AML Policy - Customer Onboarding",
        "policy_version": "3.2",
        "department": "Compliance",
        "category": "customer_onboarding",
        "content": """BULLION TRADING LTD - ANTI-MONEY LAUNDERING POLICY
        
        Section 1: Customer Onboarding Procedures
        
        1.1 Customer Identification Program (CIP)
        All new customers must provide the following documentation:
        
        For Individuals:
        - Government-issued photo identification (passport or driving license)
        - Proof of address dated within 3 months
        - Source of funds declaration
        
        For Corporate Customers:
        - Certificate of incorporation
        - Memorandum and articles of association
        - Board resolution authorizing the business relationship
        - Identification of all beneficial owners (25%+ ownership)
        - Director and authorized signatory identification
        
        1.2 Enhanced Due Diligence Triggers
        The following customer types require enhanced due diligence:
        - Politically Exposed Persons (PEPs)
        - Customers from high-risk jurisdictions
        - Cash-intensive businesses
        - Customers with complex ownership structures
        - Non-resident customers
        
        1.3 Approval Authorities
        - Standard customers: Compliance Officer approval
        - Medium-risk customers: Senior Compliance Manager approval
        - High-risk customers: Chief Compliance Officer approval
        - PEPs: Board-level approval required""",
        "effective_date": "2023-01-15",
        "review_date": "2024-01-15",
        "applies_to": ["sales_team", "compliance_team", "senior_management"],
        "approval_level": "board_approved"
    },
    {
        "id": "aml_002", 
        "title": "Bullion Trading AML Policy - Transaction Monitoring",
        "policy_version": "2.8",
        "department": "Compliance",
        "category": "transaction_monitoring", 
        "content": """Section 2: Transaction Monitoring and Suspicious Activity Detection
        
        2.1 Transaction Thresholds
        The following thresholds trigger additional scrutiny:
        - Single transactions ≥ £15,000
        - Cumulative monthly transactions ≥ £50,000
        - Cash transactions ≥ £10,000
        - International transfers ≥ £25,000
        
        2.2 Red Flag Indicators
        Transactions exhibiting the following characteristics require investigation:
        - Structuring: Multiple transactions just below reporting thresholds
        - Round numbers: Transactions in exact round figures
        - Rapid movement: Quick buy/sell cycles without clear business purpose
        - Geographic risk: Transactions involving high-risk jurisdictions
        - Inconsistent patterns: Activity inconsistent with customer profile
        
        2.3 Suspicious Activity Reporting (SAR)
        SARs must be filed within 3 business days when:
        - Transaction patterns suggest money laundering
        - Customer behavior raises suspicions
        - Attempted transactions are declined due to AML concerns
        
        2.4 Investigation Process
        1. Initial assessment by Compliance Analyst
        2. Review by Senior Compliance Manager
        3. Decision on SAR filing by Chief Compliance Officer
        4. Customer account review and potential restrictions""",
        "effective_date": "2023-03-01", 
        "review_date": "2024-03-01",
        "applies_to": ["compliance_team", "operations_team", "senior_management"],
        "approval_level": "executive_approved"
    },
    {
        "id": "aml_003",
        "title": "Bullion Trading AML Policy - Training and Awareness",
        "policy_version": "1.5", 
        "department": "Human Resources",
        "category": "training",
        "content": """Section 3: AML Training and Staff Awareness Program
        
        3.1 Mandatory Training Requirements
        All staff must complete:
        - Initial AML training within 30 days of joining
        - Annual refresher training
        - Specialized training based on role requirements
        
        3.2 Training Content
        Training modules cover:
        - UK Money Laundering Regulations overview
        - Customer due diligence procedures
        - Suspicious activity recognition
        - Internal reporting procedures
        - Regulatory penalties and consequences
        
        3.3 Role-Specific Training
        
        Sales Team:
        - Customer risk assessment
        - Red flag identification  
        - Escalation procedures
        - Record keeping requirements
        
        Compliance Team:
        - Advanced regulatory knowledge
        - Investigation techniques
        - SAR preparation and filing
        - Regulatory liaison procedures
        
        Senior Management:
        - Strategic AML oversight
        - Board reporting requirements
        - Regulatory relationship management
        - Crisis management procedures
        
        3.4 Training Records
        HR maintains records of:
        - Training completion dates
        - Assessment scores
        - Certification status
        - Refresher training schedules""",
        "effective_date": "2023-02-01",
        "review_date": "2024-02-01", 
        "applies_to": ["all_staff"],
        "approval_level": "hr_approved"
    }
]

# Combine all documents into a single structure for JSON export
ALL_COMPLIANCE_DOCUMENTS = {
    "documents": []
}

# Add regulations
for reg in AML_REGULATIONS:
    reg_copy = reg.copy()
    # Remove old ID fields, let universal loader generate UUIDs
    if 'id' in reg_copy:
        del reg_copy['id']
    # Ensure proper document_type
    reg_copy['document_type'] = 'aml_regulation'
    # Ensure source field
    if 'source' not in reg_copy:
        reg_copy['source'] = reg_copy.get('authority', 'Unknown Authority')
    ALL_COMPLIANCE_DOCUMENTS["documents"].append(reg_copy)

# Add policies
for policy in INTERNAL_POLICIES:
    policy_copy = policy.copy()
    # Remove old ID fields, let universal loader generate UUIDs
    if 'id' in policy_copy:
        del policy_copy['id'] 
    # Ensure proper document_type
    policy_copy['document_type'] = 'internal_policy'
    # Ensure source field
    if 'source' not in policy_copy:
        policy_copy['source'] = policy_copy.get('department', 'Internal Policy')
    ALL_COMPLIANCE_DOCUMENTS["documents"].append(policy_copy)

def save_json_file():
    """Save compliance documents as JSON file for universal loader"""
    import json
    output_file = Path(__file__).parent / "kyc_compliance_data.json"
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(ALL_COMPLIANCE_DOCUMENTS, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Saved {len(ALL_COMPLIANCE_DOCUMENTS['documents'])} documents to {output_file}")
    print(f"📋 To load this data, run:")
    print(f"   python scripts/load_data_with_uuid.py --index kyc_knowledge_base --file {output_file} --neo4j")
    
    return str(output_file)

if __name__ == "__main__":
    save_json_file()
        """Create separate compliance indices in Elasticsearch"""
        print("🔧 Creating Elasticsearch compliance indices...")
        
        # Create kyc_regulations index
        regulations_mapping = {
            "mappings": {
                "properties": {
                    "id": {"type": "keyword"},
                    "title": {"type": "text", "analyzer": "english"},
                    "regulation_code": {"type": "keyword"},
                    "jurisdiction": {"type": "keyword"},
                    "authority": {"type": "keyword"},
                    "category": {"type": "keyword"},
                    "content": {"type": "text", "analyzer": "english"},
                    "effective_date": {"type": "date"},
                    "last_updated": {"type": "date"},
                    "applies_to": {"type": "keyword"},
                    "compliance_requirements": {"type": "text", "analyzer": "english"}
                }
            },
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 0
            }
        }
        
        # Create internal_policies index  
        policies_mapping = {
            "mappings": {
                "properties": {
                    "id": {"type": "keyword"},
                    "title": {"type": "text", "analyzer": "english"},
                    "policy_version": {"type": "keyword"},
                    "department": {"type": "keyword"},
                    "category": {"type": "keyword"},
                    "content": {"type": "text", "analyzer": "english"},
                    "effective_date": {"type": "date"},
                    "review_date": {"type": "date"},
                    "applies_to": {"type": "keyword"},
                    "approval_level": {"type": "keyword"}
                }
            },
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 0
            }
        }
        
        # Create indices
        for index_name, mapping in [("kyc_regulations", regulations_mapping), ("internal_policies", policies_mapping)]:
            try:
                response = requests.put(f"{self.es_base_url}/{index_name}", 
                                      json=mapping,
                                      headers={"Content-Type": "application/json"})
                if response.status_code in [200, 201]:
                    print(f"   ✅ Created {index_name} index")
                else:
                    print(f"   ⚠️  {index_name} index may already exist")
            except Exception as e:
                print(f"   ❌ Error creating {index_name}: {e}")
    
    async def load_elasticsearch_data(self):
        """Load compliance data into Elasticsearch"""
        print("📥 Loading compliance data into Elasticsearch...")
        
        # Load regulations
        for reg in AML_REGULATIONS:
            try:
                response = requests.post(f"{self.es_base_url}/kyc_regulations/_doc/{reg['id']}", 
                                       json=reg,
                                       headers={"Content-Type": "application/json"})
                if response.status_code in [200, 201]:
                    print(f"   ✅ Loaded regulation: {reg['title'][:50]}...")
                else:
                    print(f"   ❌ Failed to load regulation: {reg['id']}")
            except Exception as e:
                print(f"   ❌ Error loading regulation {reg['id']}: {e}")
        
        # Load policies
        for policy in INTERNAL_POLICIES:
            try:
                response = requests.post(f"{self.es_base_url}/internal_policies/_doc/{policy['id']}", 
                                       json=policy,
                                       headers={"Content-Type": "application/json"})
                if response.status_code in [200, 201]:
                    print(f"   ✅ Loaded policy: {policy['title'][:50]}...")
                else:
                    print(f"   ❌ Failed to load policy: {policy['id']}")
            except Exception as e:
                print(f"   ❌ Error loading policy {policy['id']}: {e}")
    
    async def create_neo4j_constraints(self):
        """Create Neo4j constraints for compliance node types"""
        print("🔧 Creating Neo4j compliance constraints...")
        
        constraints = [
            "CREATE CONSTRAINT regulation_id IF NOT EXISTS FOR (r:Regulation) REQUIRE r.id IS UNIQUE",
            "CREATE CONSTRAINT policy_id IF NOT EXISTS FOR (p:Policy) REQUIRE p.id IS UNIQUE", 
            "CREATE CONSTRAINT compliance_rule_id IF NOT EXISTS FOR (c:ComplianceRule) REQUIRE c.id IS UNIQUE"
        ]
        
        driver = GraphDatabase.driver(self.neo4j_uri, auth=(self.neo4j_user, self.neo4j_password))
        
        try:
            with driver.session() as session:
                for constraint in constraints:
                    try:
                        session.run(constraint)
                        print(f"   ✅ Created constraint: {constraint.split()[2]}")
                    except Exception as e:
                        if "already exists" in str(e):
                            print(f"   ✅ Constraint already exists: {constraint.split()[2]}")
                        else:
                            print(f"   ❌ Error creating constraint: {e}")
        finally:
            driver.close()
    
    async def load_neo4j_data(self):
        """Load compliance data into Neo4j as separate node types"""
        print("📥 Loading compliance data into Neo4j...")
        
        driver = GraphDatabase.driver(self.neo4j_uri, auth=(self.neo4j_user, self.neo4j_password))
        
        try:
            with driver.session() as session:
                # Load regulations as Regulation nodes
                for reg in AML_REGULATIONS:
                    query = """
                    MERGE (r:Regulation {id: $id})
                    SET r.title = $title,
                        r.regulation_code = $regulation_code, 
                        r.jurisdiction = $jurisdiction,
                        r.authority = $authority,
                        r.category = $category,
                        r.content = $content,
                        r.effective_date = date($effective_date),
                        r.last_updated = date($last_updated),
                        r.applies_to = $applies_to,
                        r.compliance_requirements = $compliance_requirements,
                        r.node_type = 'regulation'
                    """
                    
                    session.run(query, **reg)
                    print(f"   ✅ Created Regulation node: {reg['title'][:50]}...")
                
                # Load policies as Policy nodes  
                for policy in INTERNAL_POLICIES:
                    query = """
                    MERGE (p:Policy {id: $id})
                    SET p.title = $title,
                        p.policy_version = $policy_version,
                        p.department = $department,
                        p.category = $category, 
                        p.content = $content,
                        p.effective_date = date($effective_date),
                        p.review_date = date($review_date),
                        p.applies_to = $applies_to,
                        p.approval_level = $approval_level,
                        p.node_type = 'policy'
                    """
                    
                    session.run(query, **policy)
                    print(f"   ✅ Created Policy node: {policy['title'][:50]}...")
                
                # Create compliance rule relationships
                print("🔗 Creating compliance relationships...")
                
                # Execute relationships in separate queries to avoid syntax issues
                relationship_queries = [
                    # Connect EDD regulations to EDD policies
                    """
                    MATCH (r:Regulation {category: 'enhanced_due_diligence'})
                    MATCH (p:Policy {category: 'customer_onboarding'})
                    MERGE (r)-[:IMPLEMENTED_BY]->(p)
                    """,
                    
                    # Connect monitoring regulations to monitoring policies
                    """
                    MATCH (r:Regulation {category: 'aml_guidance'})
                    MATCH (p:Policy {category: 'transaction_monitoring'})
                    MERGE (r)-[:IMPLEMENTED_BY]->(p)
                    """,
                    
                    # Create compliance rule nodes
                    """
                    MERGE (cr1:ComplianceRule {
                        id: 'cdd_requirement',
                        name: 'Customer Due Diligence Requirement',
                        description: 'All customers must undergo appropriate due diligence',
                        triggers: ['new_customer', 'high_value_transaction', 'suspicious_activity']
                    })
                    """,
                    
                    """
                    MERGE (cr2:ComplianceRule {
                        id: 'edd_requirement', 
                        name: 'Enhanced Due Diligence Requirement',
                        description: 'High-risk customers require enhanced due diligence',
                        triggers: ['pep_customer', 'high_risk_jurisdiction', 'complex_ownership']
                    })
                    """,
                    
                    # Connect regulations to compliance rules
                    """
                    MATCH (r:Regulation {category: 'customer_due_diligence'})
                    MATCH (cr:ComplianceRule {id: 'cdd_requirement'})
                    MERGE (r)-[:DEFINES]->(cr)
                    """,
                    
                    """
                    MATCH (r:Regulation {category: 'enhanced_due_diligence'})
                    MATCH (cr:ComplianceRule {id: 'edd_requirement'})
                    MERGE (r)-[:DEFINES]->(cr)
                    """
                ]
                
                for query in relationship_queries:
                    session.run(query)
                print("   ✅ Created compliance relationships")
                
        finally:
            driver.close()
    
    async def verify_data_separation(self):
        """Verify that compliance data is separate from news data"""
        print("🔍 Verifying data separation...")
        
        # Check Elasticsearch
        try:
            # Count news articles
            news_response = requests.get(f"{self.es_base_url}/bullion_articles/_count")
            news_count = news_response.json()['count'] if news_response.status_code == 200 else 0
            
            # Count regulations
            reg_response = requests.get(f"{self.es_base_url}/kyc_regulations/_count")
            reg_count = reg_response.json()['count'] if reg_response.status_code == 200 else 0
            
            # Count policies
            policy_response = requests.get(f"{self.es_base_url}/internal_policies/_count")
            policy_count = policy_response.json()['count'] if policy_response.status_code == 200 else 0
            
            print(f"   📊 Elasticsearch data separation:")
            print(f"      News articles: {news_count} (separate index)")
            print(f"      Regulations: {reg_count} (separate index)")
            print(f"      Policies: {policy_count} (separate index)")
            
        except Exception as e:
            print(f"   ❌ Error checking Elasticsearch: {e}")
        
        # Check Neo4j
        try:
            driver = GraphDatabase.driver(self.neo4j_uri, auth=(self.neo4j_user, self.neo4j_password))
            
            with driver.session() as session:
                # Count news nodes
                news_result = session.run("MATCH (n:Article) RETURN count(n) as count")
                news_count = news_result.single()['count']
                
                # Count compliance nodes
                reg_result = session.run("MATCH (n:Regulation) RETURN count(n) as count")
                reg_count = reg_result.single()['count']
                
                policy_result = session.run("MATCH (n:Policy) RETURN count(n) as count") 
                policy_count = policy_result.single()['count']
                
                rule_result = session.run("MATCH (n:ComplianceRule) RETURN count(n) as count")
                rule_count = rule_result.single()['count']
                
                print(f"   📊 Neo4j data separation:")
                print(f"      News Articles: {news_count} (Article nodes)")
                print(f"      Regulations: {reg_count} (Regulation nodes)")
                print(f"      Policies: {policy_count} (Policy nodes)")
                print(f"      Compliance Rules: {rule_count} (ComplianceRule nodes)")
                
            driver.close()
            
        except Exception as e:
            print(f"   ❌ Error checking Neo4j: {e}")

async def main():
    """Main function to load compliance data"""
    print("🚀 LOADING AML/KYC COMPLIANCE DATA")
    print("=" * 50)
    print("📋 Creating SEPARATE compliance datasets (no overlap with news data)")
    print()
    
    loader = ComplianceDataLoader()
    
    try:
        # Create Elasticsearch indices
        await loader.create_elasticsearch_indices()
        print()
        
        # Load Elasticsearch data
        await loader.load_elasticsearch_data()
        print()
        
        # Create Neo4j constraints
        await loader.create_neo4j_constraints()
        print()
        
        # Load Neo4j data
        await loader.load_neo4j_data()
        print()
        
        # Verify separation
        await loader.verify_data_separation()
        print()
        
        print("🎉 COMPLIANCE DATA LOADING COMPLETE!")
        print("✅ AML regulations and internal policies loaded successfully")
        print("✅ Data kept completely separate from existing news data") 
        print("✅ Ready for KYC agent testing with real compliance knowledge")
        
    except Exception as e:
        print(f"❌ Error during data loading: {e}")
        return False
    
    return True

if __name__ == "__main__":
    asyncio.run(main())