# Article Clustering System - Development Ready

## Multi-Role Expert Analysis Summary

**Product Owner Focus**: MVP with 200 articles → rapid clustering validation → iterate  
**CTO Focus**: Local files → Claude Sonnet 4 → Neo4j graph → cloud transition paths  
**Data Engineer Focus**: Graph RAG with cluster-article-similarity relationships in Neo4j  
**AI/ML Engineer Focus**: Claude Sonnet 4 for ALL clustering - no sklearn/DBSCAN/k-means

## Overview
Development-ready article clustering starting with local files and Claude Sonnet 4, designed for rapid iteration and intelligent content grouping through LLM-first architecture.

## Local-First Development Architecture

### Service Abstraction Pattern
```python
# Abstract interface for clustering transitions
class ClusteringService:
    """Abstraction: Local files → Claude Sonnet 4 → Neo4j → cloud"""
    async def cluster_articles(self, articles: List[dict]) -> dict
    async def find_similar_articles(self, article_id: str, limit: int) -> List[dict]
    async def store_clusters(self, clustering_result: dict) -> bool

# Local development implementation
class LocalClusteringService(ClusteringService):
    """Claude Sonnet 4 + local file storage"""
    def __init__(self, data_path: str = "./data/clusters")

# Production implementation
class GraphClusteringService(ClusteringService):
    """Claude Sonnet 4 + Neo4j for production Graph RAG"""
    def __init__(self, neo4j_uri: str, anthropic_api_key: str)
```

### LLM-First Clustering Engine (Claude Sonnet 4)
```python
from anthropic import Anthropic

class ClaudeClusteringEngine:
    """Claude Sonnet 4 for ALL article clustering - NO traditional ML algorithms"""
    
    def __init__(self):
        self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self.similarity_threshold = 0.75
        
    ARTICLE_CLUSTERING_PROMPT = """
    Analyze these articles and group them into coherent clusters based on content similarity.
    
    Articles to analyze:
    {articles}
    
    Clustering criteria:
    1. TOPIC SIMILARITY - Articles covering the same subjects or themes
    2. EVENT RELATIONSHIP - Articles about related events or developments
    3. ENTITY OVERLAP - Articles mentioning the same people, organizations, locations
    4. TEMPORAL RELEVANCE - Articles from similar timeframes or covering ongoing stories
    5. CONTENT TYPE - Similar formats (news reports, analysis, opinions)
    6. GEOGRAPHICAL SCOPE - Articles covering the same regions or locations
    
    For each cluster, provide:
    - Cluster theme/topic
    - Articles belonging to the cluster (by index)
    - Reasoning for grouping
    - Key themes and entities
    - Cluster quality score (0.0-1.0)
    
    Return as JSON:
    {{
        "clusters": [
            {{
                "cluster_id": <unique_id>,
                "theme": <main topic/theme>,
                "articles": [<list of article indices>],
                "reasoning": <explanation for grouping>,
                "key_entities": [<list of main entities>],
                "key_topics": [<list of main topics>],
                "geographical_scope": <scope of coverage>,
                "time_span": <temporal coverage>,
                "cluster_quality": <float 0.0-1.0>,
                "representative_article": <index of most representative article>
            }}
        ],
        "outliers": [<indices of articles that don't fit well in any cluster>],
        "cluster_count": <total number of clusters>,
        "clustering_quality": <overall clustering quality 0.0-1.0>,
        "clustering_reasoning": <explanation of overall clustering approach>
    }}
    """
    
    async def cluster_articles_claude(self, articles: List[dict]) -> dict:
        """Cluster articles using Claude Sonnet 4 - handles ALL domains and languages"""
        
        try:
            # Prepare article summaries for clustering
            article_summaries = []
            for i, article in enumerate(articles):
                summary = f"""
                Index: {i}
                Title: {article['title']}
                Content: {article['content'][:1000]}...
                Published: {article.get('published_date', 'Unknown')}
                Source: {article.get('source', 'Unknown')}
                """
                article_summaries.append(summary)
            
            # Limit to manageable batch size for Claude
            batch_size = 50  # Claude can handle analysis of 50 articles effectively
            if len(articles) > batch_size:
                article_summaries = article_summaries[:batch_size]
                articles = articles[:batch_size]
            
            prompt = self.ARTICLE_CLUSTERING_PROMPT.format(
                articles="\n---\n".join(article_summaries)
            )
            
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=4000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            # Parse Claude's JSON response
            import json
            result = json.loads(response.content[0].text)
            
            # Add metadata
            result['clustered_at'] = datetime.now().isoformat()
            result['model'] = 'claude-3-5-sonnet-20241022'
            result['articles_processed'] = len(articles)
            
            # Validate cluster quality
            if result['clustering_quality'] < self.similarity_threshold:
                result['low_quality_warning'] = True
            
            return result
            
        except Exception as e:
            logger.error(f"Claude article clustering failed: {e}")
            return {
                'clusters': [],
                'outliers': [],
                'cluster_count': 0,
                'clustering_quality': 0.0,
                'error': str(e)
            }
    
    async def find_similar_articles_claude(self, target_article: dict, 
                                         candidate_articles: List[dict]) -> List[dict]:
        """Find articles similar to a target article using Claude"""
        
        SIMILARITY_PROMPT = """
        Find articles similar to the target article from the candidate list.
        
        Target Article:
        Title: {target_title}
        Content: {target_content}
        
        Candidate Articles:
        {candidates}
        
        For each candidate, assess similarity based on:
        1. Topic overlap and thematic similarity
        2. Entity mentions (people, organizations, locations)
        3. Event relationships
        4. Content type and perspective
        5. Temporal relevance
        
        Return as JSON:
        {{
            "similar_articles": [
                {{
                    "article_index": <index>,
                    "similarity_score": <float 0.0-1.0>,
                    "similarity_reasons": [<list of similarity factors>],
                    "common_entities": [<shared entities>],
                    "common_topics": [<shared topics>]
                }}
            ]
        }}
        
        Only include articles with similarity_score >= 0.6
        """
        
        try:
            # Prepare candidate summaries
            candidate_summaries = []
            for i, article in enumerate(candidate_articles):
                summary = f"""
                Index: {i}
                Title: {article['title']}
                Content: {article['content'][:800]}...
                """
                candidate_summaries.append(summary)
            
            prompt = SIMILARITY_PROMPT.format(
                target_title=target_article['title'],
                target_content=target_article['content'][:1000],
                candidates="\n---\n".join(candidate_summaries)
            )
            
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            result = json.loads(response.content[0].text)
            
            # Sort by similarity score
            similar_articles = sorted(
                result['similar_articles'], 
                key=lambda x: x['similarity_score'], 
                reverse=True
            )
            
            return similar_articles
            
        except Exception as e:
            logger.error(f"Claude similarity search failed: {e}")
            return []
```

