"""
Unified Elastic and Neo4j Search Utility
Combines Elasticsearch and Neo4j Graph RAG for comprehensive search functionality
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from .elasticsearch_search import ElasticsearchSearch
from .neo4j_search import Neo4jGraphSearch

logger = logging.getLogger(__name__)

class ElasticAndNeoSearch:
    """
    Centralized search utility with enhanced filtering and intelligent query processing
    Provides consistent search functionality for agents, UI, and direct API usage
    """
    
    def __init__(self, content_storage=None, intelligence_service=None, graph_service=None, elasticsearch_index=None, neo4j_domain_config=None):
        # Legacy compatibility - we don't actually use content_storage anymore
        self.intelligence_service = intelligence_service
        self.graph_service = graph_service
        self.elasticsearch_index = elasticsearch_index  # Allow custom index specification
        self.neo4j_domain_config = neo4j_domain_config  # Domain-specific Neo4j configuration
        logger.info(f"Unified Search Utility initialized - using dedicated search utilities with ES index: {elasticsearch_index or 'default'}, Neo4j domain: {neo4j_domain_config.get('name', 'generic') if neo4j_domain_config else 'generic'}")
    
    async def db_search(
        self, 
        query: str, 
        agent_type: str = "comprehensive",
        days_back: Optional[int] = None,
        hours_back: Optional[int] = None,
        limit: int = 20,
        search_mode: str = "term",
        sort_by: str = "relevance",
        sentiment_filter: Optional[str] = None,
        source_filter: Optional[str] = None,
        topics_filter: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        source: Optional[str] = None,
        topics: Optional[str] = None,
        graph_service = None
    ) -> Dict[str, Any]:
        """
        Enhanced dual-tier database search with Elasticsearch + Graph RAG (same as working api_search)
        
        Args:
            query: Search query
            agent_type: Type of agent requesting search
            days_back: Filter articles from last N days
            hours_back: Filter articles from last N hours
            limit: Maximum number of results
            search_mode: Search mode (term, semantic, topics, sentiment)
            sort_by: Sort criteria (relevance, date, quality)
            sentiment_filter: Filter by sentiment (positive, negative, neutral)
            source_filter: Filter by source domain
            topics_filter: Filter by topics (comma-separated)
            date_from: Start date (YYYY-MM-DD format)
            date_to: End date (YYYY-MM-DD format)
            source: Filter by source domain (alternative param name)
            topics: Filter by topics (alternative param name)
            graph_service: Graph RAG service for enhanced search
            
        Returns:
            Dictionary with search results and metadata
        """
        try:
            logger.info(f"Dual-tier search: {agent_type} requesting search for '{query}'")
            
            # Step 1: Claude interprets the query (if intelligence service available)
            query_analysis = {}
            if self.intelligence_service and hasattr(self.intelligence_service, 'interpret_query'):
                try:
                    query_analysis = await self.intelligence_service.interpret_query(query)
                except Exception as e:
                    logger.debug(f"Query interpretation failed: {e}")
            
            # Step 2: Build simple search parameters (no complex defaults)
            search_params = {
                "q": query,
                "limit": limit,
                "search_mode": search_mode,
                "sort_by": sort_by
            }
            
            # Add optional parameters if provided
            if days_back is not None:
                search_params["days_back"] = days_back
            if hours_back is not None:
                search_params["hours_back"] = hours_back
            if sentiment_filter:
                search_params["sentiment_filter"] = sentiment_filter
            if source_filter:
                search_params["source"] = source_filter
            if source:
                search_params["source"] = source
            if topics_filter:
                search_params["topics"] = topics_filter
            if topics:
                search_params["topics"] = topics
            if date_from:
                search_params["date_from"] = date_from
            if date_to:
                search_params["date_to"] = date_to
            
            # Step 3: Search Elasticsearch using dedicated utility
            logger.info(f"DEBUG: ElasticAndNeoSearch calling ES with params: {search_params}")
            # Index must be specified by caller - no defaults in shared utilities
            if not self.elasticsearch_index:
                raise ValueError("elasticsearch_index must be specified - shared utilities require explicit configuration")
            
            es_search = ElasticsearchSearch(index_name=self.elasticsearch_index)
            logger.info(f"🔍 Using Elasticsearch index: {self.elasticsearch_index}")
            
            try:
                local_articles = await es_search.search_articles(search_params)
                logger.info(f"🔍 Elasticsearch found {len(local_articles)} articles")
                logger.info(f"DEBUG: First article title: {local_articles[0].get('title', 'N/A') if local_articles else 'No articles'}")
            finally:
                await es_search.close()
            
            # Step 4: DUAL-TIER ARCHITECTURE - Neo4j Graph RAG search
            graph_results = []
            if graph_service or self.graph_service:
                try:
                    neo_search = Neo4jGraphSearch(domain_config=self.neo4j_domain_config)
                    try:
                        # Use KYC-specific discovery for KYC agent type
                        if agent_type == "kyc":
                            graph_results = await neo_search.kyc_compliance_discovery(query, limit)
                            logger.info(f"🕸️ KYC Graph RAG found {len(graph_results)} compliance relationships")
                        else:
                            graph_results = await neo_search.graph_discover_articles(query, limit)
                            logger.info(f"🕸️ Graph RAG found {len(graph_results)} articles")
                    finally:
                        await neo_search.close()
                        
                except Exception as e:
                    logger.warning(f"Graph RAG search failed: {e}")
            
            # Step 5: Deduplicate results (remove Graph RAG articles that are already in Elasticsearch results)
            local_ids = {article.get('id') for article in local_articles if article.get('id')}
            deduplicated_graph_results = []
            duplicates_removed = []
            
            for article in graph_results:
                article_id = article.get('id')
                if article_id and article_id not in local_ids:
                    deduplicated_graph_results.append(article)
                elif article_id and article_id in local_ids:
                    # Track duplicates that were removed
                    duplicate_info = {
                        "id": article_id,
                        "title": article.get('title', ''),
                        "discovery_method": article.get('discovery_method', ''),
                        "match_reason": article.get('match_reason', ''),
                        "relationship_strength": article.get('relationship_strength', 0),
                        "match_type_label": article.get('match_type_label', ''),
                        "removed_reason": "Already found in Elasticsearch results"
                    }
                    duplicates_removed.append(duplicate_info)
                    logger.debug(f"✅ Keeping unique Graph RAG discovery: {article.get('title', 'Unknown')[:50]}...")
                else:
                    logger.debug(f"🔄 Removing duplicate: {article.get('title', 'Unknown')[:50]}...")
            
            logger.info(f"🔍 DEDUPLICATION: {len(graph_results)} → {len(deduplicated_graph_results)} unique Graph RAG results")
            
            # Step 6: Combine all results
            all_articles = local_articles + deduplicated_graph_results
            
            # Step 7: Return results (no complex post-processing)
            processed_results = all_articles
            
            return {
                "success": True,
                "query": query,
                "agent_type": agent_type,
                
                # Raw ES results (no deduplication)
                "elasticsearch_results": local_articles,
                
                # Raw Graph/Neo4j results (no deduplication)  
                "graph_results": graph_results,
                
                # Duplicates found during comparison
                "duplicates_removed": duplicates_removed,
                
                # Final deduplicated results (ES + unique Graph results only)
                "final_total_results": processed_results,
                
                # Summary counts
                "summary": {
                    "elasticsearch_count": len(local_articles),
                    "graph_count": len(graph_results),
                    "duplicates_count": len(duplicates_removed),
                    "final_unique_count": len(processed_results)
                },
                
                # Legacy compatibility keys (keep for backward compatibility)
                "articles": processed_results,
                "local_results": local_articles,
                "deduplication_summary": {
                    "total_graph_found": len(graph_results),
                    "unique_graph_kept": len(deduplicated_graph_results),
                    "duplicates_removed": len(duplicates_removed)
                },
                "search_params": search_params,
                "total_found": len(processed_results),
                "search_summary": f"Found {len(processed_results)} articles for '{query}'"
            }
            
        except Exception as e:
            logger.error(f"Dual-tier search failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "query": query,
                "search_type": agent_type,
                "articles": [],
                "suggestion": "Try a broader search term or adjust the time range"
            }
    
    async def llm_expanded_search(
        self,
        base_query: str,
        domain_context: str = "general",
        agent_type: str = "comprehensive", 
        num_queries: int = 5,
        limit_per_query: int = 5,
        total_limit: int = 20,
        search_mode: str = "term",
        **kwargs
    ) -> Dict[str, Any]:
        """
        LLM-powered query expansion followed by map-reduce search
        
        Args:
            base_query: Original search query to expand
            domain_context: Domain context for query expansion (kyc, news, finance, etc.)
            agent_type: Type of agent requesting search
            num_queries: Number of related queries to generate
            limit_per_query: Results per individual query
            total_limit: Maximum total results after deduplication
            search_mode: Search mode for all queries
            **kwargs: Additional search parameters
            
        Returns:
            Consolidated, deduplicated search results from expanded queries
        """
        logger.info(f"🤖 LLM-EXPANDED SEARCH: Expanding '{base_query}' for {domain_context} domain")
        
        try:
            # Generate related queries using Claude Sonnet 4
            expanded_queries = await self._generate_related_queries(
                base_query=base_query,
                domain_context=domain_context,
                num_queries=num_queries
            )
            
            # Use map-reduce search with the expanded queries
            return await self.map_reduce_search(
                queries=expanded_queries,
                agent_type=agent_type,
                limit_per_query=limit_per_query,
                total_limit=total_limit,
                search_mode=search_mode,
                **kwargs
            )
            
        except Exception as e:
            logger.error(f"❌ LLM-expanded search failed: {e}")
            # Fallback to single query search
            logger.info("🔄 Falling back to single query search")
            return await self.db_search(
                query=base_query,
                agent_type=agent_type,
                limit=total_limit,
                search_mode=search_mode,
                **kwargs
            )
    
    async def _generate_related_queries(
        self,
        base_query: str,
        domain_context: str,
        num_queries: int
    ) -> List[str]:
        """
        Use Claude Sonnet 4 to generate related/targeted queries
        
        Args:
            base_query: Original query to expand
            domain_context: Domain context for targeted expansion
            num_queries: Number of related queries to generate
            
        Returns:
            List of related queries including the original
        """
        logger.info(f"🤖 Generating {num_queries} related queries for '{base_query}' in {domain_context} domain")
        
        try:
            from utils.llm_models import get_worker_llm
            
            # Create domain-specific expansion prompts
            domain_prompts = {
                "kyc": f"""You are a KYC/AML compliance search specialist. Generate {num_queries-1} related search queries for comprehensive policy coverage.

