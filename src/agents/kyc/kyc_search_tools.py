"""
KYC Search Tools - Shared search utilities for KYC agents
"""

import logging
import json
from typing import Dict, Any, List
from langchain_core.tools import tool

logger = logging.getLogger(__name__)

@tool
async def search_compliance_policies_expanded(
    query: str, 
    customer_type: str = "individual",
    jurisdiction: str = "GBR",
    num_queries: int = 5
) -> str:  # Return string for proper ToolMessage handling
    """Search AML/KYC policies using KYC-specific query expansion and map-reduce for comprehensive results"""
    try:
        from utils.elastic_and_neo_search import ElasticAndNeoSearch
        
        logger.info("=" * 60)
        logger.info("🤖 LLM-EXPANDED KYC POLICY SEARCH STARTING")
        logger.info(f"🔍 Base query: {query}")
        logger.info(f"🔍 Customer type: {customer_type}")
        logger.info(f"🔍 Jurisdiction: {jurisdiction}")
        logger.info(f"🔍 Query expansion count: {num_queries}")
        
        # Initialize unified search utility with KYC-specific configuration
        search_util = ElasticAndNeoSearch(
            elasticsearch_index="kyc_knowledge_base",
            neo4j_domain_config={
                'name': 'kyc_compliance',
                'entity_types': ['policy', 'regulation', 'requirement'],
                'relationship_types': ['APPLIES_TO', 'REQUIRES', 'REFERENCES']
            }
        )
        
        # Initialize KYC-specific query expander
        from .kyc_query_expander import KYCQueryExpander
        kyc_expander = KYCQueryExpander()
        
        # Use LLM-expanded search with INJECTED KYC expander
        search_results = await search_util.llm_expanded_search(
            base_query=query,
            query_expander=kyc_expander,  # INJECT KYC domain expander
            agent_type="kyc",
            num_queries=num_queries,
            limit_per_query=3,
            total_limit=15,
            search_mode="match"
        )
        
        logger.info(f"🔍 LLM-expanded search returned: {search_results.get('success', False)}")
        
        if search_results.get('success', False):
            articles = search_results.get('final_total_results', [])
            stats = search_results.get('map_reduce_stats', {})
            
            logger.info(f"🔍 Map-reduce stats: {stats.get('successful_queries', 0)}/{stats.get('total_queries', 0)} queries successful")
            logger.info(f"🔍 Total unique results: {len(articles)}")
            logger.info(f"🔍 Duplicates removed: {stats.get('duplicates_removed', 0)}")
            
            # Process articles into policy results
            policy_documents = []
            for article in articles:
                policy_documents.append({
                    "title": article.get('title', 'Untitled Policy'),
                    "content_excerpt": article.get('content', '')[:1000] + ("..." if len(article.get('content', '')) > 1000 else ""),
                    "source": article.get('source', 'Internal Policy'),
                    "relevance_score": article.get('_score', 0),
                    "search_type": article.get('match_type_label', 'Standard')
                })
            
            # Create comprehensive response
            response_data = {
                "success": True,
                "query": query,
                "expansion_stats": stats,
                "found_policies": len(policy_documents),
                "policies": policy_documents,
                "customer_context": {
                    "customer_type": customer_type,
                    "jurisdiction": jurisdiction
                },
                "search_summary": f"LLM-expanded search found {len(policy_documents)} relevant policies using {stats.get('successful_queries', 0)} targeted queries"
            }
            
            logger.info(f"🔍 Successfully processed {len(policy_documents)} policy documents")
            logger.info("🤖 LLM-EXPANDED KYC POLICY SEARCH COMPLETED")
            logger.info("=" * 60)
            
            return json.dumps(response_data)
            
        else:
            error_response = {
                "success": False,
                "error": search_results.get('error', 'Search failed'),
                "query": query,
                "found_policies": 0,
                "policies": [],
                "suggestion": "Try a broader search term or check system status"
            }
            
            logger.error(f"❌ LLM-expanded search failed: {error_response['error']}")
            return json.dumps(error_response)
            
    except Exception as e:
        error_response = {
            "success": False,
            "error": str(e),
            "query": query,
            "found_policies": 0,
            "policies": [],
            "suggestion": "Check system configuration and try again"
        }
        
        logger.error(f"❌ KYC policy search failed: {e}")
        return json.dumps(error_response)

