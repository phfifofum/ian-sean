"""
KYC Monitoring Swarm using Official LangGraph Swarm Library
Proper implementation following official LangGraph Swarm patterns

This implements KYC transaction monitoring using:
- langgraph_swarm.create_swarm for swarm orchestration
- langgraph_swarm.create_handoff_tool for agent handoffs
- create_react_agent for individual specialist agents
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import asyncio
import logging
from decimal import Decimal

from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.prebuilt import create_react_agent

# Import the official LangGraph Swarm components
try:
    from langgraph_swarm import create_handoff_tool, create_swarm
    SWARM_AVAILABLE = True
except ImportError:
    SWARM_AVAILABLE = False
    print("Warning: langgraph_swarm not available. Install with: pip install langgraph-swarm")

logger = logging.getLogger(__name__)

# === DATA MODELS ===

class TransactionData(BaseModel):
    """Transaction data model for analysis"""
    transaction_id: str
    customer_id: str
    amount: float
    currency: str
    transaction_type: str
    timestamp: datetime
    country_code: str
    payment_method: str
    counterparty_id: Optional[str] = None
    counterparty_name: Optional[str] = None

class RiskAnalysisResult(BaseModel):
    """Result from risk analysis"""
    risk_score: float = Field(ge=0.0, le=100.0)
    risk_level: str
    risk_factors: List[str] = Field(default_factory=list)
    patterns_detected: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)

# === MOCK SERVICES ===

class MockDatabaseService:
    """Mock database service for development"""
    
    async def get_transaction_details(self, transaction_id: str) -> Dict[str, Any]:
        """Get transaction details from database"""
        return {
            "transaction_id": transaction_id,
            "customer_id": "customer_123",
            "amount": 5000.00,
            "currency": "GBP",
            "transaction_type": "transfer",
            "timestamp": datetime.now().isoformat(),
            "country_code": "GB",
            "payment_method": "bank_transfer",
            "counterparty_id": "cp_456",
            "counterparty_name": "ABC Limited"
        }
    
    async def get_customer_transaction_history(self, customer_id: str, days: int = 30) -> List[Dict[str, Any]]:
        """Get customer transaction history"""
        return [
            {
                "transaction_id": f"txn_{i}",
                "amount": 1000 + i * 100,
                "timestamp": (datetime.now() - timedelta(days=i)).isoformat(),
                "transaction_type": "transfer",
                "country_code": "GB"
            }
            for i in range(10)
        ]
    
    async def get_customer_kyc_limits(self, customer_id: str) -> Dict[str, Any]:
        """Get customer KYC onboarding limits"""
        return {
            "daily_limit": 10000.0,
            "monthly_limit": 50000.0,
            "single_transaction_limit": 5000.0,
            "risk_level": "medium",
            "verification_level": "standard"
        }

# === ANALYSIS TOOLS ===

@tool
def analyze_transaction_risk(transaction_data: str) -> Dict[str, Any]:
    """
    Analyze individual transaction for risk indicators
    
    Args:
        transaction_data: JSON string containing transaction details
        
    Returns:
        Risk analysis results
    """
    try:
        import json
        data = json.loads(transaction_data) if isinstance(transaction_data, str) else transaction_data
        
        amount = float(data.get("amount", 0))
        transaction_type = data.get("transaction_type", "")
        
        # Basic risk scoring logic
        risk_score = 0.0
        risk_factors = []
        
        # Amount-based risk
        if amount > 10000:
            risk_score += 30
            risk_factors.append("high_amount")
        elif amount > 5000:
            risk_score += 15
            risk_factors.append("medium_amount")
        
        # Transaction type risk
        high_risk_types = ["cash", "crypto", "international"]
        if transaction_type in high_risk_types:
            risk_score += 20
            risk_factors.append(f"high_risk_type_{transaction_type}")
        
        # Determine risk level
        if risk_score >= 70:
            risk_level = "critical"
        elif risk_score >= 50:
            risk_level = "high"
        elif risk_score >= 30:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        return {
            "analysis_type": "transaction_risk",
            "risk_score": min(risk_score, 100.0),
            "risk_level": risk_level,
            "risk_factors": risk_factors,
            "analysis_timestamp": datetime.now().isoformat()
        }
    
    except Exception as e:
        logger.error(f"Transaction risk analysis failed: {e}")
        return {
            "analysis_type": "transaction_risk",
            "risk_score": 50.0,
            "risk_level": "medium",
            "risk_factors": ["analysis_error"],
            "error": str(e)
        }

@tool
def analyze_customer_history(customer_id: str, current_transaction_data: str) -> Dict[str, Any]:
    """
    Analyze customer transaction history and patterns
    
    Args:
        customer_id: Customer identifier
        current_transaction_data: JSON string with current transaction data
        
    Returns:
        Customer history analysis results
    """
    try:
        import json
        current_data = json.loads(current_transaction_data) if isinstance(current_transaction_data, str) else current_transaction_data
        current_amount = float(current_data.get("amount", 0))
        
        # Mock historical analysis
        historical_average = 2000.0
        frequency_score = 0.7  # Normal frequency
        
        risk_factors = []
        risk_score = 0.0
        
        # Amount deviation analysis
        deviation = abs(current_amount - historical_average) / historical_average
        if deviation > 2.0:  # 200% deviation
            risk_score += 25
            risk_factors.append("unusual_amount_pattern")
        elif deviation > 1.0:  # 100% deviation
            risk_score += 15
            risk_factors.append("moderate_amount_deviation")
        
        # Frequency analysis (mock)
        if frequency_score > 0.9:
            risk_score += 20
            risk_factors.append("high_frequency_activity")
        
        # Determine risk level
        if risk_score >= 70:
            risk_level = "critical"
        elif risk_score >= 50:
            risk_level = "high"
        elif risk_score >= 30:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        return {
            "analysis_type": "customer_history",
            "risk_score": min(risk_score, 100.0),
            "risk_level": risk_level,
            "risk_factors": risk_factors,
            "historical_average": historical_average,
            "deviation_percentage": deviation * 100,
            "analysis_timestamp": datetime.now().isoformat()
        }
    
    except Exception as e:
        logger.error(f"Customer history analysis failed: {e}")
        return {
            "analysis_type": "customer_history",
            "risk_score": 50.0,
            "risk_level": "medium",
            "risk_factors": ["analysis_error"],
            "error": str(e)
        }

@tool
def check_policy_compliance(customer_id: str, transaction_data: str) -> Dict[str, Any]:
    """
    Check transaction against KYC policies and regulatory requirements
    
    Args:
        customer_id: Customer identifier
        transaction_data: JSON string containing transaction data
        
    Returns:
        Policy compliance results
    """
    try:
        import json
        data = json.loads(transaction_data) if isinstance(transaction_data, str) else transaction_data
        amount = float(data.get("amount", 0))
        
        # Mock policy compliance checks
        violations = []
        risk_score = 0.0
        
        # KYC limit checks (mock)
        daily_limit = 10000.0
        single_limit = 5000.0
        
        if amount > single_limit:
            violations.append("single_transaction_limit_exceeded")
            risk_score += 40
        
        if amount > daily_limit:
            violations.append("daily_limit_exceeded")
            risk_score += 30
        
        # Regulatory thresholds
        if amount >= 10000:
            violations.append("aml_reporting_threshold")
            risk_score += 20
        
        # Determine compliance status
        if violations:
            compliance_status = "violations_found"
            risk_level = "high" if risk_score >= 50 else "medium"
        else:
            compliance_status = "compliant"
            risk_level = "low"
        
        return {
            "analysis_type": "policy_compliance",
            "compliance_status": compliance_status,
            "violations": violations,
            "risk_score": min(risk_score, 100.0),
            "risk_level": risk_level,
            "checked_policies": ["kyc_limits", "aml_thresholds"],
            "analysis_timestamp": datetime.now().isoformat()
        }
    
    except Exception as e:
        logger.error(f"Policy compliance check failed: {e}")
        return {
            "analysis_type": "policy_compliance",
            "compliance_status": "check_failed",
            "violations": ["analysis_error"],
            "risk_score": 50.0,
            "error": str(e)
        }

@tool
def calculate_overall_risk_score() -> Dict[str, Any]:
    """
    Calculate overall risk score from all previous analyses in the conversation
    
    Returns:
        Overall risk scoring results
    """
    try:
        # This is a simplified version - in practice, the LLM will have access
        # to all previous analysis results through the message history
        
        # Mock scoring for now - the actual implementation will parse
        # previous tool results from the conversation history
        overall_score = 35.0  # This would be calculated from previous analyses
        
        # Determine final risk level and recommendation
        if overall_score >= 70:
            risk_level = "critical"
            recommendation = "investigation_required"
        elif overall_score >= 50:
            risk_level = "high"
            recommendation = "investigation_required"
        elif overall_score >= 30:
            risk_level = "medium"
            recommendation = "enhanced_monitoring"
        else:
            risk_level = "low"
            recommendation = "pass"
        
        return {
            "analysis_type": "overall_risk_scoring",
            "overall_risk_score": overall_score,
            "risk_level": risk_level,
            "recommendation": recommendation,
            "analysis_timestamp": datetime.now().isoformat(),
            "scoring_complete": True
        }
    
    except Exception as e:
        logger.error(f"Risk scoring calculation failed: {e}")
        return {
            "analysis_type": "overall_risk_scoring",
            "overall_risk_score": 50.0,
            "risk_level": "medium",
            "recommendation": "manual_review",
            "error": str(e)
        }

@tool
def make_final_decision() -> Dict[str, Any]:
    """
    Make final pass/investigation decision based on all previous analyses
    
    Returns:
        Final decision results
    """
    try:
        # This would analyze all previous tool results from message history
        # For now, using mock decision logic
        
        final_decision = "pass"  # or "investigation_required"
        decision_reasoning = [
            "All risk factors within acceptable thresholds",
            "No critical policy violations detected",
            "Customer history shows normal patterns"
        ]
        
        return {
            "analysis_type": "final_decision",
            "final_decision": final_decision,
            "decision_reasoning": decision_reasoning,
            "analysis_complete": True,
            "decision_timestamp": datetime.now().isoformat()
        }
    
    except Exception as e:
        logger.error(f"Final decision making failed: {e}")
        return {
            "analysis_type": "final_decision",
            "final_decision": "error",
            "decision_reasoning": ["Decision making failed due to system error"],
            "error": str(e)
        }

# === SWARM IMPLEMENTATION ===

class KYCMonitoringOfficialSwarm:
    """KYC Monitoring Swarm using Official LangGraph Swarm Library"""
    
    def __init__(self):
        if not SWARM_AVAILABLE:
            raise ImportError("langgraph_swarm is required but not installed. Run: pip install langgraph-swarm")
        
        self.llm = ChatAnthropic(model="claude-3-5-sonnet-20241022", temperature=0.1)
        self.database_service = MockDatabaseService()
        self.checkpointer = InMemorySaver()
        self.swarm = self._create_swarm()
    
    def _create_swarm(self):
        """Create the official LangGraph swarm with specialist agents"""
        
        # Transaction Risk Analyzer
        transaction_analyzer = create_react_agent(
            self.llm,
            tools=[
                analyze_transaction_risk,
                create_handoff_tool(
                    agent_name="CustomerHistoryAnalyzer",
                    description="Hand off to Customer History Analyzer for behavioral pattern analysis"
                )
            ],
            prompt="""You are the Transaction Risk Analyzer in a KYC monitoring swarm.