### Local Development Storage (SQLite)
```sql
-- Start simple, iterate fast
CREATE TABLE article_clusters (
    id INTEGER PRIMARY KEY,
    cluster_id TEXT NOT NULL,
    theme TEXT NOT NULL,
    article_ids TEXT, -- JSON array of article IDs
    key_entities TEXT, -- JSON array
    key_topics TEXT, -- JSON array
    geographical_scope TEXT,
    time_span TEXT,
    cluster_quality REAL NOT NULL,
    representative_article_id TEXT,
    reasoning TEXT,
    model_used TEXT DEFAULT 'claude-3-5-sonnet-20241022',
    clustered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    graph_relationships TEXT -- Future Neo4j preparation
);

CREATE TABLE article_similarities (
    id INTEGER PRIMARY KEY,
    article_a_id TEXT NOT NULL,
    article_b_id TEXT NOT NULL,
    similarity_score REAL NOT NULL,
    similarity_reasons TEXT, -- JSON array
    common_entities TEXT, -- JSON array
    common_topics TEXT, -- JSON array
    model_used TEXT DEFAULT 'claude-3-5-sonnet-20241022',
    calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_cluster_theme ON article_clusters(theme);
CREATE INDEX idx_similarity_score ON article_similarities(similarity_score);
```

### Production Graph Schema (Neo4j)
```cypher
// Claude-powered clustering nodes with rich relationships
CREATE CONSTRAINT cluster_id FOR (c:Cluster) REQUIRE c.id IS UNIQUE;

// Article clusters
CREATE (:Cluster {
    id: 'cluster_tech_ai_2024',
    theme: 'AI Technology Developments',
    key_entities: ['OpenAI', 'Google', 'Microsoft'],
    key_topics: ['artificial intelligence', 'machine learning', 'LLM'],
    geographical_scope: 'Global',
    time_span: '2024-01-15 to 2024-01-20',
    cluster_quality: 0.89,
    article_count: 12,
    created_at: datetime('2024-01-20T15:30:00Z')
});

// Rich relationships for Graph RAG
(:Article)-[:BELONGS_TO_CLUSTER]->(c:Cluster)
(:Cluster)-[:CONTAINS_TOPIC]->(t:Topic)
(:Cluster)-[:MENTIONS_ENTITY]->(e:Entity)
(:Article)-[:SIMILAR_TO {score: 0.85}]->(a2:Article)
(:Cluster)-[:RELATED_TO {relationship: 'temporal'}]->(c2:Cluster)
(:Cluster)-[:EVOLVED_FROM]->(c3:Cluster)
```

