"""
Neo4j Graph RAG Service with Optional Vector Embeddings
Clear separation of symbolic graph operations vs vector operations
"""
import logging
import json
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
import neo4j
from openai import AsyncOpenAI
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics.pairwise import cosine_similarity
import os

logger = logging.getLogger(__name__)

class EnhancedGraphRAGService:
    """
    Neo4j Graph RAG Service with clear separation of concerns:
    
    SYMBOLIC GRAPH (always works):
    - Article -> COVERS -> Topic relationships
    - Article -> MENTIONS -> Entity relationships  
    - Article -> PUBLISHED_BY -> Source relationships
    - Graph traversal queries and community detection
    
    VECTOR EMBEDDINGS (controlled by VECTORS_ENABLED):
    - VECTORS_ENABLED=true: Generate & store embeddings on new articles
    - VECTORS_ENABLED=false: Skip embedding generation to save costs
    
    VECTOR SEARCH (always available):
    - Can search existing Article.embedding properties regardless of current env setting
    - Vector search works even if VECTORS_ENABLED=false (searches old embeddings)
    - Only limited by whether query embedding can be generated (needs OpenAI key)
    """
    
    def __init__(self, neo4j_uri: str = "bolt://localhost:7687", 
                 neo4j_auth: tuple = ("neo4j", "devpassword"),
                 openai_api_key: str = None):
        self.neo4j_uri = neo4j_uri
        self.neo4j_auth = neo4j_auth
        self.driver = None
        
        # Vector configuration - controlled by env vars
        self.vectors_enabled = os.getenv("VECTORS_ENABLED", "false").lower() == "true"
        self.openai_client = None
        
        if self.vectors_enabled and openai_api_key:
            self.openai_client = AsyncOpenAI(api_key=openai_api_key)
            self.embedding_model = "text-embedding-3-small"  # Cost-effective, high-quality
            self.embedding_cache = {}  # Simple in-memory cache
            logger.info("Vector embeddings ENABLED - will use OpenAI for semantic similarity")
        else:
            logger.info("Vector embeddings DISABLED - symbolic relationships only")
        
        self.community_threshold = 0.7  # Similarity threshold for community detection
    
    async def connect(self):
        """Initialize Neo4j connection with enhanced schema"""
        try:
            self.driver = neo4j.AsyncGraphDatabase.driver(
                self.neo4j_uri, 
                auth=self.neo4j_auth
            )
            
            # Test connection
            async with self.driver.session() as session:
                result = await session.run("RETURN 1 as test")
                await result.single()
            
            logger.info("Connected to Neo4j successfully")
            await self.setup_enhanced_schema()
            
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            raise
    
    async def setup_enhanced_schema(self):
        """Setup constraints, indexes, and vector capabilities for enhanced Graph RAG"""
        
        constraints = [
            "CREATE CONSTRAINT article_id IF NOT EXISTS FOR (a:Article) REQUIRE a.id IS UNIQUE",
            "CREATE CONSTRAINT source_domain IF NOT EXISTS FOR (s:Source) REQUIRE s.domain IS UNIQUE", 
            "CREATE CONSTRAINT topic_name IF NOT EXISTS FOR (t:Topic) REQUIRE t.name IS UNIQUE",
            "CREATE CONSTRAINT entity_id IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE",
            "CREATE CONSTRAINT community_id IF NOT EXISTS FOR (c:Community) REQUIRE c.id IS UNIQUE"
        ]
        
        # Enhanced indexes for performance
        indexes = [
            "CREATE INDEX article_title_idx IF NOT EXISTS FOR (a:Article) ON (a.title)",
            "CREATE INDEX article_source_idx IF NOT EXISTS FOR (a:Article) ON (a.source)",
            "CREATE INDEX article_date_idx IF NOT EXISTS FOR (a:Article) ON (a.published_date)",
            "CREATE INDEX article_sentiment_idx IF NOT EXISTS FOR (a:Article) ON (a.sentiment)",
            "CREATE INDEX topic_frequency_idx IF NOT EXISTS FOR (t:Topic) ON (t.frequency)"
        ]
        
        async with self.driver.session() as session:
            # Create constraints
            for constraint in constraints:
                try:
                    await session.run(constraint)
                except Exception as e:
                    logger.debug(f"Constraint setup: {e}")
            
            # Create regular indexes
            for index in indexes:
                try:
                    await session.run(index)
                except Exception as e:
                    logger.debug(f"Index setup: {e}")
        
        logger.info("Enhanced Neo4j schema setup complete")
    
    async def _get_embedding_for_storage(self, text: str) -> Optional[List[float]]:
        """
        INTERNAL: Generate embeddings for article storage only
        
        This is only used internally for storing article embeddings when VECTORS_ENABLED=true
        Query embeddings for search should be handled by the intelligence service
        """
        if not self.openai_client:
            logger.debug(f"OpenAI client not available - cannot generate embedding for storage")
            return None
        
        # Cache check
        cache_key = hash(text[:500])
        if cache_key in self.embedding_cache:
            logger.debug(f"Cache hit for storage embedding")
            return self.embedding_cache[cache_key]
        
        try:
            response = await self.openai_client.embeddings.create(
                model=self.embedding_model,
                input=text[:8000]  # Limit input size for cost control
            )
            embedding = response.data[0].embedding
            self.embedding_cache[cache_key] = embedding
            logger.debug(f"Generated {len(embedding)}D embedding for storage")
            return embedding
        except Exception as e:
            logger.error(f"Failed to generate storage embedding: {e}")
            return None
    
    def _build_comprehensive_content(self, article: dict, analysis: dict) -> str:
        """Build comprehensive content string including all multimedia interpretations"""
        content_parts = []
        
        # Core article content
        if article.get('title'):
            content_parts.append(f"Title: {article['title']}")
        
        if article.get('content'):
            content_parts.append(f"Content: {article['content']}")
        
        # LLM analysis results
        if analysis.get('summary'):
            content_parts.append(f"Summary: {analysis['summary']}")
        
        if analysis.get('key_points'):
            content_parts.append(f"Key Points: {' '.join(analysis['key_points'])}")
        
        # Entity information
        entities = []
        if analysis.get('people'):
            entities.extend([f"Person: {p}" for p in analysis['people']])
        if analysis.get('organizations'):
            entities.extend([f"Organization: {o}" for o in analysis['organizations']])
        if analysis.get('locations'):
            entities.extend([f"Location: {l}" for l in analysis['locations']])
        if entities:
            content_parts.append(f"Entities: {' '.join(entities)}")
        
        # Topics
        if analysis.get('topics'):
            content_parts.append(f"Topics: {' '.join(analysis['topics'])}")
        
        # Multimedia content interpretations
        if analysis.get('image_analysis'):
            for img_analysis in analysis['image_analysis']:
                if isinstance(img_analysis, dict):
                    content_parts.append(f"Image Analysis: {img_analysis.get('description', '')}")
                else:
                    content_parts.append(f"Image Analysis: {img_analysis}")
        
        if analysis.get('pdf_content'):
            content_parts.append(f"PDF Content: {analysis['pdf_content']}")
        
        if analysis.get('video_transcript'):
            content_parts.append(f"Video Transcript: {analysis['video_transcript']}")
        
        # Metal Daily specific analysis
        if analysis.get('metal_daily_analysis'):
            metal_analysis = analysis['metal_daily_analysis']
            if isinstance(metal_analysis, dict):
                if metal_analysis.get('market_insights'):
                    content_parts.append(f"Metal Daily Insights: {metal_analysis['market_insights']}")
                if metal_analysis.get('price_analysis'):
                    content_parts.append(f"Price Analysis: {metal_analysis['price_analysis']}")
                if metal_analysis.get('trend_analysis'):
                    content_parts.append(f"Trend Analysis: {metal_analysis['trend_analysis']}")
            else:
                content_parts.append(f"Metal Daily Analysis: {metal_analysis}")
        
        # Additional metadata
        if article.get('author'):
            content_parts.append(f"Author: {article['author']}")
        
        if article.get('source'):
            content_parts.append(f"Source: {article['source']}")
        
        # Combine all content with separators
        comprehensive_text = " | ".join(content_parts)
        
        # Limit total size for embedding API (8000 chars max)
        if len(comprehensive_text) > 7500:
            comprehensive_text = comprehensive_text[:7500] + "..."
        
        return comprehensive_text
    
    async def store_article_with_enhanced_relationships(self, article: dict, analysis: dict) -> str:
        """
        Store article in Neo4j with symbolic relationships + optional vectors
        
        SYMBOLIC STORAGE (always happens):
        1. Create Article node with metadata
        2. Create Source/Entity/Topic nodes  
        3. Create relationships: PUBLISHED_BY, MENTIONS, COVERS
        
        VECTOR STORAGE (optional - if VECTORS_ENABLED=true):
        4. Generate embeddings for article content
        5. Add embedding properties to nodes: Article.embedding, Topic.embedding, etc.
        """
        
        article_id = article.get('id', f"article_{abs(hash(article.get('url', '')))}")
        
        logger.info(f"=== GRAPH RAG STORAGE ===")
        logger.info(f"Article: {article.get('title', 'No title')[:100]}...")
        
        # STEP 1: Generate embeddings for article storage (only if vectors enabled for storage)
        comprehensive_content = self._build_comprehensive_content(article, analysis)
        logger.info(f"Comprehensive content length: {len(comprehensive_content)} chars")
        
        embedding = None
        if self.vectors_enabled:
            embedding = await self._get_embedding_for_storage(comprehensive_content)
            logger.info(f"VECTOR STORAGE: Generated {len(embedding) if embedding else 0}D embedding")
        else:
            logger.info("VECTOR STORAGE: Skipped (vectors disabled - saving OpenAI costs)")
        
        async with self.driver.session() as session:
            try:
                # STEP 2: Create Article node (always)
                logger.info("SYMBOLIC: Creating Article node...")
                cypher_query = """
                    MERGE (a:Article {id: $id})
                    SET a.title = $title,
                        a.content = $content,
                        a.url = $url,
                        a.source = $source,
                        a.author = $author,
                        a.published_date = $published_date,
                        a.sentiment = $sentiment,
                        a.quality_score = $quality,
                        a.article_type = $article_type,
                        a.summary = $summary,
                        a.created_at = datetime()
                """
                
                params = {
                    'id': article_id,
                    'title': article.get('title', ''),
                    'content': article.get('content', ''),
                    'url': article.get('url', ''),
                    'source': article.get('source', ''),
                    'author': article.get('author', ''),
                    'published_date': article.get('published_date', ''),
                    'sentiment': analysis.get('sentiment', 0),
                    'quality': analysis.get('content_quality', 50),
                    'article_type': analysis.get('article_type', 'news'),
                    'summary': analysis.get('summary', '')
                }
                
                # Add embedding as additional property (if vectors enabled)
                if embedding:
                    cypher_query += ", a.embedding = $embedding"
                    params['embedding'] = embedding
                    logger.info("VECTOR: Adding embedding to Article node")
                
                await session.run(cypher_query, params)
                
                # STEP 3: Create Source relationship (symbolic graph)
                logger.info("SYMBOLIC: Creating Source relationship...")
                if article.get('source'):
                    await session.run("""
                        MATCH (a:Article {id: $article_id})
                        MERGE (s:Source {domain: $source_domain})
                        SET s.name = $source_name,
                            s.authority_score = $authority_score,
                            s.article_count = coalesce(s.article_count, 0) + 1
                        MERGE (a)-[:PUBLISHED_BY {confidence: $confidence}]->(s)
                    """, 
                        article_id=article_id,
                        source_domain=article['source'],
                        source_name=analysis.get('source_name', article['source']),
                        authority_score=analysis.get('source_authority', 50),
                        confidence=0.9
                    )
                
                # STEP 4: Create Entity relationships (symbolic + optional vectors)
                logger.info("SYMBOLIC: Creating Entity relationships...")
                entities = analysis.get('people', []) + analysis.get('organizations', []) + analysis.get('locations', [])
                
                for i, entity in enumerate(entities):
                    if isinstance(entity, str):
                        entity_name = entity
                        entity_type = "UNKNOWN"
                        confidence = 0.5
                    else:
                        entity_name = entity.get('name', str(entity))
                        entity_type = entity.get('type', 'UNKNOWN')
                        confidence = entity.get('confidence', 0.7)
                    
                    # SYMBOLIC: Create Entity node and MENTIONS relationship (always)
                    entity_params = {
                        'article_id': article_id,
                        'entity_name': entity_name,
                        'entity_type': entity_type,
                        'confidence': confidence
                    }
                    
                    entity_query = """
                        MATCH (a:Article {id: $article_id})
                        MERGE (e:Entity {name: $entity_name})
                        SET e.type = $entity_type,
                            e.mention_count = coalesce(e.mention_count, 0) + 1
                        MERGE (a)-[:MENTIONS {confidence: $confidence}]->(e)
                    """
                    
                    # VECTOR: Add embedding to Entity node (optional)
                    if self.vectors_enabled:
                        entity_embedding = await self._get_embedding_for_storage(entity_name)
                        if entity_embedding:
                            entity_query += " SET e.embedding = $embedding"
                            entity_params['embedding'] = entity_embedding
                            logger.debug(f"VECTOR: Added embedding to Entity '{entity_name}'")
                    
                    await session.run(entity_query, entity_params)
                
                # STEP 5: Create Topic relationships (symbolic + optional vectors)
                logger.info("SYMBOLIC: Creating Topic relationships...")
                topics = analysis.get('topics', [])
                
                for topic in topics:
                    topic_name = topic if isinstance(topic, str) else topic.get('name', str(topic))
                    topic_weight = topic.get('weight', 1.0) if isinstance(topic, dict) else 1.0
                    
                    # SYMBOLIC: Create Topic node and COVERS relationship (always)
                    topic_params = {
                        'article_id': article_id,
                        'topic_name': topic_name,
                        'weight': topic_weight,
                        'sentiment': analysis.get('sentiment', 0)
                    }
                    
                    topic_query = """
                        MATCH (a:Article {id: $article_id})
                        MERGE (t:Topic {name: $topic_name})
                        SET t.frequency = coalesce(t.frequency, 0) + 1,
                            t.avg_sentiment = coalesce(
                                (t.avg_sentiment * (t.frequency - 1) + $sentiment) / t.frequency, 
                                $sentiment
                            )
                        MERGE (a)-[:COVERS {weight: $weight}]->(t)
                    """
                    
                    # VECTOR: Add embedding to Topic node (optional)
                    if self.vectors_enabled:
                        topic_embedding = await self._get_embedding_for_storage(topic_name)
                        if topic_embedding:
                            topic_query += " SET t.embedding = $embedding"
                            topic_params['embedding'] = topic_embedding
                            logger.debug(f"VECTOR: Added embedding to Topic '{topic_name}'")
                    
                    await session.run(topic_query, topic_params)
                
                # Summary
                entities_count = len(entities)
                topics_count = len(topics)
                vectors_status = "with vectors" if embedding else "symbolic only"
                
                logger.info(f"✅ Stored article {article_id} {vectors_status}")
                logger.info(f"   Relations: {entities_count} entities, {topics_count} topics")
                return article_id
                
            except Exception as e:
                logger.error(f"Failed to store article in graph: {e}")
                raise
    
    async def vector_similarity_search(self, query_embedding: List[float], limit: int = 10) -> List[dict]:
        """
        VECTOR SEARCH: Always available - searches existing embeddings in Neo4j
        
        This function works regardless of VECTORS_ENABLED setting:
        - VECTORS_ENABLED=true: Can generate query embeddings + search stored embeddings
        - VECTORS_ENABLED=false: Can still search existing embeddings (if any exist from before)
        
        The env setting only controls whether we STORE new embeddings, not whether we SEARCH existing ones
        """
        if not query_embedding:
            logger.debug("No query embedding provided - skipping vector search")
            return []
        
        async with self.driver.session() as session:
            # Direct similarity calculation with stored embeddings
            return await self._direct_vector_search(query_embedding, limit, session)
    
    async def _direct_vector_search(self, query_embedding: List[float], limit: int, session) -> List[dict]:
        """
        Direct vector similarity calculation using stored embeddings
        
        This method ALWAYS works regardless of VECTORS_ENABLED setting:
        - Searches existing Article.embedding properties in Neo4j
        - Calculates cosine similarity with query embedding
        - Returns ranked results by similarity score
        """
        # Get all articles that have embeddings stored (from when vectors were enabled)
        result = await session.run("""
            MATCH (a:Article) 
            WHERE a.embedding IS NOT NULL
            RETURN a.id, a.title, a.source, a.summary, a.sentiment, a.embedding
            LIMIT 100
        """)
        
        articles = []
        query_vector = np.array(query_embedding).reshape(1, -1)
        
        async for record in result:
            article_embedding = np.array(record['a.embedding']).reshape(1, -1)
            similarity = cosine_similarity(query_vector, article_embedding)[0][0]
            
            articles.append({
                'id': record['a.id'],
                'title': record['a.title'],
                'source': record['a.source'],
                'summary': record['a.summary'],
                'sentiment': record['a.sentiment'],
                'vector_score': float(similarity),
                'discovery_method': 'vector_similarity'
            })
        
        # Sort by similarity and return top results
        articles.sort(key=lambda x: x['vector_score'], reverse=True)
        return articles[:limit]
    
    async def detect_communities(self, min_community_size: int = 3) -> List[dict]:
        """Detect article communities using topic and entity relationships"""
        
        async with self.driver.session() as session:
            # Direct community detection using topic/entity overlap
            # Get articles with their connections for community analysis
            result = await session.run("""
                MATCH (a:Article)
                OPTIONAL MATCH (a)-[:COVERS]->(t:Topic)<-[:COVERS]-(related:Article)
                WHERE a <> related
                WITH a, collect(DISTINCT related.id) as connected_articles
                RETURN a.id, a.title, a.source, a.sentiment, connected_articles
                ORDER BY size(connected_articles) DESC
            """)
            
            # Build communities from connection data
            article_connections = {}
            async for record in result:
                article_id = record['a.id']
                connected = record['connected_articles']
                if len(connected) >= min_community_size - 1:  # Has enough connections
                    article_connections[article_id] = {
                        'id': article_id,
                        'title': record['a.title'],
                        'source': record['a.source'],
                        'sentiment': record['a.sentiment'],
                        'connections': connected
                    }
            
            # Simple community detection based on shared connections
            communities = []
            processed = set()
            
            for article_id, article_data in article_connections.items():
                if article_id in processed:
                    continue
                
                # Find articles with overlapping connections
                community_articles = [article_data]
                processed.add(article_id)
                
                for other_id, other_data in article_connections.items():
                    if other_id in processed:
                        continue
                    
                    # Check connection overlap
                    overlap = set(article_data['connections']).intersection(
                        set(other_data['connections'])
                    )
                    
                    if len(overlap) >= 1:  # Shared connection threshold
                        community_articles.append(other_data)
                        processed.add(other_id)
                
                if len(community_articles) >= min_community_size:
                    communities.append({
                        'id': f"community_{len(communities)}",
                        'size': len(community_articles),
                        'articles': community_articles,
                        'detection_method': 'connection_overlap'
                    })
            
            logger.info(f"Detected {len(communities)} communities using connection analysis")
            return communities
    
    
    async def hybrid_search(self, query: str, search_params: dict = None) -> Dict[str, List[dict]]:
        """
        HYBRID SEARCH: Combines vector + graph + text search
        
        Vector search behavior based on env settings:
        - VECTORS_ENABLED=true: Generate query embedding + search existing embeddings
        - VECTORS_ENABLED=false: Skip query embedding generation, but still search any existing embeddings
        """
        
        if not search_params:
            search_params = {}
        
        results = {
            'vector_results': [],
            'graph_results': [],
            'text_results': [],
            'hybrid_score_results': []
        }
        
        # Query embedding should be provided by intelligent search
        # This service is only responsible for searching stored embeddings, not generating query embeddings
        query_embedding = search_params.get('query_embedding')
        if query_embedding:
            logger.info(f"VECTOR SEARCH: Received query embedding for search")
        else:
            logger.info(f"VECTOR SEARCH: No query embedding provided - skipping vector search")
        
        async with self.driver.session() as session:
            try:
                # 1. Vector similarity search - ALWAYS attempt if we have query embedding
                # This searches existing embeddings in Neo4j regardless of current VECTORS_ENABLED setting
                if query_embedding:
                    results['vector_results'] = await self.vector_similarity_search(
                        query_embedding, 
                        limit=search_params.get('vector_limit', 10)
                    )
                    logger.info(f"VECTOR SEARCH: Found {len(results['vector_results'])} results")
                else:
                    logger.info("VECTOR SEARCH: Skipped (no query embedding available)")
                
                # 2. Graph traversal search (relationship-based)
                graph_query = """
                    MATCH (a:Article)
                    WHERE any(term IN $search_terms WHERE 
                        toLower(a.title) CONTAINS toLower(term) OR
                        toLower(coalesce(a.summary, '')) CONTAINS toLower(term)
                    )
                    OPTIONAL MATCH (a)-[:COVERS]->(t:Topic)<-[:COVERS]-(related:Article)
                    OPTIONAL MATCH (a)-[:MENTIONS]->(e:Entity)<-[:MENTIONS]-(entity_related:Article)
                    
                    WITH a, collect(DISTINCT related) as topic_related, 
                         collect(DISTINCT entity_related) as entity_related
                    
                    RETURN a.id, a.title, a.source, a.url, a.summary, a.sentiment,
                           size(topic_related) as topic_connections,
                           size(entity_related) as entity_connections,
                           (size(topic_related) + size(entity_related)) as total_connections
                    ORDER BY total_connections DESC, a.sentiment DESC
                    LIMIT $limit
                """
                
                search_terms = query.split()
                graph_result = await session.run(graph_query, 
                    search_terms=search_terms,
                    limit=search_params.get('graph_limit', 10)
                )
                
                async for record in graph_result:
                    results['graph_results'].append({
                        'id': record['a.id'],
                        'title': record['a.title'],
                        'source': record['a.source'],
                        'url': record['a.url'],
                        'summary': record['a.summary'],
                        'sentiment': record['a.sentiment'],
                        'topic_connections': record['topic_connections'],
                        'entity_connections': record['entity_connections'],
                        'total_connections': record['total_connections'],
                        'discovery_method': 'graph_traversal'
                    })
                
                # 3. Text search (keyword-based)
                text_query = """
                    MATCH (a:Article)
                    WHERE any(term IN $search_terms WHERE 
                        toLower(a.title) CONTAINS toLower(term) OR
                        toLower(coalesce(a.content, '')) CONTAINS toLower(term) OR
                        toLower(coalesce(a.summary, '')) CONTAINS toLower(term)
                    )
                    RETURN a.id, a.title, a.source, a.url, a.summary, a.sentiment, a.quality_score
                    ORDER BY a.quality_score DESC, a.sentiment DESC
                    LIMIT $limit
                """
                
                text_result = await session.run(text_query,
                    search_terms=search_terms,
                    limit=search_params.get('text_limit', 15)
                )
                
                async for record in text_result:
                    results['text_results'].append({
                        'id': record['a.id'],
                        'title': record['a.title'],
                        'source': record['a.source'],
                        'url': record['a.url'],
                        'summary': record['a.summary'],
                        'sentiment': record['a.sentiment'],
                        'quality_score': record['a.quality_score'],
                        'discovery_method': 'text_search'
                    })
                
                # 4. Hybrid scoring - combine all methods
                results['hybrid_score_results'] = await self._calculate_hybrid_scores(
                    results, query_embedding
                )
                
                logger.info(f"Hybrid search completed: {len(results['vector_results'])} vector, "
                          f"{len(results['graph_results'])} graph, {len(results['text_results'])} text")
                
                return results
                
            except Exception as e:
                logger.error(f"Hybrid search failed: {e}")
                return results
    
    async def _calculate_hybrid_scores(self, results: Dict[str, List[dict]], 
                                     query_embedding: List[float]) -> List[dict]:
        """Calculate hybrid scores combining vector, graph, and text relevance"""
        
        all_articles = {}
        
        # Collect all unique articles with their scores
        for method, articles in results.items():
            if method == 'hybrid_score_results':
                continue
                
            for i, article in enumerate(articles):
                article_id = article['id']
                if article_id not in all_articles:
                    all_articles[article_id] = {
                        **article,
                        'scores': {'vector': 0, 'graph': 0, 'text': 0},
                        'ranks': {'vector': 999, 'graph': 999, 'text': 999}
                    }
                
                # Add method-specific scores
                if method == 'vector_results':
                    all_articles[article_id]['scores']['vector'] = article.get('vector_score', 0)
                    all_articles[article_id]['ranks']['vector'] = i + 1
                elif method == 'graph_results':
                    # Normalize graph connections to 0-1 score
                    max_connections = max([a.get('total_connections', 0) for a in articles], default=1)
                    all_articles[article_id]['scores']['graph'] = article.get('total_connections', 0) / max(max_connections, 1)
                    all_articles[article_id]['ranks']['graph'] = i + 1
                elif method == 'text_results':
                    # Normalize quality score to 0-1
                    all_articles[article_id]['scores']['text'] = article.get('quality_score', 50) / 100
                    all_articles[article_id]['ranks']['text'] = i + 1
        
        # Calculate hybrid scores with weighted combination
        hybrid_results = []
        weights = {'vector': 0.4, 'graph': 0.35, 'text': 0.25}  # Prioritize semantic similarity
        
        for article_id, article_data in all_articles.items():
            # Weighted score combination
            hybrid_score = sum(
                weights[method] * score 
                for method, score in article_data['scores'].items()
            )
            
            # Rank-based bonus (lower rank = higher bonus)
            rank_bonus = sum(
                weights[method] * (1.0 / max(rank, 1)) * 0.1
                for method, rank in article_data['ranks'].items()
            )
            
            final_score = hybrid_score + rank_bonus
            
            hybrid_results.append({
                **{k: v for k, v in article_data.items() if k not in ['scores', 'ranks']},
                'hybrid_score': final_score,
                'component_scores': article_data['scores'],
                'discovery_ranks': article_data['ranks'],
                'discovery_method': 'hybrid_search'
            })
        
        # Sort by hybrid score
        hybrid_results.sort(key=lambda x: x['hybrid_score'], reverse=True)
        
        logger.info(f"Calculated hybrid scores for {len(hybrid_results)} articles")
        return hybrid_results[:15]  # Return top 15 hybrid results
    
    async def generate_hierarchical_summary(self, community_id: str = None) -> dict:
        """Generate hierarchical summary of knowledge graph communities"""
        
        async with self.driver.session() as session:
            try:
                if community_id:
                    # Get specific community
                    communities = [{'id': community_id}]
                else:
                    # Get all communities
                    communities = await self.detect_communities()
                
                summaries = []
                
                for community in communities[:5]:  # Limit to top 5 communities
                    # Get community articles and relationships
                    community_data = await session.run("""
                        MATCH (a:Article)
                        WHERE a.id IN $article_ids
                        OPTIONAL MATCH (a)-[:COVERS]->(t:Topic)
                        OPTIONAL MATCH (a)-[:MENTIONS]->(e:Entity)
                        
                        RETURN collect(DISTINCT {
                            title: a.title,
                            summary: a.summary,
                            sentiment: a.sentiment,
                            source: a.source
                        }) as articles,
                        collect(DISTINCT t.name) as topics,
                        collect(DISTINCT e.name) as entities,
                        avg(a.sentiment) as avg_sentiment,
                        avg(a.quality_score) as avg_quality
                    """, article_ids=[a['id'] for a in community.get('articles', [])])
                    
                    community_record = await community_data.single()
                    if community_record:
                        summaries.append({
                            'community_id': community['id'],
                            'size': len(community_record['articles']),
                            'articles': community_record['articles'],
                            'dominant_topics': community_record['topics'][:5],
                            'key_entities': community_record['entities'][:10],
                            'avg_sentiment': community_record['avg_sentiment'],
                            'avg_quality': community_record['avg_quality'],
                            'detection_method': community.get('detection_method', 'manual')
                        })
                
                return {
                    'total_communities': len(summaries),
                    'community_summaries': summaries,
                    'generation_timestamp': json.dumps(str(np.datetime64('now'))),
                    'method': 'hierarchical_graph_analysis'
                }
                
            except Exception as e:
                logger.error(f"Hierarchical summary generation failed: {e}")
                raise
    
    async def enhanced_search(self, query: str, search_type: str = "hybrid") -> Dict[str, Any]:
        """Main search interface with all enhanced capabilities"""
        
        logger.info(f"Enhanced Graph RAG search: '{query}' (type: {search_type})")
        
        try:
            if search_type == "vector":
                query_embedding = await self.get_embedding(query)
                results = await self.vector_similarity_search(query_embedding)
                return {'results': results, 'method': 'vector_only'}
            
            elif search_type == "graph":
                # Traditional graph traversal
                graph_results = await self.search_graph({'key_terms': query.split()})
                return {'results': graph_results, 'method': 'graph_only'}
            
            elif search_type == "hybrid":
                # Full hybrid search with all methods
                hybrid_results = await self.hybrid_search(query)
                return {
                    'results': hybrid_results,
                    'method': 'hybrid_search',
                    'component_results': {
                        'vector_count': len(hybrid_results.get('vector_results', [])),
                        'graph_count': len(hybrid_results.get('graph_results', [])),
                        'text_count': len(hybrid_results.get('text_results', []))
                    }
                }
            
            elif search_type == "community":
                # Community-based discovery
                communities = await self.detect_communities()
                hierarchical_summary = await self.generate_hierarchical_summary()
                return {
                    'results': communities,
                    'hierarchical_summary': hierarchical_summary,
                    'method': 'community_detection'
                }
            
            else:
                # Default to hybrid
                return await self.enhanced_search(query, "hybrid")
                
        except Exception as e:
            logger.error(f"Enhanced search failed: {e}")
            raise
    
    # Keep existing methods for backward compatibility
    async def search_graph(self, query_params: dict) -> List[dict]:
        """Legacy search method for backward compatibility"""
        return await self._legacy_search_graph(query_params)
    
    async def _legacy_search_graph(self, query_params: dict) -> List[dict]:
        """Original search implementation for backward compatibility"""
        
        async with self.driver.session() as session:
            try:
                # Build dynamic Cypher query based on parameters
                cypher_parts = ["MATCH (a:Article)"]
                where_clauses = []
                params = {}
                
                # Add entity filters
                if query_params.get('entities'):
                    cypher_parts.append("MATCH (a)-[:MENTIONS]->(e:Entity)")
                    where_clauses.append("e.name IN $entities")
                    params['entities'] = query_params['entities']
                
                # Add topic filters  
                if query_params.get('topics'):
                    cypher_parts.append("MATCH (a)-[:COVERS]->(t:Topic)")
                    where_clauses.append("t.name IN $topics")
                    params['topics'] = query_params['topics']
                
                # Add source filters
                if query_params.get('sources'):
                    cypher_parts.append("MATCH (a)-[:PUBLISHED_BY]->(s:Source)")
                    where_clauses.append("s.domain IN $sources")
                    params['sources'] = query_params['sources']
                
                # Add text search
                if query_params.get('key_terms'):
                    text_conditions = []
                    for i, term in enumerate(query_params['key_terms']):
                        text_conditions.append(f"a.title CONTAINS $term{i} OR a.content CONTAINS $term{i}")
                        params[f'term{i}'] = term
                    
                    if text_conditions:
                        where_clauses.append(f"({' OR '.join(text_conditions)})")
                
                # Build complete query
                cypher_query = " ".join(cypher_parts)
                if where_clauses:
                    cypher_query += " WHERE " + " AND ".join(where_clauses)
                
                cypher_query += """
                    RETURN a.id, a.title, a.source, a.published_date, a.summary, 
                           a.sentiment, a.quality_score
                    ORDER BY a.created_at DESC 
                    LIMIT $limit
                """
                params['limit'] = query_params.get('limit', 20)
                
                result = await session.run(cypher_query, params)
                
                articles = []
                async for record in result:
                    articles.append(dict(record))
                
                logger.info(f"Legacy graph search returned {len(articles)} articles")
                return articles
                
            except Exception as e:
                logger.error(f"Legacy graph search failed: {e}")
                raise
    
    async def find_related_articles(self, article_id: str) -> Dict[str, List[dict]]:
        """Enhanced related articles using vector similarity + graph relationships"""
        
        async with self.driver.session() as session:
            try:
                # Get the target article with its embedding
                target_result = await session.run("""
                    MATCH (a:Article {id: $id})
                    RETURN a.title, a.embedding, a.summary
                """, id=article_id)
                
                target_record = await target_result.single()
                if not target_record:
                    return {"error": "Article not found"}
                
                target_embedding = target_record['a.embedding']
                
                # 1. Vector similarity if embeddings available
                vector_related = []
                if target_embedding:
                    vector_related = await self.vector_similarity_search(target_embedding, limit=5)
                    # Remove the target article itself
                    vector_related = [a for a in vector_related if a['id'] != article_id]
                
                # 2. Traditional graph relationships (enhanced)
                topic_related = await session.run("""
                    MATCH (a1:Article {id: $id})-[r1:COVERS]->(t:Topic)<-[r2:COVERS]-(a2:Article)
                    WHERE a1 <> a2
                    RETURN a2.id, a2.title, a2.source, a2.sentiment,
                           count(t) as shared_topics,
                           avg(r1.weight * r2.weight) as topic_strength
                    ORDER BY shared_topics DESC, topic_strength DESC 
                    LIMIT 8
                """, id=article_id)
                
                topic_results = []
                async for record in topic_related:
                    topic_results.append({
                        **dict(record),
                        'discovery_method': 'topic_similarity'
                    })
                
                # 3. Entity-based relationships (enhanced)
                entity_related = await session.run("""
                    MATCH (a1:Article {id: $id})-[r1:MENTIONS]->(e:Entity)<-[r2:MENTIONS]-(a2:Article)
                    WHERE a1 <> a2
                    RETURN a2.id, a2.title, a2.source, a2.sentiment,
                           count(e) as shared_entities,
                           avg(r1.confidence * r2.confidence) as entity_strength
                    ORDER BY shared_entities DESC, entity_strength DESC
                    LIMIT 8
                """, id=article_id)
                
                entity_results = []
                async for record in entity_related:
                    entity_results.append({
                        **dict(record),
                        'discovery_method': 'entity_similarity'
                    })
                
                return {
                    "vector_related": vector_related,
                    "topic_related": topic_results,
                    "entity_related": entity_results,
                    "total_found": len(vector_related) + len(topic_results) + len(entity_results)
                }
                
            except Exception as e:
                logger.error(f"Enhanced related articles search failed: {e}")
                raise
    
    async def get_trending_topics_with_communities(self, hours: int = 24) -> dict:
        """Get trending topics with community detection and hierarchical insights"""
        
        async with self.driver.session() as session:
            try:
                # Basic trending topics
                trending_result = await session.run("""
                    MATCH (a:Article)-[r:COVERS]->(t:Topic)
                    WHERE a.created_at > datetime() - duration({hours: $hours})
                    RETURN t.name, t.embedding,
                           count(a) as mentions, 
                           avg(a.sentiment) as avg_sentiment,
                           avg(r.weight) as avg_weight,
                           collect(DISTINCT a.source)[0..5] as sources
                    ORDER BY mentions DESC, avg_weight DESC
                    LIMIT 20
                """, hours=hours)
                
                trending_topics = []
                topic_embeddings = []
                
                async for record in trending_result:
                    topic_data = {
                        'name': record['t.name'],
                        'mentions': record['mentions'],
                        'avg_sentiment': record['avg_sentiment'],
                        'avg_weight': record['avg_weight'],
                        'sources': record['sources']
                    }
                    trending_topics.append(topic_data)
                    
                    # Collect embeddings for clustering
                    if record['t.embedding']:
                        topic_embeddings.append(record['t.embedding'])
                    else:
                        topic_embeddings.append([0] * 1536)  # Placeholder
                
                # Detect topic communities using embeddings
                topic_communities = []
                if len(topic_embeddings) >= 3:
                    try:
                        embeddings_array = np.array(topic_embeddings)
                        similarity_matrix = cosine_similarity(embeddings_array)
                        
                        # Hierarchical clustering of topics
                        clustering = AgglomerativeClustering(
                            n_clusters=None,
                            distance_threshold=0.3,
                            metric='precomputed',
                            linkage='average'
                        )
                        
                        distance_matrix = 1.0 - similarity_matrix
                        cluster_labels = clustering.fit_predict(distance_matrix)
                        
                        # Group topics by cluster
                        clusters = {}
                        for i, label in enumerate(cluster_labels):
                            if label not in clusters:
                                clusters[label] = []
                            clusters[label].append({
                                **trending_topics[i],
                                'topic_index': i
                            })
                        
                        # Create community summaries
                        for cluster_id, cluster_topics in clusters.items():
                            if len(cluster_topics) >= 2:  # Minimum community size
                                topic_communities.append({
                                    'community_id': f"topic_cluster_{cluster_id}",
                                    'size': len(cluster_topics),
                                    'topics': cluster_topics,
                                    'total_mentions': sum(t['mentions'] for t in cluster_topics),
                                    'avg_sentiment': np.mean([t['avg_sentiment'] for t in cluster_topics if t['avg_sentiment']]),
                                    'dominant_sources': list(set(
                                        source for t in cluster_topics 
                                        for source in t['sources']
                                    ))[:5]
                                })
                        
                        logger.info(f"Detected {len(topic_communities)} topic communities")
                        
                    except Exception as clustering_error:
                        logger.error(f"Topic clustering failed: {clustering_error}")
                        raise
                
                return {
                    'trending_topics': trending_topics,
                    'topic_communities': topic_communities,
                    'time_window_hours': hours,
                    'total_topics_analyzed': len(trending_topics),
                    'communities_detected': len(topic_communities)
                }
                
            except Exception as e:
                logger.error(f"Enhanced trending analysis failed: {e}")
                raise
    
    async def clear_all_data(self):
        """Clear all data from Neo4j database"""
        if not self.driver:
            await self.connect()
            
        async with self.driver.session() as session:
            try:
                # Delete all relationships first
                await session.run("MATCH ()-[r]-() DELETE r")
                logger.info("Cleared all relationships from Neo4j")
                
                # Then delete all nodes
                await session.run("MATCH (n) DELETE n")
                logger.info("Cleared all nodes from Neo4j")
                
                # Clear any indexes or constraints that might need rebuilding
                await self.setup_enhanced_schema()
                logger.info("Neo4j database completely cleared and reinitialized")
                
            except Exception as e:
                logger.error(f"Failed to clear Neo4j data: {e}")
                raise

    async def close(self):
        """Close connections"""
        if self.driver:
            await self.driver.close()
            logger.info("Enhanced Graph RAG service closed")
    
    # Alias methods for backward compatibility
    async def store_article(self, article: dict) -> str:
        """Alias for store_article_with_enhanced_relationships - backward compatibility"""
        # Extract analysis from article or create minimal analysis
        analysis = article.get('llm_analysis', {})
        if not analysis:
            # Create minimal analysis if none exists
            analysis = {
                'title': article.get('title', ''),
                'summary': article.get('summary', article.get('content', '')[:200] + '...' if article.get('content') else ''),
                'entities': article.get('entities', []),
                'topics': article.get('topics', []),
                'sentiment': article.get('sentiment', 0.0),
                'quality_score': article.get('quality_score', 50)
            }
        
        return await self.store_article_with_enhanced_relationships(article, analysis)
    
    async def build_relationships(self, limit: int = None) -> int:
        """Build additional relationships between existing articles - compatibility method"""
        try:
            async with self.driver.session() as session:
                # Count existing relationships
                existing_result = await session.run("""
                    MATCH ()-[r:RELATED_TO]->()
                    RETURN count(r) as count
                """)
                existing_count = (await existing_result.single())['count']
                
                # Build topic-based relationships
                topic_result = await session.run("""
                    MATCH (a1:Article)-[:COVERS]->(t:Topic)<-[:COVERS]-(a2:Article)
                    WHERE a1 <> a2
                    AND NOT EXISTS((a1)-[:RELATED_TO]-(a2))
                    WITH a1, a2, count(t) as shared_topics
                    WHERE shared_topics >= 2
                    CREATE (a1)-[:RELATED_TO {strength: shared_topics, type: 'topic_similarity'}]->(a2)
                    RETURN count(*) as new_relationships
                    LIMIT $limit
                """, limit=limit or 1000)
                
                topic_relationships = (await topic_result.single())['new_relationships']
                
                # Build entity-based relationships  
                entity_result = await session.run("""
                    MATCH (a1:Article)-[:MENTIONS]->(e:Entity)<-[:MENTIONS]-(a2:Article)
                    WHERE a1 <> a2
                    AND NOT EXISTS((a1)-[:RELATED_TO]-(a2))
                    WITH a1, a2, count(e) as shared_entities
                    WHERE shared_entities >= 1
                    CREATE (a1)-[:RELATED_TO {strength: shared_entities, type: 'entity_similarity'}]->(a2)
                    RETURN count(*) as new_relationships
                    LIMIT $limit
                """, limit=limit or 1000)
                
                entity_relationships = (await entity_result.single())['new_relationships']
                
                total_new = topic_relationships + entity_relationships
                logger.info(f"Built {total_new} new relationships ({topic_relationships} topic-based, {entity_relationships} entity-based)")
                
                return total_new
                
        except Exception as e:
            logger.error(f"Failed to build relationships: {e}")
            return 0

# Backward compatibility alias
GraphRAGService = EnhancedGraphRAGService