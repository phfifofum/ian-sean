#!/usr/bin/env python3
"""
KYC Flow Test Script
===================

Tests the complete KYC flow:
1. Generate sale data using /api/dev/kyc/generate-sale (with risk level parameter)
2. Create sale using /api/sales/create (triggers KYC monitoring)

Usage:
    python tests/test_kyc_flow.py --risk low
    python tests/test_kyc_flow.py --risk medium  
    python tests/test_kyc_flow.py --risk high
    python tests/test_kyc_flow.py --all  # Test all risk levels
"""

import asyncio
import aiohttp
import json
import logging
import argparse
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class KYCFlowTester:
    """Test the complete KYC flow with different risk levels"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = None
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def check_server_health(self) -> bool:
        """Check if the server is running and healthy"""
        try:
            async with self.session.get(f"{self.base_url}/health") as response:
                if response.status == 200:
                    health_data = await response.json()
                    logger.info(f"✅ Server is healthy")
                    services = health_data.get('services', {})
                    for service, status in services.items():
                        status_emoji = "✅" if status == "healthy" else "❌"
                        logger.info(f"   {status_emoji} {service}: {status}")
                    return True
                else:
                    logger.error(f"❌ Server health check failed: {response.status}")
                    return False
        except Exception as e:
            logger.error(f"❌ Cannot connect to server at {self.base_url}: {e}")
            return False
    
    async def generate_sale_data(self, risk_level: str) -> Optional[Dict[str, Any]]:
        """Step 1: Generate sale data with specified risk level"""
        logger.info(f"📊 Step 1: Generating {risk_level.upper()} risk sale data...")
        
        # Map risk levels to amount ranges for realistic test data
        amount_ranges = {
            "low": "small",      # Small amounts are typically lower risk
            "medium": "medium",  # Medium amounts for medium risk
            "high": "large"      # Large amounts trigger high risk assessments
        }
        
        request_data = {
            "customer_id": f"test_customer_{risk_level}_{int(datetime.now().timestamp())}",
            "sale_type": "standard_sale",
            "risk_profile": risk_level,
            "amount_range": amount_ranges.get(risk_level, "medium"),
            "metal_type": "gold"
        }
        
        try:
            async with self.session.post(
                f"{self.base_url}/api/dev/kyc/generate-sale",
                json=request_data
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    if result.get("success"):
                        sale_data = result["sale_data"]
                        logger.info(f"✅ Generated {risk_level} risk sale:")
                        logger.info(f"   🏷️  Sale Reference: {sale_data.get('sale_reference')}")
                        logger.info(f"   💰 Amount: {sale_data.get('currency', 'USD')}{sale_data.get('total_amount'):,.2f}")
                        logger.info(f"   👤 Customer ID: {sale_data.get('customer_id')}")
                        logger.info(f"   💳 Payment Method: {sale_data.get('payment_method')}")
                        logger.info(f"   📦 Delivery Method: {sale_data.get('delivery_method')}")
                        return sale_data
                    else:
                        logger.error(f"❌ Sale generation failed: {result.get('error')}")
                        return None
                else:
                    error_text = await response.text()
                    logger.error(f"❌ Sale generation request failed: {response.status} - {error_text}")
                    return None
        except Exception as e:
            logger.error(f"❌ Sale generation exception: {e}")
            return None
    
    async def create_sale(self, sale_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Step 2: Create sale and trigger KYC monitoring"""
        logger.info(f"🏪 Step 2: Creating sale and triggering KYC monitoring...")
        logger.info(f"   📋 Processing: {sale_data.get('sale_reference')} for ${sale_data.get('total_amount'):,.2f}")
        
        try:
            async with self.session.post(
                f"{self.base_url}/api/sales/create",
                json=sale_data
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    if result.get("success"):
                        created_sale = result.get("sale", {})
                        kyc_result = result.get("kyc_workflow_result", {})
                        
                        logger.info(f"✅ Sale created successfully:")
                        logger.info(f"   🆔 Sale ID: {created_sale.get('id', 'Unknown')}")
                        logger.info(f"   📅 Created: {created_sale.get('created_at', 'Unknown')}")
                        
                        if kyc_result:
                            self._log_kyc_results(kyc_result)
                        
                        return {
                            "sale": created_sale,
                            "kyc_result": kyc_result
                        }
                    else:
                        logger.error(f"❌ Sale creation failed: {result}")
                        return None
                else:
                    error_text = await response.text()
                    logger.error(f"❌ Sale creation request failed: {response.status} - {error_text}")
                    return None
        except Exception as e:
            logger.error(f"❌ Sale creation exception: {e}")
            return None
    
    def _log_kyc_results(self, kyc_result: Dict[str, Any]):
        """Log KYC workflow results in a readable format"""
        logger.info(f"🛡️  KYC Monitoring Results:")
        
        # Try to extract key information from the KYC result
        if isinstance(kyc_result, dict):
            # Look for final decision information
            final_decision = kyc_result.get('final_decision')
            risk_level = kyc_result.get('risk_level')
            workflow_status = kyc_result.get('workflow_status')
            
            if final_decision:
                decision_emoji = {
                    'approved': '✅',
                    'investigation_required': '🔍',
                    'rejected': '❌',
                    'pending': '⏳'
                }.get(final_decision.lower(), '❓')
                logger.info(f"   {decision_emoji} Final Decision: {final_decision}")
            
            if risk_level:
                risk_emoji = {
                    'low': '🟢',
                    'medium': '🟡', 
                    'high': '🔴'
                }.get(risk_level.lower(), '❓')
                logger.info(f"   {risk_emoji} Risk Level: {risk_level}")
            
            if workflow_status:
                logger.info(f"   ⚙️  Workflow Status: {workflow_status}")
            
            # Look for reasoning or messages
            reasoning = kyc_result.get('decision_reasoning', [])
            if reasoning and isinstance(reasoning, list):
                logger.info(f"   💭 Decision Reasoning:")
                for i, reason in enumerate(reasoning[:3], 1):  # Show first 3 reasons
                    logger.info(f"      {i}. {reason}")
            
            # Check for any messages in the workflow
            messages = kyc_result.get('messages', [])
            if messages:
                logger.info(f"   📨 Workflow included {len(messages)} processing steps")
        else:
            logger.info(f"   ℹ️  KYC workflow was triggered (detailed results available in logs)")
    
    async def test_risk_level(self, risk_level: str) -> Dict[str, Any]:
        """Test a specific risk level"""
        logger.info("=" * 80)
        logger.info(f"🧪 TESTING {risk_level.upper()} RISK TRANSACTION")
        logger.info("=" * 80)
        
        test_result = {
            "risk_level": risk_level,
            "timestamp": datetime.now().isoformat(),
            "success": False,
            "steps": {
                "generate_sale": False,
                "create_sale": False
            },
            "data": {}
        }
        
        # Step 1: Generate sale data
        sale_data = await self.generate_sale_data(risk_level)
        if not sale_data:
            logger.error(f"❌ Failed to generate {risk_level} risk sale data")
            return test_result
        
        test_result["steps"]["generate_sale"] = True
        test_result["data"]["sale_data"] = sale_data
        
        # Step 2: Create sale and trigger KYC
        create_result = await self.create_sale(sale_data)
        if not create_result:
            logger.error(f"❌ Failed to create {risk_level} risk sale")
            return test_result
        
        test_result["steps"]["create_sale"] = True
        test_result["data"]["create_result"] = create_result
        test_result["success"] = True
        
        logger.info(f"✅ {risk_level.upper()} risk transaction test completed successfully")
        return test_result
    
    async def test_all_risk_levels(self) -> Dict[str, Any]:
        """Test all risk levels sequentially"""
        logger.info("🚀 TESTING ALL RISK LEVELS")
        logger.info("=" * 80)
        
        results = {}
        risk_levels = ["low", "medium", "high"]
        
        for risk_level in risk_levels:
            results[risk_level] = await self.test_risk_level(risk_level)
            
            # Add a brief pause between tests
            await asyncio.sleep(2)
        
        # Summary
        logger.info("=" * 80)
        logger.info("📊 TEST SUMMARY")
        logger.info("=" * 80)
        
        for risk_level, result in results.items():
            status = "✅ PASSED" if result["success"] else "❌ FAILED"
            logger.info(f"{risk_level.upper()}: {status}")
            
            if result["success"]:
                sale_data = result["data"].get("sale_data", {})
                amount = sale_data.get("total_amount", 0)
                payment_method = sale_data.get("payment_method", "unknown")
                logger.info(f"   💰 Amount: ${amount:,.2f}")
                logger.info(f"   💳 Payment: {payment_method}")
        
        overall_success = all(result["success"] for result in results.values())
        overall_status = "✅ ALL TESTS PASSED" if overall_success else "❌ SOME TESTS FAILED"
        logger.info(f"\n{overall_status}")
        
        return {
            "overall_success": overall_success,
            "results": results,
            "summary": {
                "total_tests": len(risk_levels),
                "passed": sum(1 for r in results.values() if r["success"]),
                "failed": sum(1 for r in results.values() if not r["success"])
            }
        }

async def main():
    """Main test runner"""
    parser = argparse.ArgumentParser(description="Test KYC Flow with different risk levels")
    parser.add_argument(
        "--risk", 
        choices=["low", "medium", "high"], 
        help="Test specific risk level"
    )
    parser.add_argument(
        "--all", 
        action="store_true", 
        help="Test all risk levels"
    )
    parser.add_argument(
        "--url", 
        default="http://localhost:8000", 
        help="Base URL for the API server (default: http://localhost:8000)"
    )
    parser.add_argument(
        "--output", 
        help="Save test results to JSON file"
    )
    
    args = parser.parse_args()
    
    if not args.risk and not args.all:
        parser.error("Must specify either --risk or --all")
    
    async with KYCFlowTester(base_url=args.url) as tester:
        # Check server health first
        if not await tester.check_server_health():
            logger.error("❌ Server is not healthy - aborting tests")
            return
        
        # Run tests
        if args.all:
            results = await tester.test_all_risk_levels()
        else:
            results = await tester.test_risk_level(args.risk)
        
        # Save results if requested
        if args.output:
            output_path = Path(args.output)
            with open(output_path, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            logger.info(f"📄 Test results saved to {output_path}")

if __name__ == "__main__":
    asyncio.run(main())