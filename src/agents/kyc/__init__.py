"""
KYC Agent System

A comprehensive Know Your Customer (KYC) agent system implementing:
- Master Supervisor with intelligent routing
- Specialized sub-supervisors (Onboarding, Monitoring, Investigation, Communication)
- Swarm agents for specialized tasks
- Human-in-the-Loop (HITL) integration
- Comprehensive state management and decision tracking

Key Components:
- kyc_workflows.py: Master workflow orchestration
- kyc_onboarding_supervisor.py: Customer onboarding automation
- kyc_monitoring_supervisor.py: Transaction monitoring and alerts
- kyc_investigation_supervisor.py: Formal investigations and SAR preparation
- (kyc_swarm_agents.py removed - was redundant)
- kyc_state_schemas.py: Comprehensive state management
"""

from .kyc_workflows import create_master_supervisor_workflow, create_kyc_request
from .kyc_onboarding_supervisor import SimpleOnboardingSupervisor
from .kyc_monitoring_supervisor import SimpleMonitoringSupervisor
from .kyc_investigation_supervisor import run_simplified_investigation, create_simple_investigation_state
# from .kyc_swarm_agents import KYCSwarmCoordinator  # DEPRECATED - contained mock data
from .kyc_state_schemas import KYCAgentState, RequestType, WorkflowStatus

__all__ = [
    'create_master_supervisor_workflow',
    'create_kyc_request',
    'SimpleOnboardingSupervisor',
    'SimpleMonitoringSupervisor', 
    'run_simplified_investigation',
    'create_simple_investigation_state',
    # 'KYCSwarmCoordinator',  # DEPRECATED
    'KYCAgentState',
    'RequestType',
    'WorkflowStatus'
]