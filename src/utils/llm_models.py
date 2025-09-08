"""
Shared LLM Models Configuration

Centralized configuration for all LLM models used across the application.
Uses the latest Claude models available.
"""

import os
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from typing import Optional, List, Any

# Load environment variables
load_dotenv()

# Model Names - Claude 4 Family (Latest 2025)
CLAUDE_4_SONNET = "claude-sonnet-4-20250514"  # Claude 4 Sonnet latest
CLAUDE_4_OPUS = "claude-4-opus-20250514"  # Claude 4 Opus latest  
CLAUDE_4_OPUS_41 = "claude-opus-4-1-20250805"  # Claude 4.1 Opus latest (August 2025)
CLAUDE_4_HAIKU = "claude-4-haiku-20250514"  # Claude 4 Haiku latest

# Default Models
DEFAULT_MODEL = CLAUDE_4_SONNET
FAST_MODEL = CLAUDE_4_HAIKU
PREMIUM_MODEL = CLAUDE_4_OPUS_41  # Use latest Opus 4.1 as premium model

def get_claude_4_sonnet(temperature: float = 0, tools: Optional[List[Any]] = None) -> ChatAnthropic:
    """Get Claude 4 Sonnet model instance"""
    llm = ChatAnthropic(
        model=CLAUDE_4_SONNET,
        temperature=temperature,
        max_tokens=8192
    )
    
    if tools:
        llm = llm.bind_tools(tools)
    
    return llm

def get_claude_4_opus(temperature: float = 0, tools: Optional[List[Any]] = None) -> ChatAnthropic:
    """Get Claude 4.1 Opus model instance (most capable)"""
    llm = ChatAnthropic(
        model=CLAUDE_4_OPUS_41,
        temperature=temperature,
        max_tokens=32000  # Max output tokens for Opus 4.1
    )
    
    if tools:
        llm = llm.bind_tools(tools)
    
    return llm

def get_claude_4_haiku(temperature: float = 0, tools: Optional[List[Any]] = None) -> ChatAnthropic:
    """Get Claude 4 Haiku model instance (fastest)"""
    llm = ChatAnthropic(
        model=CLAUDE_4_HAIKU,
        temperature=temperature,
        max_tokens=8192
    )
    
    if tools:
        llm = llm.bind_tools(tools)
    
    return llm

def get_default_llm(temperature: float = 0, tools: Optional[List[Any]] = None) -> ChatAnthropic:
    """Get default LLM (Claude 4 Sonnet)"""
    return get_claude_4_sonnet(temperature=temperature, tools=tools)

def get_supervisor_llm(tools: Optional[List[Any]] = None) -> ChatAnthropic:
    """Get LLM optimized for supervisor/orchestration tasks"""
    return get_claude_4_sonnet(temperature=0, tools=tools)

def get_worker_llm(temperature: float = 0.1) -> ChatAnthropic:
    """Get LLM optimized for worker/processing tasks"""
    return get_claude_4_sonnet(temperature=temperature)

def get_customer_service_llm() -> ChatAnthropic:
    """Get LLM optimized for professional customer service communications"""
    return ChatAnthropic(
        model=CLAUDE_4_SONNET,
        temperature=0.2,  # Slightly creative but professional
        max_tokens=1500,  # Appropriate length for customer emails
    )

def get_validation_llm() -> ChatAnthropic:
    """Get LLM optimized for SOP compliance validation with deterministic output"""
    return ChatAnthropic(
        model=CLAUDE_4_OPUS_41,  # Use Opus 4.1 for larger context and detailed analysis
        temperature=0.0,  # Deterministic for consistent validation results
        max_tokens=30000,  # Near-max tokens (32K limit) for comprehensive validation
    )

# Model Information
MODEL_INFO = {
    CLAUDE_4_SONNET: {
        "name": "Claude 4 Sonnet",
        "description": "High-performance reasoning and coding with 1M context",
        "context_window": 1000000,  # 1M tokens as of 2025
        "use_cases": ["general", "coding", "reasoning", "supervisor", "large_documents"]
    },
    CLAUDE_4_OPUS_41: {
        "name": "Claude 4.1 Opus", 
        "description": "Most capable model for complex tasks (latest version)",
        "context_window": 200000,
        "use_cases": ["complex_reasoning", "research", "analysis", "premium_content_generation"]
    },
    CLAUDE_4_HAIKU: {
        "name": "Claude 4 Haiku",
        "description": "Fast model for simple tasks",
        "context_window": 200000,
        "use_cases": ["simple_tasks", "classification", "extraction"]
    }
}

def get_model_info(model_name: str) -> dict:
    """Get information about a specific model"""
    return MODEL_INFO.get(model_name, {})

def list_available_models() -> List[str]:
    """List all available model names"""
    return list(MODEL_INFO.keys())