## MVP Development Workflow
```python
# 15-minute MVP - Local article clustering with Claude
async def quick_clustering_mvp():
    """
    Rapid MVP development workflow:
    1. Read 100 articles from ./data/articles/
    2. Cluster with Claude Sonnet 4
    3. Store in local SQLite
    4. Generate clustering dashboard
    """
    
    # Initialize services
    clustering_service = LocalClusteringService("./data/clusters")
    
    # Load sample articles
    articles = load_sample_articles("./data/articles", limit=100)
    print(f"Loaded {len(articles)} articles for clustering")
    
    # Process in batches (Claude handles 50 articles effectively)
    batch_size = 50
    all_clusters = []
    batch_num = 0
    
    for i in range(0, len(articles), batch_size):
        batch = articles[i:i + batch_size]
        batch_num += 1
        
        print(f"\nProcessing batch {batch_num}: {len(batch)} articles...")
        
        # Cluster batch with Claude
        clustering_result = await clustering_service.cluster_articles(batch)
        
        # Store results
        await clustering_service.store_clusters(clustering_result)
        
        # Track results
        clusters = clustering_result.get('clusters', [])
        all_clusters.extend(clusters)
        
        print(f"✓ Found {len(clusters)} clusters with quality {clustering_result.get('clustering_quality', 0):.2f}")
        
        # Show cluster themes
        for cluster in clusters:
            print(f"  - {cluster['theme']} ({len(cluster['articles'])} articles)")
    
    # Generate clustering dashboard
    generate_clustering_dashboard(
        "./data/clustering_dashboard.html", 
        all_clusters, 
        articles
    )
    
    print(f"\n🎯 MVP Complete! Found {len(all_clusters)} total clusters")
    print("View results: ./data/clustering_dashboard.html")
    
    # Show cluster statistics
    cluster_sizes = [len(cluster['articles']) for cluster in all_clusters]
    avg_cluster_size = sum(cluster_sizes) / len(cluster_sizes) if cluster_sizes else 0
    
    print(f"\n📊 Clustering Statistics:")
    print(f"  Total clusters: {len(all_clusters)}")
    print(f"  Average cluster size: {avg_cluster_size:.1f}")
    print(f"  Largest cluster: {max(cluster_sizes) if cluster_sizes else 0}")
    print(f"  Smallest cluster: {min(cluster_sizes) if cluster_sizes else 0}")

def generate_clustering_dashboard(output_path: str, clusters: List[dict], articles: List[dict]):
    """Generate clustering analysis dashboard"""
    
    html = f"""
    <html>
    <head><title>Article Clustering Dashboard</title></head>
    <body>
    <h1>🔗 Claude Article Clustering Results</h1>
    
    <h2>📊 Cluster Overview</h2>
    <div id="cluster-stats">
        <p>Total Clusters: {len(clusters)}</p>
        <p>Total Articles Clustered: {sum(len(cluster['articles']) for cluster in clusters)}</p>
    </div>
    
    <h2>🎯 Cluster Details</h2>
    <div id="cluster-list">
        {generate_cluster_list_html(clusters, articles)}
    </div>
    
    <h2>📈 Cluster Visualization</h2>
    <div id="cluster-graph">
        <canvas id="clusterChart" width="800" height="400"></canvas>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <script>
        // Interactive cluster visualizations
        const ctx = document.getElementById('clusterChart').getContext('2d');
        new Chart(ctx, {{
            type: 'bubble',
            data: {{
                datasets: [{generate_cluster_chart_data(clusters)}]
            }},
            options: {{
                scales: {{
                    x: {{ title: {{ display: true, text: 'Cluster Quality' }} }},
                    y: {{ title: {{ display: true, text: 'Article Count' }} }}
                }}
            }}
        }});
    </script>
    </body>
    </html>
    """
    
    with open(output_path, 'w') as f:
        f.write(html)

def generate_cluster_list_html(clusters: List[dict], articles: List[dict]) -> str:
    """Generate HTML list of clusters"""
    
    cluster_items = []
    for i, cluster in enumerate(clusters):
        # Get article titles for this cluster
        article_titles = []
        for article_idx in cluster.get('articles', []):
            if article_idx < len(articles):
                article_titles.append(articles[article_idx]['title'][:100])
        
        cluster_items.append(f"""
        <div class="cluster-item" style="border: 1px solid #ccc; margin: 10px; padding: 10px;">
            <h3>Cluster {i+1}: {cluster['theme']}</h3>
            <p><strong>Quality:</strong> {cluster['cluster_quality']:.2f}</p>
            <p><strong>Articles:</strong> {len(cluster['articles'])}</p>
            <p><strong>Key Topics:</strong> {', '.join(cluster.get('key_topics', []))}</p>
            <p><strong>Key Entities:</strong> {', '.join(cluster.get('key_entities', []))}</p>
            <details>
                <summary>Article Titles ({len(article_titles)})</summary>
                <ul>
                    {''.join(f'<li>{title}</li>' for title in article_titles[:10])}
                    {f'<li>... and {len(article_titles) - 10} more</li>' if len(article_titles) > 10 else ''}
                </ul>
            </details>
        </div>
        """)
    
    return ''.join(cluster_items)

def generate_cluster_chart_data(clusters: List[dict]) -> str:
    """Generate chart data for cluster visualization"""
    
    data_points = []
    for i, cluster in enumerate(clusters):
        data_points.append({
            'x': cluster['cluster_quality'],
            'y': len(cluster['articles']),
            'r': min(len(cluster['articles']) * 2, 30),  # Bubble size
            'label': cluster['theme'][:30]
        })
    
    return json.dumps({
        'label': 'Clusters',
        'data': data_points,
        'backgroundColor': 'rgba(54, 162, 235, 0.6)'
    })

# Run the MVP
if __name__ == "__main__":
    import asyncio
    asyncio.run(quick_clustering_mvp())
```

