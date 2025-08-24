"""
KYC Swarm Agents - Specialized Task Agents

This module contains specialized agents that work as a swarm to handle specific tasks:
- Document Analysis Agent: OCR, validation, fraud detection
- Network Analysis Agent: Relationship mapping, cluster analysis
- Risk Assessment Agent: ML-like risk scoring, pattern recognition
- Communication Analysis Agent: NLP analysis of customer communications
- Regulatory Research Agent: Policy lookup and interpretation
"""

from typing import Dict, Any, List, Optional, Tuple, Union
from datetime import datetime, timedelta
import asyncio
import logging
from enum import Enum
from dataclasses import dataclass
from decimal import Decimal
import json
import re

from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import create_react_agent

from .kyc_state_schemas import (
    KYCAgentState, WorkflowStatus, AgentDecision,
    CustomerProfile, RiskLevel
)

# Mock services for now - will be replaced with actual implementations
class MockKYCDatabaseService:
    async def get_customer_profile(self, customer_id: str):
        return CustomerProfile(
            customer_id=customer_id,
            customer_type="individual",
            risk_level=RiskLevel.MEDIUM,
            country_code="GB",
            pep_status=False,
            risk_factors=["new_customer"]
        )
    
    async def get_customer_network(self, customer_id: str, depth=2, relationship_types=None):
        return {
            "nodes": [
                {"node_id": f"node_{i}", "node_type": "customer", "name": f"Entity {i}", 
                 "risk_score": 30 + i*10, "country": "GB", "pep_status": False}
                for i in range(5)
            ],
            "relationships": [
                {"source": f"node_{i}", "target": f"node_{i+1}", "relationship_type": "counterparty"}
                for i in range(4)
            ]
        }
    
    async def get_customer_transactions(self, customer_id: str, start_time=None, end_time=None):
        return [
            {"transaction_id": f"txn_{i}", "amount": 1000 + i*100, "currency": "GBP", 
             "timestamp": "2024-01-15T10:30:00", "country_code": "GB", "payment_method": "bank_transfer"}
            for i in range(10)
        ]
    
    async def get_customer_alerts(self, customer_id: str):
        return [
            {"id": f"alert_{i}", "severity": "medium", "created_at": "2024-01-15T10:30:00"}
            for i in range(3)
        ]
    
    async def get_transaction_details(self, transaction_id: str):
        return {
            "transaction_id": transaction_id,
            "customer_id": "customer_123",
            "amount": 5000.00,
            "currency": "GBP",
            "timestamp": "2024-01-15T10:30:00",
            "country_code": "GB"
        }

class MockKYCKnowledgeBaseService:
    async def search_knowledge_base(self, query: str, document_types=None, max_results=10):
        return {
            "regulations": [
                {"id": f"reg_{i}", "title": f"Mock Regulation {i}", "content": f"Mock content for {query}",
                 "score": 0.8 - i*0.1, "jurisdiction": "UK", "source": "FCA"}
                for i in range(min(3, max_results))
            ],
            "policies": [
                {"id": f"policy_{i}", "title": f"Internal Policy {i}", "content": f"Policy content for {query}",
                 "score": 0.7 - i*0.1, "applies_to": ["all_customers"]}
                for i in range(min(2, max_results))
            ]
        }

logger = logging.getLogger(__name__)

class SwarmTaskType(str, Enum):
    DOCUMENT_ANALYSIS = "document_analysis"
    NETWORK_ANALYSIS = "network_analysis"
    RISK_ASSESSMENT = "risk_assessment"
    COMMUNICATION_ANALYSIS = "communication_analysis"
    REGULATORY_RESEARCH = "regulatory_research"
    PATTERN_RECOGNITION = "pattern_recognition"

class DocumentType(str, Enum):
    PASSPORT = "passport"
    DRIVING_LICENSE = "driving_license"
    UTILITY_BILL = "utility_bill"
    BANK_STATEMENT = "bank_statement"
    INCORPORATION_CERT = "incorporation_certificate"
    PROOF_OF_ADDRESS = "proof_of_address"
    SELFIE = "selfie"
    OTHER = "other"

class DocumentAnalysisResult(BaseModel):
    """Document analysis results"""
    document_id: str
    document_type: DocumentType
    quality_score: float = Field(ge=0.0, le=1.0)
    authenticity_score: float = Field(ge=0.0, le=1.0)
    completeness_score: float = Field(ge=0.0, le=1.0)
    
    # Extracted information
    extracted_data: Dict[str, Any] = Field(default_factory=dict)
    detected_fields: List[str] = Field(default_factory=list)
    
    # Quality issues
    quality_issues: List[str] = Field(default_factory=list)
    fraud_indicators: List[str] = Field(default_factory=list)
    
    # Verification status
    verification_passed: bool = False
    manual_review_required: bool = False
    confidence_level: str = "medium"
    
    analysis_timestamp: datetime = Field(default_factory=datetime.now)
    processing_time_ms: int = 0

class NetworkAnalysisResult(BaseModel):
    """Network analysis results"""
    primary_entity_id: str
    network_depth: int
    total_nodes: int
    total_relationships: int
    
    # Risk analysis
    network_risk_score: float = Field(ge=0.0, le=100.0)
    high_risk_connections: List[Dict[str, Any]] = Field(default_factory=list)
    suspicious_clusters: List[Dict[str, Any]] = Field(default_factory=list)
    
    # Network metrics
    centrality_scores: Dict[str, float] = Field(default_factory=dict)
    clustering_coefficient: float = 0.0
    path_lengths: Dict[str, int] = Field(default_factory=dict)
    
    # Findings
    key_findings: List[str] = Field(default_factory=list)
    recommended_investigations: List[str] = Field(default_factory=list)
    
    analysis_timestamp: datetime = Field(default_factory=datetime.now)

class RiskAssessmentResult(BaseModel):
    """Risk assessment results"""
    entity_id: str
    assessment_type: str  # customer, transaction, relationship
    
    # Risk scores
    overall_risk_score: float = Field(ge=0.0, le=100.0)
    category_scores: Dict[str, float] = Field(default_factory=dict)
    
    # Risk factors
    risk_factors: List[str] = Field(default_factory=list)
    mitigating_factors: List[str] = Field(default_factory=list)
    
    # Confidence and explanation
    confidence_score: float = Field(ge=0.0, le=1.0)
    risk_explanation: str = ""
    recommended_actions: List[str] = Field(default_factory=list)
    
    # Comparative analysis
    peer_comparison: Dict[str, Any] = Field(default_factory=dict)
    historical_trend: str = "stable"  # increasing, decreasing, stable
    
    assessment_timestamp: datetime = Field(default_factory=datetime.now)

class CommunicationAnalysisResult(BaseModel):
    """Communication analysis results"""
    communication_id: str
    communication_type: str  # email, chat, phone, letter
    
    # Analysis results
    sentiment_score: float = Field(ge=-1.0, le=1.0)
    urgency_level: str = "low"  # low, medium, high, critical
    intent_classification: List[str] = Field(default_factory=list)
    
    # Risk indicators
    suspicious_language: List[str] = Field(default_factory=list)
    compliance_concerns: List[str] = Field(default_factory=list)
    evasion_indicators: List[str] = Field(default_factory=list)
    
    # Extracted entities
    mentioned_entities: List[Dict[str, Any]] = Field(default_factory=list)
    financial_amounts: List[Dict[str, Any]] = Field(default_factory=list)
    dates_mentioned: List[str] = Field(default_factory=list)
    
    # Summary and recommendations
    analysis_summary: str = ""
    follow_up_required: bool = False
    escalation_recommended: bool = False
    
    analysis_timestamp: datetime = Field(default_factory=datetime.now)

class RegulatoryResearchResult(BaseModel):
    """Regulatory research results"""
    query_text: str
    research_scope: str  # aml, kyc, sanctions, general_compliance
    
    # Relevant regulations
    applicable_regulations: List[Dict[str, Any]] = Field(default_factory=list)
    policy_interpretations: List[Dict[str, Any]] = Field(default_factory=list)
    
    # Analysis
    compliance_requirements: List[str] = Field(default_factory=list)
    recommended_actions: List[str] = Field(default_factory=list)
    potential_violations: List[str] = Field(default_factory=list)
    
    # Context
    jurisdiction_considerations: List[str] = Field(default_factory=list)
    recent_updates: List[Dict[str, Any]] = Field(default_factory=list)
    
    # Summary
    executive_summary: str = ""
    confidence_level: float = Field(ge=0.0, le=1.0)
    
    research_timestamp: datetime = Field(default_factory=datetime.now)

# Swarm Agent Base Class

