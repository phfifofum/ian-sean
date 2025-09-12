#!/usr/bin/env python3
"""
Debug DeepAgents file system and email saving
"""

import asyncio
import sys
import os

# Add the src directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

async def debug_deepagents_files():
    """Debug DeepAgents file system behavior"""
    print("🔧 DEBUGGING DEEPAGENTS FILE SYSTEM")
    print("=" * 60)
    
    try:
        # Import the trader agent
        from agents.trader.trader_agent import TraderAgent
        
        print("✅ Successfully imported TraderAgent")
        
        # Create the agent
        agent = TraderAgent()
        print("✅ TraderAgent created")
        
        # Create a simple test message that should trigger file saving
        test_messages = [
            {
                "role": "user", 
                "content": """
Customer ID: 1756896993
Trigger Type: order_inquiry
Context: {"trigger_type": "operational_inquiry", "priority": "standard"}

Customer Inquiry:
Emma Thompson is asking about her order status. Please process this and make sure to save any emails to the file system.

Test: Please use write_file to save a test file called "test.txt" with content "Hello World"
                """.strip()
            }
        ]
        
        print("📤 Invoking agent with test message...")
        print(f"📝 Message content: {test_messages[0]['content'][:200]}...")
        
        # Invoke the agent
        result = agent.invoke({"messages": test_messages})
        
        print("\n🔍 ANALYZING RESULT:")
        print("-" * 40)
        print(f"Result type: {type(result)}")
        print(f"Result keys: {list(result.keys()) if hasattr(result, 'keys') else 'Not a dict'}")
        
        # Check for files
        if 'files' in result:
            files = result['files']
            print(f"\n📁 FILES FOUND: {len(files)} files")
            for filename, content in files.items():
                print(f"📄 {filename}: {len(content)} characters")
                print(f"   Content preview: {content[:100]}...")
        else:
            print("\n❌ NO FILES FOUND IN RESULT")
            
        # Check messages
        if 'messages' in result:
            messages = result['messages']
            print(f"\n💬 MESSAGES: {len(messages)} messages")
            for i, msg in enumerate(messages):
                if hasattr(msg, 'content'):
                    content = msg.content
                    print(f"📝 Message {i+1}: {type(content)} - {len(str(content))} chars")
                    if 'write_file' in str(content).lower():
                        print("   ✅ Contains write_file reference")
                    if 'test.txt' in str(content).lower():
                        print("   ✅ Contains test.txt reference")
        else:
            print("\n❌ NO MESSAGES FOUND IN RESULT")
            
        # Print complete result structure for debugging
        print(f"\n🔍 COMPLETE RESULT STRUCTURE:")
        print(f"Result: {result}")
        
        return result
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        return None

async def test_simple_deepagents():
    """Test basic DeepAgents functionality"""
    print("\n🧪 TESTING BASIC DEEPAGENTS")
    print("=" * 60)
    
    try:
        # Test with minimal DeepAgent
        from deepagents import create_deep_agent
        
        # Create minimal agent with just file tools
        simple_agent = create_deep_agent(
            tools=[],
            instructions="""
You are a test agent. When given any input:
1. Use write_file to create "simple_test.txt" with content "This is a test file"
2. Use write_file to create "email_test.json" with content: {"test": "email data"}
3. Always use write_file for both files
            """,
            builtin_tools=["write_file", "read_file", "ls"]
        )
        
        print("✅ Created simple DeepAgent with file tools")
        
        # Test invocation
        result = simple_agent.invoke({
            "messages": [{"role": "user", "content": "Please create the test files as instructed"}]
        })
        
        print(f"📤 Simple agent result type: {type(result)}")
        print(f"📤 Simple agent keys: {list(result.keys()) if hasattr(result, 'keys') else 'Not a dict'}")
        
        if 'files' in result:
            files = result['files']
            print(f"📁 Simple agent files: {list(files.keys())}")
            for filename, content in files.items():
                print(f"📄 {filename}: {content}")
        else:
            print("❌ Simple agent: No files found")
            
        return result
        
    except Exception as e:
        print(f"❌ Simple agent test failed: {e}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        return None

async def main():
    """Run all debugging tests"""
    
    # Test 1: Debug the actual trader agent
    print("🔧 TEST 1: Debug TraderAgent file system")
    trader_result = await debug_deepagents_files()
    
    # Test 2: Test basic DeepAgents file functionality
    print("\n🔧 TEST 2: Test basic DeepAgents files")  
    simple_result = await test_simple_deepagents()
    
    # Summary
    print("\n📊 DEBUG SUMMARY")
    print("=" * 60)
    
    if trader_result and 'files' in trader_result and len(trader_result['files']) > 0:
        print("✅ TraderAgent: Files working")
    else:
        print("❌ TraderAgent: No files created")
        
    if simple_result and 'files' in simple_result and len(simple_result['files']) > 0:
        print("✅ Simple DeepAgent: Files working") 
    else:
        print("❌ Simple DeepAgent: No files created")
        
    # Specific debugging recommendations
    print("\n🔍 DEBUG RECOMMENDATIONS:")
    
    if not trader_result or 'files' not in trader_result or len(trader_result.get('files', {})) == 0:
        print("1. ❌ TraderAgent is not saving files - check agent instructions")
        print("2. ❌ Agent may not be calling write_file tool")
        print("3. ❌ Agent instructions may need to be more explicit")
        
    if not simple_result or 'files' not in simple_result or len(simple_result.get('files', {})) == 0:
        print("4. ❌ Basic DeepAgents file system not working")
        print("5. ❌ May be a DeepAgents library issue")
        
    return {
        'trader_files': trader_result.get('files', {}) if trader_result else {},
        'simple_files': simple_result.get('files', {}) if simple_result else {}
    }

if __name__ == "__main__":
    # Run debug tests
    asyncio.run(main())