## Graph RAG Integration
```python
class GraphClusteringRAG:
    """Graph RAG for article clustering using Neo4j"""
    
    def __init__(self, neo4j_driver, claude_client):
        self.neo4j = neo4j_driver
        self.claude = claude_client
    
    async def cluster_with_graph_context(self, articles: List[dict]) -> dict:
        """Article clustering with existing graph context"""
        
        # Get clustering context from graph
        context = await self.get_clustering_context(articles)
        
        # Enhanced prompt with graph context
        enhanced_prompt = f"""
        Cluster these articles with contextual understanding from existing clusters:
        
        Articles: {self.prepare_article_summaries(articles)}
        
        Existing Context from Knowledge Graph:
        - Previous cluster themes: {context['existing_themes']}
        - Common entity groupings: {context['entity_clusters']}
        - Temporal clustering patterns: {context['temporal_patterns']}
        - Topic evolution trends: {context['topic_trends']}
        
        Consider:
        1. How these articles relate to existing clusters
        2. Whether they extend or evolve existing themes
        3. New clustering patterns emerging
        4. Cross-cluster relationships
        
        Provide enhanced clustering with graph relationship awareness.
        """
        
        response = await self.claude.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=4000,
            messages=[{"role": "user", "content": enhanced_prompt}]
        )
        
        # Store results with graph relationships
        result = json.loads(response.content[0].text)
        await self.store_clusters_in_graph(result, articles)
        
        return result
    
    async def store_clusters_in_graph(self, clustering_result: dict, articles: List[dict]):
        """Store clustering results in Neo4j graph"""
        
        for cluster in clustering_result.get('clusters', []):
            # Create cluster node
            cluster_query = """
            CREATE (c:Cluster {
                id: $cluster_id,
                theme: $theme,
                cluster_quality: $quality,
                article_count: $article_count,
                geographical_scope: $geo_scope,
                time_span: $time_span,
                created_at: datetime()
            })
            
            // Connect to topics
            WITH c
            UNWIND $key_topics as topic
            MERGE (t:Topic {name: topic})
            MERGE (c)-[:CONTAINS_TOPIC]->(t)
            
            // Connect to entities  
            WITH c
            UNWIND $key_entities as entity
            MERGE (e:Entity {name: entity})
            MERGE (c)-[:MENTIONS_ENTITY]->(e)
            
            RETURN c.id as cluster_id
            """
            
            async with self.neo4j.session() as session:
                result = await session.run(cluster_query,
                    cluster_id=cluster['cluster_id'],
                    theme=cluster['theme'],
                    quality=cluster['cluster_quality'],
                    article_count=len(cluster['articles']),
                    geo_scope=cluster.get('geographical_scope', 'Unknown'),
                    time_span=cluster.get('time_span', 'Unknown'),
                    key_topics=cluster.get('key_topics', []),
                    key_entities=cluster.get('key_entities', [])
                )
                
                # Connect articles to cluster
                for article_idx in cluster['articles']:
                    if article_idx < len(articles):
                        article = articles[article_idx]
                        await self.connect_article_to_cluster(
                            article['id'], 
                            cluster['cluster_id']
                        )
    
    async def discover_cluster_evolution(self, time_window_days: int = 30) -> List[dict]:
        """Discover how clusters evolve over time"""
        
        query = """
        MATCH (c1:Cluster)-[:CONTAINS_TOPIC]->(t:Topic)<-[:CONTAINS_TOPIC]-(c2:Cluster)
        WHERE c1.created_at < c2.created_at 
        AND duration.between(c1.created_at, c2.created_at).days <= $days
        
        WITH c1, c2, count(t) as shared_topics
        WHERE shared_topics >= 2
        
        RETURN c1.theme as earlier_theme,
               c2.theme as later_theme,
               shared_topics,
               c1.created_at as earlier_date,
               c2.created_at as later_date
        ORDER BY shared_topics DESC
        LIMIT 20
        """
        
        async with self.neo4j.session() as session:
            result = await session.run(query, days=time_window_days)
            return [dict(record) for record in result]
    
    async def find_cross_cluster_relationships(self, cluster_id: str) -> dict:
        """Find relationships between clusters"""
        
        query = """
        MATCH (c:Cluster {id: $cluster_id})
        
        // Find clusters with shared entities
        MATCH (c)-[:MENTIONS_ENTITY]->(e:Entity)<-[:MENTIONS_ENTITY]-(related:Cluster)
        WHERE c <> related
        WITH c, related, count(e) as shared_entities
        
        // Find clusters with shared topics
        MATCH (c)-[:CONTAINS_TOPIC]->(t:Topic)<-[:CONTAINS_TOPIC]-(topic_related:Cluster)
        WHERE c <> topic_related
        WITH c, related, shared_entities, topic_related, count(t) as shared_topics
        
        RETURN {
            entity_related: collect(DISTINCT {
                cluster_id: related.id,
                theme: related.theme,
                shared_entities: shared_entities
            }),
            topic_related: collect(DISTINCT {
                cluster_id: topic_related.id, 
                theme: topic_related.theme,
                shared_topics: shared_topics
            })
        } as relationships
        """
        
        async with self.neo4j.session() as session:
            result = await session.run(query, cluster_id=cluster_id)
            return await result.single()["relationships"]
```

