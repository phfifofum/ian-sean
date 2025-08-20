# Content Classification System - Development Ready

## Multi-Role Expert Analysis Summary

**Product Owner Focus**: MVP with 100 articles → rapid classification validation → iterate  
**CTO Focus**: Local files → Claude Sonnet 4 → Neo4j graph → cloud transition paths  
**Data Engineer Focus**: Graph RAG with topic-article-category relationships in Neo4j  
**AI/ML Engineer Focus**: Claude Sonnet 4 for ALL classification - no scikit-learn/transformers

## Overview
Development-ready content classification starting with local files and Claude Sonnet 4, designed for rapid iteration and intelligent content understanding through LLM-first architecture.

## Local-First Development Architecture

### Service Abstraction Pattern
```python
# Abstract interface for classification transitions
class ClassificationService:
    """Abstraction: Local files → Claude Sonnet 4 → Neo4j → cloud"""
    async def classify_content(self, text: str) -> dict
    async def batch_classify(self, texts: List[str]) -> List[dict]
    async def store_classification(self, article_id: str, classification: dict) -> bool

# Local development implementation
class LocalClassificationService(ClassificationService):
    """Claude Sonnet 4 + local file storage"""
    def __init__(self, data_path: str = "./data/classifications")

# Production implementation
class GraphClassificationService(ClassificationService):
    """Claude Sonnet 4 + Neo4j for production Graph RAG"""
    def __init__(self, neo4j_uri: str, anthropic_api_key: str)
```

### LLM-First Classification Engine (Claude Sonnet 4)
```python
from anthropic import Anthropic

class ClaudeClassificationEngine:
    """Claude Sonnet 4 for ALL content classification - NO traditional ML models"""
    
    def __init__(self):
        self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self.confidence_threshold = 0.7
        
    NEWS_CLASSIFICATION_PROMPT = """
    Classify this news article into relevant categories and topics.
    
    Article Title: {title}
    Article Content: {content}
    
    Classify along these dimensions:
    
    1. PRIMARY CATEGORY (choose one):
       - Politics, Business, Technology, Science, Health, Sports, Entertainment, World, National, Local
    
    2. SECONDARY CATEGORIES (up to 3):
       - Same options as primary, or specialized subcategories
    
    3. TOPICS/THEMES (up to 5):
       - Specific subject matters discussed (e.g., "artificial intelligence", "climate change", "cryptocurrency")
    
    4. URGENCY LEVEL:
       - Breaking, High, Medium, Low
    
    5. CONTENT TYPE:
       - News Report, Analysis, Opinion, Interview, Feature, Review, Investigation
    
    6. GEOGRAPHICAL SCOPE:
       - Global, Continental, National, Regional, Local
    
    7. TARGET AUDIENCE:
       - General Public, Business Professionals, Technical Experts, Students, Government
    
    Return as JSON:
    {{
        "primary_category": <string>,
        "secondary_categories": [<list of strings>],
        "topics": [<list of strings>],
        "urgency_level": <string>,
        "content_type": <string>,
        "geographical_scope": <string>,
        "target_audience": [<list of strings>],
        "confidence_scores": {{
            "primary_category": <float 0.0-1.0>,
            "overall_classification": <float 0.0-1.0>
        }},
        "reasoning": <explanation of classification decisions>,
        "key_indicators": [<phrases that influenced classification>]
    }}
    """
    
    async def classify_content_claude(self, title: str, content: str) -> dict:
        """Classify content using Claude Sonnet 4 - handles ALL domains and languages"""
        
        try:
            prompt = self.NEWS_CLASSIFICATION_PROMPT.format(
                title=title[:500],  # Limit title length
                content=content[:4000]  # Claude context management
            )
            
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            # Parse Claude's JSON response
            import json
            result = json.loads(response.content[0].text)
            
            # Add metadata
            result['classified_at'] = datetime.now().isoformat()
            result['model'] = 'claude-3-5-sonnet-20241022'
            result['text_length'] = len(content)
            result['title_length'] = len(title)
            
            # Validate confidence threshold
            if result['confidence_scores']['overall_classification'] < self.confidence_threshold:
                result['low_confidence_warning'] = True
            
            return result
            
        except Exception as e:
            logger.error(f"Claude content classification failed: {e}")
            return {
                'primary_category': 'Unknown',
                'secondary_categories': [],
                'topics': [],
                'confidence_scores': {'overall_classification': 0.0},
                'error': str(e)
            }
```

