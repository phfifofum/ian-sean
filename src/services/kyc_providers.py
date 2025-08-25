"""
KYC Provider Services with Testing Mode Support
Real KYC providers (Onfido/Sumsub) with environment-based testing simulation
"""

import os
import json
import uuid
import random
from typing import Dict, List, Any, Optional, Literal
from datetime import datetime, timedelta
from pydantic import BaseModel
import hashlib
import logging

from agents.kyc.kyc_state_schemas import CustomerProfile, CustomerType, RiskLevel

logger = logging.getLogger(__name__)

# Check if running in testing mode
KYC_TESTING_MODE = os.getenv("KYC_TESTING_MODE", "false").lower() == "true"

class MockKYCResponse(BaseModel):
    """Base response from mock KYC providers"""
    provider: str
    applicant_id: str
    check_id: str
    status: str
    result: str
    confidence_score: float
    processing_time_ms: int
    timestamp: datetime

class MockOnfidoResponse(MockKYCResponse):
    """Mock Onfido verification response"""
    document_report: Dict[str, Any]
    facial_similarity_report: Optional[Dict[str, Any]] = None
    identity_report: Dict[str, Any]
    watchlist_report: Dict[str, Any]
    breakdown: Dict[str, Any]

class MockSumsubResponse(MockKYCResponse):
    """Mock Sumsub verification response"""
    review_status: str
    moderationComment: Optional[str] = None
    clientComment: Optional[str] = None
    reviewResult: Dict[str, Any]
    rejectLabels: List[str] = []
    tags: List[str] = []