Your role:
1. Analyze individual transaction risk indicators using analyze_transaction_risk tool
2. Identify suspicious patterns in the current transaction  
3. Calculate transaction-specific risk scores
4. Hand off to CustomerHistoryAnalyzer when your analysis is complete

Always use the analyze_transaction_risk tool first with the transaction data.
After completing your analysis, hand off to CustomerHistoryAnalyzer.""",
            name="TransactionRiskAnalyzer"
        )
        
        # Customer History Analyzer  
        customer_history_analyzer = create_react_agent(
            self.llm,
            tools=[
                analyze_customer_history,
                create_handoff_tool(
                    agent_name="PolicyComplianceChecker", 
                    description="Hand off to Policy Compliance Checker for regulatory validation"
                )
            ],
            prompt="""You are the Customer History Analyzer in a KYC monitoring swarm.

Your role:
1. Analyze customer transaction history and behavioral patterns using analyze_customer_history tool
2. Detect anomalies and deviations from normal behavior
3. Compare current transaction against historical baselines
4. Hand off to PolicyComplianceChecker when your analysis is complete

Use the customer_id and current transaction data to perform historical analysis.
After completing analysis, hand off to PolicyComplianceChecker.""",
            name="CustomerHistoryAnalyzer"
        )
        
        # Policy Compliance Checker
        policy_compliance_checker = create_react_agent(
            self.llm,
            tools=[
                check_policy_compliance,
                create_handoff_tool(
                    agent_name="RiskScoringEngine",
                    description="Hand off to Risk Scoring Engine for overall risk calculation"
                )
            ],
            prompt="""You are the Policy Compliance Checker in a KYC monitoring swarm.

