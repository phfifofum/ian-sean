"""
KYC Search Tools - Shared search utilities for KYC agents
"""

import logging
import json
from typing import Dict, Any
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