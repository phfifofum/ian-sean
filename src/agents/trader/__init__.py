"""
Trader Agent Module for Bullion Customer Service Automation

This module implements a comprehensive LangChain DeepAgents-based trader agent
for sophisticated customer service automation in the precious metals trading business.

Key Components:
- trader_agent.py: Main TraderAgent class with DeepAgent workflow
- sop/: Standard Operating Procedures for various customer service scenarios
- Real database integration with PostgreSQL (no mock data)
- Dynamic SOP discovery and todo list management
- Specialized subagent spawning based on complexity analysis
"""

from .trader_agent import TraderAgent

__all__ = ['TraderAgent']