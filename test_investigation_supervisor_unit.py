#!/usr/bin/env python3
"""
Investigation Supervisor Unit Test
=================================

Tests the investigation supervisor workflow components in isolation.
"""

import asyncio
import sys
import uuid
from datetime import datetime
sys.path.append('/Users/ian/s2s-agent/saas-agents/src')

async def test_investigation_supervisor_unit():
    """Unit test the investigation supervisor components"""
    
    print("🧪 INVESTIGATION SUPERVISOR UNIT TEST")
    print("=" * 50)
    
    # Test 1: Customer Transaction History Detection
    print("\n🔍 Test 1: Transaction History Detection")
    print("-" * 30)
    
    try:
        from agents.kyc.kyc_investigation_supervisor import supervisor_node
        from services.kyc.kyc_database_service import KYCDatabaseService
        import os
        
        # Test customer with known transactions
        test_customer_id = "3523a806-bc2c-44eb-b02c-653cb6ef3e77"  # Customer with 8+ transactions
        
        # Create minimal state for testing
        test_state = {
            "customer_id": test_customer_id,
            "customer_data": {
                "id": str(uuid.uuid4()),
                "customer_id": test_customer_id,
                "sale_reference": "TEST-12345",
                "first_name": "Test",
                "last_name": "Customer"
            },
            "investigation_triggers": ["high_amount_transaction"],
            "current_stage": "case_initialization",
            "messages": []
        }
        
        print(f"📋 Testing customer: {test_customer_id}")
        
        # Test transaction history detection directly
        db_service = KYCDatabaseService(
            postgres_dsn=os.getenv('POSTGRES_URL', "postgresql://saas_user:devpassword@localhost:5432/saas_agents"),
            elasticsearch_url=os.getenv('ELASTICSEARCH_URL', "http://localhost:9200"),
            neo4j_uri=os.getenv('NEO4J_URI', "bolt://localhost:7687"),
            neo4j_user=os.getenv('NEO4J_USER', "neo4j"),
            neo4j_password=os.getenv('NEO4J_PASSWORD', "devpassword")
        )
        await db_service.initialize()
        
        customer_uuid = uuid.UUID(test_customer_id)
        async with db_service.get_postgres_connection() as conn:
            sales_count = await conn.fetchval(
                "SELECT COUNT(*) FROM sales WHERE customer_id = $1",
                customer_uuid
            )
        
        await db_service.close()
        
        print(f"✅ Direct DB Query - Sales Count: {sales_count}")
        
        # Test 2: Supervisor Node Processing
        print("\n🔍 Test 2: Supervisor Node Processing")
        print("-" * 30)
        
        # This will test the full supervisor logic
        result = await supervisor_node(test_state)
        
        print(f"✅ Supervisor Result Keys: {list(result.keys())}")
        print(f"📊 Investigation Status: {result.get('investigation_supervisor_task_status', 'unknown')}")
        
        if 'messages' in result and result['messages']:
            last_message = result['messages'][-1]
            if hasattr(last_message, 'content'):
                print(f"📨 Last Message: {last_message.content[:100]}...")
        
        print("\n✅ INVESTIGATION SUPERVISOR UNIT TEST COMPLETED")
        
    except Exception as e:
        print(f"❌ Unit test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_investigation_supervisor_unit())