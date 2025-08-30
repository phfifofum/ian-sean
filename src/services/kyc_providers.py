"""
Real KYC Provider Services - NO MOCK DATA
Requires actual API credentials for Onfido/Sumsub integration
"""

import os
import logging
from typing import Dict, Any
from datetime import datetime
from pydantic import BaseModel

logger = logging.getLogger(__name__)

# Real KYC provider response schemas - no mock data allowed
class KYCProviderResponse(BaseModel):
    """Base response from real KYC providers"""
    provider: str
    applicant_id: str
    check_id: str
    status: str
    result: str
    confidence_score: float
    processing_time_ms: int
    timestamp: datetime

class KYCProviderService:
    """Real KYC Provider Service - requires actual provider credentials"""
    
    def __init__(self, onfido_api_key: str = None, sumsub_api_key: str = None):
        # Require real API keys - no mock data allowed
        self.onfido_api_key = onfido_api_key or os.getenv('ONFIDO_API_KEY')
        self.sumsub_api_key = sumsub_api_key or os.getenv('SUMSUB_API_KEY')
        
        if not self.onfido_api_key:
            raise ValueError("ONFIDO_API_KEY environment variable is required for KYC verification")
        if not self.sumsub_api_key:
            raise ValueError("SUMSUB_API_KEY environment variable is required for KYC verification")
    
    async def perform_onfido_verification(self, customer_data: Dict[str, Any]) -> KYCProviderResponse:
        """Perform real Onfido verification - requires API credentials"""
        # This would make actual API calls to Onfido
        logger.info(f"Performing real Onfido verification for customer: {customer_data.get('id', 'unknown')}")
        raise NotImplementedError("Real Onfido integration not yet implemented - requires API setup")
    
    async def perform_sumsub_verification(self, customer_data: Dict[str, Any]) -> KYCProviderResponse:
        """Perform real Sumsub verification - requires API credentials"""
        # This would make actual API calls to Sumsub  
        logger.info(f"Performing real Sumsub verification for customer: {customer_data.get('id', 'unknown')}")
        raise NotImplementedError("Real Sumsub integration not yet implemented - requires API setup")

# Factory functions for real KYC verification - no mock functions
async def get_onfido_verification(customer_data: Dict[str, Any]) -> KYCProviderResponse:
    """Get real Onfido verification result - requires API credentials"""
    service = KYCProviderService()
    return await service.perform_onfido_verification(customer_data)

async def get_sumsub_verification(customer_data: Dict[str, Any]) -> KYCProviderResponse:
    """Get real Sumsub verification result - requires API credentials"""
    service = KYCProviderService()
    return await service.perform_sumsub_verification(customer_data)

# All mock data and functions have been removed
# Only real KYC provider integrations are allowed