## Development Environment Setup
```bash
#!/bin/bash
# setup_clustering_dev.sh - Local development environment

echo "🚀 Setting up Claude Clustering Development Environment..."

# Create virtual environment
python -m venv clustering_venv
source clustering_venv/bin/activate

# Install minimal dependencies
pip install anthropic sqlite3 neo4j python-dotenv asyncio

# Create data directories
mkdir -p data/articles
mkdir -p data/clusters
mkdir -p data/graphs
mkdir -p data/dashboards

# Create .env file
cat > .env << EOF
ANTHROPIC_API_KEY=your_claude_api_key_here
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password
EOF

# Start local Neo4j (optional for advanced features)
docker run -d --name neo4j \
    -p 7474:7474 -p 7687:7687 \
    -e NEO4J_AUTH=neo4j/password \
    neo4j:latest

echo "✅ Environment ready! Run: python quick_clustering_mvp.py"
```

## Quick Start Development
```python
# quick_start_clustering.py - 30-minute development guide
"""
🎯 QUICK START: Claude Article Clustering (30 minutes)

1. Environment Setup (5 min)
2. Basic Clustering (10 min) 
3. Similarity Search (10 min)
4. Graph Integration (5 min)
"""

# Step 1: Environment Setup (5 minutes)
def setup_environment():
    import os
    from dotenv import load_dotenv
    from anthropic import Anthropic
    
    load_dotenv()
    
    if not os.getenv('ANTHROPIC_API_KEY'):
        print('❌ Set ANTHROPIC_API_KEY in .env file')
        return False
        
    client = Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
    print('✅ Claude client initialized')
    return client

# Step 2: Basic Clustering (10 minutes)
async def basic_article_clustering(client):
    test_articles = [
        {"id": "1", "title": "Apple Releases New AI iPhone Features", 
         "content": "Apple unveiled advanced AI capabilities for iPhone users, including enhanced Siri and camera features."},
        {"id": "2", "title": "Google Advances in Machine Learning", 
         "content": "Google announced breakthrough developments in machine learning algorithms for natural language processing."},
        {"id": "3", "title": "Fed Raises Interest Rates Again", 
         "content": "The Federal Reserve increased interest rates by 0.25% to combat ongoing inflation concerns."},
        {"id": "4", "title": "Meta Launches New VR Headset", 
         "content": "Meta introduced its latest virtual reality headset with improved graphics and user experience."},
        {"id": "5", "title": "Economic Growth Slows in Q3", 
         "content": "Economic indicators show slower growth in the third quarter due to various market factors."}
    ]
    
    clustering_result = await cluster_with_claude(client, test_articles)
    
    print("Clustering Results:")
    for cluster in clustering_result.get('clusters', []):
        print(f"\nCluster: {cluster['theme']}")
        print(f"Quality: {cluster['cluster_quality']:.2f}")
        print(f"Articles: {len(cluster['articles'])}")
        print(f"Topics: {', '.join(cluster.get('key_topics', []))}")

# Step 3: Similarity Search (10 minutes)
async def similarity_search_demo(client):
    target_article = {
        "title": "Microsoft Integrates AI into Office Suite",
        "content": "Microsoft announced the integration of advanced AI features into its Office productivity suite, enhancing user productivity with intelligent suggestions and automation."
    }
    
    candidate_articles = [
        {"title": "Google Workspace Gets AI Updates", 
         "content": "Google enhanced its Workspace suite with AI-powered features for document creation and collaboration."},
        {"title": "Climate Change Protests Continue", 
         "content": "Environmental activists staged protests in major cities demanding action on climate change policies."},
        {"title": "Adobe Adds AI to Creative Cloud", 
         "content": "Adobe introduced artificial intelligence tools to its Creative Cloud suite for enhanced design capabilities."}
    ]
    
    similar_articles = await find_similar_with_claude(client, target_article, candidate_articles)
    
    print("\nSimilarity Search Results:")
    print(f"Target: {target_article['title']}")
    print("Similar articles found:")
    for similar in similar_articles:
        print(f"  - Article {similar['article_index']}: {similar['similarity_score']:.2f}")
        print(f"    Reasons: {', '.join(similar['similarity_reasons'])}")

# Step 4: Graph Integration (5 minutes)  
def setup_graph_integration():
    print("🔗 Graph integration ready for advanced features")
    print("Next: Connect Neo4j for cluster relationship mapping")
    return True

if __name__ == '__main__':
    import asyncio
    
    async def quick_start():
        client = setup_environment()
        if client:
            await basic_article_clustering(client)
            await similarity_search_demo(client)
            setup_graph_integration()
            print("\n🎉 Quick start complete!")
    
    asyncio.run(quick_start())
```