### Local Development Storage (SQLite)
```sql
-- Start simple, iterate fast
CREATE TABLE content_classifications (
    id INTEGER PRIMARY KEY,
    article_id TEXT NOT NULL,
    primary_category TEXT NOT NULL,
    secondary_categories TEXT, -- JSON array
    topics TEXT, -- JSON array
    urgency_level TEXT,
    content_type TEXT,
    geographical_scope TEXT,
    target_audience TEXT, -- JSON array
    confidence_score REAL NOT NULL,
    reasoning TEXT,
    key_indicators TEXT, -- JSON array
    model_used TEXT DEFAULT 'claude-3-5-sonnet-20241022',
    classified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    graph_relationships TEXT -- Future Neo4j preparation
);

CREATE INDEX idx_classification_article ON content_classifications(article_id);
CREATE INDEX idx_classification_primary ON content_classifications(primary_category);
CREATE INDEX idx_classification_urgency ON content_classifications(urgency_level);
```

### Production Graph Schema (Neo4j)
```cypher
// Claude-powered classification nodes with rich relationships
CREATE CONSTRAINT category_id FOR (c:Category) REQUIRE c.id IS UNIQUE;
CREATE CONSTRAINT topic_id FOR (t:Topic) REQUIRE t.id IS UNIQUE;

// Primary categories
CREATE (:Category {
    id: 'cat_politics',
    name: 'Politics',
    type: 'primary',
    description: 'Political news and government affairs'
});

CREATE (:Category {
    id: 'cat_technology',
    name: 'Technology',
    type: 'primary',
    description: 'Technology news and innovations'
});

// Specific topics
CREATE (:Topic {
    id: 'topic_ai',
    name: 'Artificial Intelligence',
    category: 'Technology',
    popularity_score: 0.95,
    first_seen: datetime('2024-01-01T00:00:00Z'),
    mention_count: 150
});

// Rich relationships for Graph RAG
(:Article)-[:CLASSIFIED_AS]->(c:Category)
(:Article)-[:COVERS_TOPIC]->(t:Topic)
(:Topic)-[:BELONGS_TO]->(c:Category)
(:Topic)-[:RELATED_TO]->(t2:Topic)
(:Article)-[:HAS_URGENCY]->(u:UrgencyLevel)
(:Article)-[:TARGETS_AUDIENCE]->(a:Audience)
```

## MVP Development Workflow
```python
# 10-minute MVP - Local content classification with Claude
async def quick_classification_mvp():
    """
    Rapid MVP development workflow:
    1. Read 50 articles from ./data/articles/
    2. Classify with Claude Sonnet 4
    3. Store in local SQLite
    4. Generate classification dashboard
    """
    
    # Initialize services
    classification_service = LocalClassificationService("./data/classifications")
    
    # Load sample articles
    articles = load_sample_articles("./data/articles", limit=50)
    
    # Quick classification
    classification_results = []
    category_stats = {}
    
    for article in articles:
        print(f"Classifying: {article['title'][:50]}...")
        
        # Classify with Claude
        classification = await classification_service.classify_content(
            article['title'], 
            article['content']
        )
        
        # Store results
        await classification_service.store_classification(
            article['id'], classification
        )
        
        # Track statistics
        primary_cat = classification['primary_category']
        category_stats[primary_cat] = category_stats.get(primary_cat, 0) + 1
        
        classification_results.append({
            'article_id': article['id'],
            'title': article['title'][:100],
            'classification': classification
        })
        
        print(f"✓ Category: {primary_cat} (confidence: {classification['confidence_scores']['overall_classification']:.2f})")
    
    # Generate classification dashboard
    generate_classification_dashboard(
        "./data/classification_dashboard.html", 
        classification_results, 
        category_stats
    )
    
    print(f"\n🎯 MVP Complete! Classified {len(articles)} articles")
    print("View results: ./data/classification_dashboard.html")
    
    # Show category distribution
    print("\n📊 Category Distribution:")
    for category, count in sorted(category_stats.items()):
        print(f"  {category}: {count}")

def generate_classification_dashboard(output_path: str, results: List[dict], stats: dict):
    """Generate classification analysis dashboard"""
    
    html = f"""
    <html>
    <head><title>Content Classification Dashboard</title></head>
    <body>
    <h1>📂 Claude Content Classification Results</h1>
    
    <h2>📊 Category Distribution</h2>
    <div id="category-chart">
        {generate_category_chart_html(stats)}
    </div>
    
    <h2>🎯 Classification Details</h2>
    <div id="classification-list">
        {generate_classification_table_html(results)}
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <script>
        // Interactive classification visualizations
        // Implementation details...
    </script>
    </body>
    </html>
    """
    
    with open(output_path, 'w') as f:
        f.write(html)

def generate_category_chart_html(stats: dict) -> str:
    """Generate HTML for category distribution chart"""
    categories = list(stats.keys())
    counts = list(stats.values())
    
    return f"""
    <canvas id="categoryChart" width="400" height="200"></canvas>
    <script>
        const ctx = document.getElementById('categoryChart').getContext('2d');
        new Chart(ctx, {{
            type: 'bar',
            data: {{
                labels: {json.dumps(categories)},
                datasets: [{{
                    label: 'Article Count',
                    data: {json.dumps(counts)},
                    backgroundColor: 'rgba(54, 162, 235, 0.6)'
                }}]
            }}
        }});
    </script>
    """

def generate_classification_table_html(results: List[dict]) -> str:
    """Generate HTML table of classification results"""
    
    table_rows = []
    for result in results[:20]:  # Show first 20
        classification = result['classification']
        topics = ', '.join(classification.get('topics', [])[:3])  # First 3 topics
        confidence = classification['confidence_scores']['overall_classification']
        
        table_rows.append(f"""
        <tr>
            <td>{result['title']}</td>
            <td>{classification['primary_category']}</td>
            <td>{topics}</td>
            <td>{confidence:.2f}</td>
        </tr>
        """)
    
    return f"""
    <table border="1" style="width:100%">
        <tr>
            <th>Article Title</th>
            <th>Primary Category</th>
            <th>Topics</th>
            <th>Confidence</th>
        </tr>
        {''.join(table_rows)}
    </table>
    """

# Run the MVP
if __name__ == "__main__":
    import asyncio
    asyncio.run(quick_classification_mvp())
```

