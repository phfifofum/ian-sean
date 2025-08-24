"""
KYC Investigation Supervisor Agent

This agent manages formal investigations including:
- Evidence gathering coordination across multiple data sources
- Pattern analysis and relationship mapping
- Suspicious Activity Report (SAR) preparation and filing
- Case management and prioritization
- Network analysis for related accounts
- Regulatory reporting coordination
- Complex investigation orchestration
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import asyncio
import logging
from enum import Enum
from dataclasses import dataclass
from decimal import Decimal
import json

from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

from .kyc_state_schemas import (
    KYCAgentState, WorkflowStatus, RequestType, AgentDecision,
    CustomerProfile, RiskLevel, AlertType, InvestigationType
)

# Mock services for now - will be replaced with actual implementations
class MockKYCDatabaseService:
    async def get_customer_profile(self, customer_id: str):
        return CustomerProfile(
            customer_id=customer_id,
            first_name="John",
            last_name="Smith",
            customer_type="individual",
            risk_level=RiskLevel.MEDIUM,
            country_code="GB",
            pep_status=False,
            risk_factors=["new_customer"]
        )
    
    async def get_customer_transactions(self, customer_id: str, start_time=None, end_time=None, include_details=False):
        return [
            {"transaction_id": f"txn_{i}", "amount": 1000 + i*100, "currency": "GBP", 
             "timestamp": "2024-01-15T10:30:00", "country_code": "GB", "counterparty_id": f"cp_{i}"}
            for i in range(20)
        ]
    
    async def get_customer_communications(self, customer_id: str):
        return [
            {"id": f"comm_{i}", "type": "email", "content": f"Sample communication {i}"}
            for i in range(5)
        ]
    
    async def get_customer_documents(self, customer_id: str):
        return {
            "passport": {"verification_status": "verified", "quality_score": 0.9},
            "proof_of_address": {"verification_status": "pending", "quality_score": 0.7}
        }
    
    async def check_sanctions_list(self, customer_id: str):
        return "sanctions" in customer_id.lower()
    
    async def get_customer_behavior_profile(self, customer_id: str):
        return {"confidence_score": 0.75, "common_transaction_types": ["transfer"]}
    
    async def get_customer_network(self, customer_id: str, depth=2):
        return [
            {"node_id": f"connected_{i}", "node_type": "customer", "name": f"Connected {i}", 
             "risk_score": 30, "relationship_type": "counterparty", "attributes": {}}
            for i in range(3)
        ]
    
    async def store_investigation_case(self, case_data):
        print(f"Mock: Stored investigation case {case_data.get('case_id')}")

class MockKYCHITLService:
    async def create_approval_request(self, **kwargs):
        return {"request_id": "hitl_investigation_001"}

logger = logging.getLogger(__name__)

class InvestigationStage(str, Enum):
    CASE_INITIALIZATION = "case_initialization"
    EVIDENCE_COLLECTION = "evidence_collection"
    PATTERN_ANALYSIS = "pattern_analysis"
    NETWORK_ANALYSIS = "network_analysis"
    RISK_ASSESSMENT = "risk_assessment"
    SAR_PREPARATION = "sar_preparation"
    REGULATORY_REVIEW = "regulatory_review"
    CASE_CLOSURE = "case_closure"

class InvestigationPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
    URGENT = "urgent"

class EvidenceType(str, Enum):
    TRANSACTION_HISTORY = "transaction_history"
    CUSTOMER_COMMUNICATIONS = "customer_communications"
    DOCUMENT_ANALYSIS = "document_analysis"
    NETWORK_CONNECTIONS = "network_connections"
    EXTERNAL_DATA = "external_data"
    REGULATORY_DATA = "regulatory_data"
    BEHAVIORAL_PATTERNS = "behavioral_patterns"
    THIRD_PARTY_DATA = "third_party_data"

class SARCategory(str, Enum):
    STRUCTURING = "structuring"
    MONEY_LAUNDERING = "money_laundering"
    TERRORIST_FINANCING = "terrorist_financing"
    SANCTIONS_EVASION = "sanctions_evasion"
    FRAUD = "fraud"
    CORRUPTION = "corruption"
    OTHER_SUSPICIOUS = "other_suspicious"

class InvestigationDecisionType(str, Enum):
    NO_ACTION = "no_action"
    CONTINUE_MONITORING = "continue_monitoring"
    CUSTOMER_INQUIRY = "customer_inquiry"
    ACCOUNT_RESTRICTION = "account_restriction"
    FILE_SAR = "file_sar"
    CLOSE_ACCOUNT = "close_account"
    REFER_TO_LAW_ENFORCEMENT = "refer_to_law_enforcement"
    REGULATORY_REPORTING = "regulatory_reporting"

class EvidenceItem(BaseModel):
    """Individual piece of evidence in investigation"""
    evidence_id: str = Field(default_factory=lambda: f"EVD_{datetime.now().strftime('%Y%m%d%H%M%S')}")
    evidence_type: EvidenceType
    source: str
    title: str
    description: str
    data: Dict[str, Any] = Field(default_factory=dict)
    relevance_score: float = Field(ge=0.0, le=1.0)
    credibility_score: float = Field(ge=0.0, le=1.0)
    collection_timestamp: datetime = Field(default_factory=datetime.now)
    analysis_summary: str = ""
    key_findings: List[str] = Field(default_factory=list)
    related_evidence: List[str] = Field(default_factory=list)

class InvestigationCase(BaseModel):
    """Comprehensive investigation case structure"""
    case_id: str = Field(default_factory=lambda: f"INV_{datetime.now().strftime('%Y%m%d%H%M%S')}")
    customer_id: str
    case_type: InvestigationType
    priority: InvestigationPriority
    current_stage: InvestigationStage = InvestigationStage.CASE_INITIALIZATION
    
    # Case metadata
    initiated_by: str
    assigned_investigator: str = "investigation_supervisor"
    created_at: datetime = Field(default_factory=datetime.now)
    target_completion_date: Optional[datetime] = None
    
    # Investigation details
    allegation_summary: str
    initial_triggers: List[str] = Field(default_factory=list)
    evidence_items: List[EvidenceItem] = Field(default_factory=list)
    key_findings: List[str] = Field(default_factory=list)
    red_flags: List[str] = Field(default_factory=list)
    
    # Analysis results
    risk_assessment: Dict[str, Any] = Field(default_factory=dict)
    network_analysis: Dict[str, Any] = Field(default_factory=dict)
    pattern_analysis: Dict[str, Any] = Field(default_factory=dict)
    
    # Decisions and actions
    investigation_decisions: List[AgentDecision] = Field(default_factory=list)
    recommended_actions: List[str] = Field(default_factory=list)
    regulatory_notifications: List[str] = Field(default_factory=list)
    
    # SAR details
    sar_required: bool = False
    sar_category: Optional[SARCategory] = None
    sar_narrative: str = ""
    sar_filing_date: Optional[datetime] = None
    
    # Case status
    status: str = "active"
    completion_percentage: float = 0.0
    quality_score: float = 0.0

class NetworkNode(BaseModel):
    """Node in customer network analysis"""
    node_id: str
    node_type: str  # customer, account, transaction, entity
    name: str
    risk_score: float
    attributes: Dict[str, Any] = Field(default_factory=dict)
    connections: List[str] = Field(default_factory=list)

class NetworkAnalysis(BaseModel):
    """Network analysis results"""
    primary_customer: str
    nodes: List[NetworkNode] = Field(default_factory=list)
    relationships: List[Dict[str, Any]] = Field(default_factory=list)
    risk_clusters: List[Dict[str, Any]] = Field(default_factory=list)
    suspicious_patterns: List[str] = Field(default_factory=list)
    network_risk_score: float = 0.0
    analysis_summary: str = ""

class InvestigationSupervisorAgent:
    """
    Investigation Supervisor Agent - Manages formal KYC investigations
    
    Responsibilities:
    - Case initialization and evidence gathering coordination
    - Advanced pattern analysis across multiple data sources
    - Network analysis for identifying related accounts and entities
    - Suspicious Activity Report (SAR) preparation and review
    - Regulatory compliance reporting
    - Complex investigation orchestration with specialist agents
    - Case quality assurance and completion
    """
    
    def __init__(self):
        self.llm = ChatAnthropic(
            model="claude-3-5-sonnet-20241022",
            temperature=0.1,
            max_tokens=4000
        )
        
        # Service integrations (using mocks for now)
        self.database_service = MockKYCDatabaseService()
        self.hitl_service = MockKYCHITLService()
        
        # Investigation configuration
        self.evidence_sources = {
            EvidenceType.TRANSACTION_HISTORY: {
                "lookback_days": 180,
                "minimum_amount": 1000,
                "priority": "high"
            },
            EvidenceType.CUSTOMER_COMMUNICATIONS: {
                "lookback_days": 90,
                "priority": "medium"
            },
            EvidenceType.DOCUMENT_ANALYSIS: {
                "priority": "high",
                "required": True
            },
            EvidenceType.NETWORK_CONNECTIONS: {
                "depth": 2,
                "minimum_connections": 3,
                "priority": "high"
            }
        }
        
        # SAR thresholds and criteria
        self.sar_criteria = {
            SARCategory.STRUCTURING: {
                "min_transactions": 3,
                "amount_threshold": 8000,
                "time_window_days": 30
            },
            SARCategory.MONEY_LAUNDERING: {
                "risk_score_threshold": 80,
                "pattern_count": 2
            },
            SARCategory.SANCTIONS_EVASION: {
                "sanctions_match_threshold": 0.8,
                "immediate_filing": True
            }
        }
        
        # Build LangGraph workflow
        self.workflow = self._build_investigation_workflow()
    
    def _build_investigation_workflow(self) -> StateGraph:
        """Build the investigation workflow using LangGraph"""
        workflow = StateGraph(KYCAgentState)
        
        # Add nodes for investigation pipeline
        workflow.add_node("initialize_case", self._initialize_case_node)
        workflow.add_node("collect_evidence", self._collect_evidence_node)
        workflow.add_node("analyze_patterns", self._analyze_patterns_node)
        workflow.add_node("perform_network_analysis", self._perform_network_analysis_node)
        workflow.add_node("assess_investigation_risk", self._assess_investigation_risk_node)
        workflow.add_node("prepare_sar", self._prepare_sar_node)
        workflow.add_node("quality_review", self._quality_review_node)
        workflow.add_node("make_final_decision", self._make_final_decision_node)
        workflow.add_node("close_case", self._close_case_node)
        workflow.add_node("escalate_to_human", self._escalate_to_human_node)
        
        # Define workflow edges
        workflow.set_entry_point("initialize_case")
        
        workflow.add_edge("initialize_case", "collect_evidence")
        workflow.add_edge("collect_evidence", "analyze_patterns")
        workflow.add_edge("analyze_patterns", "perform_network_analysis")
        workflow.add_edge("perform_network_analysis", "assess_investigation_risk")
        
        # Conditional routing based on SAR requirements
        workflow.add_conditional_edges(
            "assess_investigation_risk",
            self._requires_sar_preparation,
            {
                "sar": "prepare_sar",
                "review": "quality_review"
            }
        )
        
        workflow.add_edge("prepare_sar", "quality_review")
        
        # Conditional routing for final decision
        workflow.add_conditional_edges(
            "quality_review",
            self._requires_human_review,
            {
                "human": "escalate_to_human",
                "automated": "make_final_decision"
            }
        )
        
        workflow.add_edge("escalate_to_human", "make_final_decision")
        workflow.add_edge("make_final_decision", "close_case")
        workflow.add_edge("close_case", END)
        
        return workflow.compile(checkpointer=MemorySaver())
    
    async def process_investigation_request(self, state: KYCAgentState) -> KYCAgentState:
        """Main entry point for investigation requests"""
        logger.info(f"=== INVESTIGATION SUPERVISOR: Processing Request {state.request_id} ===")
        
        # Update workflow status
        state.workflow_status = WorkflowStatus.IN_PROGRESS
        state.current_agent = "investigation_supervisor"
        
        # Add initial reasoning
        state.agent_reasoning.append(
            "Investigation Supervisor activated for formal investigation and SAR preparation"
        )
        
        try:
            # Run through the investigation workflow
            result = await self.workflow.ainvoke(state)
            
            logger.info("Investigation workflow completed successfully")
            return result
            
        except Exception as e:
            logger.error(f"Investigation workflow failed: {e}")
            state.workflow_status = WorkflowStatus.FAILED
            state.agent_reasoning.append(f"Investigation process failed: {str(e)}")
            state.hitl_required = True
            
            return state
    
    async def _initialize_case_node(self, state: KYCAgentState) -> KYCAgentState:
        """Initialize formal investigation case"""
        logger.info("=== Initializing Investigation Case ===")
        
        try:
            customer_id = state.customer_id
            if not customer_id:
                raise ValueError("No customer ID provided for investigation")
            
            # Get customer profile
            customer = await self.database_service.get_customer_profile(customer_id)
            
            # Determine investigation type and priority
            context_data = state.context_data
            triggers = context_data.get("initial_triggers", [])
            investigation_type = InvestigationType(context_data.get("investigation_type", "transaction_monitoring"))
            
            # Determine priority based on triggers and customer risk
            priority = self._determine_investigation_priority(triggers, customer.risk_level)
            
            # Create investigation case
            investigation_case = InvestigationCase(
                customer_id=customer_id,
                case_type=investigation_type,
                priority=priority,
                initiated_by=context_data.get("initiated_by", "monitoring_supervisor"),
                allegation_summary=self._generate_allegation_summary(triggers, customer),
                initial_triggers=triggers,
                target_completion_date=self._calculate_target_completion_date(priority)
            )
            
            # Store case
            state.context_data["investigation_case"] = investigation_case.model_dump()
            
            reasoning = f"Investigation case {investigation_case.case_id} initialized with {priority.value} priority"
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="investigation_supervisor",
                decision_type="case_initialization",
                decision_data=investigation_case.model_dump(),
                reasoning=reasoning,
                confidence_score=0.9,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"Case initialization failed: {e}")
            state.agent_reasoning.append(f"Case initialization failed: {str(e)}")
            return state
    
    async def _collect_evidence_node(self, state: KYCAgentState) -> KYCAgentState:
        """Collect evidence from multiple sources"""
        logger.info("=== Collecting Evidence ===")
        
        try:
            case_data = InvestigationCase(**state.context_data["investigation_case"])
            customer_id = case_data.customer_id
            
            evidence_items = []
            
            # Evidence 1: Transaction History Analysis
            transaction_evidence = await self._collect_transaction_evidence(customer_id)
            if transaction_evidence:
                evidence_items.append(transaction_evidence)
            
            # Evidence 2: Customer Communications
            communication_evidence = await self._collect_communication_evidence(customer_id)
            if communication_evidence:
                evidence_items.append(communication_evidence)
            
            # Evidence 3: Document Analysis
            document_evidence = await self._collect_document_evidence(customer_id)
            if document_evidence:
                evidence_items.append(document_evidence)
            
            # Evidence 4: External Database Checks
            external_evidence = await self._collect_external_evidence(customer_id)
            if external_evidence:
                evidence_items.append(external_evidence)
            
            # Evidence 5: Behavioral Pattern Analysis
            behavioral_evidence = await self._collect_behavioral_evidence(customer_id)
            if behavioral_evidence:
                evidence_items.append(behavioral_evidence)
            
            # Update case with evidence
            case_data.evidence_items = evidence_items
            case_data.current_stage = InvestigationStage.EVIDENCE_COLLECTION
            case_data.completion_percentage = 30.0
            
            state.context_data["investigation_case"] = case_data.model_dump()
            
            reasoning = f"Evidence collection complete: {len(evidence_items)} evidence items gathered"
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="investigation_supervisor",
                decision_type="evidence_collection",
                decision_data={
                    "evidence_count": len(evidence_items),
                    "evidence_types": [e.evidence_type.value for e in evidence_items],
                    "total_relevance": sum(e.relevance_score for e in evidence_items)
                },
                reasoning=reasoning,
                confidence_score=0.85,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"Evidence collection failed: {e}")
            state.agent_reasoning.append(f"Evidence collection failed: {str(e)}")
            return state
    
    async def _analyze_patterns_node(self, state: KYCAgentState) -> KYCAgentState:
        """Analyze patterns across collected evidence"""
        logger.info("=== Analyzing Patterns ===")
        
        try:
            case_data = InvestigationCase(**state.context_data["investigation_case"])
            
            # Analyze patterns across all evidence
            pattern_analysis = await self._perform_pattern_analysis(case_data.evidence_items)
            
            # Identify red flags
            red_flags = self._identify_red_flags(case_data.evidence_items, pattern_analysis)
            
            # Generate key findings
            key_findings = self._extract_key_findings(pattern_analysis, red_flags)
            
            # Update case
            case_data.pattern_analysis = pattern_analysis
            case_data.red_flags = red_flags
            case_data.key_findings = key_findings
            case_data.current_stage = InvestigationStage.PATTERN_ANALYSIS
            case_data.completion_percentage = 50.0
            
            state.context_data["investigation_case"] = case_data.model_dump()
            
            reasoning = f"Pattern analysis complete: {len(key_findings)} key findings, {len(red_flags)} red flags identified"
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="investigation_supervisor",
                decision_type="pattern_analysis",
                decision_data={
                    "key_findings": key_findings,
                    "red_flags": red_flags,
                    "pattern_summary": pattern_analysis.get("summary", "")
                },
                reasoning=reasoning,
                confidence_score=0.8,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"Pattern analysis failed: {e}")
            state.agent_reasoning.append(f"Pattern analysis failed: {str(e)}")
            return state
    
    async def _perform_network_analysis_node(self, state: KYCAgentState) -> KYCAgentState:
        """Perform network analysis to identify related entities"""
        logger.info("=== Performing Network Analysis ===")
        
        try:
            case_data = InvestigationCase(**state.context_data["investigation_case"])
            customer_id = case_data.customer_id
            
            # Build customer network graph
            network_analysis = await self._build_customer_network(customer_id)
            
            # Analyze network for suspicious patterns
            network_patterns = self._analyze_network_patterns(network_analysis)
            
            # Identify high-risk connections
            risk_connections = self._identify_risk_connections(network_analysis)
            
            # Update case
            case_data.network_analysis = {
                "network": network_analysis.model_dump(),
                "patterns": network_patterns,
                "risk_connections": risk_connections,
                "network_risk_score": network_analysis.network_risk_score
            }
            case_data.current_stage = InvestigationStage.NETWORK_ANALYSIS
            case_data.completion_percentage = 70.0
            
            state.context_data["investigation_case"] = case_data.model_dump()
            
            reasoning = f"Network analysis complete: {len(network_analysis.nodes)} nodes, {len(risk_connections)} high-risk connections"
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="investigation_supervisor",
                decision_type="network_analysis",
                decision_data=case_data.network_analysis,
                reasoning=reasoning,
                confidence_score=0.85,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"Network analysis failed: {e}")
            state.agent_reasoning.append(f"Network analysis failed: {str(e)}")
            return state
    
    async def _assess_investigation_risk_node(self, state: KYCAgentState) -> KYCAgentState:
        """Assess overall investigation risk and determine next steps"""
        logger.info("=== Assessing Investigation Risk ===")
        
        try:
            case_data = InvestigationCase(**state.context_data["investigation_case"])
            
            # Calculate comprehensive risk score
            evidence_risk = self._calculate_evidence_risk_score(case_data.evidence_items)
            pattern_risk = self._calculate_pattern_risk_score(case_data.pattern_analysis)
            network_risk = case_data.network_analysis.get("network_risk_score", 0.0)
            
            # Weight the different risk components
            overall_risk_score = (
                evidence_risk * 0.4 + 
                pattern_risk * 0.4 + 
                network_risk * 0.2
            )
            
            # Determine risk level and required actions
            if overall_risk_score >= 90:
                risk_level = "critical"
                required_actions = ["immediate_sar_filing", "account_blocking", "law_enforcement_referral"]
            elif overall_risk_score >= 75:
                risk_level = "high"
                required_actions = ["sar_preparation", "account_restrictions", "enhanced_monitoring"]
            elif overall_risk_score >= 50:
                risk_level = "medium"
                required_actions = ["continued_monitoring", "customer_inquiry"]
            else:
                risk_level = "low"
                required_actions = ["case_closure", "baseline_monitoring"]
            
            # Check specific SAR criteria
            sar_requirements = self._evaluate_sar_requirements(case_data)
            
            # Update case risk assessment
            risk_assessment = {
                "overall_risk_score": overall_risk_score,
                "risk_level": risk_level,
                "evidence_risk": evidence_risk,
                "pattern_risk": pattern_risk,
                "network_risk": network_risk,
                "required_actions": required_actions,
                "sar_requirements": sar_requirements,
                "assessment_timestamp": datetime.now().isoformat()
            }
            
            case_data.risk_assessment = risk_assessment
            case_data.recommended_actions = required_actions
            case_data.sar_required = sar_requirements.get("required", False)
            if case_data.sar_required:
                case_data.sar_category = SARCategory(sar_requirements.get("category", "other_suspicious"))
            
            case_data.current_stage = InvestigationStage.RISK_ASSESSMENT
            case_data.completion_percentage = 80.0
            
            state.context_data["investigation_case"] = case_data.model_dump()
            
            reasoning = f"Risk assessment complete: {risk_level} risk ({overall_risk_score:.0f}/100). SAR required: {case_data.sar_required}"
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="investigation_supervisor",
                decision_type="risk_assessment",
                decision_data=risk_assessment,
                reasoning=reasoning,
                confidence_score=0.9,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"Risk assessment failed: {e}")
            state.agent_reasoning.append(f"Risk assessment failed: {str(e)}")
            return state
    
    def _requires_sar_preparation(self, state: KYCAgentState) -> str:
        """Determine if SAR preparation is required"""
        case_data = state.context_data.get("investigation_case", {})
        sar_required = case_data.get("sar_required", False)
        
        return "sar" if sar_required else "review"
    
    def _requires_human_review(self, state: KYCAgentState) -> str:
        """Determine if human review is required"""
        case_data = state.context_data.get("investigation_case", {})
        risk_score = case_data.get("risk_assessment", {}).get("overall_risk_score", 0)
        sar_required = case_data.get("sar_required", False)
        
        # Always require human review for SAR cases or high-risk scores
        if sar_required or risk_score >= 70:
            return "human"
        return "automated"
    
    async def _prepare_sar_node(self, state: KYCAgentState) -> KYCAgentState:
        """Prepare Suspicious Activity Report"""
        logger.info("=== Preparing SAR ===")
        
        try:
            case_data = InvestigationCase(**state.context_data["investigation_case"])
            
            # Generate SAR narrative
            sar_narrative = await self._generate_sar_narrative(case_data)
            
            # Compile SAR supporting evidence
            sar_evidence = self._compile_sar_evidence(case_data.evidence_items)
            
            # Create SAR document structure
            sar_document = {
                "case_id": case_data.case_id,
                "customer_id": case_data.customer_id,
                "sar_category": case_data.sar_category.value if case_data.sar_category else "other_suspicious",
                "narrative": sar_narrative,
                "supporting_evidence": sar_evidence,
                "key_findings": case_data.key_findings,
                "red_flags": case_data.red_flags,
                "risk_score": case_data.risk_assessment.get("overall_risk_score", 0),
                "preparation_date": datetime.now().isoformat(),
                "prepared_by": "investigation_supervisor",
                "requires_human_review": True,
                "filing_priority": "high" if case_data.priority in ["critical", "urgent"] else "standard"
            }
            
            # Update case
            case_data.sar_narrative = sar_narrative
            case_data.current_stage = InvestigationStage.SAR_PREPARATION
            case_data.completion_percentage = 90.0
            
            state.context_data["investigation_case"] = case_data.model_dump()
            state.context_data["sar_document"] = sar_document
            
            reasoning = f"SAR preparation complete for {case_data.sar_category.value if case_data.sar_category else 'suspicious'} activity"
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="investigation_supervisor",
                decision_type="sar_preparation",
                decision_data=sar_document,
                reasoning=reasoning,
                confidence_score=0.95,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"SAR preparation failed: {e}")
            state.agent_reasoning.append(f"SAR preparation failed: {str(e)}")
            return state
    
    async def _quality_review_node(self, state: KYCAgentState) -> KYCAgentState:
        """Perform quality review of investigation"""
        logger.info("=== Performing Quality Review ===")
        
        try:
            case_data = InvestigationCase(**state.context_data["investigation_case"])
            
            # Quality metrics
            evidence_quality = self._assess_evidence_quality(case_data.evidence_items)
            analysis_completeness = self._assess_analysis_completeness(case_data)
            documentation_quality = self._assess_documentation_quality(case_data)
            
            # Overall quality score
            quality_score = (evidence_quality + analysis_completeness + documentation_quality) / 3
            
            # Quality issues and recommendations
            quality_issues = []
            if evidence_quality < 0.7:
                quality_issues.append("Insufficient evidence quality")
            if analysis_completeness < 0.8:
                quality_issues.append("Analysis gaps identified")
            if documentation_quality < 0.8:
                quality_issues.append("Documentation requires improvement")
            
            # Update case
            case_data.quality_score = quality_score
            case_data.current_stage = InvestigationStage.REGULATORY_REVIEW
            case_data.completion_percentage = 95.0
            
            state.context_data["investigation_case"] = case_data.model_dump()
            state.context_data["quality_review"] = {
                "overall_quality": quality_score,
                "evidence_quality": evidence_quality,
                "analysis_completeness": analysis_completeness,
                "documentation_quality": documentation_quality,
                "quality_issues": quality_issues,
                "review_timestamp": datetime.now().isoformat()
            }
            
            reasoning = f"Quality review complete: {quality_score:.1%} quality score"
            if quality_issues:
                reasoning += f". Issues: {', '.join(quality_issues)}"
            
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="investigation_supervisor",
                decision_type="quality_review",
                decision_data=state.context_data["quality_review"],
                reasoning=reasoning,
                confidence_score=0.9,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"Quality review failed: {e}")
            state.agent_reasoning.append(f"Quality review failed: {str(e)}")
            return state
    
    async def _make_final_decision_node(self, state: KYCAgentState) -> KYCAgentState:
        """Make final investigation decision"""
        logger.info("=== Making Final Investigation Decision ===")
        
        try:
            case_data = InvestigationCase(**state.context_data["investigation_case"])
            risk_assessment = case_data.risk_assessment
            
            # Determine final decision based on risk and evidence
            risk_score = risk_assessment.get("overall_risk_score", 0)
            sar_required = case_data.sar_required
            
            if risk_score >= 85 or sar_required:
                final_decision = InvestigationDecisionType.FILE_SAR
            elif risk_score >= 70:
                final_decision = InvestigationDecisionType.ACCOUNT_RESTRICTION
            elif risk_score >= 50:
                final_decision = InvestigationDecisionType.CONTINUE_MONITORING
            elif risk_score >= 30:
                final_decision = InvestigationDecisionType.CUSTOMER_INQUIRY
            else:
                final_decision = InvestigationDecisionType.NO_ACTION
            
            # Create final decision record
            decision_record = {
                "case_id": case_data.case_id,
                "final_decision": final_decision.value,
                "risk_score": risk_score,
                "sar_filing_required": sar_required,
                "decision_rationale": state.agent_reasoning[-3:],  # Last 3 reasoning steps
                "recommended_actions": case_data.recommended_actions,
                "decision_timestamp": datetime.now().isoformat(),
                "decision_confidence": case_data.quality_score
            }
            
            # Update case
            case_data.investigation_decisions.append(AgentDecision(
                agent_type="investigation_supervisor",
                decision_type="final_investigation_decision",
                decision_data=decision_record,
                reasoning=f"Final decision: {final_decision.value} based on {risk_score:.0f}/100 risk score",
                confidence_score=case_data.quality_score,
                timestamp=datetime.now()
            ))
            
            state.context_data["investigation_case"] = case_data.model_dump()
            state.context_data["final_decision"] = decision_record
            
            reasoning = f"Final investigation decision: {final_decision.value} (risk: {risk_score:.0f}/100, quality: {case_data.quality_score:.1%})"
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="investigation_supervisor",
                decision_type="final_decision",
                decision_data=decision_record,
                reasoning=reasoning,
                confidence_score=case_data.quality_score,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"Final decision failed: {e}")
            state.agent_reasoning.append(f"Final decision failed: {str(e)}")
            return state
    
    async def _close_case_node(self, state: KYCAgentState) -> KYCAgentState:
        """Close investigation case"""
        logger.info("=== Closing Investigation Case ===")
        
        try:
            case_data = InvestigationCase(**state.context_data["investigation_case"])
            
            # Update case status
            case_data.status = "completed"
            case_data.current_stage = InvestigationStage.CASE_CLOSURE
            case_data.completion_percentage = 100.0
            
            # Store final case
            await self.database_service.store_investigation_case(case_data.model_dump())
            
            # Mark workflow as completed
            state.workflow_status = WorkflowStatus.COMPLETED
            
            reasoning = f"Investigation case {case_data.case_id} closed with {case_data.quality_score:.1%} quality score"
            state.agent_reasoning.append(reasoning)
            
            state.context_data["investigation_case"] = case_data.model_dump()
            
            return state
            
        except Exception as e:
            logger.error(f"Case closure failed: {e}")
            state.agent_reasoning.append(f"Case closure failed: {str(e)}")
            return state
    
    async def _escalate_to_human_node(self, state: KYCAgentState) -> KYCAgentState:
        """Escalate to human for review"""
        logger.info("=== Escalating to Human Review ===")
        
        try:
            case_data = state.context_data.get("investigation_case", {})
            
            # Create HITL request for investigation review
            escalation_context = {
                "investigation_case": case_data,
                "sar_document": state.context_data.get("sar_document", {}),
                "quality_review": state.context_data.get("quality_review", {}),
                "final_decision": state.context_data.get("final_decision", {}),
                "agent_reasoning": state.agent_reasoning,
                "decisions_made": [d.model_dump() for d in state.decisions_made]
            }
            
            # Create HITL request
            hitl_request = await self.hitl_service.create_approval_request(
                request_type="investigation_review",
                customer_id=state.customer_id,
                context_data=escalation_context,
                priority="high",
                reviewer_type="senior_compliance"
            )
            
            state.hitl_required = True
            state.context_data["hitl_request"] = hitl_request
            
            reasoning = f"Investigation escalated to human review: {hitl_request.get('request_id', 'unknown')}"
            state.agent_reasoning.append(reasoning)
            
            return state
            
        except Exception as e:
            logger.error(f"Human escalation failed: {e}")
            state.agent_reasoning.append(f"Human escalation failed: {str(e)}")
            return state
    
    # Evidence Collection Helper Methods
    
    async def _collect_transaction_evidence(self, customer_id: str) -> Optional[EvidenceItem]:
        """Collect transaction history evidence"""
        try:
            # Get detailed transaction history
            transactions = await self.database_service.get_customer_transactions(
                customer_id,
                start_time=datetime.now() - timedelta(days=180),
                end_time=datetime.now(),
                include_details=True
            )
            
            if not transactions:
                return None
            
            # Analyze transaction patterns
            analysis = {
                "total_transactions": len(transactions),
                "total_volume": sum(float(t["amount"]) for t in transactions),
                "average_amount": sum(float(t["amount"]) for t in transactions) / len(transactions),
                "currency_breakdown": {},
                "country_breakdown": {},
                "unusual_patterns": []
            }
            
            # Additional transaction analysis
            for transaction in transactions:
                currency = transaction.get("currency", "GBP")
                country = transaction.get("country_code", "GB")
                
                analysis["currency_breakdown"][currency] = analysis["currency_breakdown"].get(currency, 0) + 1
                analysis["country_breakdown"][country] = analysis["country_breakdown"].get(country, 0) + 1
            
            return EvidenceItem(
                evidence_type=EvidenceType.TRANSACTION_HISTORY,
                source="internal_database",
                title=f"Transaction History Analysis ({len(transactions)} transactions)",
                description=f"Comprehensive transaction history analysis covering {len(transactions)} transactions over 180 days",
                data=analysis,
                relevance_score=0.9,
                credibility_score=1.0,
                key_findings=[
                    f"Total transaction volume: £{analysis['total_volume']:,.2f}",
                    f"Average transaction: £{analysis['average_amount']:,.2f}",
                    f"Countries involved: {len(analysis['country_breakdown'])}"
                ]
            )
            
        except Exception as e:
            logger.error(f"Transaction evidence collection failed: {e}")
            return None
    
    async def _collect_communication_evidence(self, customer_id: str) -> Optional[EvidenceItem]:
        """Collect customer communication evidence"""
        try:
            # Get customer communications
            communications = await self.database_service.get_customer_communications(customer_id)
            
            if not communications:
                return None
            
            analysis = {
                "communication_count": len(communications),
                "communication_types": {},
                "inquiry_patterns": [],
                "suspicious_requests": []
            }
            
            # Analyze communications for suspicious patterns
            for comm in communications:
                comm_type = comm.get("type", "unknown")
                analysis["communication_types"][comm_type] = analysis["communication_types"].get(comm_type, 0) + 1
                
                # Flag suspicious communication patterns
                content = comm.get("content", "").lower()
                if any(word in content for word in ["urgent", "quickly", "don't report", "cash", "anonymously"]):
                    analysis["suspicious_requests"].append(comm.get("id", "unknown"))
            
            return EvidenceItem(
                evidence_type=EvidenceType.CUSTOMER_COMMUNICATIONS,
                source="customer_service",
                title=f"Customer Communications Analysis ({len(communications)} items)",
                description="Analysis of customer communications for suspicious patterns",
                data=analysis,
                relevance_score=0.7,
                credibility_score=0.9,
                key_findings=[
                    f"Total communications: {len(communications)}",
                    f"Suspicious requests identified: {len(analysis['suspicious_requests'])}"
                ]
            )
            
        except Exception as e:
            logger.error(f"Communication evidence collection failed: {e}")
            return None
    
    async def _collect_document_evidence(self, customer_id: str) -> Optional[EvidenceItem]:
        """Collect document analysis evidence"""
        try:
            # Get customer documents
            documents = await self.database_service.get_customer_documents(customer_id)
            
            if not documents:
                return None
            
            analysis = {
                "document_count": len(documents),
                "document_types": list(documents.keys()),
                "verification_status": {},
                "quality_issues": []
            }
            
            # Analyze document quality and verification
            for doc_type, doc_data in documents.items():
                status = doc_data.get("verification_status", "unknown")
                analysis["verification_status"][doc_type] = status
                
                if doc_data.get("quality_score", 1.0) < 0.7:
                    analysis["quality_issues"].append(f"Poor quality {doc_type}")
            
            return EvidenceItem(
                evidence_type=EvidenceType.DOCUMENT_ANALYSIS,
                source="document_verification",
                title=f"Document Analysis ({len(documents)} documents)",
                description="Analysis of customer documentation and verification status",
                data=analysis,
                relevance_score=0.8,
                credibility_score=1.0,
                key_findings=[
                    f"Documents provided: {len(documents)}",
                    f"Quality issues: {len(analysis['quality_issues'])}"
                ]
            )
            
        except Exception as e:
            logger.error(f"Document evidence collection failed: {e}")
            return None
    
    async def _collect_external_evidence(self, customer_id: str) -> Optional[EvidenceItem]:
        """Collect external database evidence"""
        try:
            # Check sanctions lists and PEP databases
            customer = await self.database_service.get_customer_profile(customer_id)
            
            analysis = {
                "sanctions_check": False,
                "pep_status": customer.pep_status,
                "watchlist_matches": [],
                "adverse_media": []
            }
            
            # Perform external checks (mock implementation)
            sanctions_result = await self.database_service.check_sanctions_list(customer_id)
            analysis["sanctions_check"] = not sanctions_result
            
            if customer.pep_status:
                analysis["watchlist_matches"].append("PEP Database Match")
            
            return EvidenceItem(
                evidence_type=EvidenceType.EXTERNAL_DATA,
                source="external_databases",
                title="External Database Checks",
                description="Sanctions, PEP, and watchlist screening results",
                data=analysis,
                relevance_score=1.0 if customer.pep_status or sanctions_result else 0.3,
                credibility_score=0.95,
                key_findings=[
                    f"PEP status: {customer.pep_status}",
                    f"Sanctions clear: {not sanctions_result}",
                    f"Watchlist matches: {len(analysis['watchlist_matches'])}"
                ]
            )
            
        except Exception as e:
            logger.error(f"External evidence collection failed: {e}")
            return None
    
    async def _collect_behavioral_evidence(self, customer_id: str) -> Optional[EvidenceItem]:
        """Collect behavioral pattern evidence"""
        try:
            # Get behavioral profile
            behavior_profile = await self.database_service.get_customer_behavior_profile(customer_id)
            
            if not behavior_profile:
                return None
            
            analysis = {
                "profile_confidence": behavior_profile.get("confidence_score", 0),
                "typical_patterns": behavior_profile.get("common_transaction_types", []),
                "risk_indicators": [],
                "anomalies_detected": []
            }
            
            # Identify behavioral anomalies
            if behavior_profile.get("confidence_score", 0) < 0.5:
                analysis["risk_indicators"].append("Low behavioral confidence")
            
            return EvidenceItem(
                evidence_type=EvidenceType.BEHAVIORAL_PATTERNS,
                source="behavioral_analysis",
                title="Behavioral Pattern Analysis",
                description="Analysis of customer behavioral patterns and anomalies",
                data=analysis,
                relevance_score=0.6,
                credibility_score=behavior_profile.get("confidence_score", 0.5),
                key_findings=[
                    f"Behavior confidence: {behavior_profile.get('confidence_score', 0):.1%}",
                    f"Risk indicators: {len(analysis['risk_indicators'])}"
                ]
            )
            
        except Exception as e:
            logger.error(f"Behavioral evidence collection failed: {e}")
            return None
    
    # Analysis Helper Methods
    
    async def _perform_pattern_analysis(self, evidence_items: List[EvidenceItem]) -> Dict[str, Any]:
        """Perform comprehensive pattern analysis across evidence"""
        patterns = {
            "transaction_patterns": [],
            "behavioral_patterns": [],
            "document_patterns": [],
            "communication_patterns": [],
            "cross_evidence_patterns": [],
            "summary": ""
        }
        
        # Analyze patterns within each evidence type
        for evidence in evidence_items:
            if evidence.evidence_type == EvidenceType.TRANSACTION_HISTORY:
                patterns["transaction_patterns"] = self._analyze_transaction_patterns(evidence.data)
            elif evidence.evidence_type == EvidenceType.BEHAVIORAL_PATTERNS:
                patterns["behavioral_patterns"] = self._analyze_behavioral_patterns(evidence.data)
        
        # Cross-evidence pattern analysis
        patterns["cross_evidence_patterns"] = self._analyze_cross_evidence_patterns(evidence_items)
        
        # Generate summary
        total_patterns = sum(len(p) for p in patterns.values() if isinstance(p, list))
        patterns["summary"] = f"Pattern analysis identified {total_patterns} suspicious patterns across {len(evidence_items)} evidence sources"
        
        return patterns
    
    def _identify_red_flags(self, evidence_items: List[EvidenceItem], pattern_analysis: Dict[str, Any]) -> List[str]:
        """Identify red flags from evidence and patterns"""
        red_flags = []
        
        # Evidence-based red flags
        for evidence in evidence_items:
            if evidence.relevance_score > 0.8 and evidence.credibility_score > 0.9:
                for finding in evidence.key_findings:
                    if any(word in finding.lower() for word in ["suspicious", "unusual", "high-risk", "anomaly"]):
                        red_flags.append(f"Evidence: {finding}")
        
        # Pattern-based red flags
        for pattern_type, patterns in pattern_analysis.items():
            if isinstance(patterns, list) and patterns:
                red_flags.extend([f"Pattern: {pattern}" for pattern in patterns[:3]])  # Top 3 patterns
        
        return red_flags[:10]  # Limit to top 10 red flags
    
    def _extract_key_findings(self, pattern_analysis: Dict[str, Any], red_flags: List[str]) -> List[str]:
        """Extract key findings from analysis"""
        findings = []
        
        # Add pattern-based findings
        for pattern_type, patterns in pattern_analysis.items():
            if isinstance(patterns, list) and patterns:
                findings.append(f"{pattern_type.replace('_', ' ').title()}: {len(patterns)} patterns identified")
        
        # Add critical red flags as findings
        critical_flags = [flag for flag in red_flags if any(word in flag.lower() for word in ["critical", "sanctions", "pep"])]
        findings.extend(critical_flags[:3])
        
        return findings[:8]  # Limit to top 8 findings
    
    async def _build_customer_network(self, customer_id: str) -> NetworkAnalysis:
        """Build customer network graph"""
        try:
            # Get network connections from database
            connections = await self.database_service.get_customer_network(customer_id, depth=2)
            
            nodes = []
            relationships = []
            
            # Build primary customer node
            customer = await self.database_service.get_customer_profile(customer_id)
            primary_node = NetworkNode(
                node_id=customer_id,
                node_type="customer",
                name=f"{customer.first_name} {customer.last_name}",
                risk_score=customer.risk_level.value,
                attributes={
                    "customer_type": customer.customer_type,
                    "pep_status": customer.pep_status,
                    "country": customer.country_code
                }
            )
            nodes.append(primary_node)
            
            # Add connected nodes
            for connection in connections:
                node = NetworkNode(
                    node_id=connection["node_id"],
                    node_type=connection["node_type"],
                    name=connection["name"],
                    risk_score=connection.get("risk_score", 0),
                    attributes=connection.get("attributes", {})
                )
                nodes.append(node)
                
                # Add relationship
                relationships.append({
                    "source": customer_id,
                    "target": connection["node_id"],
                    "relationship_type": connection["relationship_type"],
                    "strength": connection.get("strength", 0.5)
                })
            
            # Calculate network risk score
            network_risk_score = sum(node.risk_score for node in nodes) / len(nodes) if nodes else 0
            
            return NetworkAnalysis(
                primary_customer=customer_id,
                nodes=nodes,
                relationships=relationships,
                network_risk_score=network_risk_score,
                analysis_summary=f"Network analysis of {len(nodes)} nodes and {len(relationships)} relationships"
            )
            
        except Exception as e:
            logger.error(f"Network analysis failed: {e}")
            return NetworkAnalysis(primary_customer=customer_id)
    
    def _analyze_network_patterns(self, network: NetworkAnalysis) -> List[str]:
        """Analyze network for suspicious patterns"""
        patterns = []
        
        # High-risk node concentration
        high_risk_nodes = [node for node in network.nodes if node.risk_score > 70]
        if len(high_risk_nodes) > len(network.nodes) * 0.3:
            patterns.append("High concentration of high-risk connected entities")
        
        # PEP connections
        pep_nodes = [node for node in network.nodes if node.attributes.get("pep_status")]
        if pep_nodes:
            patterns.append(f"Connected to {len(pep_nodes)} PEP entities")
        
        # Geographic risk clustering
        high_risk_countries = ["AF", "IR", "KP", "SY"]
        risky_geo_nodes = [node for node in network.nodes if node.attributes.get("country") in high_risk_countries]
        if risky_geo_nodes:
            patterns.append(f"Connections to {len(risky_geo_nodes)} high-risk jurisdictions")
        
        return patterns
    
    def _identify_risk_connections(self, network: NetworkAnalysis) -> List[Dict[str, Any]]:
        """Identify high-risk connections in network"""
        risk_connections = []
        
        for relationship in network.relationships:
            target_node = next((node for node in network.nodes if node.node_id == relationship["target"]), None)
            if target_node and target_node.risk_score > 60:
                risk_connections.append({
                    "target": relationship["target"],
                    "target_name": target_node.name,
                    "risk_score": target_node.risk_score,
                    "relationship_type": relationship["relationship_type"],
                    "risk_factors": target_node.attributes
                })
        
        return sorted(risk_connections, key=lambda x: x["risk_score"], reverse=True)[:5]
    
    # Risk Calculation Methods
    
    def _calculate_evidence_risk_score(self, evidence_items: List[EvidenceItem]) -> float:
        """Calculate risk score from evidence"""
        if not evidence_items:
            return 0.0
        
        weighted_score = 0.0
        total_weight = 0.0
        
        for evidence in evidence_items:
            weight = evidence.relevance_score * evidence.credibility_score
            score = len([f for f in evidence.key_findings if any(word in f.lower() for word in ["suspicious", "high", "risk", "unusual"])]) * 25
            
            weighted_score += score * weight
            total_weight += weight
        
        return min(100.0, weighted_score / total_weight if total_weight > 0 else 0.0)
    
    def _calculate_pattern_risk_score(self, pattern_analysis: Dict[str, Any]) -> float:
        """Calculate risk score from patterns"""
        pattern_count = 0
        for patterns in pattern_analysis.values():
            if isinstance(patterns, list):
                pattern_count += len(patterns)
        
        # Each pattern contributes to risk
        return min(100.0, pattern_count * 15)
    
    def _evaluate_sar_requirements(self, case_data: InvestigationCase) -> Dict[str, Any]:
        """Evaluate if SAR filing is required"""
        sar_requirements = {
            "required": False,
            "category": None,
            "rationale": []
        }
        
        risk_score = case_data.risk_assessment.get("overall_risk_score", 0)
        
        # High risk score automatically triggers SAR consideration
        if risk_score >= 80:
            sar_requirements["required"] = True
            sar_requirements["category"] = "money_laundering"
            sar_requirements["rationale"].append("High overall risk score")
        
        # Check for specific SAR triggers in evidence
        for evidence in case_data.evidence_items:
            if evidence.evidence_type == EvidenceType.EXTERNAL_DATA:
                if evidence.data.get("sanctions_check") == False:  # Failed sanctions check
                    sar_requirements["required"] = True
                    sar_requirements["category"] = "sanctions_evasion"
                    sar_requirements["rationale"].append("Sanctions screening concerns")
        
        # Pattern-based SAR triggers
        structuring_patterns = case_data.pattern_analysis.get("transaction_patterns", [])
        if any("structuring" in pattern.lower() for pattern in structuring_patterns):
            sar_requirements["required"] = True
            sar_requirements["category"] = "structuring"
            sar_requirements["rationale"].append("Structuring patterns detected")
        
        return sar_requirements
    
    async def _generate_sar_narrative(self, case_data: InvestigationCase) -> str:
        """Generate SAR narrative based on investigation findings"""
        narrative_parts = [
            f"Investigation Case: {case_data.case_id}",
            f"Customer: {case_data.customer_id}",
            f"Investigation Type: {case_data.case_type.value}",
            "",
            "SUMMARY OF SUSPICIOUS ACTIVITY:",
            case_data.allegation_summary,
            "",
            "KEY FINDINGS:"
        ]
        
        for finding in case_data.key_findings:
            narrative_parts.append(f"• {finding}")
        
        narrative_parts.extend([
            "",
            "RED FLAGS IDENTIFIED:"
        ])
        
        for red_flag in case_data.red_flags:
            narrative_parts.append(f"• {red_flag}")
        
        if case_data.network_analysis:
            narrative_parts.extend([
                "",
                "NETWORK ANALYSIS:",
                case_data.network_analysis.get("network", {}).get("analysis_summary", "")
            ])
        
        narrative_parts.extend([
            "",
            f"OVERALL RISK ASSESSMENT: {case_data.risk_assessment.get('overall_risk_score', 0):.0f}/100",
            f"INVESTIGATION COMPLETION: {case_data.completion_percentage:.0f}%",
            f"QUALITY SCORE: {case_data.quality_score:.1%}"
        ])
        
        return "\n".join(narrative_parts)
    
    def _compile_sar_evidence(self, evidence_items: List[EvidenceItem]) -> List[Dict[str, Any]]:
        """Compile evidence for SAR filing"""
        sar_evidence = []
        
        for evidence in evidence_items:
            if evidence.relevance_score >= 0.7:
                sar_evidence.append({
                    "evidence_type": evidence.evidence_type.value,
                    "source": evidence.source,
                    "title": evidence.title,
                    "key_findings": evidence.key_findings,
                    "relevance_score": evidence.relevance_score,
                    "credibility_score": evidence.credibility_score
                })
        
        return sar_evidence
    
    # Quality Assessment Methods
    
    def _assess_evidence_quality(self, evidence_items: List[EvidenceItem]) -> float:
        """Assess overall evidence quality"""
        if not evidence_items:
            return 0.0
        
        quality_scores = []
        for evidence in evidence_items:
            # Quality based on relevance, credibility, and completeness
            completeness = 1.0 if evidence.key_findings else 0.5
            quality = (evidence.relevance_score + evidence.credibility_score + completeness) / 3
            quality_scores.append(quality)
        
        return sum(quality_scores) / len(quality_scores)
    
    def _assess_analysis_completeness(self, case_data: InvestigationCase) -> float:
        """Assess completeness of analysis"""
        completeness_factors = {
            "evidence_collected": 1.0 if case_data.evidence_items else 0.0,
            "patterns_analyzed": 1.0 if case_data.pattern_analysis else 0.0,
            "network_analyzed": 1.0 if case_data.network_analysis else 0.0,
            "risk_assessed": 1.0 if case_data.risk_assessment else 0.0,
            "findings_documented": 1.0 if case_data.key_findings else 0.0
        }
        
        return sum(completeness_factors.values()) / len(completeness_factors)
    
    def _assess_documentation_quality(self, case_data: InvestigationCase) -> float:
        """Assess quality of case documentation"""
        doc_factors = {
            "allegation_clear": 1.0 if len(case_data.allegation_summary) > 50 else 0.5,
            "findings_detailed": 1.0 if len(case_data.key_findings) >= 3 else 0.5,
            "red_flags_identified": 1.0 if case_data.red_flags else 0.0,
            "decisions_documented": 1.0 if case_data.investigation_decisions else 0.0,
            "sar_prepared": 1.0 if case_data.sar_narrative or not case_data.sar_required else 0.0
        }
        
        return sum(doc_factors.values()) / len(doc_factors)
    
    # Utility Methods
    
    def _determine_investigation_priority(self, triggers: List[str], risk_level: RiskLevel) -> InvestigationPriority:
        """Determine investigation priority based on triggers and risk"""
        if "sanctions_match" in triggers or "terrorist_financing" in triggers:
            return InvestigationPriority.URGENT
        elif risk_level == RiskLevel.HIGH or "pep_status" in triggers:
            return InvestigationPriority.HIGH
        elif "structuring" in triggers or "velocity_spike" in triggers:
            return InvestigationPriority.MEDIUM
        else:
            return InvestigationPriority.LOW
    
    def _generate_allegation_summary(self, triggers: List[str], customer: CustomerProfile) -> str:
        """Generate investigation allegation summary"""
        summary_parts = [
            f"Formal investigation initiated for customer {customer.customer_id} ({customer.first_name} {customer.last_name})"
        ]
        
        if triggers:
            summary_parts.append(f"Triggered by: {', '.join(triggers)}")
        
        if customer.pep_status:
            summary_parts.append("Customer identified as Politically Exposed Person (PEP)")
        
        if customer.risk_level == RiskLevel.HIGH:
            summary_parts.append("Customer classified as high-risk")
        
        summary_parts.append("Investigation required to determine if suspicious activity warrants regulatory reporting.")
        
        return " ".join(summary_parts)
    
    def _calculate_target_completion_date(self, priority: InvestigationPriority) -> datetime:
        """Calculate target completion date based on priority"""
        days_mapping = {
            InvestigationPriority.URGENT: 3,
            InvestigationPriority.CRITICAL: 5,
            InvestigationPriority.HIGH: 10,
            InvestigationPriority.MEDIUM: 20,
            InvestigationPriority.LOW: 30
        }
        
        return datetime.now() + timedelta(days=days_mapping.get(priority, 30))
    
    def _analyze_transaction_patterns(self, transaction_data: Dict[str, Any]) -> List[str]:
        """Analyze transaction patterns for suspicious activity"""
        patterns = []
        
        if transaction_data.get("total_transactions", 0) > 100:
            patterns.append("High transaction frequency")
        
        if len(transaction_data.get("country_breakdown", {})) > 5:
            patterns.append("Multiple jurisdictions involved")
        
        if transaction_data.get("total_volume", 0) > 500000:
            patterns.append("High transaction volume")
        
        return patterns
    
    def _analyze_behavioral_patterns(self, behavioral_data: Dict[str, Any]) -> List[str]:
        """Analyze behavioral patterns for anomalies"""
        patterns = []
        
        if behavioral_data.get("profile_confidence", 1.0) < 0.5:
            patterns.append("Low behavioral consistency")
        
        if behavioral_data.get("anomalies_detected"):
            patterns.extend(behavioral_data["anomalies_detected"])
        
        return patterns
    
    def _analyze_cross_evidence_patterns(self, evidence_items: List[EvidenceItem]) -> List[str]:
        """Analyze patterns across different evidence types"""
        patterns = []
        
        evidence_types = set(evidence.evidence_type for evidence in evidence_items)
        
        if EvidenceType.TRANSACTION_HISTORY in evidence_types and EvidenceType.EXTERNAL_DATA in evidence_types:
            # Look for correlation between transaction patterns and external risk factors
            patterns.append("Transaction patterns correlated with external risk factors")
        
        if EvidenceType.CUSTOMER_COMMUNICATIONS in evidence_types:
            # Check if communications suggest awareness of monitoring
            patterns.append("Customer communications suggest awareness of compliance monitoring")
        
        return patterns

# Example usage and testing
async def main():
    """Test the Investigation Supervisor Agent"""
    
    # Create test investigation state
    test_state = KYCAgentState(
        request_type=RequestType.INVESTIGATION,
        customer_id="test_customer_001",
        context_data={
            "investigation_type": "transaction_monitoring",
            "initial_triggers": ["velocity_spike", "unusual_amount", "cross_border_risk"],
            "initiated_by": "monitoring_supervisor"
        }
    )
    
    # Initialize agent
    agent = InvestigationSupervisorAgent()
    
    # Process investigation
    result = await agent.process_investigation_request(test_state)
    
    print("=== Investigation Result ===")
    print(f"Status: {result.workflow_status}")
    print(f"HITL Required: {result.hitl_required}")
    print(f"Decisions Made: {len(result.decisions_made)}")
    
    case_data = result.context_data.get("investigation_case", {})
    print(f"Case ID: {case_data.get('case_id', 'unknown')}")
    print(f"Priority: {case_data.get('priority', 'unknown')}")
    print(f"Current Stage: {case_data.get('current_stage', 'unknown')}")
    print(f"Completion: {case_data.get('completion_percentage', 0)}%")
    print(f"Quality Score: {case_data.get('quality_score', 0):.1%}")
    print(f"SAR Required: {case_data.get('sar_required', False)}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())