## Research and Learning Tasks

**Next Development Steps:**
1. **Study Claude's clustering reasoning** - How does Claude group similar content?
2. **Dynamic cluster evolution** - How clusters change and merge over time
3. **Multi-lingual clustering** - Clustering across different languages
4. **Hierarchical clustering** - Creating nested cluster structures
5. **Real-time cluster updates** - Updating clusters as new articles arrive

**Learning Resources:**
- Claude API documentation for content analysis patterns
- Graph algorithms for cluster relationship analysis
- News clustering evaluation metrics
- Temporal clustering in news streams

## Cloud Transition Architecture

### Phase 1: Local Development (Current)
```
┌─────────────────────────────────────┐
│     Local Development Stack        │
│                                     │
│  📁 ./data/articles/               │
│  🤖 Claude Sonnet 4 API            │
│  💾 SQLite clustering storage      │
│  📊 Local HTML dashboards          │
└─────────────────────────────────────┘
```

### Phase 2: Graph Development
```
┌─────────────────────────────────────┐
│     Graph RAG Architecture         │
│                                     │
│  🤖 Claude Sonnet 4 API            │
│  🔗 Local Neo4j (Docker)           │
│  📈 Graph-enhanced clustering       │
│  🎯 Context-aware grouping          │
└─────────────────────────────────────┘
```