## Graph RAG Integration
```python
class GraphClassificationRAG:
    """Graph RAG for content classification using Neo4j"""
    
    def __init__(self, neo4j_driver, claude_client):
        self.neo4j = neo4j_driver
        self.claude = claude_client
    
    async def classify_with_graph_context(self, article_text: str, 
                                        article_id: str) -> dict:
        """Content classification with graph context"""
        
        # Get related classification context from graph
        context = await self.get_classification_context(article_id)
        
        # Enhanced prompt with graph context
        enhanced_prompt = f"""
        Classify this article with contextual understanding from related content:
        
        Article: {article_text}
        
        Related Context from Knowledge Graph:
        - Similar articles were classified as: {context['related_categories']}
        - Common topics in this domain: {context['common_topics']}
        - Trending classifications: {context['trending_categories']}
        - Geographic context: {context['geographic_indicators']}
        
        Use this context to make more accurate classification decisions.
        Consider emerging topics and category relationships.
        """
        
        response = await self.claude.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=2000,
            messages=[{"role": "user", "content": enhanced_prompt}]
        )
        
        # Store results with graph relationships
        result = json.loads(response.content[0].text)
        await self.store_classification_in_graph(article_id, result)
        
        return result
    
    async def store_classification_in_graph(self, article_id: str, classification: dict):
        """Store classification results in Neo4j graph"""
        
        # Create or match primary category
        category_query = """
        MERGE (c:Category {name: $category, type: 'primary'})
        ON CREATE SET c.id = randomUUID(), c.created_at = datetime()
        
        WITH c
        MATCH (a:Article {id: $article_id})
        MERGE (a)-[r:CLASSIFIED_AS]->(c)
        ON CREATE SET r.confidence = $confidence, r.classified_at = datetime()
        
        RETURN c.id as category_id
        """
        
        async with self.neo4j.session() as session:
            await session.run(category_query,
                article_id=article_id,
                category=classification['primary_category'],
                confidence=classification['confidence_scores']['overall_classification']
            )
            
            # Create topic relationships
            for topic in classification.get('topics', []):
                topic_query = """
                MERGE (t:Topic {name: $topic})
                ON CREATE SET t.id = randomUUID(), t.created_at = datetime(), t.mention_count = 1
                ON MATCH SET t.mention_count = t.mention_count + 1
                
                WITH t
                MATCH (a:Article {id: $article_id})
                MERGE (a)-[r:COVERS_TOPIC]->(t)
                ON CREATE SET r.relevance = 1.0, r.first_mentioned = datetime()
                
                // Connect topic to category
                WITH t
                MATCH (c:Category {name: $category})
                MERGE (t)-[:BELONGS_TO]->(c)
                
                RETURN t.id as topic_id
                """
                
                await session.run(topic_query,
                    article_id=article_id,
                    topic=topic,
                    category=classification['primary_category']
                )
    
    async def discover_emerging_topics(self, time_window_hours: int = 24) -> List[dict]:
        """Discover emerging topics using graph analysis"""
        
        query = """
        MATCH (t:Topic)-[r:BELONGS_TO]->(c:Category)
        WHERE datetime() - duration({hours: $hours}) <= t.created_at <= datetime()
        
        RETURN t.name as topic,
               c.name as category,
               t.mention_count as mentions,
               t.created_at as first_seen
        ORDER BY t.mention_count DESC
        LIMIT 20
        """
        
        async with self.neo4j.session() as session:
            result = await session.run(query, hours=time_window_hours)
            return [dict(record) for record in result]
```

