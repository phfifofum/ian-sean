"""
Simple Onboarding State Schema

Re-exports the state from the main supervisor file for compatibility.
"""

from .kyc_onboarding_supervisor import (
    SimpleOnboardingState,
    create_simple_onboarding_state
)

# Re-export for compatibility
OnboardingState = SimpleOnboardingState
create_initial_onboarding_state = create_simple_onboarding_state

__all__ = [
    'OnboardingState', 
    'SimpleOnboardingState',
    'create_initial_onboarding_state',
    'create_simple_onboarding_state'
]