### Phase 3: Production Cloud
```
┌─────────────────────────────────────┐
│     Cloud Production Stack         │
│                                     │
│  ☁️  Claude API (production)       │
│  🏛️  Neo4j AuraDB                  │
│  🚀 Kubernetes deployment          │
│  📊 Real-time dashboards           │
│  🔄 Auto-scaling workers           │
└─────────────────────────────────────┘
```

## Advanced LLM-First Features

### Claude-Powered Hierarchical Clustering
```python
class ClaudeHierarchicalClustering:
    """Claude Sonnet 4 for hierarchical article clustering"""
    
    HIERARCHICAL_CLUSTERING_PROMPT = """
    Create a hierarchical clustering structure for these articles:
    
    Articles: {articles}
    
    Create multiple levels:
    
    LEVEL 1: Broad topical categories (3-5 clusters)
    LEVEL 2: Specific themes within each category
    LEVEL 3: Sub-themes and related stories
    
    For each level, provide:
    - Cluster assignments
    - Hierarchical relationships
    - Merge/split rationale
    
    Return as JSON with hierarchical structure:
    {{
        "hierarchy_levels": 3,
        "level_1_clusters": [...],
        "level_2_clusters": [...],
        "level_3_clusters": [...],
        "cluster_tree": {{...}}
    }}
    """
    
    async def hierarchical_cluster_claude(self, articles: List[dict]) -> dict:
        """Create hierarchical clusters using Claude"""
        
        try:
            article_summaries = self.prepare_article_summaries(articles)
            prompt = self.HIERARCHICAL_CLUSTERING_PROMPT.format(articles=article_summaries)
            
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=3000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return json.loads(response.content[0].text)
            
        except Exception as e:
            logger.error(f"Claude hierarchical clustering failed: {e}")
            return {'hierarchy_levels': 0, 'error': str(e)}
```

### Dynamic Cluster Evolution
```python
class ClaudeClusterEvolution:
    """Track and predict how clusters evolve over time"""
    
    EVOLUTION_ANALYSIS_PROMPT = """
    Analyze how these article clusters have evolved over time:
    
    Previous Clusters (Time T1): {previous_clusters}
    Current Articles (Time T2): {current_articles}
    
    Identify:
    1. Clusters that have grown or shrunk
    2. New emerging clusters
    3. Clusters that have merged or split
    4. Topic evolution within clusters
    5. Predicted future cluster changes
    
    Return evolution analysis:
    {{
        "cluster_changes": [
            {{
                "cluster_id": <string>,
                "change_type": "growth|shrink|merge|split|emerge|dissolve",
                "confidence": <float>,
                "evidence": <explanation>,
                "articles_affected": [<list>]
            }}
        ],
        "new_clusters": [...],
        "merged_clusters": [...],
        "evolution_trends": [...],
        "predictions": [...]
    }}
    """
    
    async def analyze_cluster_evolution(self, previous_clusters: List[dict], 
                                      current_articles: List[dict]) -> dict:
        """Analyze how clusters evolve with new articles"""
        
        try:
            prompt = self.EVOLUTION_ANALYSIS_PROMPT.format(
                previous_clusters=json.dumps(previous_clusters[:10]),  # Limit for context
                current_articles=self.prepare_article_summaries(current_articles[:20])
            )
            
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=2500,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return json.loads(response.content[0].text)
            
        except Exception as e:
            logger.error(f"Claude cluster evolution analysis failed: {e}")
            return {'cluster_changes': [], 'error': str(e)}
```

### Multi-Modal Clustering
```python
class ClaudeMultiModalClustering:
    """Cluster articles considering text, images, metadata, and engagement"""
    
    MULTIMODAL_CLUSTERING_PROMPT = """
    Cluster these articles considering multiple data types:
    
    Articles with metadata: {articles_with_metadata}
    
    Consider for clustering:
    1. Text content similarity
    2. Image content descriptions
    3. Source and author patterns
    4. Publication timing and frequency
    5. Social engagement patterns
    6. Geographic distribution
    
    Provide multi-modal clustering with explanations for each grouping factor.
    """
    
    async def multimodal_cluster_claude(self, articles_with_metadata: List[dict]) -> dict:
        """Cluster articles using all available data dimensions"""
        
        # Prepare rich article data
        enriched_articles = []
        for article in articles_with_metadata:
            enriched = {
                'id': article['id'],
                'title': article['title'],
                'content': article['content'][:800],
                'source': article.get('source', ''),
                'published_date': article.get('published_date', ''),
                'image_descriptions': article.get('image_descriptions', []),
                'engagement_metrics': article.get('engagement', {}),
                'geographic_tags': article.get('location', [])
            }
            enriched_articles.append(enriched)
        
        prompt = self.MULTIMODAL_CLUSTERING_PROMPT.format(
            articles_with_metadata=json.dumps(enriched_articles[:30])
        )
        
        response = await self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=3500,
            messages=[{"role": "user", "content": prompt}]
        )
        
        return json.loads(response.content[0].text)
```