Your role:
1. Check transaction against KYC policies and regulatory requirements using check_policy_compliance tool
2. Validate against customer onboarding limits
3. Identify policy violations and compliance issues  
4. Hand off to RiskScoringEngine when your analysis is complete

Use the customer_id and transaction data to check compliance.
After completing analysis, hand off to RiskScoringEngine.""",
            name="PolicyComplianceChecker"
        )
        
        # Risk Scoring Engine
        risk_scoring_engine = create_react_agent(
            self.llm,
            tools=[
                calculate_overall_risk_score,
                create_handoff_tool(
                    agent_name="FinalDecisionAgent",
                    description="Hand off to Final Decision Agent for the final pass/investigation decision"
                )
            ],
            prompt="""You are the Risk Scoring Engine in a KYC monitoring swarm.

Your role:
1. Calculate overall risk score from all previous analyses using calculate_overall_risk_score tool
2. Review all analysis results from previous agents in the conversation
3. Determine overall risk levels and preliminary recommendations
4. Hand off to FinalDecisionAgent for the final decision

Use the calculate_overall_risk_score tool to aggregate all findings.
After completing scoring, hand off to FinalDecisionAgent.""",
            name="RiskScoringEngine"
        )
        
        # Final Decision Agent
        final_decision_agent = create_react_agent(
            self.llm,
            tools=[make_final_decision],
            prompt="""You are the Final Decision Agent in a KYC monitoring swarm.