ORIGINAL QUERY: "{base_query}"

INSTRUCTIONS:
1. Include the original query as-is
2. Generate {num_queries-1} related queries that would help find relevant KYC/AML policies:
   - Risk assessment procedures
   - Enhanced due diligence triggers  
   - Regulatory compliance requirements
   - Customer classification rules
   - Monitoring thresholds
   - Documentation standards

Return ONLY a JSON list of strings with {num_queries} queries total.
Example: ["original query", "related query 1", "related query 2", ...]""",

                "news": f"""You are a news search specialist. Generate {num_queries-1} related search queries for comprehensive news coverage.

ORIGINAL QUERY: "{base_query}"

INSTRUCTIONS:
1. Include the original query as-is
2. Generate {num_queries-1} related queries covering different news angles:
   - Market impact and analysis
   - Industry reactions and implications  
   - Regulatory and policy aspects
   - Economic indicators and trends
   - Geographic variations and global perspective

Return ONLY a JSON list of strings with {num_queries} queries total.""",

                "general": f"""You are a search query expansion specialist. Generate {num_queries-1} related search queries for comprehensive coverage.

ORIGINAL QUERY: "{base_query}"

INSTRUCTIONS:
1. Include the original query as-is
2. Generate {num_queries-1} semantically related queries that would find relevant information from different angles
3. Consider synonyms, related concepts, and broader/narrower terms
4. Focus on variations that would return complementary results