## Development Environment Setup
```bash
#!/bin/bash
# setup_classification_dev.sh - Local development environment

echo "🚀 Setting up Claude Classification Development Environment..."

# Create virtual environment
python -m venv classification_venv
source classification_venv/bin/activate

# Install minimal dependencies
pip install anthropic sqlite3 neo4j python-dotenv asyncio

# Create data directories
mkdir -p data/articles
mkdir -p data/classifications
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

echo "✅ Environment ready! Run: python quick_classification_mvp.py"
```

## Quick Start Development
```python
# quick_start_classification.py - 30-minute development guide
"""
🎯 QUICK START: Claude Content Classification (30 minutes)

1. Environment Setup (5 min)
2. Basic Classification (10 min) 
3. Batch Processing (10 min)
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

# Step 2: Basic Classification (10 minutes)
async def basic_content_classification(client):
    test_articles = [
        {
            "title": "Apple Announces New AI Features for iPhone",
            "content": "Apple Inc. unveiled advanced artificial intelligence capabilities for its latest iPhone models, focusing on enhanced user experience and privacy-first AI processing."
        },
        {
            "title": "Federal Reserve Raises Interest Rates",
            "content": "The Federal Reserve announced a 0.25% increase in interest rates to combat inflation, marking the third rate hike this year amid economic uncertainty."
        },
        {
            "title": "Climate Summit Reaches Historic Agreement",
            "content": "World leaders at COP28 reached a landmark agreement on reducing carbon emissions, with commitments from 195 countries to transition to renewable energy."
        }
    ]
    
    for article in test_articles:
        result = await classify_with_claude(client, article['title'], article['content'])
        print(f"Title: {article['title']}")
        print(f"Category: {result['primary_category']}")
        print(f"Topics: {', '.join(result.get('topics', []))}")
        print(f"Confidence: {result['confidence_scores']['overall_classification']:.2f}")
        print("---")

# Step 3: Batch Processing (10 minutes)
async def batch_classification_processing(client):
    articles = load_sample_articles('./data/articles/', limit=10)
    
    category_distribution = {}
    topic_frequency = {}
    
    for article in articles:
        classification = await classify_with_claude(
            client, article['title'], article['content'][:2000]
        )
        
        # Track category distribution
        primary_cat = classification['primary_category']
        category_distribution[primary_cat] = category_distribution.get(primary_cat, 0) + 1
        
        # Track topic frequency
        for topic in classification.get('topics', []):
            topic_frequency[topic] = topic_frequency.get(topic, 0) + 1
    
    print(f"📊 Processed {len(articles)} articles")
    print("\nCategory Distribution:")
    for category, count in sorted(category_distribution.items()):
        print(f"  {category}: {count}")
    
    print("\nTop Topics:")
    top_topics = sorted(topic_frequency.items(), key=lambda x: x[1], reverse=True)[:10]
    for topic, count in top_topics:
        print(f"  {topic}: {count}")
    
    return category_distribution, topic_frequency

# Step 4: Graph Integration (5 minutes)
def setup_graph_integration():
    print("🔗 Graph integration ready for advanced features")
    print("Next: Connect Neo4j for classification relationship mapping")
    return True

if __name__ == '__main__':
    import asyncio
    
    async def quick_start():
        client = setup_environment()
        if client:
            await basic_content_classification(client)
            await batch_classification_processing(client)
            setup_graph_integration()
            print("\n🎉 Quick start complete!")
    
    asyncio.run(quick_start())
```