Your role:
1. Review all analysis results from the swarm conversation
2. Make the final pass/investigation decision using make_final_decision tool
3. Provide clear reasoning for the decision
4. Complete the monitoring workflow

Based on all previous analyses:
- Low/Medium risk with no critical violations: PASS
- High/Critical risk or significant violations: INVESTIGATION REQUIRED

Use make_final_decision tool to finalize the decision.""",
            name="FinalDecisionAgent"
        )
        
        # Create the swarm workflow
        workflow = create_swarm(
            agents=[
                transaction_analyzer,
                customer_history_analyzer, 
                policy_compliance_checker,
                risk_scoring_engine,
                final_decision_agent
            ],
            default_active_agent="TransactionRiskAnalyzer"
        )
        
        return workflow.compile(checkpointer=self.checkpointer)
    
    async def monitor_transaction(self, transaction_id: str) -> Dict[str, Any]:
        """
        Monitor a transaction using the official KYC swarm
        
        Args:
            transaction_id: Transaction to monitor
            
        Returns:
            Monitoring results with decision
        """
        try:
            logger.info(f"=== Starting Official KYC Monitoring Swarm for Transaction {transaction_id} ===")
            
            # Get transaction data
            transaction_data = await self.database_service.get_transaction_details(transaction_id)
            
            # Prepare transaction data for analysis
            import json
            transaction_json = json.dumps(transaction_data)
            
            # Create initial message with transaction context
            initial_message = f"""Please monitor transaction {transaction_id} for KYC compliance.

