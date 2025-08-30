#!/usr/bin/env python3
"""
Generate Test Transactions Script
=================================

Simple script that generates low, medium, and high risk transactions 
using the /api/dev/kyc/generate-sale endpoint and returns the data.

Usage:
    python tests/generate_test_transactions.py --risk low
    python tests/generate_test_transactions.py --risk medium
    python tests/generate_test_transactions.py --risk high
    python tests/generate_test_transactions.py --all
    python tests/generate_test_transactions.py --count 5 --risk high  # Generate 5 high risk transactions
"""

import asyncio
import aiohttp
import json
import argparse
from datetime import datetime
from typing import Dict, Any, List
from pathlib import Path

class TransactionGenerator:
    """Generate test transactions with different risk levels"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def generate_transaction(self, risk_level: str, index: int = 1) -> Dict[str, Any]:
        """Generate a single transaction with specified risk level"""
        
        # Map risk levels to appropriate amount ranges
        amount_ranges = {
            "low": "small",      # $1,000 - $5,000
            "medium": "medium",  # $15,000 - $50,000
            "high": "large"      # $500,000 - $2,000,000 (EXTREME)
        }
        
        request_data = {
            "customer_id": f"test_customer_{risk_level}_{int(datetime.now().timestamp())}_{index}",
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
                        return {
                            "success": True,
                            "risk_level": risk_level,
                            "transaction_data": result["sale_data"],
                            "metadata": result.get("metadata", {}),
                            "generated_at": datetime.now().isoformat()
                        }
                    else:
                        return {
                            "success": False,
                            "risk_level": risk_level,
                            "error": result.get("error", "Unknown error"),
                            "generated_at": datetime.now().isoformat()
                        }
                else:
                    error_text = await response.text()
                    return {
                        "success": False,
                        "risk_level": risk_level,
                        "error": f"HTTP {response.status}: {error_text}",
                        "generated_at": datetime.now().isoformat()
                    }
        except Exception as e:
            return {
                "success": False,
                "risk_level": risk_level,
                "error": str(e),
                "generated_at": datetime.now().isoformat()
            }
    
    async def generate_multiple(self, risk_level: str, count: int) -> List[Dict[str, Any]]:
        """Generate multiple transactions of the same risk level"""
        tasks = [self.generate_transaction(risk_level, i+1) for i in range(count)]
        results = await asyncio.gather(*tasks)
        return results
    
    async def generate_all_risk_levels(self, count_each: int = 1) -> Dict[str, List[Dict[str, Any]]]:
        """Generate transactions for all risk levels"""
        risk_levels = ["low", "medium", "high"]
        all_results = {}
        
        for risk_level in risk_levels:
            print(f"Generating {count_each} {risk_level} risk transaction{'s' if count_each > 1 else ''}...")
            results = await self.generate_multiple(risk_level, count_each)
            all_results[risk_level] = results
            
            # Show summary for each risk level
            successful = [r for r in results if r["success"]]
            if successful:
                amounts = [r["transaction_data"]["total_amount"] for r in successful]
                avg_amount = sum(amounts) / len(amounts)
                print(f"✅ {risk_level.upper()}: {len(successful)}/{count_each} successful")
                print(f"   💰 Average amount: ${avg_amount:,.2f}")
                if successful:
                    sample = successful[0]["transaction_data"]
                    print(f"   📋 Sample: {sample['sale_reference']} - ${sample['total_amount']:,.2f}")
            else:
                print(f"❌ {risk_level.upper()}: 0/{count_each} successful")
            
            print()
        
        return all_results

def print_transaction_summary(transaction: Dict[str, Any]):
    """Print a formatted summary of a transaction"""
    if transaction["success"]:
        data = transaction["transaction_data"]
        print(f"✅ {transaction['risk_level'].upper()} Risk Transaction:")
        print(f"   🏷️  Reference: {data['sale_reference']}")
        print(f"   💰 Amount: {data['currency']}{data['total_amount']:,.2f}")
        print(f"   👤 Customer: {data['customer_id']}")
        print(f"   💳 Payment: {data['payment_method']}")
        print(f"   📦 Delivery: {data['delivery_method']}")
        print(f"   📅 Date: {data['sale_date']}")
        
        # Show risk indicators
        if data.get('aml_check_required'):
            print(f"   🛡️  AML Check Required: {data['aml_check_required']}")
        if data.get('large_transaction_reported'):
            print(f"   📊 Large Transaction Reported: {data['large_transaction_reported']}")
        
        print()
    else:
        print(f"❌ {transaction['risk_level'].upper()} Risk Transaction FAILED:")
        print(f"   Error: {transaction['error']}")
        print()

async def main():
    parser = argparse.ArgumentParser(description="Generate test transactions with different risk levels")
    parser.add_argument(
        "--risk", 
        choices=["low", "medium", "high"], 
        help="Generate transaction with specific risk level"
    )
    parser.add_argument(
        "--all", 
        action="store_true", 
        help="Generate transactions for all risk levels"
    )
    parser.add_argument(
        "--count", 
        type=int, 
        default=1, 
        help="Number of transactions to generate per risk level (default: 1)"
    )
    parser.add_argument(
        "--url", 
        default="http://localhost:8000", 
        help="Base URL for the API server (default: http://localhost:8000)"
    )
    parser.add_argument(
        "--output", 
        help="Save results to JSON file"
    )
    parser.add_argument(
        "--quiet", 
        action="store_true", 
        help="Only output JSON results, no formatting"
    )
    
    args = parser.parse_args()
    
    if not args.risk and not args.all:
        parser.error("Must specify either --risk or --all")
    
    async with TransactionGenerator(base_url=args.url) as generator:
        if args.all:
            results = await generator.generate_all_risk_levels(args.count)
            
            if not args.quiet:
                print("=" * 60)
                print("GENERATED TRANSACTIONS SUMMARY")
                print("=" * 60)
                
                for risk_level, transactions in results.items():
                    print(f"\n{risk_level.upper()} RISK TRANSACTIONS ({len(transactions)}):")
                    print("-" * 40)
                    for transaction in transactions:
                        print_transaction_summary(transaction)
            
        else:
            # Generate single risk level
            if not args.quiet:
                print(f"Generating {args.count} {args.risk} risk transaction{'s' if args.count > 1 else ''}...")
                print()
            
            transactions = await generator.generate_multiple(args.risk, args.count)
            results = {args.risk: transactions}
            
            if not args.quiet:
                for transaction in transactions:
                    print_transaction_summary(transaction)
        
        # Output results
        if args.quiet:
            # Just output JSON
            print(json.dumps(results, indent=2, default=str))
        elif args.output:
            # Save to file
            output_path = Path(args.output)
            with open(output_path, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            print(f"📄 Results saved to {output_path}")
        else:
            # Show JSON summary
            print("=" * 60)
            print("JSON OUTPUT")
            print("=" * 60)
            print(json.dumps(results, indent=2, default=str))

if __name__ == "__main__":
    asyncio.run(main())