@tool
async def search_compliance_policies(
    query: str, 
    customer_type: str = "individual",
    jurisdiction: str = "GBR"
) -> str:  # Return string for proper ToolMessage handling
    """Search AML/KYC policies and regulations for compliance guidance using unified search utility (legacy single query)"""
    try:
        from utils.elastic_and_neo_search import ElasticAndNeoSearch
        
        # Keep queries simple for better Elasticsearch matching - minimal enhancement
        compliance_query = query  # Use original query for best full-text search results
        
        logger.info("=" * 60)
        logger.info("🔍 POLICY SEARCH STARTING (Using Unified Search Utility)")
        logger.info(f"🔍 Original query: {query}")
        logger.info(f"🔍 Customer type: {customer_type}")
        logger.info(f"🔍 Jurisdiction: {jurisdiction}")
        logger.info(f"🔍 Enhanced query: {compliance_query}")
        
        # Initialize unified search utility with KYC-specific configuration
        search_util = ElasticAndNeoSearch(
            elasticsearch_index="kyc_knowledge_base",
            neo4j_domain_config={
                'name': 'kyc_compliance',
                'entity_types': ['policy', 'regulation', 'requirement'],
                'relationship_types': ['APPLIES_TO', 'REQUIRES', 'REFERENCES']
            }
        )
        
        # Perform search using unified utility with match query for full-text policy search
        search_results = await search_util.db_search(
            query=compliance_query,
            agent_type="kyc",
            limit=5,
            search_mode="match",  # Use match query for full-text search of policy documents
            sort_by="relevance"
        )
        
        logger.info(f"🔍 Unified search returned: {search_results.get('success', False)}")
        logger.info(f"🔍 Total results found: {len(search_results.get('final_total_results', []))}")
        logger.info(f"🔍 DEBUG: Full search_results keys: {list(search_results.keys())}")
        logger.info(f"🔍 DEBUG: search_results success: {search_results.get('success')}")
        logger.info(f"🔍 DEBUG: final_total_results type: {type(search_results.get('final_total_results'))}")
        logger.info(f"🔍 DEBUG: final_total_results content: {search_results.get('final_total_results', 'NOT_FOUND')}")
        
        if search_results.get('success') and search_results.get('final_total_results'):
            articles = search_results['final_total_results']
            policies = []
            
            logger.info("🔍 PROCESSING UNIFIED SEARCH RESULTS:")
            for i, article in enumerate(articles):
                logger.info(f"🔍 Article #{i+1}:")
                logger.info(f"   📋 Title: {article.get('title', 'No title')}")
                logger.info(f"   📊 Score: {article.get('relevance_score', 0)}")
                logger.info(f"   🏷️ Source: {article.get('source', 'No source')}")
                logger.info(f"   📝 Content preview: {str(article.get('content', ''))[:100]}...")
                
                policy = {
                    "title": article.get("title", "Unknown Policy"),
                    "content_excerpt": article.get('summary', article.get('content', '')[:300]),
                    "source": article.get("source", "Internal Policy"),
                    "relevance_score": article.get('relevance_score', 0),
                    "full_content_preview": str(article.get('content', ''))[:500],
                    "document_type": article.get("document_type", "policy"),
                    "category": article.get("category", "compliance"),
                    "url": article.get("url", ""),
                    "published_date": article.get("published_date", ""),
                    "topics": article.get("topics", []),
                    "discovery_method": article.get("discovery_method", "elasticsearch")
                }
                policies.append(policy)
            
            policy_summary = {
                "success": True,
                "found_policies": len(policies),
                "policies": policies,
                "search_summary": f"Found {len(policies)} compliance policies for query: {query}",
                "search_metadata": {
                    "query_enhanced": compliance_query,
                    "customer_type": customer_type,
                    "jurisdiction": jurisdiction,
                    "search_timestamp": search_results.get('search_timestamp', ''),
                    "total_elasticsearch_results": len(search_results.get('elasticsearch_results', [])),
                    "total_graph_results": len(search_results.get('graph_results', []))
                }
            }
            
            logger.info(f"🔍 Successfully processed {len(policies)} policy documents")
            logger.info("🔍 POLICY SEARCH COMPLETED SUCCESSFULLY")
            logger.info("=" * 60)
            
            return json.dumps(policy_summary)
            
        else:
            logger.warning(f"🔍 No policies found for query: {query}")
            logger.info("🔍 POLICY SEARCH COMPLETED (No Results)")
            logger.info("=" * 60)
            
            no_results = {
                "success": False,
                "found_policies": 0,
                "policies": [],
                "search_summary": f"No compliance policies found for query: {query}",
                "search_metadata": {
                    "query_enhanced": compliance_query,
                    "customer_type": customer_type,
                    "jurisdiction": jurisdiction
                }
            }
            
            return json.dumps(no_results)
        
    except Exception as e:
        logger.error(f"❌ Policy search failed: {e}")
        logger.info("🔍 POLICY SEARCH FAILED")
        logger.info("=" * 60)
        
        error_result = {
            "success": False,
            "found_policies": 0,
            "policies": [],
            "error": str(e),
            "search_summary": f"Policy search failed for query: {query}"
        }
        
        return json.dumps(error_result)

