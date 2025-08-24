"""
KYC Services

Core services for the KYC agent system including:
- Database operations and data access
- Knowledge base and Elasticsearch integration
- Human-in-the-Loop (HITL) workflow management
- Gmail integration for customer communications
- Mock KYC provider services for testing

Key Services:
- kyc_database_service.py: Comprehensive database operations
- kyc_knowledge_base.py: Elasticsearch AML regulations and policy search
- kyc_hitl_service.py: Human approval and decision support workflows
- kyc_gmail_service.py: Intelligent customer communication generation
- mock_kyc_providers.py: Testing services for Onfido/Sumsub integration
"""

from .kyc_database_service import KYCDatabaseService
from .kyc_knowledge_base import KYCKnowledgeBaseService
from .kyc_hitl_service import KYCHITLService
from .kyc_gmail_service import KYCGmailService
# from .mock_kyc_providers import MockOnfidoService, MockSumsubService  # TODO: Create if needed

__all__ = [
    'KYCDatabaseService',
    'KYCKnowledgeBaseService', 
    'KYCHITLService',
    'KYCGmailService',
    # 'MockOnfidoService',
    # 'MockSumsubService'
]