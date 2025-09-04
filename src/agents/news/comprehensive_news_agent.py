"""
Comprehensive News Analysis Agent
Enhanced news intelligence system with source differentiation and graph relationships
"""
import os
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from utils.query_parser import parse_news_query

logger = logging.getLogger(__name__)

class ComprehensiveNewsAgent:
    """
    Professional news analysis agent that differentiates between direct matches
    and graph-related articles to create comprehensive broadcast-style reports
    """
    
    def __init__(self, content_storage, intelligence_service, graph_service=None):
        self.content_storage = content_storage
        self.intelligence_service = intelligence_service
        self.graph_service = graph_service
        logger.info("Comprehensive News Agent initialized")
    
    async def generate_news_report(self, query: str, days_back: int = 7) -> Dict[str, Any]:
        """
        Generate comprehensive news report with source differentiation
        
        Args:
            query: Search query for news analysis
            
        Returns:
            Dictionary containing success status, report content, and processing logs
        """
        try:
            if not query.strip():
                return {
                    "success": False,
                    "error": "Query cannot be empty",
                    "processing_log": []
                }
            
            # Step 1: Search for articles using enhanced logic with source tracking
            direct_matches = []
            related_articles = []
            processing_log = [f"🚀 Starting news report generation for: {query}"]
            
            # Step 1a: Parse query into structured search parameters
            search_params = await parse_news_query(query, "comprehensive")
            processing_log.append(f"🧠 Query parsed: {query} → {search_params.get('q', query)}")
            
            # Step 1b: Get Elasticsearch direct matches with enhanced search
            elasticsearch_limit = os.getenv('NEWS_AGENT_ELASTICSEARCH_LIMIT', '')
            elasticsearch_limit = int(elasticsearch_limit) if elasticsearch_limit.strip() else 50
            
            # Use centralized search utility for enhanced search
            from utils.elastic_and_neo_search import ElasticAndNeoSearch
            
            # Define news domain configuration for Neo4j
            news_domain_config = {
                'name': 'bullion_news',
                'entity_label': 'Entity',
                'article_label': 'Article',  # News uses Article nodes
                'topic_label': 'Topic',
                'source_label': 'Source',
                'mentions_relationship': 'MENTIONS',
                'covers_relationship': 'COVERS',
                'published_by_relationship': 'PUBLISHED_BY'
            }
            
            search_util = ElasticAndNeoSearch(
                self.content_storage, 
                self.intelligence_service, 
                elasticsearch_index="bullion_articles",  # Explicitly specify bullion articles index
                neo4j_domain_config=news_domain_config  # Pass news domain configuration
            )
            # Use parsed parameters for search with all filters
            search_result = await search_util.db_search(
                query=search_params.get("q", query),
                agent_type="comprehensive", 
                days_back=search_params.get("days_back", days_back),
                hours_back=search_params.get("hours_back"),
                limit=search_params.get("limit", elasticsearch_limit),
                search_mode=search_params.get("search_mode", "term"),
                sort_by=search_params.get("sort_by", "relevance"),
                sentiment_filter=search_params.get("sentiment_filter"),
                source_filter=search_params.get("source_filter"),
                topics_filter=search_params.get("topics_filter")
            )
            
            if not search_result.get("success"):
                processing_log.append(f"❌ Search failed: {search_result.get('error', 'Unknown error')}")
                return {
                    "success": False,
                    "error": f"Search failed: {search_result.get('error', 'Unknown error')}",
                    "processing_log": processing_log
                }
            
            elasticsearch_results = search_result.get("articles", [])
            processing_log.append(search_result.get("search_summary", "Search completed"))
            # Mark these as direct matches
            for article in elasticsearch_results:
                article['result_type'] = 'direct_match'
                article['match_reason'] = 'Title/content contains search terms'
            direct_matches.extend(elasticsearch_results)
            processing_log.append(f"📊 Found {len(elasticsearch_results)} direct matches from Elasticsearch")
            
            # Step 1c: Get Graph RAG related articles if available
            graph_related = []
            if self.graph_service:
                try:
                    graph_search_result = await self.graph_service.enhanced_search(
                        query, 
                        search_type="hybrid"
                    )
                    
                    # Extract different types of graph results with specific categorization
                    if graph_search_result.get("results"):
                        # Graph relationship results (entities, topics, sources)
                        graph_results = graph_search_result["results"].get("graph_results", [])
                        for article in graph_results:
                            article['result_type'] = 'graph_related'
                            article['match_reason'] = 'Related through entities, topics, or sources'
                        
                        # Text similarity results  
                        text_results = graph_search_result["results"].get("text_results", [])
                        for article in text_results:
                            article['result_type'] = 'contextually_related'
                            article['match_reason'] = 'Similar content and themes'
                            
                        # Hybrid scoring results
                        hybrid_results = graph_search_result["results"].get("hybrid_score_results", [])
                        for article in hybrid_results:
                            if article.get('result_type') is None:  # Only set if not already set
                                article['result_type'] = 'hybrid_match'
                                article['match_reason'] = 'Combined relevance scoring'
                        
                        graph_related.extend(graph_results)
                        graph_related.extend(text_results) 
                        graph_related.extend(hybrid_results)
                        
                    processing_log.append(f"🕸️ Found {len(graph_related)} related articles from Graph RAG")
                    
                except Exception as e:
                    processing_log.append(f"⚠️ Graph RAG search failed: {str(e)}")
            
            # Step 1d: Intelligently combine results prioritizing direct matches
            search_results = await self._deduplicate_articles(direct_matches, graph_related)
            direct_count = len([a for a in search_results if a.get('result_type') == 'direct_match'])
            related_count = len(search_results) - direct_count
            
            processing_log.append(f"✅ Total unique articles: {len(search_results)} ({direct_count} direct + {related_count} related)")
            
            # Apply date filtering based on days_back parameter
            if days_back > 0:
                original_count = len(search_results)
                search_results = self._filter_articles_by_date(search_results, days_back)
                filtered_count = len(search_results)
                if filtered_count != original_count:
                    processing_log.append(f"📅 Date filter applied: {filtered_count}/{original_count} articles within past {days_back} days")
            
            if not search_results:
                return {
                    "success": False,
                    "error": "No articles found for the given query",
                    "processing_log": processing_log
                }
            
            # Step 2: Generate comprehensive report using Claude
            detailed_articles = self._prepare_detailed_articles(search_results)
            report_content = await self._generate_report(query, detailed_articles, processing_log)
            
            return {
                "success": True,
                "query": query,
                "report": report_content,
                "processing_log": processing_log,
                "statistics": {
                    "total_articles": len(search_results),
                    "direct_matches": direct_count,
                    "related_articles": related_count,
                    "sources_analyzed": len(set(article.get('source', '') for article in detailed_articles))
                }
            }
            
        except Exception as e:
            logger.error(f"News report generation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "processing_log": processing_log if 'processing_log' in locals() else []
            }
    
    async def _deduplicate_articles(self, direct_matches: List[Dict], graph_related: List[Dict]) -> List[Dict]:
        """Deduplicate articles while preserving source tracking"""
        seen_ids = set()
        seen_urls = set() 
        unique_results = []
        
        # First pass: Add all direct matches (highest priority)
        for article in direct_matches:
            article_id = article.get('id') or article.get('article_id')
            url = article.get('url', '')
            
            if article_id and article_id not in seen_ids:
                seen_ids.add(article_id)
                unique_results.append(article)
            elif not article_id and url and url not in seen_urls:
                seen_urls.add(url)
                unique_results.append(article)
        
        # Second pass: Add unique graph-related articles
        for article in graph_related:
            article_id = article.get('id') or article.get('article_id')
            url = article.get('url', '')
            
            if article_id and article_id not in seen_ids:
                seen_ids.add(article_id)
                unique_results.append(article)
            elif not article_id and url and url not in seen_urls:
                seen_urls.add(url)
                unique_results.append(article)
        
        # Apply final limit if specified in environment  
        final_limit = os.getenv('NEWS_AGENT_FINAL_LIMIT', '')
        if final_limit.strip():
            return unique_results[:int(final_limit)]
        return unique_results
    
    def _filter_articles_by_date(self, articles: List[Dict], days_back: int) -> List[Dict]:
        """Filter articles to only include those within the specified days_back period"""
        from datetime import datetime, timedelta
        
        if days_back <= 0:
            return articles
        
        cutoff_date = datetime.now() - timedelta(days=days_back)
        filtered_articles = []
        
        for article in articles:
            # Try to parse the published_date
            published_date = article.get('published_date') or article.get('created_at')
            if not published_date or published_date in ['Unknown', '<UNKNOWN>']:
                continue
                
            try:
                # Handle various date formats
                if isinstance(published_date, str):
                    # Try different date formats
                    for date_format in [
                        '%Y-%m-%d %H:%M:%S',  # 2024-08-27 10:30:00
                        '%Y-%m-%d',           # 2024-08-27
                        '%Y-%m-%dT%H:%M:%S',  # 2024-08-27T10:30:00
                        '%Y-%m-%dT%H:%M:%SZ', # 2024-08-27T10:30:00Z
                    ]:
                        try:
                            article_date = datetime.strptime(published_date, date_format)
                            break
                        except ValueError:
                            continue
                    else:
                        # If no format matches, skip this article
                        continue
                elif isinstance(published_date, datetime):
                    article_date = published_date
                else:
                    continue
                    
                # Check if article is within the time range
                if article_date >= cutoff_date:
                    filtered_articles.append(article)
                    
            except (ValueError, TypeError):
                # Skip articles with unparseable dates
                continue
                
        return filtered_articles
    
    def _prepare_detailed_articles(self, search_results: List[Dict]) -> List[Dict]:
        """Prepare detailed article information for report generation"""
        detailed_articles = []
        for i, article in enumerate(search_results, 1):
            # Handle both Elasticsearch and Neo4j article formats
            if 'llm_analysis' in article and article['llm_analysis']:
                # Elasticsearch format - parse LLM analysis
                try:
                    llm_analysis = article['llm_analysis'] if isinstance(article['llm_analysis'], dict) else {}
                except:
                    llm_analysis = {}
                
                content_summary = llm_analysis.get('summary', '') or article.get('content_summary', '')
            else:
                # Neo4j format - use summary directly
                content_summary = article.get('summary', '')
            
            detailed_articles.append({
                'order': i,
                'title': article.get('title', 'Unknown'),
                'source_domain': article.get('source', 'Unknown'),
                'url': article.get('url', ''),
                'content_summary': content_summary[:500],
                'published_date': article.get('published_date', article.get('created_at', 'Unknown')),
                'result_type': article.get('result_type', 'unknown'),
                'match_reason': article.get('match_reason', 'Unknown relevance')
            })
        
        return detailed_articles
    
    async def _generate_report(self, query: str, detailed_articles: List[Dict], processing_log: List[str]) -> str:
        """Generate comprehensive broadcast-style report"""
        timestamp = datetime.now().strftime("%B %d, %Y at %I:%M %p")
        
        # Separate direct matches from related articles for better context
        direct_articles = [art for art in detailed_articles if art['result_type'] == 'direct_match']
        related_articles = [art for art in detailed_articles if art['result_type'] != 'direct_match']
        
        report_prompt = f"""
Create a comprehensive news broadcast analysis report for "{query.upper()}" from {len(detailed_articles)} articles:

DIRECT MATCHES ({len(direct_articles)} articles that specifically mention "{query}"):
{direct_articles}

RELATED CONTEXT ({len(related_articles)} articles connected through graph relationships):
{related_articles}

Generate a structured broadcast-style report that intelligently weaves together direct matches and related context:

## 1. EXECUTIVE SUMMARY
Brief overview of key developments regarding {query}, distinguishing between direct developments and broader context

## 2. LEAD STORY ANALYSIS  
Focus on the most important direct development, supported by related context from graph connections

## 3. DIRECT COVERAGE ANALYSIS
Analysis of articles that explicitly cover {query}:
- **[Source Title](URL)** format for clickable links
- Key insights and specific developments about {query}
- Direct impact and implications

## 4. RELATED CONTEXT & CONNECTIONS  
Articles that provide valuable context through graph relationships:
- **[Source Title](URL)** format for clickable links
- How these connect to the main story (entities, topics, sources)
- Supporting context and broader implications
- Why these relationships matter for understanding {query}

## 5. CROSS-STORY SYNTHESIS
- How direct coverage and related context reinforce each other
- Timeline connecting all developments
- Geographic and thematic patterns
- Relationships discovered through graph analysis

## 6. COMPREHENSIVE IMPLICATIONS
- Economic and political impact analysis combining all sources
- Policy implications from both direct and contextual coverage
- Future outlook informed by complete picture

CRITICAL INSTRUCTIONS:
- CLEARLY DISTINGUISH between direct matches and related context in your analysis
- EXPLAIN WHY related articles matter - what connections make them relevant
- WEAVE together direct and contextual information to create comprehensive understanding
- Use EXACT URLs from article data for all clickable links
- Professional broadcast news tone throughout
- Make every source title clickable using [Title](URL) format
"""

        # Use the intelligence service to generate the report
        analysis = await self.intelligence_service.llm.ainvoke([
            {"role": "system", "content": "You are a professional news analyst creating comprehensive broadcast reports."},
            {"role": "user", "content": report_prompt}
        ])
        
        claude_analysis = analysis.content.strip()
        processing_log.append(f"✅ Comprehensive analysis generated: {len(claude_analysis)} characters")
        
        # Build final report
        broadcast_report = f"""# Comprehensive News Analysis Report - {query.upper()}
*Generated: {timestamp}*

**Query**: {query}  
**Articles Analyzed**: {len(detailed_articles)} from multiple sources  

**Article Processing Summary**:

"""
        
        # Add article summary list with source differentiation
        direct_articles = [art for art in detailed_articles if art['result_type'] == 'direct_match']
        related_articles = [art for art in detailed_articles if art['result_type'] != 'direct_match']
        
        if direct_articles:
            broadcast_report += f"\n**DIRECT MATCHES ({len(direct_articles)} articles):**\n"
            for i, article in enumerate(direct_articles, 1):
                article_url = article.get('url', '')
                published = article.get('published_date', 'Unknown')
                published_str = f" ({published})" if published and published not in ['Unknown', '<UNKNOWN>'] else ""
                
                if article_url:
                    broadcast_report += f"{i}. **{article['source_domain']}**: {article['title'][:50]}...{published_str}\n"
                else:
                    broadcast_report += f"{i}. **{article['source_domain']}**: {article['title'][:50]}... (No URL available){published_str}\n"
        
        if related_articles:
            broadcast_report += f"\n**RELATED CONTEXT ({len(related_articles)} articles):**\n"
            for i, article in enumerate(related_articles, 1):
                article_url = article.get('url', '')
                published = article.get('published_date', 'Unknown')
                published_str = f" ({published})" if published and published not in ['Unknown', '<UNKNOWN>'] else ""
                
                match_reason = article.get('match_reason', 'Unknown relevance')
                if article_url:
                    broadcast_report += f"{i}. **{article['source_domain']}**: {article['title'][:50]}... - *{match_reason}*{published_str}\n"
                else:
                    broadcast_report += f"{i}. **{article['source_domain']}**: {article['title'][:50]}... - *{match_reason}* (No URL available){published_str}\n"
        
        broadcast_report += f"""

---

{claude_analysis}

---

## REFERENCES

"""
        
        # Add references section
        for i, article in enumerate(detailed_articles, 1):
            article_url = article.get('url', '')
            if article_url:
                broadcast_report += f"{i}. [{article['title']}]({article_url}) - {article['source_domain']}\n"
            else:
                broadcast_report += f"{i}. {article['title']} - {article['source_domain']} (No URL available)\n"
        
        broadcast_report += f"""*Report generated using comprehensive news analysis with multi-source search and AI-powered professional broadcast formatting.*"""
        
        processing_log.append("🎉 News report completed!")
        
        return broadcast_report