@tool
async def search_investigation_evidence(
    customer_id: str,
    evidence_type: str,
    investigation_triggers: List[str] = None,
    search_criteria: Dict[str, Any] = None
) -> str:
    """Search for actual investigation evidence - customer data, transactions, communications, etc."""
    try:
        logger.info("=" * 60)
        logger.info("🔍 INVESTIGATION EVIDENCE SEARCH STARTING")
        logger.info(f"🔍 Customer ID: {customer_id}")
        logger.info(f"🔍 Evidence type: {evidence_type}")
        logger.info(f"🔍 Investigation triggers: {investigation_triggers}")
        
        # Connect to actual PostgreSQL database for real investigation evidence
        import asyncpg
        import os
        
        # Database connection
        db_url = os.getenv("DATABASE_URL", "postgresql://saas_user:devpassword@localhost:5432/saas_agents")
        
        try:
            conn = await asyncpg.connect(db_url)
        except Exception as db_error:
            logger.error(f"Could not connect to database: {db_error}")
            raise Exception(f"Database connection failed: {db_error}")
        
        investigation_evidence = {}
        
        if evidence_type == "transaction_evidence":
                # Query actual sales and purchases tables
                sales_query = """
                    SELECT s.sale_date, s.total_amount, s.payment_method, s.sale_status,
                           p.product_name, p.metal_type, s.quantity, s.spot_price_at_sale
                    FROM sales s
                    JOIN products p ON s.product_id = p.id
                    WHERE s.customer_id = (SELECT id FROM customers WHERE customer_number = $1 OR id::text = $1)
                    ORDER BY s.sale_date DESC
                    LIMIT 50
                """
                
                purchases_query = """
                    SELECT p.purchase_date, p.total_purchase_value, p.payment_method, p.purchase_status,
                           p.metal_type, p.troy_ounces, p.spot_price_at_purchase
                    FROM purchases p
                    WHERE p.customer_id = (SELECT id FROM customers WHERE customer_number = $1 OR id::text = $1)
                    ORDER BY p.purchase_date DESC
                    LIMIT 50
                """
                
                sales_data = await conn.fetch(sales_query, customer_id)
                purchases_data = await conn.fetch(purchases_query, customer_id)
                
                # Calculate transaction summary
                total_transactions = len(sales_data) + len(purchases_data)
                total_volume = sum([float(row['total_amount'] or 0) for row in sales_data]) + \
                              sum([float(row['total_purchase_value'] or 0) for row in purchases_data])
                
                # Analyze for unusual patterns
                unusual_patterns = []
                risk_indicators = []
                
                if total_transactions > 20:
                    unusual_patterns.append(f"High transaction velocity: {total_transactions} transactions")
                if total_volume > 100000:
                    unusual_patterns.append(f"Large transaction volume: ${total_volume:,.2f}")
                
                # Build transaction details
                transaction_details = []
                for sale in sales_data[:10]:  # Top 10 recent transactions
                    transaction_details.append({
                        "date": sale['sale_date'].isoformat() if sale['sale_date'] else None,
                        "type": "sale",
                        "amount": float(sale['total_amount'] or 0),
                        "metal_type": sale['metal_type'],
                        "payment_method": sale['payment_method'],
                        "status": sale['sale_status']
                    })
                
                for purchase in purchases_data[:10]:
                    transaction_details.append({
                        "date": purchase['purchase_date'].isoformat() if purchase['purchase_date'] else None,
                        "type": "purchase", 
                        "amount": float(purchase['total_purchase_value'] or 0),
                        "metal_type": purchase['metal_type'],
                        "payment_method": purchase['payment_method'],
                        "status": purchase['purchase_status']
                    })
                
                investigation_evidence = {
                    "evidence_type": "transaction_evidence",
                    "customer_id": customer_id,
                    "transaction_summary": {
                        "total_transactions_30d": total_transactions,
                        "total_volume_30d": total_volume,
                        "unusual_patterns": unusual_patterns,
                        "risk_indicators": risk_indicators
                    },
                    "transaction_details": sorted(transaction_details, key=lambda x: x['date'] or '', reverse=True)
                }
            
        elif evidence_type == "customer_communication_evidence":
            # Query communication history from customer record
            comm_query = """
                SELECT communication_history
                FROM customers 
                WHERE customer_number = $1 OR id::text = $1
            """
            
            comm_data = await conn.fetchrow(comm_query, customer_id)
            communication_history = []
            
            # Parse JSON communication history if it exists
            if comm_data and comm_data['communication_history']:
                try:
                    communication_history = json.loads(comm_data['communication_history'])
                    if not isinstance(communication_history, list):
                        communication_history = []
                except (json.JSONDecodeError, TypeError):
                    communication_history = []
            
            # Analyze communications for suspicious indicators
            suspicious_indicators = []
            key_communications = []
            
            for comm in communication_history:
                if isinstance(comm, dict) and comm.get('risk_indicator'):
                    suspicious_indicators.append(comm.get('summary', 'Unknown communication issue'))
                    key_communications.append({
                        "date": comm.get('date'),
                        "type": comm.get('type'),
                        "summary": comm.get('summary'),
                        "risk_indicator": comm.get('risk_indicator')
                    })
            
            investigation_evidence = {
                "evidence_type": "customer_communication_evidence",
                "customer_id": customer_id,
                "communication_analysis": {
                    "total_interactions": len(communication_history),
                    "suspicious_indicators": suspicious_indicators,
                    "key_communications": key_communications
                }
            }
            
        elif evidence_type == "document_evidence":
            # Query document verification data from customer record
            doc_query = """
                SELECT identity_verification_status, identity_verification_score,
                       address_verification_status, identity_documents, address_documents,
                       document_verification_status, missing_documents
                FROM customers 
                WHERE customer_number = $1 OR id::text = $1
            """
            
            doc_data = await conn.fetchrow(doc_query, customer_id)
            
            # Analyze document verification status
            suspicious_findings = []
            verification_scores = {}
            verification_status = "VERIFIED"
            
            if doc_data:
                identity_score = doc_data['identity_verification_score'] or 0
                verification_scores['identity_document'] = identity_score
                
                if identity_score < 70:
                    suspicious_findings.append("Identity verification score below threshold")
                    verification_status = "PARTIAL_FAILURE"
                
                if doc_data['address_verification_status'] != 'verified':
                    suspicious_findings.append("Address verification incomplete or failed")
                    verification_status = "PARTIAL_FAILURE"
                
                missing_docs = doc_data['missing_documents'] or []
                if missing_docs:
                    suspicious_findings.append(f"Missing documents: {', '.join([str(doc) for doc in missing_docs])}")
            
            investigation_evidence = {
                "evidence_type": "document_evidence", 
                "customer_id": customer_id,
                "document_analysis": {
                    "verification_status": verification_status,
                    "suspicious_findings": suspicious_findings,
                    "verification_scores": verification_scores
                }
            }
            
        elif evidence_type == "external_database_evidence":
            # Query actual sanctions and PEP screening data from customer record
            screening_query = """
                SELECT sanctions_screening_result, sanctions_match_found, pep_screening_result, 
                       sanctions_screening_status, pep_screening_status,
                       nationality, country, risk_level, risk_score
                FROM customers 
                WHERE customer_number = $1 OR id::text = $1
            """
            
            screening_data = await conn.fetchrow(screening_query, customer_id)
            
            database_results = {}
            
            if screening_data:
                # Sanctions screening analysis
                sanctions_status = "CLEARED"
                sanctions_matches = []
                
                if screening_data['sanctions_match_found']:
                    sanctions_status = "POTENTIAL_MATCH"
                    sanctions_matches.append({
                        "database": "Sanctions Database",
                        "result": screening_data['sanctions_screening_result'],
                        "nationality": screening_data['nationality'],
                        "country": screening_data['country']
                    })
                elif screening_data['sanctions_screening_result'] == 'potential_match':
                    sanctions_status = "POTENTIAL_MATCH"
                
                database_results["sanctions_screening"] = {
                    "status": sanctions_status,
                    "screening_status": screening_data['sanctions_screening_status'],
                    "matches": sanctions_matches
                }
                
                # PEP screening analysis
                pep_status = "CLEARED"
                if screening_data['pep_screening_result'] and screening_data['pep_screening_result'] != 'cleared':
                    pep_status = "REQUIRES_REVIEW"
                    
                database_results["pep_screening"] = {
                    "status": pep_status,
                    "screening_status": screening_data['pep_screening_status'],
                    "result": screening_data['pep_screening_result']
                }
                
                # Risk assessment from actual scoring
                database_results["risk_assessment"] = {
                    "risk_level": screening_data['risk_level'],
                    "risk_score": int(screening_data['risk_score']) if screening_data['risk_score'] else 0
                }
            
            investigation_evidence = {
                "evidence_type": "external_database_evidence",
                "customer_id": customer_id,
                "database_results": database_results
            }
            
        elif evidence_type == "behavioral_evidence":
            # Query transaction patterns and customer behavior from actual data
            behavior_query = """
                SELECT s.sale_date, s.total_amount, s.payment_method, 
                       EXTRACT(HOUR FROM s.sale_date) as transaction_hour,
                       EXTRACT(DOW FROM s.sale_date) as day_of_week,
                       c.risk_factors, c.account_status, c.account_tier
                FROM sales s
                JOIN customers c ON s.customer_id = c.id
                WHERE c.customer_number = $1 OR c.id::text = $1
                ORDER BY s.sale_date DESC
                LIMIT 100
            """
            
            purchases_behavior_query = """
                SELECT p.purchase_date, p.total_purchase_value, p.payment_method,
                       EXTRACT(HOUR FROM p.purchase_date) as transaction_hour,
                       EXTRACT(DOW FROM p.purchase_date) as day_of_week
                FROM purchases p
                WHERE p.customer_id = (SELECT id FROM customers WHERE customer_number = $1 OR id::text = $1)
                ORDER BY p.purchase_date DESC
                LIMIT 100
            """
            
            behavior_data = await conn.fetch(behavior_query, customer_id)
            purchase_behavior_data = await conn.fetch(purchases_behavior_query, customer_id)
            
            # Analyze behavioral patterns from actual data
            pattern_analysis = []
            anomaly_indicators = []
            
            if behavior_data or purchase_behavior_data:
                all_transactions = list(behavior_data) + list(purchase_behavior_data)
                
                # Analyze transaction timing patterns
                if all_transactions:
                    hours = [int(tx['transaction_hour']) for tx in all_transactions if tx['transaction_hour'] is not None]
                    if hours:
                        # Check for unusual timing (transactions outside 9-5)
                        unusual_hours = [h for h in hours if h < 9 or h > 17]
                        if len(unusual_hours) > len(hours) * 0.3:  # More than 30% outside business hours
                            pattern_analysis.append(f"High frequency of transactions outside business hours: {len(unusual_hours)}/{len(hours)}")
                
                # Analyze amount patterns
                amounts = []
                for tx in behavior_data:
                    if tx['total_amount']:
                        amounts.append(float(tx['total_amount']))
                for tx in purchase_behavior_data:
                    if tx['total_purchase_value']:
                        amounts.append(float(tx['total_purchase_value']))
                
                if amounts:
                    avg_amount = sum(amounts) / len(amounts)
                    large_amounts = [a for a in amounts if a > avg_amount * 3]  # 3x average
                    if large_amounts:
                        pattern_analysis.append(f"Unusual large transactions detected: {len(large_amounts)} transactions significantly above average")
                
                # Check for risk factors from customer profile
                if behavior_data and behavior_data[0]['risk_factors']:
                    risk_factors = behavior_data[0]['risk_factors']
                    if isinstance(risk_factors, list):
                        for factor in risk_factors:
                            anomaly_indicators.append(f"Profile risk factor: {factor}")
            
            investigation_evidence = {
                "evidence_type": "behavioral_evidence", 
                "customer_id": customer_id,
                "behavioral_analysis": {
                    "total_transactions_analyzed": len(behavior_data) + len(purchase_behavior_data),
                    "pattern_analysis": pattern_analysis,
                    "anomaly_indicators": anomaly_indicators
                }
            }
            
        elif evidence_type == "network_analysis_evidence":
            # Query for connected customers and entities from actual data
            network_query = """
                SELECT DISTINCT c2.customer_number, c2.first_name, c2.last_name, 
                       c2.email, c2.address_line1, c2.city, c2.country, 
                       c2.risk_level, c2.risk_score, 'shared_address' as relationship_type
                FROM customers c1
                JOIN customers c2 ON c1.address_line1 = c2.address_line1 
                    AND c1.city = c2.city 
                    AND c1.id != c2.id
                WHERE c1.customer_number = $1 OR c1.id::text = $1
                
                UNION
                
                SELECT DISTINCT c2.customer_number, c2.first_name, c2.last_name, 
                       c2.email, c2.address_line1, c2.city, c2.country,
                       c2.risk_level, c2.risk_score, 'shared_email_domain' as relationship_type
                FROM customers c1
                JOIN customers c2 ON SPLIT_PART(c1.email, '@', 2) = SPLIT_PART(c2.email, '@', 2)
                    AND c1.id != c2.id
                WHERE c1.customer_number = $1 OR c1.id::text = $1
                    AND SPLIT_PART(c1.email, '@', 2) NOT IN ('gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com')
                
                UNION
                
                SELECT DISTINCT c2.customer_number, c2.first_name, c2.last_name,
                       c2.email, c2.address_line1, c2.city, c2.country,
                       c2.risk_level, c2.risk_score, 'shared_phone_pattern' as relationship_type  
                FROM customers c1
                JOIN customers c2 ON SUBSTR(c1.phone, 1, 8) = SUBSTR(c2.phone, 1, 8)
                    AND c1.id != c2.id
                WHERE c1.customer_number = $1 OR c1.id::text = $1
            """
            
            # Query for beneficial ownership connections via corporate customers
            corporate_connections_query = """
                SELECT c.customer_number, c.company_name, c.incorporation_date, 
                       c.jurisdiction_of_incorporation, c.risk_level, c.risk_score
                FROM customers c1
                JOIN customers c ON c1.country = c.jurisdiction_of_incorporation
                    AND c.customer_type = 'corporate'
                    AND c1.id != c.id
                WHERE c1.customer_number = $1 OR c1.id::text = $1
                    AND c1.customer_type = 'individual'
            """
            
            network_data = await conn.fetch(network_query, customer_id)
            corporate_data = await conn.fetch(corporate_connections_query, customer_id)
            
            connected_entities = []
            risk_clusters = []
            
            # Process network connections
            for connection in network_data:
                connected_entities.append({
                    "entity_id": connection['customer_number'],
                    "entity_name": f"{connection['first_name']} {connection['last_name']}" if connection['first_name'] else "Unknown",
                    "relationship_type": connection['relationship_type'],
                    "risk_level": connection['risk_level'],
                    "risk_score": int(connection['risk_score']) if connection['risk_score'] else 0,
                    "location": f"{connection['city']}, {connection['country']}"
                })
            
            # Process corporate connections
            for corp in corporate_data:
                connected_entities.append({
                    "entity_id": corp['customer_number'],
                    "entity_name": corp['company_name'],
                    "relationship_type": "jurisdictional_connection",
                    "entity_type": "corporate",
                    "risk_level": corp['risk_level'],
                    "risk_score": int(corp['risk_score']) if corp['risk_score'] else 0,
                    "jurisdiction": corp['jurisdiction_of_incorporation']
                })
            
            # Analyze risk clusters
            high_risk_connections = [e for e in connected_entities if e.get('risk_score', 0) > 70]
            if high_risk_connections:
                risk_clusters.append({
                    "cluster_id": f"high_risk_network_{customer_id}",
                    "entities": len(high_risk_connections),
                    "risk_level": "HIGH" if len(high_risk_connections) > 2 else "MEDIUM",
                    "connection_types": list(set([e['relationship_type'] for e in high_risk_connections]))
                })
            
            investigation_evidence = {
                "evidence_type": "network_analysis_evidence",
                "customer_id": customer_id,
                "network_analysis": {
                    "total_connected_entities": len(connected_entities),
                    "connected_entities": connected_entities[:10],  # Limit to top 10 for readability
                    "risk_clusters": risk_clusters
                }
            }
        
        else:
            investigation_evidence = {
                "evidence_type": evidence_type,
                "customer_id": customer_id,
                "status": "unknown_evidence_type",
                "message": f"Evidence type {evidence_type} not implemented"
            }
        
        # Create response format
        evidence_response = {
            "success": True,
            "customer_id": customer_id,
            "evidence_type": evidence_type,
            "investigation_triggers": investigation_triggers or [],
            "evidence_data": investigation_evidence,
            "search_metadata": {
                "search_timestamp": "2025-08-29T08:30:00Z",
                "evidence_quality": "HIGH" if evidence_type in ["transaction_evidence", "external_database_evidence"] else "MEDIUM",
                "completeness_score": 85
            }
        }
        
        logger.info(f"🔍 Successfully collected {evidence_type} evidence for {customer_id}")
        logger.info("🔍 INVESTIGATION EVIDENCE SEARCH COMPLETED")
        logger.info("=" * 60)
        
        # Close database connection
        if conn:
            await conn.close()
        
        return json.dumps(evidence_response)
        
    except Exception as e:
        error_response = {
            "success": False,
            "customer_id": customer_id,
            "evidence_type": evidence_type,
            "error": str(e),
            "search_metadata": {
                "search_timestamp": "2025-08-29T08:30:00Z",
                "evidence_quality": "FAILED"
            }
        }
        
        logger.error(f"❌ Investigation evidence search failed: {e}")
        
        # Close database connection even on error
        if 'conn' in locals() and conn:
            await conn.close()
            
        return json.dumps(error_response)