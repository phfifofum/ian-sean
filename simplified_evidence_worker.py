async def simplified_evidence_collection_worker(state: SimpleInvestigationState) -> Dict[str, Any]:
    """Simplified evidence collection - directly query PostgreSQL for customer profile and transactions"""
    import json
    import os
    import uuid
    from datetime import datetime
    
    logger.info("=" * 60)
    logger.info("🔍 SIMPLIFIED EVIDENCE COLLECTION WORKER")
    logger.info("=" * 60)
    
    customer_id = state.get("customer_id")
    case_id = state.get("case_id")
    investigation_triggers = state.get("investigation_triggers", [])
    
    logger.info(f"📋 Customer ID: {customer_id}")
    logger.info(f"📋 Case ID: {case_id}")
    logger.info(f"📋 Investigation triggers: {investigation_triggers}")
    
    try:
        # Connect directly to PostgreSQL for evidence collection
        import asyncpg
        db_url = os.getenv("DATABASE_URL", "postgresql://saas_user:devpassword@localhost:5432/saas_agents")
        conn = await asyncpg.connect(db_url)
        
        # Convert customer_id to UUID for queries
        customer_uuid = uuid.UUID(customer_id) if isinstance(customer_id, str) else customer_id
        
        # COLLECT CUSTOMER PROFILE EVIDENCE
        logger.info("🔍 Collecting customer profile evidence...")
        customer_query = """
            SELECT customer_number, first_name, last_name, email, phone, 
                   address_line1, city, country, nationality, date_of_birth,
                   customer_type, account_status, account_tier, risk_level, risk_score,
                   identity_verification_status, identity_verification_score,
                   address_verification_status, sanctions_screening_result, pep_screening_result,
                   sanctions_match_found, communication_history, risk_factors,
                   created_at, updated_at
            FROM customers 
            WHERE id = $1
        """
        
        customer_data = await conn.fetchrow(customer_query, customer_uuid)
        
        if not customer_data:
            raise ValueError(f"Customer not found: {customer_id}")
        
        # COLLECT TRANSACTION EVIDENCE (SALES)
        logger.info("🔍 Collecting sales transaction evidence...")
        sales_query = """
            SELECT s.id, s.sale_date, s.total_amount, s.payment_method, s.sale_status,
                   s.quantity, s.spot_price_at_sale, s.premium_amount, s.tax_amount,
                   p.product_name, p.metal_type, p.weight_oz, p.purity,
                   s.created_at, s.updated_at
            FROM sales s
            JOIN products p ON s.product_id = p.id
            WHERE s.customer_id = $1
            ORDER BY s.sale_date DESC
            LIMIT 50
        """
        
        sales_data = await conn.fetch(sales_query, customer_uuid)
        
        # COLLECT PURCHASE EVIDENCE
        logger.info("🔍 Collecting purchase transaction evidence...")
        purchases_query = """
            SELECT id, purchase_date, total_purchase_value, payment_method, purchase_status,
                   metal_type, troy_ounces, spot_price_at_purchase, premium_paid,
                   created_at, updated_at
            FROM purchases
            WHERE customer_id = $1
            ORDER BY purchase_date DESC
            LIMIT 50
        """
        
        purchases_data = await conn.fetch(purchases_query, customer_uuid)
        
        await conn.close()
        
        # PROCESS AND ANALYZE THE EVIDENCE
        logger.info("🔍 Processing collected evidence...")
        
        # Customer Profile Analysis
        profile_evidence = {
            "customer_id": customer_id,
            "customer_number": customer_data['customer_number'],
            "name": f"{customer_data['first_name']} {customer_data['last_name']}",
            "contact": {
                "email": customer_data['email'],
                "phone": customer_data['phone']
            },
            "address": {
                "address": customer_data['address_line1'],
                "city": customer_data['city'],
                "country": customer_data['country'],
                "nationality": customer_data['nationality']
            },
            "verification": {
                "identity_status": customer_data['identity_verification_status'],
                "identity_score": customer_data['identity_verification_score'],
                "address_status": customer_data['address_verification_status']
            },
            "screening": {
                "sanctions_result": customer_data['sanctions_screening_result'],
                "pep_result": customer_data['pep_screening_result'],
                "sanctions_match": customer_data['sanctions_match_found']
            },
            "risk_profile": {
                "risk_level": customer_data['risk_level'],
                "risk_score": customer_data['risk_score'],
                "risk_factors": customer_data['risk_factors']
            },
            "account": {
                "type": customer_data['customer_type'],
                "status": customer_data['account_status'],
                "tier": customer_data['account_tier'],
                "created": customer_data['created_at'].isoformat() if customer_data['created_at'] else None
            }
        }
        
        # Transaction Analysis
        total_sales = len(sales_data)
        total_purchases = len(purchases_data)
        
        sales_volume = sum([float(row['total_amount'] or 0) for row in sales_data])
        purchase_volume = sum([float(row['total_purchase_value'] or 0) for row in purchases_data])
        total_volume = sales_volume + purchase_volume
        
        # Identify unusual patterns
        unusual_patterns = []
        risk_indicators = []
        
        if total_sales + total_purchases > 20:
            unusual_patterns.append(f"High transaction frequency: {total_sales + total_purchases} transactions")
        
        if total_volume > 100000:
            unusual_patterns.append(f"High transaction volume: ${total_volume:,.2f}")
            risk_indicators.append("large_transaction_volume")
        
        if total_volume > 1000000:
            risk_indicators.append("very_high_transaction_volume")
        
        # Payment method analysis
        payment_methods = set()
        for sale in sales_data:
            if sale['payment_method']:
                payment_methods.add(sale['payment_method'])
        for purchase in purchases_data:
            if purchase['payment_method']:
                payment_methods.add(purchase['payment_method'])
        
        if 'crypto' in [pm.lower() for pm in payment_methods]:
            risk_indicators.append("cryptocurrency_payments")
            unusual_patterns.append("Cryptocurrency payment methods detected")
        
        # Recent transaction analysis (last 30 days)
        from datetime import datetime, timedelta
        thirty_days_ago = datetime.now() - timedelta(days=30)
        
        recent_sales = [s for s in sales_data if s['sale_date'] and s['sale_date'] >= thirty_days_ago]
        recent_purchases = [p for p in purchases_data if p['purchase_date'] and p['purchase_date'] >= thirty_days_ago]
        
        # Transaction Evidence Summary
        transaction_evidence = {
            "total_transactions": total_sales + total_purchases,
            "sales_count": total_sales,
            "purchases_count": total_purchases,
            "total_volume": total_volume,
            "sales_volume": sales_volume,
            "purchase_volume": purchase_volume,
            "recent_activity_30d": {
                "sales": len(recent_sales),
                "purchases": len(recent_purchases)
            },
            "payment_methods": list(payment_methods),
            "unusual_patterns": unusual_patterns,
            "risk_indicators": risk_indicators,
            "transaction_details": {
                "recent_sales": [
                    {
                        "date": sale['sale_date'].isoformat() if sale['sale_date'] else None,
                        "amount": float(sale['total_amount'] or 0),
                        "metal_type": sale['metal_type'],
                        "product": sale['product_name'],
                        "payment_method": sale['payment_method']
                    } for sale in sales_data[:10]  # Top 10 recent
                ],
                "recent_purchases": [
                    {
                        "date": purchase['purchase_date'].isoformat() if purchase['purchase_date'] else None,
                        "amount": float(purchase['total_purchase_value'] or 0),
                        "metal_type": purchase['metal_type'],
                        "payment_method": purchase['payment_method']
                    } for purchase in purchases_data[:10]  # Top 10 recent
                ]
            }
        }
        
        # Compile final evidence collection
        evidence_collection = {
            "total_evidence_items": 2,  # Profile + Transactions
            "evidence_types_collected": ["customer_profile", "transaction_history"],
            "collection_timestamp": datetime.now().isoformat(),
            "completion_percentage": 100.0,
            "quality_score": 0.95,  # High quality direct database evidence
            "evidence_summary": {
                "customer_profile": profile_evidence,
                "transaction_evidence": transaction_evidence
            },
            "investigation_assessment": {
                "total_risk_indicators": len(risk_indicators),
                "risk_indicators": risk_indicators,
                "transaction_volume_risk": "high" if total_volume > 500000 else ("medium" if total_volume > 100000 else "low"),
                "activity_level": "high" if total_sales + total_purchases > 15 else ("medium" if total_sales + total_purchases > 5 else "low")
            }
        }
        
        logger.info(f"✅ Evidence collection completed:")
        logger.info(f"   Customer: {profile_evidence['name']}")
        logger.info(f"   Total transactions: {total_sales + total_purchases}")
        logger.info(f"   Total volume: ${total_volume:,.2f}")
        logger.info(f"   Risk indicators: {len(risk_indicators)}")
        logger.info(f"   Unusual patterns: {len(unusual_patterns)}")
        
        return {
            "evidence_collection": evidence_collection,
            "current_stage": "assimilation",
            "messages": [HumanMessage(content=f"Evidence collected: Customer profile and {total_sales + total_purchases} transactions (${total_volume:,.2f} volume)")]
        }
        
    except Exception as e:
        logger.error(f"❌ Evidence collection failed: {e}")
        import traceback
        traceback.print_exc()
        
        # Return error state
        return {
            "evidence_collection": {
                "total_evidence_items": 0,
                "evidence_types_collected": [],
                "collection_timestamp": datetime.now().isoformat(),
                "completion_percentage": 0.0,
                "error": str(e)
            },
            "current_stage": "evidence_collection",
            "messages": [HumanMessage(content=f"Evidence collection failed: {e}")]
        }