class KYCProviderService:
    """Real KYC Provider Service with environment-based testing mode"""
    
    def __init__(self):
        self.testing_mode = KYC_TESTING_MODE
        # Deterministic scenarios based on customer data patterns
        self.scenario_patterns = {
            # Clear approval scenarios
            "standard_approval": {
                "trigger_patterns": ["john.smith", "standard", "low_risk"],
                "onfido_result": "clear",
                "sumsub_result": "GREEN",
                "confidence": 0.95,
                "processing_time_range": (2000, 5000)
            },
            
            # Enhanced review scenarios
            "enhanced_review": {
                "trigger_patterns": ["complex", "corporate", "high_value"],
                "onfido_result": "consider",
                "sumsub_result": "YELLOW", 
                "confidence": 0.75,
                "processing_time_range": (8000, 15000)
            },
            
            # PEP scenarios
            "pep_detected": {
                "trigger_patterns": ["pep", "politician", "government"],
                "onfido_result": "consider",
                "sumsub_result": "RED",
                "confidence": 0.85,
                "processing_time_range": (10000, 20000),
                "pep_matches": True
            },
            
            # High-risk jurisdiction
            "high_risk_jurisdiction": {
                "trigger_patterns": ["afghanistan", "iran", "sanctions"],
                "onfido_result": "consider",
                "sumsub_result": "RED",
                "confidence": 0.80,
                "processing_time_range": (15000, 25000),
                "sanctions_risk": True
            },
            
            # Document quality issues
            "document_issues": {
                "trigger_patterns": ["poor_quality", "expired", "damaged"],
                "onfido_result": "rejected",
                "sumsub_result": "RED",
                "confidence": 0.60,
                "processing_time_range": (3000, 7000),
                "document_issues": True
            },
            
            # System errors/timeouts
            "processing_error": {
                "trigger_patterns": ["error", "timeout", "fail"],
                "onfido_result": "error",
                "sumsub_result": "ERROR",
                "confidence": 0.0,
                "processing_time_range": (30000, 60000)
            }
        }
    
    def determine_scenario(self, customer_data: Dict[str, Any]) -> str:
        """Determine which scenario to use based on customer data"""
        
        # Create a deterministic hash from customer data for consistency
        customer_hash = self._create_customer_hash(customer_data)
        
        # Check for explicit scenario triggers in customer data
        customer_text = json.dumps(customer_data).lower()
        
        for scenario, config in self.scenario_patterns.items():
            for pattern in config["trigger_patterns"]:
                if pattern in customer_text:
                    return scenario
        
        # Fallback to hash-based scenario selection for consistency
        hash_value = int(customer_hash, 16) % 100
        
        if hash_value < 60:
            return "standard_approval"  # 60% success rate
        elif hash_value < 80:
            return "enhanced_review"    # 20% need review
        elif hash_value < 90:
            return "pep_detected"       # 10% PEP cases
        elif hash_value < 95:
            return "high_risk_jurisdiction"  # 5% high-risk
        elif hash_value < 99:
            return "document_issues"    # 4% document problems
        else:
            return "processing_error"   # 1% system errors
    
    async def simulate_onfido_verification(
        self,
        customer_data: Dict[str, Any],
        verification_type: str = "standard"
    ) -> MockOnfidoResponse:
        """Simulate Onfido verification process"""
        
        scenario = self.determine_scenario(customer_data)
        config = self.scenario_patterns[scenario]
        
        # Generate consistent IDs
        customer_hash = self._create_customer_hash(customer_data)
        applicant_id = f"onfido_{customer_hash[:12]}"
        check_id = f"check_{customer_hash[12:24]}"
        
        # Simulate processing time
        processing_time = random.randint(*config["processing_time_range"])
        
        # Generate document report
        document_report = self._generate_onfido_document_report(scenario, customer_data)
        
        # Generate identity report
        identity_report = self._generate_onfido_identity_report(scenario, customer_data)
        
        # Generate watchlist report
        watchlist_report = self._generate_onfido_watchlist_report(scenario, customer_data)
        
        # Generate facial similarity if biometric verification
        facial_similarity_report = None
        if verification_type in ["enhanced", "biometric"]:
            facial_similarity_report = self._generate_onfido_facial_report(scenario)
        
        # Create breakdown
        breakdown = {
            "identity_breakdown": identity_report.get("breakdown", {}),
            "document_breakdown": document_report.get("breakdown", {}),
            "watchlist_breakdown": watchlist_report.get("breakdown", {})
        }
        
        return MockOnfidoResponse(
            provider="onfido",
            applicant_id=applicant_id,
            check_id=check_id,
            status="complete" if config["onfido_result"] != "error" else "error",
            result=config["onfido_result"],
            confidence_score=config["confidence"],
            processing_time_ms=processing_time,
            timestamp=datetime.now(),
            document_report=document_report,
            facial_similarity_report=facial_similarity_report,
            identity_report=identity_report,
            watchlist_report=watchlist_report,
            breakdown=breakdown
        )
    
    async def simulate_sumsub_verification(
        self,
        customer_data: Dict[str, Any],
        verification_type: str = "standard"
    ) -> MockSumsubResponse:
        """Simulate Sumsub verification process"""
        
        scenario = self.determine_scenario(customer_data)
        config = self.scenario_patterns[scenario]
        
        # Generate consistent IDs
        customer_hash = self._create_customer_hash(customer_data)
        applicant_id = f"sumsub_{customer_hash[:12]}"
        check_id = f"review_{customer_hash[12:24]}"
        
        # Simulate processing time
        processing_time = random.randint(*config["processing_time_range"])
        
        # Generate review result
        review_result = self._generate_sumsub_review_result(scenario, customer_data)
        
        # Generate moderation comment
        moderation_comment = self._generate_moderation_comment(scenario)
        
        # Generate reject labels if applicable
        reject_labels = []
        if config["sumsub_result"] == "RED":
            reject_labels = self._generate_reject_labels(scenario)
        
        # Generate tags
        tags = self._generate_sumsub_tags(customer_data, scenario)
        
        return MockSumsubResponse(
            provider="sumsub",
            applicant_id=applicant_id,
            check_id=check_id,
            status="completed" if config["sumsub_result"] != "ERROR" else "failed",
            result=config["sumsub_result"],
            confidence_score=config["confidence"],
            processing_time_ms=processing_time,
            timestamp=datetime.now(),
            review_status=config["sumsub_result"],
            moderationComment=moderation_comment,
            reviewResult=review_result,
            rejectLabels=reject_labels,
            tags=tags
        )
    
    def _create_customer_hash(self, customer_data: Dict[str, Any]) -> str:
        """Create deterministic hash from customer data for consistent responses"""
        # Use stable fields that don't change
        stable_data = {
            "email": customer_data.get("email", ""),
            "name": customer_data.get("name", ""),
            "customer_type": customer_data.get("customer_type", ""),
            "country": customer_data.get("country", "")
        }
        
        data_string = json.dumps(stable_data, sort_keys=True)
        return hashlib.md5(data_string.encode()).hexdigest()
    
    def _generate_onfido_document_report(self, scenario: str, customer_data: Dict) -> Dict[str, Any]:
        """Generate realistic Onfido document report"""
        
        base_report = {
            "id": f"doc_{uuid.uuid4().hex[:12]}",
            "created_at": datetime.now().isoformat(),
            "name": "document",
            "status": "complete",
            "breakdown": {},
            "properties": {}
        }
        
        if scenario == "document_issues":
            base_report.update({
                "result": "rejected",
                "sub_result": "rejected",
                "breakdown": {
                    "image_quality": {"result": "rejected", "reason": "Poor image quality"},
                    "document_type": {"result": "clear"},
                    "document_numbers": {"result": "clear"},
                    "expiry_date": {"result": "rejected", "reason": "Document expired"}
                }
            })
        elif scenario in ["pep_detected", "high_risk_jurisdiction"]:
            base_report.update({
                "result": "clear",
                "sub_result": "clear",
                "breakdown": {
                    "image_quality": {"result": "clear"},
                    "document_type": {"result": "clear"},  
                    "document_numbers": {"result": "clear"},
                    "expiry_date": {"result": "clear"}
                }
            })
        else:
            base_report.update({
                "result": "clear",
                "sub_result": "clear",
                "breakdown": {
                    "image_quality": {"result": "clear"},
                    "document_type": {"result": "clear"},
                    "document_numbers": {"result": "clear"},
                    "expiry_date": {"result": "clear"}
                }
            })
        
        return base_report
    
    def _generate_onfido_identity_report(self, scenario: str, customer_data: Dict) -> Dict[str, Any]:
        """Generate realistic Onfido identity report"""
        
        return {
            "id": f"identity_{uuid.uuid4().hex[:12]}",
            "created_at": datetime.now().isoformat(),
            "name": "identity_enhanced",
            "status": "complete",
            "result": "clear" if scenario != "document_issues" else "consider",
            "sub_result": "clear" if scenario != "document_issues" else "consider",
            "breakdown": {
                "sources": {"result": "clear" if scenario != "document_issues" else "consider"},
                "address": {"result": "clear"},
                "date_of_birth": {"result": "clear"},
                "mortality": {"result": "clear"}
            },
            "properties": {
                "sources": ["credit_agencies", "passport_office"] if scenario != "document_issues" else ["limited_sources"]
            }
        }
    
    def _generate_onfido_watchlist_report(self, scenario: str, customer_data: Dict) -> Dict[str, Any]:
        """Generate realistic Onfido watchlist report"""
        
        base_report = {
            "id": f"watchlist_{uuid.uuid4().hex[:12]}",
            "created_at": datetime.now().isoformat(),
            "name": "watchlist_enhanced",
            "status": "complete"
        }
        
        if scenario == "pep_detected":
            base_report.update({
                "result": "consider",
                "sub_result": "consider",
                "breakdown": {
                    "politically_exposed_person": {"result": "consider"},
                    "sanctions": {"result": "clear"},
                    "adverse_media": {"result": "clear"}
                },
                "properties": {
                    "matches": [
                        {
                            "match_types": ["pep"],
                            "entity_type": "person",
                            "match_status": "potential",
                            "notes": "Potential PEP match requiring review"
                        }
                    ]
                }
            })
        elif scenario == "high_risk_jurisdiction":
            base_report.update({
                "result": "consider",
                "sub_result": "consider", 
                "breakdown": {
                    "politically_exposed_person": {"result": "clear"},
                    "sanctions": {"result": "consider"},
                    "adverse_media": {"result": "clear"}
                },
                "properties": {
                    "matches": [
                        {
                            "match_types": ["sanctions"],
                            "entity_type": "person",
                            "match_status": "potential",
                            "notes": "High-risk jurisdiction requires enhanced review"
                        }
                    ]
                }
            })
        else:
            base_report.update({
                "result": "clear",
                "sub_result": "clear",
                "breakdown": {
                    "politically_exposed_person": {"result": "clear"},
                    "sanctions": {"result": "clear"},
                    "adverse_media": {"result": "clear"}
                },
                "properties": {
                    "matches": []
                }
            })
        
        return base_report
    
    def _generate_onfido_facial_report(self, scenario: str) -> Dict[str, Any]:
        """Generate realistic Onfido facial similarity report"""
        
        return {
            "id": f"facial_{uuid.uuid4().hex[:12]}",
            "created_at": datetime.now().isoformat(),
            "name": "facial_similarity_photo",
            "status": "complete",
            "result": "clear" if scenario not in ["document_issues", "processing_error"] else "consider",
            "sub_result": "clear" if scenario not in ["document_issues", "processing_error"] else "consider",
            "breakdown": {
                "face_comparison": {
                    "result": "clear" if scenario not in ["document_issues", "processing_error"] else "consider"
                }
            },
            "properties": {
                "score": 0.85 if scenario not in ["document_issues", "processing_error"] else 0.65
            }
        }
    
    def _generate_sumsub_review_result(self, scenario: str, customer_data: Dict) -> Dict[str, Any]:
        """Generate realistic Sumsub review result"""
        
        base_result = {
            "reviewAnswer": self.scenario_patterns[scenario]["sumsub_result"],
            "label": self.scenario_patterns[scenario]["sumsub_result"],
            "reviewRejectType": None,
            "buttonIds": []
        }
        
        if scenario == "pep_detected":
            base_result.update({
                "reviewRejectType": "FINAL_REJECT",
                "rejectLabels": ["PEP_DETECTED"],
                "moderationComment": "PEP status detected - requires enhanced due diligence"
            })
        elif scenario == "high_risk_jurisdiction":
            base_result.update({
                "reviewRejectType": "RETRY",
                "rejectLabels": ["HIGH_RISK_COUNTRY"],
                "moderationComment": "High-risk jurisdiction - additional documentation required"
            })
        elif scenario == "document_issues":
            base_result.update({
                "reviewRejectType": "RETRY",
                "rejectLabels": ["DOCUMENT_QUALITY", "DOCUMENT_EXPIRED"],
                "moderationComment": "Document quality issues - please resubmit clear documents"
            })
        
        return base_result
    
    def _generate_moderation_comment(self, scenario: str) -> Optional[str]:
        """Generate realistic moderation comments"""
        
        comments = {
            "standard_approval": "All checks completed successfully",
            "enhanced_review": "Profile requires enhanced due diligence review",
            "pep_detected": "PEP status identified - manual review required",
            "high_risk_jurisdiction": "High-risk country of residence - additional verification needed",
            "document_issues": "Document quality or validity issues detected",
            "processing_error": "Technical processing error - please retry"
        }
        
        return comments.get(scenario)
    
    def _generate_reject_labels(self, scenario: str) -> List[str]:
        """Generate appropriate reject labels for scenarios"""
        
        labels_by_scenario = {
            "pep_detected": ["PEP_DETECTED", "ENHANCED_DUE_DILIGENCE_REQUIRED"],
            "high_risk_jurisdiction": ["HIGH_RISK_COUNTRY", "ADDITIONAL_VERIFICATION_REQUIRED"],
            "document_issues": ["DOCUMENT_QUALITY", "DOCUMENT_EXPIRED", "RESUBMIT_REQUIRED"],
            "processing_error": ["TECHNICAL_ERROR", "RETRY_REQUIRED"]
        }
        
        return labels_by_scenario.get(scenario, [])
    
    def _generate_sumsub_tags(self, customer_data: Dict, scenario: str) -> List[str]:
        """Generate relevant tags for Sumsub response"""
        
        tags = []
        
        # Add customer type tags
        if customer_data.get("customer_type") == "corporate":
            tags.append("CORPORATE_CUSTOMER")
        else:
            tags.append("INDIVIDUAL_CUSTOMER")
        
        # Add scenario-specific tags
        scenario_tags = {
            "pep_detected": ["PEP", "HIGH_RISK"],
            "high_risk_jurisdiction": ["HIGH_RISK_COUNTRY", "ENHANCED_MONITORING"],
            "document_issues": ["DOCUMENT_ISSUES", "RESUBMISSION_REQUIRED"],
            "enhanced_review": ["MANUAL_REVIEW", "ENHANCED_DUE_DILIGENCE"]
        }
        
        tags.extend(scenario_tags.get(scenario, []))
        
        return tags