class BaseSwarmAgent:
    """Base class for specialized swarm agents"""
    
    def __init__(self, agent_type: SwarmTaskType):
        self.agent_type = agent_type
        self.llm = ChatAnthropic(
            model="claude-3-5-sonnet-20241022",
            temperature=0.1,
            max_tokens=4000
        )
        self.database_service = MockKYCDatabaseService()
        
    async def process_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process specialized task - to be implemented by subclasses"""
        raise NotImplementedError("Subclasses must implement process_task method")
    
    def _log_decision(self, decision_type: str, decision_data: Dict[str, Any], reasoning: str) -> AgentDecision:
        """Create standardized decision record"""
        return AgentDecision(
            agent_type=f"{self.agent_type.value}_swarm",
            decision_type=decision_type,
            decision_data=decision_data,
            reasoning=reasoning,
            confidence_score=0.8,
            timestamp=datetime.now()
        )

# Document Analysis Swarm Agent

class DocumentAnalysisSwarmAgent(BaseSwarmAgent):
    """Specialized agent for document analysis and verification"""
    
    def __init__(self):
        super().__init__(SwarmTaskType.DOCUMENT_ANALYSIS)
        
        # Document validation rules
        self.validation_rules = {
            DocumentType.PASSPORT: {
                "required_fields": ["passport_number", "full_name", "date_of_birth", "expiry_date", "nationality"],
                "format_patterns": {"passport_number": r"^[A-Z]{2}[0-9]{6,9}$"},
                "expiry_check": True
            },
            DocumentType.DRIVING_LICENSE: {
                "required_fields": ["license_number", "full_name", "date_of_birth", "expiry_date", "address"],
                "format_patterns": {"license_number": r"^[A-Z0-9]{8,16}$"},
                "expiry_check": True
            },
            DocumentType.UTILITY_BILL: {
                "required_fields": ["account_holder_name", "address", "bill_date", "provider_name"],
                "age_limit_days": 90
            },
            DocumentType.BANK_STATEMENT: {
                "required_fields": ["account_holder", "account_number", "statement_date", "bank_name"],
                "age_limit_days": 30
            }
        }
        
        # Fraud detection patterns
        self.fraud_indicators = {
            "font_inconsistency": ["mixed fonts", "font irregularities"],
            "digital_manipulation": ["pixelation", "compression artifacts", "inconsistent lighting"],
            "template_matching": ["generic template", "duplicate serial numbers"],
            "suspicious_modifications": ["altered text", "overwritten information"]
        }
    
    async def process_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process document analysis task"""
        logger.info(f"=== DOCUMENT ANALYSIS SWARM: Processing {task_data.get('document_type', 'unknown')} ===")
        
        try:
            document_id = task_data.get("document_id")
            document_type = DocumentType(task_data.get("document_type", "other"))
            document_data = task_data.get("document_data", {})
            
            # Simulate document analysis (in production would use OCR/ML services)
            analysis_result = await self._analyze_document(document_id, document_type, document_data)
            
            return {
                "task_type": self.agent_type.value,
                "result": analysis_result.model_dump(),
                "success": True,
                "processing_time_ms": analysis_result.processing_time_ms
            }
            
        except Exception as e:
            logger.error(f"Document analysis failed: {e}")
            return {
                "task_type": self.agent_type.value,
                "result": {},
                "success": False,
                "error": str(e)
            }
    
    async def _analyze_document(self, document_id: str, document_type: DocumentType, document_data: Dict[str, Any]) -> DocumentAnalysisResult:
        """Analyze document for quality, authenticity, and completeness"""
        start_time = datetime.now()
        
        # Extract text and fields (simulated)
        extracted_data = await self._extract_document_data(document_data)
        
        # Validate required fields
        validation_rules = self.validation_rules.get(document_type, {})
        required_fields = validation_rules.get("required_fields", [])
        detected_fields = list(extracted_data.keys())
        
        completeness_score = len(set(detected_fields) & set(required_fields)) / len(required_fields) if required_fields else 1.0
        
        # Quality assessment
        quality_score = await self._assess_document_quality(document_data)
        
        # Authenticity assessment
        authenticity_score = await self._assess_document_authenticity(document_type, extracted_data)
        
        # Fraud detection
        fraud_indicators = self._detect_fraud_indicators(document_data, extracted_data)
        
        # Quality issues
        quality_issues = self._identify_quality_issues(document_type, extracted_data, quality_score)
        
        # Verification decision
        verification_passed = (
            completeness_score >= 0.8 and 
            quality_score >= 0.7 and 
            authenticity_score >= 0.8 and
            not fraud_indicators
        )
        
        manual_review_required = (
            completeness_score < 0.8 or 
            quality_score < 0.6 or 
            authenticity_score < 0.7 or
            len(fraud_indicators) > 0
        )
        
        # Confidence level
        avg_score = (completeness_score + quality_score + authenticity_score) / 3
        if avg_score >= 0.9:
            confidence_level = "high"
        elif avg_score >= 0.7:
            confidence_level = "medium"
        else:
            confidence_level = "low"
        
        processing_time = (datetime.now() - start_time).total_seconds() * 1000
        
        return DocumentAnalysisResult(
            document_id=document_id,
            document_type=document_type,
            quality_score=quality_score,
            authenticity_score=authenticity_score,
            completeness_score=completeness_score,
            extracted_data=extracted_data,
            detected_fields=detected_fields,
            quality_issues=quality_issues,
            fraud_indicators=fraud_indicators,
            verification_passed=verification_passed,
            manual_review_required=manual_review_required,
            confidence_level=confidence_level,
            processing_time_ms=int(processing_time)
        )
    
    async def _extract_document_data(self, document_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract data from document using OCR simulation"""
        # Simulate OCR extraction based on document data
        extracted = {}
        
        # Mock extraction based on available data
        if "text_content" in document_data:
            text = document_data["text_content"]
            
            # Extract common patterns
            name_match = re.search(r"Name[:\s]+([A-Z][a-z]+ [A-Z][a-z]+)", text)
            if name_match:
                extracted["full_name"] = name_match.group(1)
            
            dob_match = re.search(r"(?:DOB|Date of Birth)[:\s]+(\d{2}/\d{2}/\d{4})", text)
            if dob_match:
                extracted["date_of_birth"] = dob_match.group(1)
            
            # Address extraction
            address_match = re.search(r"Address[:\s]+([A-Za-z0-9\s,]+)", text)
            if address_match:
                extracted["address"] = address_match.group(1)
        
        # Use provided metadata
        for key, value in document_data.items():
            if key not in ["text_content", "image_data"]:
                extracted[key] = value
        
        return extracted
    
    async def _assess_document_quality(self, document_data: Dict[str, Any]) -> float:
        """Assess document image quality"""
        quality_factors = []
        
        # Simulate quality assessment
        if document_data.get("image_resolution"):
            res = document_data["image_resolution"]
            if res >= 300:
                quality_factors.append(1.0)
            elif res >= 200:
                quality_factors.append(0.8)
            else:
                quality_factors.append(0.5)
        else:
            quality_factors.append(0.7)  # Default
        
        # Text clarity simulation
        if document_data.get("text_clarity_score"):
            quality_factors.append(document_data["text_clarity_score"])
        else:
            quality_factors.append(0.8)  # Default
        
        # Color/contrast
        quality_factors.append(0.85)  # Simulated
        
        return sum(quality_factors) / len(quality_factors)
    
    async def _assess_document_authenticity(self, document_type: DocumentType, extracted_data: Dict[str, Any]) -> float:
        """Assess document authenticity"""
        authenticity_factors = []
        
        # Format validation
        validation_rules = self.validation_rules.get(document_type, {})
        format_patterns = validation_rules.get("format_patterns", {})
        
        format_score = 1.0
        for field, pattern in format_patterns.items():
            if field in extracted_data:
                if not re.match(pattern, str(extracted_data[field])):
                    format_score -= 0.2
        
        authenticity_factors.append(max(0.0, format_score))
        
        # Expiry date validation
        if validation_rules.get("expiry_check") and "expiry_date" in extracted_data:
            try:
                expiry_str = extracted_data["expiry_date"]
                # Assume date format is DD/MM/YYYY
                expiry_date = datetime.strptime(expiry_str, "%d/%m/%Y")
                if expiry_date > datetime.now():
                    authenticity_factors.append(1.0)
                else:
                    authenticity_factors.append(0.0)  # Expired
            except:
                authenticity_factors.append(0.5)  # Invalid date format
        else:
            authenticity_factors.append(0.9)  # No expiry check needed
        
        # Age limit validation (for bills/statements)
        age_limit = validation_rules.get("age_limit_days")
        if age_limit and "statement_date" in extracted_data or "bill_date" in extracted_data:
            date_field = "statement_date" if "statement_date" in extracted_data else "bill_date"
            try:
                doc_date = datetime.strptime(extracted_data[date_field], "%d/%m/%Y")
                days_old = (datetime.now() - doc_date).days
                if days_old <= age_limit:
                    authenticity_factors.append(1.0)
                else:
                    authenticity_factors.append(max(0.0, 1.0 - (days_old - age_limit) / age_limit))
            except:
                authenticity_factors.append(0.5)
        else:
            authenticity_factors.append(0.9)
        
        return sum(authenticity_factors) / len(authenticity_factors) if authenticity_factors else 0.5
    
    def _detect_fraud_indicators(self, document_data: Dict[str, Any], extracted_data: Dict[str, Any]) -> List[str]:
        """Detect potential fraud indicators"""
        indicators = []
        
        # Check for suspicious patterns in extracted data
        if "serial_number" in extracted_data:
            # Check for obviously fake serial numbers
            serial = str(extracted_data["serial_number"])
            if serial in ["000000", "123456", "111111"]:
                indicators.append("Suspicious serial number pattern")
        
        # Simulated fraud detection based on document metadata
        if document_data.get("suspicious_modifications"):
            indicators.append("Digital modifications detected")
        
        if document_data.get("template_match_score", 0) > 0.9:
            indicators.append("High template similarity - possible fake")
        
        # Date consistency checks
        if "date_of_birth" in extracted_data and "expiry_date" in extracted_data:
            try:
                dob = datetime.strptime(extracted_data["date_of_birth"], "%d/%m/%Y")
                expiry = datetime.strptime(extracted_data["expiry_date"], "%d/%m/%Y")
                age_at_issue = expiry.year - dob.year
                if age_at_issue < 16:  # Too young for document
                    indicators.append("Age inconsistency detected")
            except:
                pass
        
        return indicators
    
    def _identify_quality_issues(self, document_type: DocumentType, extracted_data: Dict[str, Any], quality_score: float) -> List[str]:
        """Identify specific quality issues"""
        issues = []
        
        if quality_score < 0.7:
            issues.append("Poor image quality")
        
        validation_rules = self.validation_rules.get(document_type, {})
        required_fields = validation_rules.get("required_fields", [])
        
        missing_fields = set(required_fields) - set(extracted_data.keys())
        if missing_fields:
            issues.append(f"Missing required fields: {', '.join(missing_fields)}")
        
        # Check for partial/unclear text extraction
        for field, value in extracted_data.items():
            if isinstance(value, str) and len(value) < 3:
                issues.append(f"Unclear {field} extraction")
        
        return issues

# Network Analysis Swarm Agent

class NetworkAnalysisSwarmAgent(BaseSwarmAgent):
    """Specialized agent for network analysis and relationship mapping"""
    
    def __init__(self):
        super().__init__(SwarmTaskType.NETWORK_ANALYSIS)
        
        self.risk_threshold_configs = {
            "high_risk_connection_score": 70,
            "suspicious_cluster_size": 5,
            "max_analysis_depth": 3,
            "minimum_relationship_strength": 0.3
        }
    
    async def process_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process network analysis task"""
        logger.info(f"=== NETWORK ANALYSIS SWARM: Processing network for {task_data.get('primary_entity_id')} ===")
        
        try:
            primary_entity_id = task_data.get("primary_entity_id")
            analysis_depth = task_data.get("depth", 2)
            relationship_types = task_data.get("relationship_types", ["all"])
            
            # Perform network analysis
            analysis_result = await self._analyze_network(primary_entity_id, analysis_depth, relationship_types)
            
            return {
                "task_type": self.agent_type.value,
                "result": analysis_result.model_dump(),
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Network analysis failed: {e}")
            return {
                "task_type": self.agent_type.value,
                "result": {},
                "success": False,
                "error": str(e)
            }
    
    async def _analyze_network(self, primary_entity_id: str, depth: int, relationship_types: List[str]) -> NetworkAnalysisResult:
        """Perform comprehensive network analysis"""
        
        # Get network data from database
        network_data = await self.database_service.get_customer_network(
            primary_entity_id, 
            depth=depth,
            relationship_types=relationship_types
        )
        
        # Build network graph
        nodes = network_data.get("nodes", [])
        relationships = network_data.get("relationships", [])
        
        # Calculate network metrics
        centrality_scores = self._calculate_centrality_scores(nodes, relationships)
        clustering_coefficient = self._calculate_clustering_coefficient(nodes, relationships)
        
        # Risk analysis
        network_risk_score = self._calculate_network_risk_score(nodes, relationships)
        high_risk_connections = self._identify_high_risk_connections(nodes, relationships)
        suspicious_clusters = self._identify_suspicious_clusters(nodes, relationships)
        
        # Generate findings and recommendations
        key_findings = self._generate_network_findings(nodes, relationships, high_risk_connections, suspicious_clusters)
        recommendations = self._generate_investigation_recommendations(high_risk_connections, suspicious_clusters)
        
        return NetworkAnalysisResult(
            primary_entity_id=primary_entity_id,
            network_depth=depth,
            total_nodes=len(nodes),
            total_relationships=len(relationships),
            network_risk_score=network_risk_score,
            high_risk_connections=high_risk_connections,
            suspicious_clusters=suspicious_clusters,
            centrality_scores=centrality_scores,
            clustering_coefficient=clustering_coefficient,
            key_findings=key_findings,
            recommended_investigations=recommendations
        )
    
    def _calculate_centrality_scores(self, nodes: List[Dict[str, Any]], relationships: List[Dict[str, Any]]) -> Dict[str, float]:
        """Calculate centrality scores for network nodes"""
        centrality = {}
        
        # Simple degree centrality calculation
        for node in nodes:
            node_id = node["node_id"]
            connections = sum(1 for rel in relationships if rel["source"] == node_id or rel["target"] == node_id)
            centrality[node_id] = connections / max(1, len(nodes) - 1)
        
        return centrality
    
    def _calculate_clustering_coefficient(self, nodes: List[Dict[str, Any]], relationships: List[Dict[str, Any]]) -> float:
        """Calculate network clustering coefficient"""
        if len(nodes) < 3:
            return 0.0
        
        # Simplified clustering calculation
        total_possible_triangles = len(nodes) * (len(nodes) - 1) * (len(nodes) - 2) / 6
        actual_connections = len(relationships)
        
        return min(1.0, actual_connections / max(1, total_possible_triangles))
    
    def _calculate_network_risk_score(self, nodes: List[Dict[str, Any]], relationships: List[Dict[str, Any]]) -> float:
        """Calculate overall network risk score"""
        if not nodes:
            return 0.0
        
        risk_factors = []
        
        # Node-based risk
        high_risk_nodes = sum(1 for node in nodes if node.get("risk_score", 0) > 70)
        node_risk = (high_risk_nodes / len(nodes)) * 100
        risk_factors.append(node_risk)
        
        # Relationship density risk
        avg_connections = len(relationships) / len(nodes) if nodes else 0
        if avg_connections > 5:  # Highly connected network
            risk_factors.append(25)
        elif avg_connections > 3:
            risk_factors.append(15)
        else:
            risk_factors.append(0)
        
        # Geographic risk
        high_risk_countries = sum(1 for node in nodes if node.get("country", "GB") in ["AF", "IR", "KP", "SY"])
        geo_risk = (high_risk_countries / len(nodes)) * 50 if nodes else 0
        risk_factors.append(geo_risk)
        
        return min(100.0, sum(risk_factors) / len(risk_factors) if risk_factors else 0)
    
    def _identify_high_risk_connections(self, nodes: List[Dict[str, Any]], relationships: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify high-risk connections in the network"""
        high_risk_connections = []
        
        for relationship in relationships:
            source_node = next((n for n in nodes if n["node_id"] == relationship["source"]), None)
            target_node = next((n for n in nodes if n["node_id"] == relationship["target"]), None)
            
            if source_node and target_node:
                # Check if either node is high risk
                source_risk = source_node.get("risk_score", 0)
                target_risk = target_node.get("risk_score", 0)
                
                if source_risk > self.risk_threshold_configs["high_risk_connection_score"] or \
                   target_risk > self.risk_threshold_configs["high_risk_connection_score"]:
                    
                    high_risk_connections.append({
                        "source_id": relationship["source"],
                        "target_id": relationship["target"],
                        "source_name": source_node.get("name", "Unknown"),
                        "target_name": target_node.get("name", "Unknown"),
                        "relationship_type": relationship.get("relationship_type", "unknown"),
                        "source_risk": source_risk,
                        "target_risk": target_risk,
                        "combined_risk": (source_risk + target_risk) / 2,
                        "risk_factors": self._identify_connection_risk_factors(source_node, target_node, relationship)
                    })
        
        return sorted(high_risk_connections, key=lambda x: x["combined_risk"], reverse=True)[:10]
    
    def _identify_suspicious_clusters(self, nodes: List[Dict[str, Any]], relationships: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify suspicious clusters in the network"""
        clusters = []
        
        # Group nodes by connection patterns (simplified clustering)
        processed_nodes = set()
        
        for node in nodes:
            if node["node_id"] in processed_nodes:
                continue
            
            # Find all nodes connected to this node
            connected_nodes = [node["node_id"]]
            connections = [rel for rel in relationships if rel["source"] == node["node_id"] or rel["target"] == node["node_id"]]
            
            for connection in connections:
                other_id = connection["target"] if connection["source"] == node["node_id"] else connection["source"]
                if other_id not in connected_nodes:
                    connected_nodes.append(other_id)
            
            # If cluster is large enough and has high risk, flag it
            if len(connected_nodes) >= self.risk_threshold_configs["suspicious_cluster_size"]:
                cluster_nodes = [n for n in nodes if n["node_id"] in connected_nodes]
                avg_risk = sum(n.get("risk_score", 0) for n in cluster_nodes) / len(cluster_nodes)
                
                if avg_risk > 50:
                    clusters.append({
                        "cluster_id": f"cluster_{len(clusters) + 1}",
                        "node_count": len(connected_nodes),
                        "average_risk_score": avg_risk,
                        "cluster_nodes": connected_nodes,
                        "risk_indicators": self._identify_cluster_risk_indicators(cluster_nodes)
                    })
            
            processed_nodes.update(connected_nodes)
        
        return sorted(clusters, key=lambda x: x["average_risk_score"], reverse=True)
    
    def _identify_connection_risk_factors(self, source_node: Dict[str, Any], target_node: Dict[str, Any], relationship: Dict[str, Any]) -> List[str]:
        """Identify risk factors for a specific connection"""
        risk_factors = []
        
        # PEP connections
        if source_node.get("pep_status") or target_node.get("pep_status"):
            risk_factors.append("PEP connection")
        
        # High-risk geography
        high_risk_countries = ["AF", "IR", "KP", "SY"]
        if source_node.get("country") in high_risk_countries or target_node.get("country") in high_risk_countries:
            risk_factors.append("High-risk jurisdiction connection")
        
        # Cross-border relationships
        if source_node.get("country") != target_node.get("country"):
            risk_factors.append("Cross-border relationship")
        
        # Business relationships with high transaction volume
        if relationship.get("relationship_type") == "business" and relationship.get("transaction_volume", 0) > 100000:
            risk_factors.append("High-value business relationship")
        
        return risk_factors
    
    def _identify_cluster_risk_indicators(self, cluster_nodes: List[Dict[str, Any]]) -> List[str]:
        """Identify risk indicators for a cluster"""
        indicators = []
        
        # High PEP concentration
        pep_count = sum(1 for node in cluster_nodes if node.get("pep_status"))
        if pep_count > len(cluster_nodes) * 0.3:
            indicators.append(f"High PEP concentration ({pep_count}/{len(cluster_nodes)})")
        
        # Geographic clustering in high-risk areas
        countries = [node.get("country", "unknown") for node in cluster_nodes]
        country_dist = {country: countries.count(country) for country in set(countries)}
        for country, count in country_dist.items():
            if country in ["AF", "IR", "KP", "SY"] and count > 1:
                indicators.append(f"Cluster in high-risk jurisdiction: {country}")
        
        # Similar business types (potential coordination)
        business_types = [node.get("business_type", "unknown") for node in cluster_nodes if node.get("node_type") == "business"]
        if len(set(business_types)) == 1 and len(business_types) > 2:
            indicators.append(f"Similar business type clustering: {business_types[0]}")
        
        return indicators
    
    def _generate_network_findings(self, nodes: List[Dict[str, Any]], relationships: List[Dict[str, Any]], 
                                   high_risk_connections: List[Dict[str, Any]], suspicious_clusters: List[Dict[str, Any]]) -> List[str]:
        """Generate key findings from network analysis"""
        findings = []
        
        findings.append(f"Network analysis completed: {len(nodes)} entities, {len(relationships)} relationships")
        
        if high_risk_connections:
            findings.append(f"Identified {len(high_risk_connections)} high-risk connections")
            top_connection = high_risk_connections[0]
            findings.append(f"Highest risk connection: {top_connection['source_name']} -> {top_connection['target_name']} (risk: {top_connection['combined_risk']:.0f})")
        
        if suspicious_clusters:
            findings.append(f"Found {len(suspicious_clusters)} suspicious clusters")
            largest_cluster = max(suspicious_clusters, key=lambda x: x["node_count"])
            findings.append(f"Largest suspicious cluster: {largest_cluster['node_count']} entities (avg risk: {largest_cluster['average_risk_score']:.0f})")
        
        # Network density finding
        density = len(relationships) / (len(nodes) * (len(nodes) - 1) / 2) if len(nodes) > 1 else 0
        if density > 0.3:
            findings.append("High network density suggests tight coordination")
        
        return findings
    
    def _generate_investigation_recommendations(self, high_risk_connections: List[Dict[str, Any]], 
                                               suspicious_clusters: List[Dict[str, Any]]) -> List[str]:
        """Generate investigation recommendations"""
        recommendations = []
        
        if high_risk_connections:
            recommendations.append("Investigate high-risk connections for potential coordination")
            recommendations.append("Review transaction patterns between high-risk connected entities")
        
        if suspicious_clusters:
            recommendations.append("Conduct enhanced due diligence on suspicious clusters")
            recommendations.append("Analyze communication patterns within clusters")
        
        recommendations.append("Monitor network for new connections and changes")
        recommendations.append("Cross-reference network entities with watchlists")
        
        return recommendations

# Risk Assessment Swarm Agent

class RiskAssessmentSwarmAgent(BaseSwarmAgent):
    """Specialized agent for comprehensive risk assessment"""
    
    def __init__(self):
        super().__init__(SwarmTaskType.RISK_ASSESSMENT)
        
        # Risk assessment weights and thresholds
        self.risk_weights = {
            "customer_profile": 0.25,
            "transaction_behavior": 0.30,
            "geographic_risk": 0.15,
            "network_risk": 0.20,
            "compliance_history": 0.10
        }
        
        self.risk_categories = {
            "aml_risk": ["structuring", "layering", "integration", "smurfing"],
            "sanctions_risk": ["pep_status", "sanctions_match", "jurisdiction_risk"],
            "fraud_risk": ["identity_fraud", "document_fraud", "transaction_fraud"],
            "operational_risk": ["data_quality", "system_risk", "process_risk"]
        }
    
    async def process_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process risk assessment task"""
        logger.info(f"=== RISK ASSESSMENT SWARM: Processing risk for {task_data.get('entity_id')} ===")
        
        try:
            entity_id = task_data.get("entity_id")
            assessment_type = task_data.get("assessment_type", "customer")
            risk_factors = task_data.get("risk_factors", {})
            
            # Perform risk assessment
            assessment_result = await self._assess_risk(entity_id, assessment_type, risk_factors)
            
            return {
                "task_type": self.agent_type.value,
                "result": assessment_result.model_dump(),
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Risk assessment failed: {e}")
            return {
                "task_type": self.agent_type.value,
                "result": {},
                "success": False,
                "error": str(e)
            }
    
    async def _assess_risk(self, entity_id: str, assessment_type: str, risk_factors: Dict[str, Any]) -> RiskAssessmentResult:
        """Perform comprehensive risk assessment"""
        
        # Collect risk data
        if assessment_type == "customer":
            risk_data = await self._collect_customer_risk_data(entity_id)
        elif assessment_type == "transaction":
            risk_data = await self._collect_transaction_risk_data(entity_id)
        else:
            risk_data = risk_factors
        
        # Calculate category scores
        category_scores = {}
        for category, factors in self.risk_categories.items():
            category_scores[category] = self._calculate_category_risk(risk_data, factors)
        
        # Calculate overall risk score
        overall_risk = self._calculate_overall_risk_score(category_scores, risk_data)
        
        # Identify risk and mitigating factors
        risk_factors_identified = self._identify_risk_factors(risk_data, category_scores)
        mitigating_factors = self._identify_mitigating_factors(risk_data)
        
        # Generate explanation and recommendations
        risk_explanation = self._generate_risk_explanation(overall_risk, category_scores, risk_factors_identified)
        recommendations = self._generate_risk_recommendations(overall_risk, category_scores)
        
        # Calculate confidence
        confidence_score = self._calculate_confidence_score(risk_data, category_scores)
        
        # Peer comparison and trend analysis
        peer_comparison = await self._perform_peer_comparison(entity_id, assessment_type, overall_risk)
        historical_trend = await self._analyze_risk_trend(entity_id, assessment_type)
        
        return RiskAssessmentResult(
            entity_id=entity_id,
            assessment_type=assessment_type,
            overall_risk_score=overall_risk,
            category_scores=category_scores,
            risk_factors=risk_factors_identified,
            mitigating_factors=mitigating_factors,
            confidence_score=confidence_score,
            risk_explanation=risk_explanation,
            recommended_actions=recommendations,
            peer_comparison=peer_comparison,
            historical_trend=historical_trend
        )
    
    async def _collect_customer_risk_data(self, customer_id: str) -> Dict[str, Any]:
        """Collect comprehensive customer risk data"""
        risk_data = {}
        
        # Customer profile data
        customer = await self.database_service.get_customer_profile(customer_id)
        if customer:
            risk_data.update({
                "pep_status": customer.pep_status,
                "risk_level": customer.risk_level.value,
                "country_code": customer.country_code,
                "customer_type": customer.customer_type,
                "onboarding_date": customer.created_at.isoformat() if hasattr(customer, 'created_at') else None
            })
        
        # Transaction behavior data
        transactions = await self.database_service.get_customer_transactions(
            customer_id,
            start_time=datetime.now() - timedelta(days=90),
            end_time=datetime.now()
        )
        
        if transactions:
            risk_data.update({
                "transaction_count": len(transactions),
                "total_volume": sum(float(t["amount"]) for t in transactions),
                "avg_transaction_amount": sum(float(t["amount"]) for t in transactions) / len(transactions),
                "unique_countries": len(set(t.get("country_code", "GB") for t in transactions)),
                "cash_transactions": sum(1 for t in transactions if t.get("payment_method") == "cash")
            })
        
        # Compliance history
        alerts = await self.database_service.get_customer_alerts(customer_id)
        risk_data.update({
            "total_alerts": len(alerts),
            "high_risk_alerts": sum(1 for a in alerts if a.get("severity") == "high"),
            "recent_alerts": sum(1 for a in alerts if 
                               datetime.fromisoformat(a["created_at"]) > datetime.now() - timedelta(days=30))
        })
        
        # Network risk
        network_data = await self.database_service.get_customer_network(customer_id, depth=1)
        risk_data.update({
            "network_size": len(network_data.get("nodes", [])),
            "high_risk_connections": sum(1 for n in network_data.get("nodes", []) if n.get("risk_score", 0) > 70)
        })
        
        return risk_data
    
    async def _collect_transaction_risk_data(self, transaction_id: str) -> Dict[str, Any]:
        """Collect transaction-specific risk data"""
        risk_data = {}
        
        # Transaction details
        transaction = await self.database_service.get_transaction_details(transaction_id)
        if transaction:
            risk_data.update(transaction)
        
        return risk_data
    
    def _calculate_category_risk(self, risk_data: Dict[str, Any], risk_factors: List[str]) -> float:
        """Calculate risk score for a specific category"""
        factor_scores = []
        
        for factor in risk_factors:
            if factor == "pep_status" and risk_data.get("pep_status"):
                factor_scores.append(80)
            elif factor == "sanctions_match" and risk_data.get("sanctions_match"):
                factor_scores.append(95)
            elif factor == "jurisdiction_risk":
                country = risk_data.get("country_code", "GB")
                if country in ["AF", "IR", "KP", "SY"]:
                    factor_scores.append(70)
                elif country in ["RU", "CN", "TR"]:
                    factor_scores.append(40)
                else:
                    factor_scores.append(10)
            elif factor == "structuring":
                cash_ratio = risk_data.get("cash_transactions", 0) / max(1, risk_data.get("transaction_count", 1))
                if cash_ratio > 0.5:
                    factor_scores.append(60)
                elif cash_ratio > 0.3:
                    factor_scores.append(30)
                else:
                    factor_scores.append(5)
            elif factor == "data_quality":
                # Assess based on completeness of data
                completeness = len([v for v in risk_data.values() if v is not None]) / len(risk_data)
                factor_scores.append(max(0, (1 - completeness) * 50))
        
        return sum(factor_scores) / len(factor_scores) if factor_scores else 0
    
    def _calculate_overall_risk_score(self, category_scores: Dict[str, float], risk_data: Dict[str, Any]) -> float:
        """Calculate overall risk score using weighted categories"""
        weighted_score = 0
        total_weight = 0
        
        for category, score in category_scores.items():
            weight = self.risk_weights.get(category, 0.1)  # Default weight
            weighted_score += score * weight
            total_weight += weight
        
        base_score = weighted_score / total_weight if total_weight > 0 else 0
        
        # Apply multipliers for critical factors
        multiplier = 1.0
        if risk_data.get("pep_status"):
            multiplier *= 1.3
        if risk_data.get("sanctions_match"):
            multiplier *= 1.5
        if risk_data.get("high_risk_alerts", 0) > 3:
            multiplier *= 1.2
        
        return min(100.0, base_score * multiplier)
    
    def _identify_risk_factors(self, risk_data: Dict[str, Any], category_scores: Dict[str, float]) -> List[str]:
        """Identify specific risk factors contributing to the score"""
        factors = []
        
        # High category scores
        for category, score in category_scores.items():
            if score > 60:
                factors.append(f"High {category.replace('_', ' ')} risk ({score:.0f}/100)")
        
        # Specific data-driven factors
        if risk_data.get("pep_status"):
            factors.append("Politically Exposed Person (PEP) status")
        
        if risk_data.get("country_code") in ["AF", "IR", "KP", "SY"]:
            factors.append(f"High-risk jurisdiction: {risk_data.get('country_code')}")
        
        if risk_data.get("high_risk_alerts", 0) > 2:
            factors.append(f"Multiple compliance alerts ({risk_data.get('high_risk_alerts')})")
        
        if risk_data.get("unique_countries", 0) > 5:
            factors.append("Transactions across multiple jurisdictions")
        
        if risk_data.get("cash_transactions", 0) / max(1, risk_data.get("transaction_count", 1)) > 0.4:
            factors.append("High proportion of cash transactions")
        
        return factors[:8]  # Limit to top 8 factors
    
    def _identify_mitigating_factors(self, risk_data: Dict[str, Any]) -> List[str]:
        """Identify factors that mitigate risk"""
        factors = []
        
        # Long-standing customer relationship
        if risk_data.get("onboarding_date"):
            try:
                onboarding_date = datetime.fromisoformat(risk_data["onboarding_date"])
                years_active = (datetime.now() - onboarding_date).days / 365
                if years_active > 3:
                    factors.append(f"Long-standing customer relationship ({years_active:.1f} years)")
            except:
                pass
        
        # Low alert history
        if risk_data.get("total_alerts", 0) == 0:
            factors.append("Clean compliance history - no alerts")
        elif risk_data.get("total_alerts", 0) < 2:
            factors.append("Minimal compliance concerns")
        
        # Regular transaction patterns
        if risk_data.get("transaction_count", 0) > 20:
            avg_amount = risk_data.get("avg_transaction_amount", 0)
            if 100 <= avg_amount <= 5000:
                factors.append("Regular, moderate transaction amounts")
        
        # Domestic focus
        if risk_data.get("unique_countries", 1) <= 2:
            factors.append("Primarily domestic transaction activity")
        
        # Low cash usage
        cash_ratio = risk_data.get("cash_transactions", 0) / max(1, risk_data.get("transaction_count", 1))
        if cash_ratio < 0.1:
            factors.append("Low cash transaction usage")
        
        return factors
    
    def _generate_risk_explanation(self, overall_risk: float, category_scores: Dict[str, float], risk_factors: List[str]) -> str:
        """Generate human-readable risk explanation"""
        risk_level = "Low"
        if overall_risk >= 70:
            risk_level = "High"
        elif overall_risk >= 40:
            risk_level = "Medium"
        
        explanation = f"{risk_level} risk assessment ({overall_risk:.0f}/100). "
        
        # Top contributing categories
        top_categories = sorted(category_scores.items(), key=lambda x: x[1], reverse=True)[:2]
        if top_categories:
            explanation += f"Primary concerns: {', '.join([cat.replace('_', ' ') for cat, score in top_categories if score > 30])}. "
        
        # Key risk factors
        if risk_factors:
            explanation += f"Key factors: {'. '.join(risk_factors[:3])}."
        
        return explanation
    
    def _generate_risk_recommendations(self, overall_risk: float, category_scores: Dict[str, float]) -> List[str]:
        """Generate risk mitigation recommendations"""
        recommendations = []
        
        if overall_risk >= 80:
            recommendations.extend([
                "Immediate escalation to senior compliance required",
                "Consider account restrictions pending investigation",
                "Enhanced due diligence mandatory"
            ])
        elif overall_risk >= 60:
            recommendations.extend([
                "Enhanced monitoring recommended",
                "Additional documentation required",
                "Quarterly risk review"
            ])
        elif overall_risk >= 30:
            recommendations.extend([
                "Increased transaction monitoring",
                "Annual risk assessment"
            ])
        else:
            recommendations.append("Standard monitoring sufficient")
        
        # Category-specific recommendations
        if category_scores.get("aml_risk", 0) > 60:
            recommendations.append("AML specialist review required")
        
        if category_scores.get("sanctions_risk", 0) > 60:
            recommendations.append("Sanctions compliance verification needed")
        
        if category_scores.get("fraud_risk", 0) > 60:
            recommendations.append("Fraud prevention measures activation")
        
        return recommendations[:6]  # Limit recommendations
    
    def _calculate_confidence_score(self, risk_data: Dict[str, Any], category_scores: Dict[str, float]) -> float:
        """Calculate confidence in risk assessment"""
        confidence_factors = []
        
        # Data completeness
        non_null_fields = sum(1 for v in risk_data.values() if v is not None and v != "")
        completeness = non_null_fields / max(1, len(risk_data))
        confidence_factors.append(completeness)
        
        # Data recency (for transactions)
        if risk_data.get("transaction_count", 0) > 10:
            confidence_factors.append(0.9)  # High confidence with sufficient transaction data
        elif risk_data.get("transaction_count", 0) > 5:
            confidence_factors.append(0.7)
        else:
            confidence_factors.append(0.5)
        
        # Category score consistency
        scores = list(category_scores.values())
        if scores:
            score_variance = sum((s - sum(scores)/len(scores))**2 for s in scores) / len(scores)
            consistency = max(0, 1 - score_variance / 1000)  # Normalize variance
            confidence_factors.append(consistency)
        
        return sum(confidence_factors) / len(confidence_factors) if confidence_factors else 0.5
    
    async def _perform_peer_comparison(self, entity_id: str, assessment_type: str, risk_score: float) -> Dict[str, Any]:
        """Compare risk score against peer group"""
        # Mock peer comparison (in production would use statistical analysis)
        peer_data = {
            "peer_group": f"{assessment_type}_similar_profile",
            "peer_count": 150,
            "peer_average_risk": 35.2,
            "percentile_rank": min(100, max(0, risk_score * 1.2)),  # Simplified calculation
            "risk_relative_to_peers": "above_average" if risk_score > 35.2 else "below_average"
        }
        
        return peer_data
    
    async def _analyze_risk_trend(self, entity_id: str, assessment_type: str) -> str:
        """Analyze historical risk trend"""
        # Mock trend analysis (in production would use historical data)
        # Return one of: "increasing", "decreasing", "stable"
        return "stable"  # Default

# Communication Analysis Swarm Agent

class CommunicationAnalysisSwarmAgent(BaseSwarmAgent):
    """Specialized agent for analyzing customer communications"""
    
    def __init__(self):
        super().__init__(SwarmTaskType.COMMUNICATION_ANALYSIS)
        
        # Suspicious language patterns
        self.suspicious_patterns = {
            "urgency_keywords": ["urgent", "quickly", "asap", "immediately", "rush"],
            "evasion_keywords": ["don't report", "keep quiet", "confidential", "off the books", "cash only"],
            "structuring_keywords": ["small amounts", "split", "divide", "under threshold", "avoid reporting"],
            "money_laundering_keywords": ["clean money", "wash", "legitimate source", "business expenses"]
        }
        
        # Compliance concern indicators
        self.compliance_indicators = {
            "documentation_requests": ["documents", "paperwork", "verification", "proof"],
            "reporting_concerns": ["report", "authorities", "compliance", "regulation"],
            "account_issues": ["blocked", "frozen", "restricted", "suspended"],
            "investigation_related": ["investigation", "suspicious", "review", "questions"]
        }
    
    async def process_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process communication analysis task"""
        logger.info(f"=== COMMUNICATION ANALYSIS SWARM: Processing {task_data.get('communication_type')} ===")
        
        try:
            communication_id = task_data.get("communication_id")
            communication_type = task_data.get("communication_type", "email")
            content = task_data.get("content", "")
            metadata = task_data.get("metadata", {})
            
            # Analyze communication
            analysis_result = await self._analyze_communication(communication_id, communication_type, content, metadata)
            
            return {
                "task_type": self.agent_type.value,
                "result": analysis_result.model_dump(),
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Communication analysis failed: {e}")
            return {
                "task_type": self.agent_type.value,
                "result": {},
                "success": False,
                "error": str(e)
            }
    
    async def _analyze_communication(self, communication_id: str, comm_type: str, content: str, metadata: Dict[str, Any]) -> CommunicationAnalysisResult:
        """Analyze communication content for risk indicators"""
        
        # Sentiment analysis
        sentiment_score = self._analyze_sentiment(content)
        
        # Urgency assessment
        urgency_level = self._assess_urgency(content)
        
        # Intent classification
        intent_classification = self._classify_intent(content)
        
        # Suspicious language detection
        suspicious_language = self._detect_suspicious_language(content)
        
        # Compliance concerns
        compliance_concerns = self._identify_compliance_concerns(content)
        
        # Evasion indicators
        evasion_indicators = self._detect_evasion_indicators(content)
        
        # Entity extraction
        mentioned_entities = self._extract_entities(content)
        financial_amounts = self._extract_financial_amounts(content)
        dates_mentioned = self._extract_dates(content)
        
        # Generate summary and recommendations
        analysis_summary = self._generate_analysis_summary(
            sentiment_score, urgency_level, suspicious_language, compliance_concerns
        )
        
        follow_up_required = len(compliance_concerns) > 0 or urgency_level in ["high", "critical"]
        escalation_recommended = len(evasion_indicators) > 0 or len(suspicious_language) > 2
        
        return CommunicationAnalysisResult(
            communication_id=communication_id,
            communication_type=comm_type,
            sentiment_score=sentiment_score,
            urgency_level=urgency_level,
            intent_classification=intent_classification,
            suspicious_language=suspicious_language,
            compliance_concerns=compliance_concerns,
            evasion_indicators=evasion_indicators,
            mentioned_entities=mentioned_entities,
            financial_amounts=financial_amounts,
            dates_mentioned=dates_mentioned,
            analysis_summary=analysis_summary,
            follow_up_required=follow_up_required,
            escalation_recommended=escalation_recommended
        )
    
    def _analyze_sentiment(self, content: str) -> float:
        """Analyze sentiment of communication"""
        content_lower = content.lower()
        
        # Simple sentiment scoring based on keywords
        positive_words = ["thank", "pleased", "satisfied", "good", "excellent", "appreciate"]
        negative_words = ["angry", "frustrated", "disappointed", "terrible", "awful", "unacceptable"]
        neutral_words = ["question", "inquiry", "information", "regarding", "concerning"]
        
        positive_count = sum(1 for word in positive_words if word in content_lower)
        negative_count = sum(1 for word in negative_words if word in content_lower)
        
        if positive_count > negative_count:
            return min(1.0, 0.2 + positive_count * 0.2)
        elif negative_count > positive_count:
            return max(-1.0, -0.2 - negative_count * 0.2)
        else:
            return 0.0
    
    def _assess_urgency(self, content: str) -> str:
        """Assess urgency level of communication"""
        content_lower = content.lower()
        
        urgency_score = 0
        for keyword in self.suspicious_patterns["urgency_keywords"]:
            urgency_score += content_lower.count(keyword)
        
        # Check for urgency indicators
        if "!!!" in content or "emergency" in content_lower:
            urgency_score += 3
        elif "!!" in content or "asap" in content_lower:
            urgency_score += 2
        elif "!" in content or "soon" in content_lower:
            urgency_score += 1
        
        if urgency_score >= 5:
            return "critical"
        elif urgency_score >= 3:
            return "high"
        elif urgency_score >= 1:
            return "medium"
        else:
            return "low"
    
    def _classify_intent(self, content: str) -> List[str]:
        """Classify the intent of the communication"""
        content_lower = content.lower()
        intents = []
        
        # Common intents
        if any(word in content_lower for word in ["question", "ask", "inquiry", "wondering"]):
            intents.append("inquiry")
        
        if any(word in content_lower for word in ["complaint", "problem", "issue", "wrong"]):
            intents.append("complaint")
        
        if any(word in content_lower for word in ["request", "need", "require", "want"]):
            intents.append("request")
        
        if any(word in content_lower for word in ["thank", "appreciate", "grateful"]):
            intents.append("appreciation")
        
        if any(word in content_lower for word in ["update", "change", "modify", "correct"]):
            intents.append("update_request")
        
        return intents if intents else ["general"]
    
    def _detect_suspicious_language(self, content: str) -> List[str]:
        """Detect suspicious language patterns"""
        content_lower = content.lower()
        suspicious_found = []
        
        for category, keywords in self.suspicious_patterns.items():
            for keyword in keywords:
                if keyword in content_lower:
                    suspicious_found.append(f"{category}: '{keyword}'")
        
        return suspicious_found
    
    def _identify_compliance_concerns(self, content: str) -> List[str]:
        """Identify compliance-related concerns in communication"""
        content_lower = content.lower()
        concerns = []
        
        for category, keywords in self.compliance_indicators.items():
            matches = [keyword for keyword in keywords if keyword in content_lower]
            if matches:
                concerns.append(f"{category.replace('_', ' ').title()}: {', '.join(matches)}")
        
        return concerns
    
    def _detect_evasion_indicators(self, content: str) -> List[str]:
        """Detect potential evasion or avoidance indicators"""
        content_lower = content.lower()
        indicators = []
        
        # Evasion patterns
        evasion_patterns = [
            ("reporting_avoidance", ["don't report", "avoid reporting", "keep quiet", "no need to report"]),
            ("authority_concern", ["authorities", "government", "tax office", "hmrc"]),
            ("cash_preference", ["cash only", "no trace", "untraceable", "anonymous"]),
            ("documentation_avoidance", ["no paperwork", "off the books", "informal", "verbal agreement"])
        ]
        
        for pattern_name, patterns in evasion_patterns:
            for pattern in patterns:
                if pattern in content_lower:
                    indicators.append(f"{pattern_name}: '{pattern}'")
        
        return indicators
    
    def _extract_entities(self, content: str) -> List[Dict[str, Any]]:
        """Extract mentioned entities (people, organizations, locations)"""
        entities = []
        
        # Simple entity extraction using patterns
        # Names (capitalized words)
        name_pattern = r'\b[A-Z][a-z]+ [A-Z][a-z]+\b'
        names = re.findall(name_pattern, content)
        for name in names:
            entities.append({"type": "person", "value": name, "confidence": 0.7})
        
        # Organizations (Ltd, Inc, Corp, etc.)
        org_pattern = r'\b[A-Z][A-Za-z\s]+(Ltd|Inc|Corp|Company|Bank|Financial)\b'
        orgs = re.findall(org_pattern, content)
        for org in orgs:
            entities.append({"type": "organization", "value": org, "confidence": 0.8})
        
        # Locations (countries, cities)
        common_locations = ["London", "UK", "United Kingdom", "USA", "United States", "Dubai", "Switzerland"]
        for location in common_locations:
            if location in content:
                entities.append({"type": "location", "value": location, "confidence": 0.9})
        
        return entities
    
    def _extract_financial_amounts(self, content: str) -> List[Dict[str, Any]]:
        """Extract financial amounts mentioned"""
        amounts = []
        
        # Currency patterns
        currency_patterns = [
            (r'£([\d,]+(?:\.\d{2})?)', "GBP"),
            (r'\$([\d,]+(?:\.\d{2})?)', "USD"),
            (r'€([\d,]+(?:\.\d{2})?)', "EUR"),
            (r'([\d,]+(?:\.\d{2})?)\s*(?:pounds|gbp)', "GBP"),
            (r'([\d,]+(?:\.\d{2})?)\s*(?:dollars|usd)', "USD")
        ]
        
        for pattern, currency in currency_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches:
                try:
                    amount = float(match.replace(',', ''))
                    amounts.append({
                        "amount": amount,
                        "currency": currency,
                        "raw_text": match,
                        "context": "mentioned in communication"
                    })
                except ValueError:
                    continue
        
        return amounts
    
    def _extract_dates(self, content: str) -> List[str]:
        """Extract dates mentioned in communication"""
        date_patterns = [
            r'\b\d{1,2}/\d{1,2}/\d{4}\b',  # DD/MM/YYYY or MM/DD/YYYY
            r'\b\d{1,2}-\d{1,2}-\d{4}\b',  # DD-MM-YYYY
            r'\b\d{4}-\d{1,2}-\d{1,2}\b',  # YYYY-MM-DD
            r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b'
        ]
        
        dates = []
        for pattern in date_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            dates.extend(matches)
        
        return dates
    
    def _generate_analysis_summary(self, sentiment: float, urgency: str, suspicious_language: List[str], compliance_concerns: List[str]) -> str:
        """Generate analysis summary"""
        summary_parts = []
        
        # Sentiment summary
        if sentiment > 0.3:
            summary_parts.append("Positive sentiment")
        elif sentiment < -0.3:
            summary_parts.append("Negative sentiment")
        else:
            summary_parts.append("Neutral sentiment")
        
        # Urgency summary
        if urgency in ["high", "critical"]:
            summary_parts.append(f"{urgency} urgency level")
        
        # Risk indicators
        if suspicious_language:
            summary_parts.append(f"{len(suspicious_language)} suspicious language patterns detected")
        
        if compliance_concerns:
            summary_parts.append(f"{len(compliance_concerns)} compliance concerns identified")
        
        if not suspicious_language and not compliance_concerns:
            summary_parts.append("No significant risk indicators")
        
        return ". ".join(summary_parts) + "."

# Regulatory Research Swarm Agent

class RegulatoryResearchSwarmAgent(BaseSwarmAgent):
    """Specialized agent for regulatory research and policy interpretation"""
    
    def __init__(self):
        super().__init__(SwarmTaskType.REGULATORY_RESEARCH)
        self.knowledge_base = MockKYCKnowledgeBaseService()
    
    async def process_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process regulatory research task"""
        logger.info(f"=== REGULATORY RESEARCH SWARM: Processing query '{task_data.get('query_text', '')[:50]}...' ===")
        
        try:
            query_text = task_data.get("query_text", "")
            research_scope = task_data.get("research_scope", "general_compliance")
            jurisdiction = task_data.get("jurisdiction", "UK")
            
            # Perform regulatory research
            research_result = await self._conduct_regulatory_research(query_text, research_scope, jurisdiction)
            
            return {
                "task_type": self.agent_type.value,
                "result": research_result.model_dump(),
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Regulatory research failed: {e}")
            return {
                "task_type": self.agent_type.value,
                "result": {},
                "success": False,
                "error": str(e)
            }
    
    async def _conduct_regulatory_research(self, query_text: str, research_scope: str, jurisdiction: str) -> RegulatoryResearchResult:
        """Conduct comprehensive regulatory research"""
        
        # Search knowledge base for relevant regulations
        search_results = await self.knowledge_base.search_knowledge_base(
            query=query_text,
            document_types=["aml_regulation", "internal_policy"] if research_scope == "aml" else None,
            max_results=10
        )
        
        # Process and categorize results
        applicable_regulations = self._process_regulation_results(search_results.get("regulations", []))
        policy_interpretations = self._process_policy_results(search_results.get("policies", []))
        
        # Extract compliance requirements
        compliance_requirements = self._extract_compliance_requirements(applicable_regulations, policy_interpretations)
        
        # Generate recommendations
        recommended_actions = self._generate_regulatory_recommendations(query_text, applicable_regulations)
        
        # Identify potential violations
        potential_violations = self._identify_potential_violations(query_text, applicable_regulations)
        
        # Jurisdiction considerations
        jurisdiction_considerations = self._analyze_jurisdiction_considerations(jurisdiction, applicable_regulations)
        
        # Recent updates (mock data)
        recent_updates = self._get_recent_regulatory_updates(research_scope)
        
        # Generate executive summary
        executive_summary = self._generate_executive_summary(
            query_text, applicable_regulations, compliance_requirements, recommended_actions
        )
        
        # Calculate confidence
        confidence_level = self._calculate_research_confidence(search_results, applicable_regulations)
        
        return RegulatoraryResearchResult(
            query_text=query_text,
            research_scope=research_scope,
            applicable_regulations=applicable_regulations,
            policy_interpretations=policy_interpretations,
            compliance_requirements=compliance_requirements,
            recommended_actions=recommended_actions,
            potential_violations=potential_violations,
            jurisdiction_considerations=jurisdiction_considerations,
            recent_updates=recent_updates,
            executive_summary=executive_summary,
            confidence_level=confidence_level
        )
    
    def _process_regulation_results(self, regulation_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process regulation search results"""
        processed = []
        
        for result in regulation_results:
            processed.append({
                "regulation_id": result.get("id", "unknown"),
                "title": result.get("title", "Unknown Regulation"),
                "section": result.get("section", "General"),
                "content": result.get("content", ""),
                "relevance_score": result.get("score", 0.5),
                "effective_date": result.get("effective_date", ""),
                "jurisdiction": result.get("jurisdiction", "UK"),
                "source": result.get("source", "FCA")
            })
        
        return sorted(processed, key=lambda x: x["relevance_score"], reverse=True)
    
    def _process_policy_results(self, policy_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process internal policy search results"""
        processed = []
        
        for result in policy_results:
            processed.append({
                "policy_id": result.get("id", "unknown"),
                "title": result.get("title", "Internal Policy"),
                "section": result.get("section", "General"),
                "interpretation": result.get("content", ""),
                "relevance_score": result.get("score", 0.5),
                "last_updated": result.get("last_updated", ""),
                "applies_to": result.get("applies_to", ["all_customers"])
            })
        
        return sorted(processed, key=lambda x: x["relevance_score"], reverse=True)
    
    def _extract_compliance_requirements(self, regulations: List[Dict[str, Any]], policies: List[Dict[str, Any]]) -> List[str]:
        """Extract specific compliance requirements"""
        requirements = []
        
        # Extract from regulations
        for reg in regulations[:5]:  # Top 5 most relevant
            content = reg.get("content", "").lower()
            
            # Common compliance requirement patterns
            if "due diligence" in content:
                requirements.append("Enhanced due diligence procedures required")
            if "record keeping" in content:
                requirements.append("Comprehensive record keeping mandatory")
            if "reporting" in content and "suspicious" in content:
                requirements.append("Suspicious activity reporting obligation")
            if "customer identification" in content:
                requirements.append("Customer identification program compliance")
            if "ongoing monitoring" in content:
                requirements.append("Ongoing transaction monitoring required")
        
        # Extract from policies
        for policy in policies[:3]:  # Top 3 most relevant
            interpretation = policy.get("interpretation", "").lower()
            
            if "approval" in interpretation:
                requirements.append("Management approval required for high-risk cases")
            if "documentation" in interpretation:
                requirements.append("Complete documentation must be maintained")
            if "training" in interpretation:
                requirements.append("Staff training requirements apply")
        
        return list(set(requirements))  # Remove duplicates
    
    def _generate_regulatory_recommendations(self, query_text: str, regulations: List[Dict[str, Any]]) -> List[str]:
        """Generate regulatory compliance recommendations"""
        recommendations = []
        
        query_lower = query_text.lower()
        
        # Query-specific recommendations
        if "pep" in query_lower or "politically exposed" in query_lower:
            recommendations.extend([
                "Implement enhanced due diligence for PEP customers",
                "Obtain senior management approval for PEP relationships",
                "Conduct ongoing monitoring of PEP transactions"
            ])
        
        if "suspicious" in query_lower or "unusual" in query_lower:
            recommendations.extend([
                "File Suspicious Activity Report (SAR) if required",
                "Document all suspicious activity findings",
                "Ensure timely reporting to appropriate authorities"
            ])
        
        if "sanctions" in query_lower:
            recommendations.extend([
                "Conduct comprehensive sanctions screening",
                "Implement ongoing sanctions monitoring",
                "Maintain updated sanctions lists"
            ])
        
        # General recommendations based on regulations
        if any("monitoring" in reg.get("content", "").lower() for reg in regulations):
            recommendations.append("Implement robust transaction monitoring systems")
        
        if any("training" in reg.get("content", "").lower() for reg in regulations):
            recommendations.append("Provide regular compliance training to staff")
        
        return recommendations[:6]  # Limit to 6 recommendations
    
    def _identify_potential_violations(self, query_text: str, regulations: List[Dict[str, Any]]) -> List[str]:
        """Identify potential regulatory violations"""
        violations = []
        
        query_lower = query_text.lower()
        
        # Pattern-based violation detection
        if "failed to report" in query_lower or "unreported" in query_lower:
            violations.append("Potential failure to report suspicious activity")
        
        if "inadequate" in query_lower and "due diligence" in query_lower:
            violations.append("Inadequate customer due diligence procedures")
        
        if "late" in query_lower and ("report" in query_lower or "filing" in query_lower):
            violations.append("Late regulatory reporting")
        
        if "missing" in query_lower and ("records" in query_lower or "documentation" in query_lower):
            violations.append("Incomplete record keeping")
        
        # Regulation-specific violations
        for reg in regulations[:3]:
            content = reg.get("content", "").lower()
            if "shall" in content and "failure" in query_lower:
                violations.append(f"Potential violation of {reg.get('title', 'regulation')}")
        
        return violations
    
    def _analyze_jurisdiction_considerations(self, jurisdiction: str, regulations: List[Dict[str, Any]]) -> List[str]:
        """Analyze jurisdiction-specific considerations"""
        considerations = []
        
        if jurisdiction == "UK":
            considerations.extend([
                "FCA regulations apply to all financial services activities",
                "Money Laundering Regulations 2017 compliance required",
                "Proceeds of Crime Act 2002 obligations apply"
            ])
        
        # Cross-border considerations
        if any("international" in reg.get("content", "").lower() for reg in regulations):
            considerations.append("Consider cross-border compliance requirements")
        
        # EU considerations for UK entities
        if jurisdiction == "UK":
            considerations.append("Consider EU regulations for EU business activities")
        
        return considerations
    
    def _get_recent_regulatory_updates(self, research_scope: str) -> List[Dict[str, Any]]:
        """Get recent regulatory updates (mock data)"""
        updates = []
        
        if research_scope == "aml":
            updates.extend([
                {
                    "title": "Updated AML Guidance for Virtual Assets",
                    "date": "2024-01-15",
                    "summary": "New guidance on cryptocurrency compliance",
                    "impact": "medium"
                },
                {
                    "title": "Enhanced PEP Screening Requirements",
                    "date": "2023-12-01",
                    "summary": "Additional requirements for PEP identification",
                    "impact": "high"
                }
            ])
        
        return updates
    
    def _generate_executive_summary(self, query_text: str, regulations: List[Dict[str, Any]], 
                                    requirements: List[str], recommendations: List[str]) -> str:
        """Generate executive summary of research"""
        summary_parts = [
            f"Regulatory research completed for: '{query_text[:100]}{'...' if len(query_text) > 100 else ''}'",
            f"Found {len(regulations)} applicable regulations and {len(requirements)} specific compliance requirements.",
        ]
        
        if requirements:
            summary_parts.append(f"Key requirements include: {'; '.join(requirements[:2])}.")
        
        if recommendations:
            summary_parts.append(f"Primary recommendations: {'; '.join(recommendations[:2])}.")
        
        summary_parts.append("Comprehensive compliance review recommended to ensure full regulatory adherence.")
        
        return " ".join(summary_parts)
    
    def _calculate_research_confidence(self, search_results: Dict[str, Any], regulations: List[Dict[str, Any]]) -> float:
        """Calculate confidence in research results"""
        confidence_factors = []
        
        # Number of relevant results
        total_results = len(search_results.get("regulations", [])) + len(search_results.get("policies", []))
        if total_results >= 5:
            confidence_factors.append(0.9)
        elif total_results >= 3:
            confidence_factors.append(0.7)
        else:
            confidence_factors.append(0.5)
        
        # Relevance scores
        if regulations:
            avg_relevance = sum(reg.get("relevance_score", 0) for reg in regulations) / len(regulations)
            confidence_factors.append(avg_relevance)
        
        # Recent updates availability
        confidence_factors.append(0.8)  # Mock confidence for update recency
        
        return sum(confidence_factors) / len(confidence_factors) if confidence_factors else 0.5

# Main Swarm Coordinator

class KYCSwarmCoordinator:
    """Coordinates tasks across specialized swarm agents"""
    
    def __init__(self):
        self.agents = {
            SwarmTaskType.DOCUMENT_ANALYSIS: DocumentAnalysisSwarmAgent(),
            SwarmTaskType.NETWORK_ANALYSIS: NetworkAnalysisSwarmAgent(), 
            SwarmTaskType.RISK_ASSESSMENT: RiskAssessmentSwarmAgent(),
            SwarmTaskType.COMMUNICATION_ANALYSIS: CommunicationAnalysisSwarmAgent(),
            SwarmTaskType.REGULATORY_RESEARCH: RegulatoryResearchSwarmAgent()
        }
        
        self.database_service = MockKYCDatabaseService()
    
    async def coordinate_swarm_tasks(self, tasks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Coordinate execution of multiple swarm tasks"""
        logger.info(f"=== KYC SWARM COORDINATOR: Processing {len(tasks)} tasks ===")
        
        results = []
        
        # Execute tasks concurrently where possible
        task_groups = self._group_tasks_by_dependencies(tasks)
        
        for task_group in task_groups:
            # Execute tasks in parallel within each group
            group_tasks = []
            for task in task_group:
                task_type = SwarmTaskType(task["task_type"])
                agent = self.agents.get(task_type)
                
                if agent:
                    group_tasks.append(agent.process_task(task))
            
            if group_tasks:
                group_results = await asyncio.gather(*group_tasks, return_exceptions=True)
                results.extend(group_results)
        
        return results
    
    def _group_tasks_by_dependencies(self, tasks: List[Dict[str, Any]]) -> List[List[Dict[str, Any]]]:
        """Group tasks by their dependencies for parallel execution"""
        # Simple grouping - in production would analyze dependencies
        # For now, return all tasks in a single group for parallel execution
        return [tasks]

# Example usage and testing
async def main():
    """Test the KYC Swarm Agents"""
    
    # Test Document Analysis
    doc_task = {
        "task_type": "document_analysis",
        "document_id": "doc_123",
        "document_type": "passport",
        "document_data": {
            "text_content": "Name: John Smith DOB: 15/03/1980 Passport Number: GB123456789 Expiry Date: 20/08/2030",
            "image_resolution": 300,
            "text_clarity_score": 0.9
        }
    }
    
    # Test Network Analysis
    network_task = {
        "task_type": "network_analysis",
        "primary_entity_id": "customer_123",
        "depth": 2,
        "relationship_types": ["all"]
    }
    
    # Test Risk Assessment
    risk_task = {
        "task_type": "risk_assessment",
        "entity_id": "customer_123",
        "assessment_type": "customer",
        "risk_factors": {"pep_status": True, "high_risk_country": False}
    }
    
    # Initialize swarm coordinator
    coordinator = KYCSwarmCoordinator()
    
    # Execute swarm tasks
    results = await coordinator.coordinate_swarm_tasks([doc_task, network_task, risk_task])
    
    print("=== SWARM RESULTS ===")
    for i, result in enumerate(results):
        if isinstance(result, dict):
            print(f"Task {i+1}: {result.get('task_type')} - Success: {result.get('success', False)}")
            if result.get('success'):
                result_data = result.get('result', {})
                print(f"  Key metrics: {list(result_data.keys())[:5]}")
        else:
            print(f"Task {i+1}: Error - {result}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())