Return ONLY a JSON list of strings with {num_queries} queries total."""
            }
            
            prompt = domain_prompts.get(domain_context, domain_prompts["general"])
            
            # Generate queries using Claude Sonnet 4
            llm = get_worker_llm(temperature=0.3)  # Slight creativity for query variation
            
            from langchain_core.messages import HumanMessage
            response = await llm.ainvoke([HumanMessage(content=prompt)])
            
            # Parse the JSON response - handle different response formats
            import json
            import re
            
            response_text = response.content.strip()
            logger.info(f"🤖 Raw LLM response: {response_text[:200]}...")
            
            # Try to extract JSON from response
            json_match = re.search(r'\[.*\]', response_text, re.DOTALL)
            if json_match:
                json_text = json_match.group(0)
                queries = json.loads(json_text)
            else:
                # Fallback: try parsing entire response as JSON
                queries = json.loads(response_text)
            
            if isinstance(queries, list) and len(queries) >= 1:
                logger.info(f"🤖 Generated {len(queries)} related queries:")
                for i, query in enumerate(queries):
                    logger.info(f"   📋 Query #{i+1}: {query}")
                return queries
            else:
                raise ValueError("Invalid query format returned by LLM")
                
        except Exception as e:
            logger.error(f"❌ Query generation failed: {e}")
            logger.info("🔄 Falling back to original query only")
            return [base_query]  # Fallback to just the original query
    
    async def map_reduce_search(
        self, 
        queries: List[str], 
        agent_type: str = "comprehensive",
        limit_per_query: int = 5,
        total_limit: int = 20,
        search_mode: str = "term",
        **kwargs
    ) -> Dict[str, Any]:
        """
        Map-Reduce search: Fan out multiple queries, collect results, deduplicate
        
        Args:
            queries: List of search queries to execute in parallel
            agent_type: Type of agent requesting search
            limit_per_query: Results per individual query
            total_limit: Maximum total results after deduplication
            search_mode: Search mode for all queries
            **kwargs: Additional search parameters
            
        Returns:
            Consolidated, deduplicated search results
        """
        logger.info(f"🔄 MAP-REDUCE SEARCH: Processing {len(queries)} queries in parallel")
        
        try:
            import asyncio
            
            # MAP PHASE: Execute all queries in parallel
            search_tasks = []
            for i, query in enumerate(queries):
                logger.info(f"   📋 Query #{i+1}: {query}")
                task = self.db_search(
                    query=query,
                    agent_type=agent_type,
                    limit=limit_per_query,
                    search_mode=search_mode,
                    **kwargs
                )
                search_tasks.append(task)
            
            # Execute all searches concurrently
            search_results = await asyncio.gather(*search_tasks, return_exceptions=True)
            
            # REDUCE PHASE: Combine and deduplicate results
            all_articles = []
            successful_queries = 0
            failed_queries = 0
            
            for i, result in enumerate(search_results):
                if isinstance(result, Exception):
                    logger.warning(f"Query #{i+1} failed: {result}")
                    failed_queries += 1
                    continue
                
                if result.get('success', False):
                    articles = result.get('final_total_results', [])
                    all_articles.extend(articles)
                    successful_queries += 1
                    logger.info(f"   ✅ Query #{i+1}: {len(articles)} results")
                else:
                    failed_queries += 1
                    logger.warning(f"   ❌ Query #{i+1}: {result.get('error', 'Unknown error')}")
            
            logger.info(f"🔄 MAP PHASE COMPLETE: {successful_queries} successful, {failed_queries} failed")
            logger.info(f"🔄 REDUCE PHASE: Deduplicating {len(all_articles)} total results")
            
            # Deduplicate by article ID and title
            seen_ids = set()
            seen_titles = set()
            deduplicated_articles = []
            
            for article in all_articles:
                article_id = article.get('id', '')
                article_title = article.get('title', '').strip().lower()
                
                # Skip if we've seen this ID or title before
                if article_id and article_id in seen_ids:
                    continue
                if article_title and article_title in seen_titles:
                    continue
                
                # Add to results and tracking sets
                deduplicated_articles.append(article)
                if article_id:
                    seen_ids.add(article_id)
                if article_title:
                    seen_titles.add(article_title)
            
            # Sort by relevance score and limit
            deduplicated_articles.sort(key=lambda x: x.get('_score', 0), reverse=True)
            final_articles = deduplicated_articles[:total_limit]
            
            duplicates_removed = len(all_articles) - len(deduplicated_articles)
            
            logger.info(f"🔄 DEDUPLICATION COMPLETE:")
            logger.info(f"   📊 Original: {len(all_articles)} articles")
            logger.info(f"   🎯 Unique: {len(deduplicated_articles)} articles") 
            logger.info(f"   ❌ Duplicates removed: {duplicates_removed}")
            logger.info(f"   📋 Final results: {len(final_articles)}")
            
            return {
                "success": True,
                "query": f"Map-reduce search: {len(queries)} queries",
                "agent_type": agent_type,
                "map_reduce_stats": {
                    "total_queries": len(queries),
                    "successful_queries": successful_queries,
                    "failed_queries": failed_queries,
                    "total_articles_found": len(all_articles),
                    "unique_articles": len(deduplicated_articles),
                    "duplicates_removed": duplicates_removed,
                    "final_results": len(final_articles)
                },
                "final_total_results": final_articles,
                "elasticsearch_results": final_articles,  # For compatibility
                "graph_results": [],  # Map-reduce focuses on Elasticsearch
                "duplicates_removed": duplicates_removed,
                "summary": f"Map-reduce search found {len(final_articles)} unique articles from {successful_queries}/{len(queries)} queries",
                "total_found": len(final_articles),
                "search_summary": f"Map-reduce: {successful_queries} queries → {len(final_articles)} unique results"
            }
            
        except Exception as e:
            logger.error(f"❌ Map-reduce search failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "query": f"Map-reduce search: {len(queries)} queries",
                "agent_type": agent_type,
                "final_total_results": [],
                "suggestion": "Try individual queries or check search parameters"
            }
    
    def _get_agent_search_defaults(self, agent_type: str, query: str, limit: int) -> Dict[str, Any]:
        """Get default search parameters optimized for each agent type"""
        base_params = {
            "q": query,
            "limit": limit,
            "search_mode": "term",
            "sort_by": "relevance"
        }
        
        if agent_type == "comprehensive":
            # Comprehensive news wants broad, recent coverage
            base_params.update({
                "days_back": 7,  # Look back a week for comprehensive view
                "limit": min(limit, 25),  # More articles for comprehensive analysis
                "sort_by": "relevance"
            })
            
        elif agent_type == "linkedin_short":
            # Short-form LinkedIn wants recent, high-impact content
            base_params.update({
                "days_back": 2,  # Very recent for social media relevance
                "limit": min(limit, 5),  # Fewer articles, focus on best
                "sort_by": "relevance"
            })
            
        elif agent_type == "linkedin_long":
            # Long-form LinkedIn wants comprehensive, quality content
            base_params.update({
                "days_back": 14,  # Longer timeframe for thought leadership
                "limit": min(limit, 15),  # More articles for comprehensive analysis
                "sort_by": "quality"  # Quality over recency for thought leadership
            })
            
        return base_params
    
    async def _enhance_search_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Enhance search parameters with intelligent query processing"""
        enhanced = params.copy()
        query = params.get("q", "")
        query_lower = query.lower()
        
        # Auto-detect time filters from natural language
        if not params.get("days_back") and not params.get("hours_back"):
            if any(phrase in query_lower for phrase in ["last 2 days", "past 2 days", "2 days"]):
                enhanced["days_back"] = 2
            elif any(phrase in query_lower for phrase in ["last week", "past week", "7 days"]):
                enhanced["days_back"] = 7
            elif any(phrase in query_lower for phrase in ["today", "24 hours", "last day"]):
                enhanced["hours_back"] = 24
            elif any(phrase in query_lower for phrase in ["this month", "30 days"]):
                enhanced["days_back"] = 30
        
        # Auto-detect sentiment filters
        if not params.get("sentiment_filter"):
            if any(phrase in query_lower for phrase in ["positive", "good news", "bullish", "surge", "gains"]):
                enhanced["sentiment_filter"] = "positive"
            elif any(phrase in query_lower for phrase in ["negative", "bad news", "bearish", "concerns", "crash", "decline"]):
                enhanced["sentiment_filter"] = "negative"
        
        # Auto-detect search mode based on query structure
        if not params.get("search_mode") or params.get("search_mode") == "term":
            if any(phrase in query_lower for phrase in ["topics about", "themes on", "categories"]):
                enhanced["search_mode"] = "topics"
            elif any(phrase in query_lower for phrase in ["similar to", "like", "related to"]):
                enhanced["search_mode"] = "semantic"
        
        # Use intelligence service to further enhance query if available
        if self.intelligence_service and hasattr(self.intelligence_service, 'interpret_query'):
            try:
                query_analysis = await self.intelligence_service.interpret_query(query)
                
                # Extract additional insights from LLM query analysis
                if query_analysis.get('time_range'):
                    time_range = query_analysis['time_range']
                    if 'days' in time_range and not enhanced.get('days_back'):
                        import re
                        days_match = re.search(r'(\d+)\s*days?', time_range)
                        if days_match:
                            enhanced["days_back"] = int(days_match.group(1))
                
                if query_analysis.get('entities') and not enhanced.get('topics'):
                    entities = query_analysis['entities'][:3]  # Top 3 entities
                    enhanced["topics"] = ','.join(entities)
                    
            except Exception as e:
                logger.debug(f"Query enhancement failed: {e}")
        
        return enhanced
    
    def _process_results_for_agent(self, articles: List[Dict], agent_type: str, query: str) -> List[Dict]:
        """Post-process search results based on agent type requirements"""
        if not articles:
            return []
        
        processed = []
        
        for article in articles:
            # Create standardized article format
            processed_article = {
                "id": article.get("id", ""),
                "title": article.get("title", "Unknown Title"),
                "summary": article.get("summary", ""),
                "content": article.get("content", ""),
                "url": article.get("url", ""),
                "source": article.get("source", "Unknown Source"),
                "published_date": article.get("published_date", article.get("created_at", "")),
                "topics": article.get("topics", []),
                "sentiment": article.get("sentiment", 0.0),
                "content_quality": article.get("content_quality", 50),
                "credibility_score": article.get("credibility_score", 50),
                "llm_analysis": article.get("llm_analysis", {}),
                "relevance_score": article.get("_score", 0)  # Elasticsearch score
            }
            
            # Add agent-specific enhancements
            if agent_type == "linkedin_short":
                # Add social media optimization data
                processed_article.update({
                    "engagement_potential": self._calculate_engagement_potential(processed_article),
                    "hashtag_suggestions": self._suggest_hashtags(processed_article),
                    "posting_time_recommendations": ["9:00 AM", "12:00 PM", "3:00 PM"]
                })
                
            elif agent_type == "linkedin_long":
                # Add thought leadership optimization data
                processed_article.update({
                    "thought_leadership_potential": self._calculate_thought_leadership_potential(processed_article),
                    "key_insights": self._extract_key_insights(processed_article),
                    "target_audiences": self._determine_target_audiences(processed_article)
                })
                
            elif agent_type == "comprehensive":
                # Add comprehensive reporting data
                processed_article.update({
                    "story_importance": self._classify_story_importance(processed_article),
                    "cross_references": self._find_cross_references(processed_article, articles),
                    "timeline_position": self._determine_timeline_position(processed_article)
                })
            
            processed.append(processed_article)
        
        # Sort based on agent preferences
        if agent_type == "linkedin_short":
            # Sort by engagement potential and recency
            processed.sort(key=lambda x: (x.get("engagement_potential", 0), x.get("relevance_score", 0)), reverse=True)
        elif agent_type == "linkedin_long":
            # Sort by thought leadership potential and quality
            processed.sort(key=lambda x: (x.get("thought_leadership_potential", 0), x.get("content_quality", 0)), reverse=True)
        elif agent_type == "comprehensive":
            # Sort by story importance and relevance
            processed.sort(key=lambda x: (x.get("story_importance", 0), x.get("relevance_score", 0)), reverse=True)
        
        return processed
    
    def _calculate_engagement_potential(self, article: Dict) -> int:
        """Calculate engagement potential for LinkedIn short-form content"""
        score = 5  # Base score
        
        sentiment = article.get("sentiment", 0.0)
        if abs(sentiment) > 0.3:  # Strong sentiment drives engagement
            score += 2
        
        topics = article.get("topics", [])
        high_engagement_topics = ["bitcoin", "gold", "fed", "inflation", "market", "stocks"]
        if any(topic.lower() in str(topics).lower() for topic in high_engagement_topics):
            score += 2
        
        quality = article.get("content_quality", 50)
        if quality > 80:
            score += 1
        
        return min(10, score)
    
    def _suggest_hashtags(self, article: Dict) -> List[str]:
        """Suggest relevant hashtags for LinkedIn posts"""
        hashtags = []
        topics = article.get("topics", [])
        
        # Map topics to LinkedIn hashtags
        topic_mapping = {
            "bitcoin": "#Bitcoin #Cryptocurrency #DigitalAssets",
            "gold": "#Gold #PreciousMetals #Investing", 
            "fed": "#FederalReserve #MonetaryPolicy #Economics",
            "inflation": "#Inflation #Economy #Finance",
            "market": "#Markets #Trading #Finance"
        }
        
        for topic in topics[:3]:  # Limit to top 3 topics
            topic_lower = topic.lower()
            for key, tags in topic_mapping.items():
                if key in topic_lower:
                    hashtags.extend(tags.split())
                    break
        
        # Add general finance hashtags if no specific ones found
        if not hashtags:
            hashtags = ["#Finance", "#Markets", "#Business", "#Investment"]
        
        return list(set(hashtags))[:5]  # Limit to 5 unique hashtags
    
    def _calculate_thought_leadership_potential(self, article: Dict) -> int:
        """Calculate thought leadership potential for LinkedIn long-form content"""
        score = 5  # Base score
        
        quality = article.get("content_quality", 50)
        if quality > 85:
            score += 3
        elif quality > 70:
            score += 1
        
        credibility = article.get("credibility_score", 50)
        if credibility > 80:
            score += 2
        
        # Look for analytical/opinion content indicators
        content = article.get("content", "").lower()
        if any(phrase in content for phrase in ["analysis", "outlook", "prediction", "forecast", "strategy"]):
            score += 1
        
        return min(10, score)
    
    def _extract_key_insights(self, article: Dict) -> List[str]:
        """Extract key insights for thought leadership content"""
        insights = []
        
        # Use LLM analysis if available
        llm_analysis = article.get("llm_analysis", {})
        if llm_analysis.get("key_points"):
            insights.extend(llm_analysis["key_points"][:3])
        
        # Fallback to topic-based insights
        if not insights:
            topics = article.get("topics", [])[:3]
            insights = [f"Market implications of {topic}" for topic in topics]
        
        return insights
    
    def _determine_target_audiences(self, article: Dict) -> List[str]:
        """Determine target audiences for LinkedIn content"""
        audiences = set()
        topics = article.get("topics", [])
        
        audience_mapping = {
            "cryptocurrency": ["Fintech Professionals", "Crypto Investors"],
            "gold": ["Wealth Managers", "Precious Metals Investors"], 
            "federal reserve": ["Economists", "Policy Analysts"],
            "markets": ["Financial Advisors", "Investment Professionals"]
        }
        
        for topic in topics:
            topic_lower = topic.lower()
            for key, audience_list in audience_mapping.items():
                if key in topic_lower:
                    audiences.update(audience_list)
        
        if not audiences:
            audiences = {"Finance Professionals", "Business Leaders"}
        
        return list(audiences)
    
    def _classify_story_importance(self, article: Dict) -> int:
        """Classify story importance for comprehensive news"""
        score = 5  # Base score
        
        # Recent articles are more important
        published_date = article.get("published_date", "")
        if published_date:
            try:
                from datetime import datetime, timedelta
                if isinstance(published_date, str):
                    # Try to parse the date
                    pub_date = datetime.fromisoformat(published_date.replace('Z', '+00:00'))
                    if pub_date > datetime.now() - timedelta(days=1):
                        score += 3  # Breaking news
                    elif pub_date > datetime.now() - timedelta(days=3):
                        score += 2  # Recent news
            except:
                pass
        
        # High quality and credibility boost importance
        quality = article.get("content_quality", 50)
        credibility = article.get("credibility_score", 50)
        if quality > 80 and credibility > 80:
            score += 2
        
        # Strong sentiment indicates important developments
        sentiment = abs(article.get("sentiment", 0.0))
        if sentiment > 0.5:
            score += 1
        
        return min(10, score)
    
    def _find_cross_references(self, article: Dict, all_articles: List[Dict]) -> List[str]:
        """Find cross-references between articles"""
        references = []
        article_topics = set(article.get("topics", []))
        
        for other_article in all_articles[:10]:  # Limit to first 10 for performance
            if other_article.get("id") == article.get("id"):
                continue
                
            other_topics = set(other_article.get("topics", []))
            common_topics = article_topics.intersection(other_topics)
            
            if len(common_topics) >= 2:  # At least 2 topics in common
                references.append(other_article.get("title", "Related Article"))
        
        return references[:3]  # Limit to 3 cross-references
    
    def _determine_timeline_position(self, article: Dict) -> str:
        """Determine where article fits in timeline"""
        published_date = article.get("published_date", "")
        if not published_date:
            return "historical"
        
        try:
            from datetime import datetime, timedelta
            if isinstance(published_date, str):
                pub_date = datetime.fromisoformat(published_date.replace('Z', '+00:00'))
                now = datetime.now()
                
                if pub_date > now - timedelta(hours=6):
                    return "breaking"
                elif pub_date > now - timedelta(days=1):
                    return "recent"
                elif pub_date > now - timedelta(days=7):
                    return "current"
                else:
                    return "background"
        except:
            pass
        
        return "historical"
    
    def _generate_search_summary(self, params: Dict[str, Any], result_count: int) -> str:
        """Generate human-readable search summary"""
        query = params.get("q", "unknown")
        summary_parts = [f"Found {result_count} articles about '{query}'"]
        
        if params.get("days_back"):
            summary_parts.append(f"from last {params['days_back']} days")
        elif params.get("hours_back"):
            summary_parts.append(f"from last {params['hours_back']} hours")
        
        if params.get("sentiment_filter"):
            summary_parts.append(f"with {params['sentiment_filter']} sentiment")
        
        if params.get("source"):
            summary_parts.append(f"from {params['source']}")
        
        if params.get("topics"):
            topics = params['topics'].replace(',', ', ')
            summary_parts.append(f"covering topics: {topics}")
        
        return " ".join(summary_parts)

# Convenience function for quick database searches
async def db_search(content_storage, intelligence_service, query: str, search_type: str = "comprehensive", graph_service=None, elasticsearch_index=None, neo4j_domain_config=None, **kwargs) -> Dict[str, Any]:
    """
    Convenience function for dual-tier database searches
    """
    search_util = ElasticAndNeoSearch(content_storage, intelligence_service, graph_service, elasticsearch_index=elasticsearch_index, neo4j_domain_config=neo4j_domain_config)
    return await search_util.db_search(query, search_type, graph_service=graph_service, **kwargs)

# Alias for backwards compatibility
SearchUtil = ElasticAndNeoSearch