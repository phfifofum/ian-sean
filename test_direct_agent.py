#!/usr/bin/env python3
"""
Test TraderAgent directly without FastAPI
"""

import asyncio
import sys
import os

# Add the src directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from agents.trader.trader_agent import TraderAgent

async def test_direct():
    print('🧪 TESTING DIRECT TRADER AGENT INVOCATION')
    print('=' * 60)
    
    # Create agent
    agent = TraderAgent()
    print('✅ TraderAgent created')
    
    # Test message
    test_messages = [{
        'role': 'user', 
        'content': '''Customer ID: 1756896993
Trigger Type: operational_inquiry
Context: {"trigger_type": "operational_inquiry", "priority": "standard"}

Customer Inquiry:
Emma Thompson needs order status update for her gold orders. Please send her an email.

Please process this customer service request.'''
    }]
    
    print('🚀 Invoking agent directly...')
    result = agent.invoke({'messages': test_messages})
    
    print(f'📊 Result type: {type(result)}')
    print(f'📊 Result keys: {list(result.keys()) if hasattr(result, "keys") else "Not a dict"}')
    
    if hasattr(result, 'get') and result.get('files'):
        files = result['files']
        print(f'📁 FILES FOUND: {len(files)} files')
        for filename, content in files.items():
            print(f'📄 {filename}: {len(content)} characters')
            print(f'📄 Content preview: {content[:200]}...')
    else:
        print('❌ NO FILES FOUND IN RESULT')
    
    return result

if __name__ == "__main__":
    # Run test
    result = asyncio.run(test_direct())