## Research and Learning Tasks

**Next Development Steps:**
1. **Study Claude's classification reasoning** - How does Claude make categorization decisions?
2. **Hierarchical classification** - Multi-level category structures with parent-child relationships
3. **Multi-label classification** - Articles belonging to multiple categories simultaneously
4. **Dynamic category evolution** - How new categories emerge from content patterns
5. **Cross-domain classification** - Adapting classification across different news domains

**Learning Resources:**
- Claude API documentation for classification patterns
- Knowledge graph construction for content taxonomy
- Multi-label classification evaluation metrics
- News content classification benchmarks

## Cloud Transition Architecture

### Phase 1: Local Development (Current)
```
┌─────────────────────────────────────┐
│     Local Development Stack        │
│                                     │
│  📁 ./data/articles/               │
│  🤖 Claude Sonnet 4 API            │
│  💾 SQLite classification storage  │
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
│  📈 Graph-enhanced classification   │
│  🎯 Context-aware categorization    │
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

### Claude-Powered Hierarchical Classification
```python
class ClaudeHierarchicalClassification:
    """Claude Sonnet 4 for hierarchical content classification"""
    
    HIERARCHICAL_PROMPT = """
    Classify this content using a hierarchical taxonomy structure:
    
    Article: {text}
    
    Classify at multiple levels:
    
    LEVEL 1 (Broad Categories):
    - News, Analysis, Opinion, Feature, Entertainment
    
    LEVEL 2 (Domain Categories):
    - Politics, Business, Technology, Science, Health, Sports, World, Culture
    
    LEVEL 3 (Specific Topics):
    - More specific subcategories within each domain
    
    LEVEL 4 (Granular Topics):
    - Highly specific topics and themes
    
    Return as JSON:
    {{
        "hierarchical_classification": {{
            "level_1": <string>,
            "level_2": <string>,
            "level_3": <string>,
            "level_4": [<list of specific topics>]
        }},
        "classification_path": <string like "News > Technology > AI > Machine Learning">,
        "confidence_by_level": {{
            "level_1": <float>,
            "level_2": <float>, 
            "level_3": <float>,
            "level_4": <float>
        }},
        "reasoning": <explanation of hierarchical decisions>
    }}
    """
    
    async def classify_hierarchical_claude(self, text: str) -> dict:
        """Perform hierarchical classification using Claude"""
        
        try:
            prompt = self.HIERARCHICAL_PROMPT.format(text=text[:4000])
            
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return json.loads(response.content[0].text)
            
        except Exception as e:
            logger.error(f"Claude hierarchical classification failed: {e}")
            return {'hierarchical_classification': {}, 'error': str(e)}
```

### Dynamic Category Discovery
```python
class ClaudeCategoryDiscovery:
    """Discover new content categories using Claude"""
    
    CATEGORY_DISCOVERY_PROMPT = """
    Analyze these articles and suggest new content categories that aren't captured by existing ones:
    
    Existing Categories: {existing_categories}
    
    Articles to analyze:
    {articles}
    
    Identify:
    1. Content patterns not fitting existing categories
    2. Emerging themes requiring new categories
    3. Subcategories that could be promoted to main categories
    4. Cross-cutting themes spanning multiple categories
    
    Return as JSON:
    {{
        "suggested_categories": [
            {{
                "category_name": <string>,
                "description": <string>,
                "reasoning": <why this category is needed>,
                "example_articles": [<titles that fit this category>],
                "parent_category": <existing category this relates to>,
                "confidence": <float>
            }}
        ],
        "category_gaps_identified": [<list of content areas not well covered>]
    }}
    """
    
    async def discover_new_categories(self, articles: List[dict], 
                                    existing_categories: List[str]) -> dict:
        """Discover new content categories using Claude's analysis"""
        
        try:
            # Prepare articles summary for analysis
            article_summaries = []
            for article in articles[:20]:  # Analyze recent articles
                summary = f"Title: {article['title']}\nContent: {article['content'][:500]}..."
                article_summaries.append(summary)
            
            prompt = self.CATEGORY_DISCOVERY_PROMPT.format(
                existing_categories=", ".join(existing_categories),
                articles="\n\n---\n\n".join(article_summaries)
            )
            
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=2500,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return json.loads(response.content[0].text)
            
        except Exception as e:
            logger.error(f"Claude category discovery failed: {e}")
            return {'suggested_categories': [], 'error': str(e)}