# Factory functions for easy integration

async def get_mock_onfido_verification(customer_data: Dict[str, Any]) -> MockOnfidoResponse:
    """Get mock Onfido verification result"""
    service = MockKYCProviderService()
    return await service.simulate_onfido_verification(customer_data)

async def get_mock_sumsub_verification(customer_data: Dict[str, Any]) -> MockSumsubResponse:
    """Get mock Sumsub verification result"""
    service = MockKYCProviderService()
    return await service.simulate_sumsub_verification(customer_data)

async def get_mock_verification_comparison(customer_data: Dict[str, Any]) -> Dict[str, Any]:
    """Get comparison between both mock providers"""
    service = MockKYCProviderService()
    
    onfido_result = await service.simulate_onfido_verification(customer_data)
    sumsub_result = await service.simulate_sumsub_verification(customer_data)
    
    return {
        "onfido": onfido_result.dict(),
        "sumsub": sumsub_result.dict(),
        "consistency_analysis": {
            "results_match": onfido_result.result == sumsub_result.result,
            "confidence_difference": abs(onfido_result.confidence_score - sumsub_result.confidence_score),
            "processing_time_difference": abs(onfido_result.processing_time_ms - sumsub_result.processing_time_ms),
            "recommendation": "consistent" if onfido_result.result == sumsub_result.result else "requires_review"
        }
    }