Transaction Data: {transaction_json}
Customer ID: {transaction_data['customer_id']}

Please perform a complete analysis through all specialist agents:
1. Transaction Risk Analysis
2. Customer History Analysis  
3. Policy Compliance Check
4. Risk Score Calculation
5. Final Decision

Start with transaction risk analysis."""
            
            # Run the swarm
            config = {"configurable": {"thread_id": f"kyc_monitor_{transaction_id}"}}
            
            result = self.swarm.invoke(
                {"messages": [{"role": "user", "content": initial_message}]},
                config=config
            )
            
            # Extract the final decision from the conversation
            messages = result.get("messages", [])
            
            # Parse the results from the conversation
            final_decision = "unknown"
            decision_reasoning = []
            overall_risk_score = 0.0
            analyses = {}
            
            # Look for tool results in the messages
            import json
            
            for msg in messages:
                # Check for ToolMessage results
                if hasattr(msg, 'content') and hasattr(msg, 'name') and isinstance(msg.content, str):
                    try:
                        tool_result = json.loads(msg.content)
                        analysis_type = tool_result.get('analysis_type', '')
                        
                        if analysis_type == 'final_decision':
                            final_decision = tool_result.get('final_decision', 'unknown')
                            decision_reasoning = tool_result.get('decision_reasoning', [])
                        elif analysis_type == 'overall_risk_scoring':
                            overall_risk_score = tool_result.get('overall_risk_score', 0.0)
                        
                        # Store all analyses
                        analyses[analysis_type] = tool_result
                        
                    except (json.JSONDecodeError, AttributeError, TypeError):
                        continue
            
            # For now, return structured result
            monitoring_result = {
                "transaction_id": transaction_id,
                "decision": final_decision,
                "reasoning": decision_reasoning,
                "overall_risk_score": overall_risk_score,
                "analyses": analyses,
                "completed_at": datetime.now().isoformat(),
                "swarm_messages": len(messages),
                "full_conversation": messages  # Include for debugging
            }
            
            logger.info(f"KYC Monitoring Complete - Decision: {monitoring_result['decision']}")
            return monitoring_result
            
        except Exception as e:
            logger.error(f"Official KYC monitoring swarm failed: {e}")
            return {
                "transaction_id": transaction_id,
                "decision": "error",
                "error": str(e),
                "completed_at": datetime.now().isoformat()
            }

# === FACTORY FUNCTION ===

def create_kyc_monitoring_official_swarm() -> KYCMonitoringOfficialSwarm:
    """Factory function to create official KYC monitoring swarm"""
    return KYCMonitoringOfficialSwarm()

# === EXAMPLE USAGE ===

async def main():
    """Example usage of the official KYC monitoring swarm"""
    if not SWARM_AVAILABLE:
        print("Error: langgraph_swarm is not installed. Run: pip install langgraph-swarm")
        return
    
    swarm = create_kyc_monitoring_official_swarm()
    
    # Monitor a transaction
    result = await swarm.monitor_transaction("txn_12345")
    
    print("=== Official KYC Monitoring Result ===")
    print(f"Decision: {result['decision']}")
    print(f"Risk Score: {result['overall_risk_score']}")
    print(f"Reasoning: {result.get('reasoning', [])}")
    print(f"Messages exchanged: {result.get('swarm_messages', 0)}")

if __name__ == "__main__":
    asyncio.run(main())