## Testing Data Requirements

Store in `data/` directory:
- `data/clustering_training/` - Sample articles with known cluster assignments
- `data/cluster_examples/` - Clear examples of different cluster types
- `data/similarity_pairs/` - Articles with known similarity scores
- `data/temporal_clusters/` - Time-series clustering examples
- `data/hierarchical_samples/` - Multi-level clustering examples
- `data/multilingual_clusters/` - Cross-language clustering data

## Testing and Validation

### Claude Clustering Validation Suite
```python
class ClaudeClusteringValidator:
    """Validate Claude's clustering performance"""
    
    async def validate_clustering_quality(self, test_cases: List[dict]) -> dict:
        """Test Claude's clustering against ground truth"""
        
        results = {
            'total_test_cases': len(test_cases),
            'clustering_accuracy_scores': [],
            'similarity_accuracy_scores': [],
            'cluster_coherence_scores': []
        }
        
        for test_case in test_cases:
            articles = test_case['articles']
            expected_clusters = test_case['expected_clusters']
            
            # Perform clustering with Claude
            claude_result = await self.cluster_articles_claude(articles)
            predicted_clusters = claude_result.get('clusters', [])
            
            # Calculate clustering accuracy metrics
            accuracy_score = self.calculate_clustering_accuracy(
                expected_clusters, predicted_clusters
            )
            results['clustering_accuracy_scores'].append(accuracy_score)
            
            # Evaluate cluster coherence
            coherence_scores = []
            for cluster in predicted_clusters:
                coherence = self.evaluate_cluster_coherence(
                    cluster, articles
                )
                coherence_scores.append(coherence)
            
            avg_coherence = np.mean(coherence_scores) if coherence_scores else 0
            results['cluster_coherence_scores'].append(avg_coherence)
        
        # Calculate overall metrics
        results['average_clustering_accuracy'] = np.mean(results['clustering_accuracy_scores'])
        results['average_cluster_coherence'] = np.mean(results['cluster_coherence_scores'])
        
        return results
    
    def calculate_clustering_accuracy(self, expected: List[dict], 
                                    predicted: List[dict]) -> float:
        """Calculate clustering accuracy using adjusted rand index"""
        
        # Convert cluster assignments to comparable format
        expected_labels = self.clusters_to_labels(expected)
        predicted_labels = self.clusters_to_labels(predicted)
        
        # Calculate adjusted rand index
        from sklearn.metrics import adjusted_rand_score
        return adjusted_rand_score(expected_labels, predicted_labels)
    
    def evaluate_cluster_coherence(self, cluster: dict, articles: List[dict]) -> float:
        """Evaluate how coherent a cluster is"""
        
        cluster_articles = []
        for article_idx in cluster.get('articles', []):
            if article_idx < len(articles):
                cluster_articles.append(articles[article_idx])
        
        if len(cluster_articles) < 2:
            return 1.0  # Single article clusters are perfectly coherent
        
        # Calculate pairwise similarity within cluster
        similarities = []
        for i in range(len(cluster_articles)):
            for j in range(i + 1, len(cluster_articles)):
                similarity = self.calculate_content_similarity(
                    cluster_articles[i], cluster_articles[j]
                )
                similarities.append(similarity)
        
        return np.mean(similarities) if similarities else 0.0

if __name__ == "__main__":
    # Run validation
    validator = ClaudeClusteringValidator()
    test_cases = load_test_cases('./data/clustering_validation/')
    
    asyncio.run(validator.validate_clustering_quality(test_cases))
```

This Article Clustering System leverages Claude Sonnet 4's advanced understanding to group, organize, and discover relationships between articles with superior contextual awareness and semantic understanding compared to traditional clustering algorithms.