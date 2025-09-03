#!/usr/bin/env python3
"""
Unit Test for Short Form LinkedIn Agent
Tests the short form worker in isolation to debug the Elasticsearch issue
"""

import asyncio
import sys
from pathlib import Path
import traceback
import logging

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_short_form_initialization():
    """Test ShortFormWorker initialization in isolation"""
    print("=" * 80)
    print("🧪 UNIT TEST: Short Form Worker Initialization")
    print("=" * 80)
    
    try:
        # Test 1: Import the worker
        print("📦 Step 1: Importing ShortFormWorker...")
        from agents.news_new.short_form_worker import ShortFormWorker
        print("✅ Import successful")
        
        # Test 2: Create worker instance
        print("📦 Step 2: Creating worker instance...")
        worker = ShortFormWorker()
        print("✅ Worker instance created")
        
        # Test 3: Check initial state
        print("📦 Step 3: Checking initial state...")
        print(f"   es_client: {worker.es_client}")
        print(f"   intelligence_service: {worker.intelligence_service}")
        
        # Test 4: Initialize services
        print("📦 Step 4: Initializing services...")
        await worker.initialize_services()
        print("✅ Services initialized successfully!")
        
        # Test 5: Verify services
        print("📦 Step 5: Verifying services...")
        print(f"   es_client: {type(worker.es_client)}")
        print(f"   intelligence_service: {type(worker.intelligence_service)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        print(f"❌ Exception type: {type(e)}")
        print(f"❌ Full traceback:")
        traceback.print_exc()
        return False

async def test_short_form_generation():
    """Test short form content generation"""
    print("\n" + "=" * 80)
    print("🧪 UNIT TEST: Short Form Content Generation")
    print("=" * 80)
    
    try:
        from agents.news_new.short_form_worker import ShortFormWorker
        
        # Create and initialize worker
        worker = ShortFormWorker()
        await worker.initialize_services()
        
        # Test content generation
        print("📝 Testing content generation...")
        result = await worker.generate_short_content(
            topic="Latest silver price movement trends",
            content_format="linkedin_post",
            word_count=100,
            include_sources=False  # Skip sources to avoid search issues
        )
        
        print("✅ Content generation successful!")
        print(f"📊 Result keys: {list(result.keys())}")
        
        if "short_content" in result:
            content = result["short_content"]
            print(f"📝 Generated content length: {len(content)}")
            print("📋 Content preview:")
            print("-" * 50)
            print(content[:300] + "..." if len(content) > 300 else content)
            
        return True
        
    except Exception as e:
        print(f"❌ Content generation test failed: {e}")
        traceback.print_exc()
        return False

async def test_elasticsearch_direct():
    """Test Elasticsearch connection directly"""
    print("\n" + "=" * 80)
    print("🧪 UNIT TEST: Direct Elasticsearch Connection")
    print("=" * 80)
    
    try:
        print("📦 Testing direct Elasticsearch import...")
        from services.news.elasticsearch_storage import ElasticsearchContentStorage
        print("✅ Direct import successful")
        
        print("📦 Creating Elasticsearch storage...")
        storage = ElasticsearchContentStorage()
        print("✅ Storage instance created")
        
        print("📦 Initializing storage...")
        await storage.initialize()
        print("✅ Storage initialized")
        
        print(f"📊 Storage details:")
        print(f"   Type: {type(storage)}")
        print(f"   Hosts: {storage.hosts}")
        print(f"   Index: {storage.index_name}")
        print(f"   ES client: {storage.es}")
        
        return True
        
    except Exception as e:
        print(f"❌ Direct Elasticsearch test failed: {e}")
        traceback.print_exc()
        return False

async def test_import_paths():
    """Test all import paths used by the short form worker"""
    print("\n" + "=" * 80)
    print("🧪 UNIT TEST: Import Path Analysis")
    print("=" * 80)
    
    try:
        # Test services.base import
        print("📦 Testing services.base import...")
        from services.base import LocalContentStorage
        print(f"✅ LocalContentStorage: {LocalContentStorage}")
        
        # Check base module state
        from services import base
        print(f"   ELASTICSEARCH_AVAILABLE: {base.ELASTICSEARCH_AVAILABLE}")
        
        # Test direct instantiation
        print("📦 Testing direct instantiation...")
        storage = LocalContentStorage()
        print(f"✅ Created: {type(storage)}")
        
        # Test initialization
        print("📦 Testing initialization...")
        await storage.initialize()
        print("✅ Initialization successful")
        
        # Test intelligence service
        print("📦 Testing intelligence service...")
        from services.news.intelligence import LocalIntelligenceService
        intel_service = LocalIntelligenceService()
        print(f"✅ Intelligence service: {type(intel_service)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Import path test failed: {e}")
        traceback.print_exc()
        return False

async def main():
    """Run all unit tests"""
    print("🚀 Starting Short Form LinkedIn Unit Tests")
    print("=" * 80)
    
    # Load environment
    from dotenv import load_dotenv
    load_dotenv()
    
    results = {}
    
    # Run tests
    results["import_paths"] = await test_import_paths()
    results["elasticsearch_direct"] = await test_elasticsearch_direct()
    results["worker_init"] = await test_short_form_initialization()
    results["content_generation"] = await test_short_form_generation()
    
    # Summary
    print("\n" + "=" * 80)
    print("📋 UNIT TEST SUMMARY")
    print("=" * 80)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name.replace('_', ' ').title():20} {status}")
    
    passed_tests = sum(1 for result in results.values() if result)
    total_tests = len(results)
    
    print(f"\n🎯 OVERALL: {passed_tests}/{total_tests} tests passed")
    
    return passed_tests == total_tests

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)