```

### Multi-Modal Classification
```python
class ClaudeMultiModalClassification:
    """Classify content considering text, images, and metadata"""
    
    MULTIMODAL_PROMPT = """
    Classify this article considering all available information:
    
    Text Content: {text}
    Image Descriptions: {image_descriptions}
    Metadata: {metadata}
    Source Information: {source_info}
    
    Provide comprehensive classification considering:
    1. Text content analysis
    2. Visual content context
    3. Source credibility and bias
    4. Publication timing and context
    5. Audience engagement patterns
    
    Return enhanced classification with multi-modal reasoning.
    """
    
    async def classify_multimodal_claude(self, article_data: dict) -> dict:
        """Multi-modal classification using all available article data"""
        
        # Prepare multi-modal prompt
        prompt = self.MULTIMODAL_PROMPT.format(
            text=article_data.get('content', '')[:3000],
            image_descriptions=article_data.get('image_descriptions', 'None'),
            metadata=json.dumps(article_data.get('metadata', {})),
            source_info=article_data.get('source', {})
        )
        
        response = await self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=2000,
            messages=[{"role": "user", "content": prompt}]
        )
        
        return json.loads(response.content[0].text)
```

## Testing Data Requirements

Store in `data/` directory:
- `data/classification_training/` - Sample articles with known classifications
- `data/category_examples/` - Clear examples of each content category
- `data/hierarchical_samples/` - Examples of multi-level classifications
- `data/edge_cases/` - Ambiguous or hard-to-classify content
- `data/emerging_topics/` - New content requiring category discovery
- `data/multilingual_classification/` - Multi-language classification examples

## Testing and Validation

### Claude Classification Validation Suite
```python
class ClaudeClassificationValidator:
    """Validate Claude's content classification performance"""
    
    async def validate_classification_accuracy(self, test_cases: List[dict]) -> dict:
        """Test Claude's classification accuracy against labeled data"""
        
        results = {
            'total_articles': len(test_cases),
            'correct_primary_categories': 0,
            'accuracy_by_category': {},
            'topic_precision': [],
            'topic_recall': []
        }
        
        for test_case in test_cases:
            # Classify with Claude
            claude_result = await self.classify_content_claude(
                test_case['title'], test_case['content']
            )
            
            # Compare primary category
            expected_category = test_case['expected_primary_category']
            predicted_category = claude_result['primary_category']
            
            if expected_category.lower() == predicted_category.lower():
                results['correct_primary_categories'] += 1
                
            # Track accuracy by category
            if expected_category not in results['accuracy_by_category']:
                results['accuracy_by_category'][expected_category] = {'correct': 0, 'total': 0}
            
            results['accuracy_by_category'][expected_category]['total'] += 1
            if expected_category.lower() == predicted_category.lower():
                results['accuracy_by_category'][expected_category]['correct'] += 1
            
            # Evaluate topic extraction
            expected_topics = set(t.lower() for t in test_case.get('expected_topics', []))
            predicted_topics = set(t.lower() for t in claude_result.get('topics', []))
            
            if expected_topics:
                precision = len(expected_topics & predicted_topics) / len(predicted_topics) if predicted_topics else 0
                recall = len(expected_topics & predicted_topics) / len(expected_topics) if expected_topics else 0
                
                results['topic_precision'].append(precision)
                results['topic_recall'].append(recall)
        
        # Calculate overall metrics
        results['primary_category_accuracy'] = results['correct_primary_categories'] / results['total_articles']
        results['average_topic_precision'] = np.mean(results['topic_precision']) if results['topic_precision'] else 0
        results['average_topic_recall'] = np.mean(results['topic_recall']) if results['topic_recall'] else 0
        
        # Calculate accuracy by category
        for category in results['accuracy_by_category']:
            category_data = results['accuracy_by_category'][category]
            category_data['accuracy'] = category_data['correct'] / category_data['total']
        
        return results

if __name__ == "__main__":
    # Run validation
    validator = ClaudeClassificationValidator()
    test_cases = load_test_cases('./data/classification_validation/')
    
    asyncio.run(validator.validate_classification_accuracy(test_cases))
```

This Content Classification System leverages Claude Sonnet 4's advanced understanding to categorize, organize, and discover patterns in news content with superior accuracy and contextual awareness compared to traditional machine learning approaches.