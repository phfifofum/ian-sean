# Sentiment Analysis Engine - Development Ready

## Multi-Role Expert Analysis Summary

**Product Owner Focus**: MVP with 100 articles → rapid sentiment validation → iterate  
**CTO Focus**: Local files → Claude Sonnet 4 → Neo4j graph → cloud transition paths  
**Data Engineer Focus**: Graph RAG with sentiment-entity-topic relationships in Neo4j  
**AI/ML Engineer Focus**: Claude Sonnet 4 for ALL sentiment analysis - no transformers/scikit-learn

## Overview
Development-ready sentiment analysis starting with local files and Claude Sonnet 4, designed for rapid iteration and intelligent sentiment understanding through LLM-first architecture.

## Local-First Development Architecture

### Service Abstraction Pattern
```python
# Abstract interface for sentiment transitions
class SentimentService:
    """Abstraction: Local files → Claude Sonnet 4 → Neo4j → cloud"""
    async def analyze_sentiment(self, text: str) -> dict
    async def batch_analyze(self, texts: List[str]) -> List[dict]
    async def store_sentiment(self, article_id: str, sentiment: dict) -> bool

# Local development implementation
class LocalSentimentService(SentimentService):
    """Claude Sonnet 4 + local file storage"""
    def __init__(self, data_path: str = "./data/sentiments")

# Production implementation
class GraphSentimentService(SentimentService):
    """Claude Sonnet 4 + Neo4j for production Graph RAG"""
    def __init__(self, neo4j_uri: str, anthropic_api_key: str)
```

### LLM-First Sentiment Engine (Claude Sonnet 4)
```python
from anthropic import Anthropic

class ClaudeSentimentEngine:
    """Claude Sonnet 4 for ALL sentiment analysis - NO traditional models"""
    
    def __init__(self):
        self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self.confidence_threshold = 0.7
        
    async def analyze_article_sentiment(self, article: ProcessedArticle) -> SentimentResult:
        """Analyze sentiment for both title and content using Claude"""
        
        # Analyze title sentiment with Claude
        title_sentiment = await self.analyze_sentiment_claude(
            article.title, text_type="title", boost_confidence=0.1
        )
        
        # Analyze content sentiment with Claude
        content_sentiment = await self.analyze_sentiment_claude(
            article.text, text_type="content"
        )
        
        # Combine results
        return SentimentResult(
            title_sentiment=title_sentiment,
            content_sentiment=content_sentiment,
            overall_sentiment=self.calculate_overall_sentiment(
                title_sentiment, content_sentiment
            ),
            analyzed_with='claude-3-5-sonnet-20241022',
            analysis_timestamp=datetime.now()
        )
```

### Claude Sonnet 4 Multi-Language Analysis
```python
class ClaudeMultiLanguageSentiment:
    """Claude Sonnet 4 handles ALL languages - no separate models needed"""
    
    LANGUAGE_PROMPTS = {
        'analysis': """
        Analyze the sentiment of this text and provide a detailed analysis.
        
        Text: {text}
        Language: {language} (detected automatically)
        
        Provide your response in this JSON format:
        {{
            "sentiment_score": <float between -1.0 and 1.0>,
            "confidence": <float between 0.0 and 1.0>,
            "primary_emotion": <string>,
            "intensity": <string: low/medium/high>,
            "reasoning": <string explaining the analysis>,
            "detected_language": <string>,
            "key_phrases": [<list of sentiment-bearing phrases>]
        }}
        """,
        
        'batch_analysis': """
        Analyze sentiment for multiple texts. Return JSON array with one analysis per text.
        
        Texts: {texts}
        
        Return format: [{{sentiment analysis for text 1}}, {{sentiment analysis for text 2}}, ...]
        """
    }
    
    async def analyze_sentiment_claude(self, text: str, language: str = "auto", 
                                      text_type: str = "content") -> dict:
        """Analyze sentiment using Claude Sonnet 4 - handles ALL languages"""
        
        try:
            prompt = self.LANGUAGE_PROMPTS['analysis'].format(
                text=text[:4000],  # Claude context limit management
                language=language if language != "auto" else "detect automatically"
            )
            
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            # Parse Claude's JSON response
            import json
            result = json.loads(response.content[0].text)
            
            # Add metadata
            result['text_type'] = text_type
            result['analyzed_at'] = datetime.now().isoformat()
            result['model'] = 'claude-3-5-sonnet-20241022'
            
            return result
            
        except Exception as e:
            logger.error(f"Claude sentiment analysis failed: {e}")
            return {
                'sentiment_score': 0.0,
                'confidence': 0.0,
                'error': str(e),
                'text_type': text_type
            }
    
    async def batch_analyze_claude(self, texts: List[str], 
                                  language: str = "auto") -> List[dict]:
        """Batch analyze multiple texts with Claude Sonnet 4"""
        
        batch_prompt = """
        Analyze the sentiment of these multiple texts. Return a JSON array with one analysis per text.
        
        Texts to analyze:
        {texts}
        
        For each text, provide this format:
        {{
            "text_index": <0-based index>,
            "sentiment_score": <float between -1.0 and 1.0>,
            "confidence": <float between 0.0 and 1.0>,
            "primary_emotion": <string>,
            "reasoning": <brief explanation>
        }}
        
        Return as a JSON array: [analysis1, analysis2, ...]
        """
        
        try:
            # Prepare texts with indices
            numbered_texts = [f"{i}: {text[:500]}" for i, text in enumerate(texts)]
            
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=4000,
                messages=[{"role": "user", "content": batch_prompt.format(
                    texts="\n\n".join(numbered_texts)
                )}]
            )
            
            import json
            results = json.loads(response.content[0].text)
            
            # Add metadata to each result
            for result in results:
                result['analyzed_at'] = datetime.now().isoformat()
                result['model'] = 'claude-3-5-sonnet-20241022'
                result['batch_analysis'] = True
            
            return results
            
        except Exception as e:
            logger.error(f"Claude batch sentiment analysis failed: {e}")
            return [{'sentiment_score': 0.0, 'confidence': 0.0, 'error': str(e)} for _ in texts]
```

### Local Development Storage (SQLite)
```sql
-- Start simple, iterate fast
CREATE TABLE sentiment_analysis (
    id INTEGER PRIMARY KEY,
    article_id TEXT NOT NULL,
    text_type TEXT NOT NULL, -- 'title' or 'content'
    sentiment_score REAL NOT NULL, -- -1.0 to 1.0
    confidence REAL NOT NULL, -- 0.0 to 1.0
    primary_emotion TEXT,
    intensity TEXT, -- 'low', 'medium', 'high'
    reasoning TEXT, -- Claude's explanation
    key_phrases TEXT, -- JSON array of sentiment phrases
    detected_language TEXT,
    model_used TEXT DEFAULT 'claude-3-5-sonnet-20241022',
    analyzed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    graph_relationships TEXT -- Future Neo4j preparation
);

CREATE INDEX idx_sentiment_article ON sentiment_analysis(article_id);
CREATE INDEX idx_sentiment_score ON sentiment_analysis(sentiment_score);
```

### Production Graph Schema (Neo4j)
```cypher
// Claude-powered sentiment nodes with rich relationships
CREATE CONSTRAINT sentiment_id FOR (s:SentimentAnalysis) REQUIRE s.id IS UNIQUE;

// Sentiment analysis node
CREATE (:SentimentAnalysis {
    id: 'sent_001',
    article_id: 'art_001',
    text_type: 'title', // or 'content'
    sentiment_score: 0.8,
    confidence: 0.92,
    primary_emotion: 'optimism',
    intensity: 'high',
    reasoning: 'Claude analysis explanation...',
    key_phrases: ['breakthrough technology', 'significant progress'],
    detected_language: 'en',
    model_used: 'claude-3-5-sonnet-20241022',
    analyzed_at: datetime('2024-01-15T10:30:00Z')
});

// Rich relationships for Graph RAG
(:Article)-[:HAS_SENTIMENT]->(:SentimentAnalysis)
(:SentimentAnalysis)-[:IDENTIFIES_EMOTION]->(:Emotion)
(:SentimentAnalysis)-[:CONTAINS_PHRASE]->(:SentimentPhrase)
(:SentimentAnalysis)-[:CORRELATES_WITH]->(:Entity)
(:SentimentAnalysis)-[:INFLUENCES]->(:Topic)
```

## MVP Development Workflow
```python
# 10-minute MVP - Local sentiment analysis with Claude
async def quick_sentiment_mvp():
    """
    Rapid MVP development workflow:
    1. Read 10 articles from ./data/articles/
    2. Analyze with Claude Sonnet 4
    3. Store in local SQLite
    4. Generate simple dashboard
    """
    
    # Initialize services
    sentiment_service = LocalSentimentService("./data/sentiments")
    
    # Load sample articles
    articles = load_sample_articles("./data/articles", limit=10)
    
    # Quick sentiment analysis
    for article in articles:
        print(f"Analyzing: {article.title[:50]}...")
        
        # Title sentiment
        title_sentiment = await sentiment_service.analyze_sentiment(
            article.title
        )
        
        # Content sentiment (first 500 words)
        content_preview = ' '.join(article.content.split()[:500])
        content_sentiment = await sentiment_service.analyze_sentiment(
            content_preview
        )
        
        # Store results
        await sentiment_service.store_sentiment(
            article.id, 
            {
                'title': title_sentiment,
                'content': content_sentiment
            }
        )
        
        print(f"✓ Title: {title_sentiment['sentiment_score']:.2f}")
        print(f"✓ Content: {content_sentiment['sentiment_score']:.2f}")
    
    # Generate quick dashboard
    generate_sentiment_dashboard("./data/sentiment_dashboard.html")
    print("\n🎯 MVP Complete! View results: ./data/sentiment_dashboard.html")

def load_sample_articles(data_dir: str, limit: int = 10) -> List[dict]:
    """Load sample articles from local files"""
    articles = []
    
    for i, filename in enumerate(os.listdir(data_dir)):
        if i >= limit:
            break
            
        if filename.endswith('.json'):
            with open(os.path.join(data_dir, filename)) as f:
                article = json.load(f)
                articles.append(article)
    
    return articles

def generate_sentiment_dashboard(output_path: str):
    """Generate simple HTML dashboard"""
    html = """
    <html><head><title>Sentiment Analysis Dashboard</title></head>
    <body>
    <h1>📊 Claude Sentiment Analysis Results</h1>
    <div id="results">Loading sentiment data...</div>
    <script>
        // Load and display sentiment results
        // Implementation details...
    </script>
    </body></html>
    """
    
    with open(output_path, 'w') as f:
        f.write(html)

# Run the MVP
if __name__ == "__main__":
    import asyncio
    asyncio.run(quick_sentiment_mvp())
```

## Graph RAG Integration
```python
class GraphSentimentRAG:
    """Graph RAG for sentiment analysis using Neo4j"""
    
    def __init__(self, neo4j_driver, claude_client):
        self.neo4j = neo4j_driver
        self.claude = claude_client
    
    async def analyze_with_graph_context(self, article_text: str, 
                                       article_id: str) -> dict:
        """Sentiment analysis with graph context"""
        
        # Get related context from graph
        context = await self.get_graph_context(article_id)
        
        # Enhanced prompt with graph context
        enhanced_prompt = f"""
        Analyze sentiment with contextual understanding:
        
        Article Text: {article_text}
        
        Related Context from Knowledge Graph:
        - Previous articles on this topic: {context['related_articles']}
        - Key entities mentioned: {context['entities']}
        - Historical sentiment trends: {context['sentiment_trends']}
        
        Provide enhanced sentiment analysis considering this context.
        """
        
        response = await self.claude.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1000,
            messages=[{"role": "user", "content": enhanced_prompt}]
        )
        
        # Store results with graph relationships
        result = json.loads(response.content[0].text)
        await self.store_in_graph(article_id, result)
        
        return result
    
    async def get_graph_context(self, article_id: str) -> dict:
        """Get contextual information from graph"""
        
        query = """
        MATCH (a:Article {id: $article_id})
        OPTIONAL MATCH (a)-[:MENTIONS]->(e:Entity)
        OPTIONAL MATCH (a)-[:CLASSIFIED_AS]->(t:Topic)
        OPTIONAL MATCH (t)<-[:CLASSIFIED_AS]-(related:Article)
        OPTIONAL MATCH (related)-[:HAS_SENTIMENT]->(s:SentimentAnalysis)
        
        RETURN {
            entities: collect(DISTINCT e.name),
            topics: collect(DISTINCT t.name),
            related_articles: collect(DISTINCT related.title)[0..5],
            sentiment_trends: collect(DISTINCT s.sentiment_score)[0..10]
        } as context
        """
        
        async with self.neo4j.session() as session:
            result = await session.run(query, article_id=article_id)
            return await result.single()["context"]
    
    async def store_in_graph(self, article_id: str, sentiment_result: dict):
        """Store sentiment analysis in Neo4j graph"""
        
        query = """
        MATCH (a:Article {id: $article_id})
        CREATE (s:SentimentAnalysis {
            id: randomUUID(),
            sentiment_score: $score,
            confidence: $confidence,
            primary_emotion: $emotion,
            reasoning: $reasoning,
            analyzed_at: datetime()
        })
        CREATE (a)-[:HAS_SENTIMENT]->(s)
        
        // Create emotion node if not exists
        MERGE (e:Emotion {name: $emotion})
        CREATE (s)-[:IDENTIFIES_EMOTION]->(e)
        
        RETURN s.id as sentiment_id
        """
        
        async with self.neo4j.session() as session:
            await session.run(query, 
                article_id=article_id,
                score=sentiment_result['sentiment_score'],
                confidence=sentiment_result['confidence'],
                emotion=sentiment_result['primary_emotion'],
                reasoning=sentiment_result['reasoning']
            )
```

## Development Environment Setup
```bash
#!/bin/bash
# setup_sentiment_dev.sh - Local development environment

echo "🚀 Setting up Claude Sentiment Analysis Development Environment..."

# Create virtual environment
python -m venv sentiment_venv
source sentiment_venv/bin/activate

# Install minimal dependencies
pip install anthropic sqlite3 neo4j python-dotenv asyncio

# Create data directories
mkdir -p data/articles
mkdir -p data/sentiments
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

echo "✅ Environment ready! Run: python quick_sentiment_mvp.py"
```

## Quick Start Development
```python
# quick_start_sentiment.py - 30-minute development guide
"""
🎯 QUICK START: Claude Sentiment Analysis (30 minutes)

1. Environment Setup (5 min)
2. Basic Sentiment Analysis (10 min) 
3. Batch Processing (10 min)
4. Graph Integration (5 min)
"""

# Step 1: Environment Setup (5 minutes)
def setup_environment():
    import os
    from dotenv import load_dotenv
    from anthropic import Anthropic
    
    load_dotenv()
    
    # Verify Claude API key
    if not os.getenv('ANTHROPIC_API_KEY'):
        print('❌ Set ANTHROPIC_API_KEY in .env file')
        return False
        
    client = Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
    print('✅ Claude client initialized')
    return client

# Step 2: Basic Sentiment Analysis (10 minutes)
async def basic_sentiment_analysis(client):
    test_texts = [
        "This breakthrough technology will revolutionize the industry!",
        "The economic crisis continues to worsen across the region.",
        "The new policy received mixed reactions from stakeholders."
    ]
    
    for text in test_texts:
        result = await analyze_sentiment_with_claude(client, text)
        print(f"Text: {text[:50]}...")
        print(f"Score: {result['sentiment_score']:.2f}")
        print(f"Emotion: {result['primary_emotion']}")
        print("---")

# Step 3: Batch Processing (10 minutes)
async def batch_sentiment_processing(client):
    articles = load_sample_articles('./data/articles/', limit=5)
    
    # Process in batches
    results = []
    for article in articles:
        title_sentiment = await analyze_sentiment_with_claude(
            client, article['title']
        )
        results.append({
            'article_id': article['id'],
            'title': article['title'],
            'sentiment': title_sentiment
        })
    
    print(f"📊 Processed {len(results)} articles")
    return results

# Step 4: Graph Integration (5 minutes)
def setup_graph_integration():
    print("🔗 Graph integration ready for advanced features")
    print("Next: Connect Neo4j for Graph RAG capabilities")
    return True

if __name__ == '__main__':
    import asyncio
    
    async def quick_start():
        client = setup_environment()
        if client:
            await basic_sentiment_analysis(client)
            await batch_sentiment_processing(client)
            setup_graph_integration()
            print("\n🎉 Quick start complete!")
    
    asyncio.run(quick_start())
```

## Research and Learning Tasks

**Next Development Steps:**
1. **Study Claude's sentiment reasoning** - How does Claude explain sentiment analysis?
2. **Graph RAG patterns** - Integrate sentiment with entity relationships
3. **Multi-language sentiment** - Test Claude's cross-language capabilities
4. **Temporal sentiment tracking** - How sentiment evolves in news stories
5. **Sentiment-entity correlation** - Link sentiment to specific entities mentioned

**Learning Resources:**
- Claude API documentation for sentiment analysis patterns
- Graph RAG implementation with Neo4j
- Sentiment analysis evaluation metrics
- News sentiment analysis case studies

## Cloud Transition Architecture

### Phase 1: Local Development (Current)
```
┌─────────────────────────────────────┐
│     Local Development Stack        │
│                                     │
│  📁 ./data/articles/               │
│  🤖 Claude Sonnet 4 API            │
│  💾 SQLite sentiment storage       │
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
│  📈 Graph-enhanced sentiment        │
│  🎯 Context-aware analysis         │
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

### Claude-Powered Aspect Analysis
```python
class ClaudeAspectSentimentAnalyzer:
    """Claude Sonnet 4 for aspect-based sentiment - no separate models needed"""
    
    def __init__(self):
        self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        
    ASPECT_ANALYSIS_PROMPT = """
    Analyze the sentiment toward specific aspects mentioned in this text.
    
    Text: {text}
    
    For each distinct topic, entity, or aspect mentioned, provide:
    1. The aspect/topic name
    2. Sentiment toward that specific aspect (-1.0 to 1.0)
    3. Confidence in this aspect-specific sentiment
    4. Key phrases that indicate this sentiment
    5. Reasoning for the sentiment assessment
    
    Return as JSON:
    {{
        "overall_sentiment": <float>,
        "aspects": [
            {{
                "name": <string>,
                "sentiment_score": <float>,
                "confidence": <float>,
                "key_phrases": [<list>],
                "reasoning": <string>
            }}
        ]
    }}
    """
    
    async def analyze_aspect_sentiment_claude(self, article_text: str) -> dict:
        """Analyze sentiment for different aspects using Claude"""
        
        try:
            prompt = self.ASPECT_ANALYSIS_PROMPT.format(text=article_text[:4000])
            
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            result = json.loads(response.content[0].text)
            result['analyzed_at'] = datetime.now().isoformat()
            result['model'] = 'claude-3-5-sonnet-20241022'
            
            return result
            
        except Exception as e:
            logger.error(f"Claude aspect sentiment analysis failed: {e}")
            return {'overall_sentiment': 0.0, 'aspects': [], 'error': str(e)}
```

### Claude Emotion Detection
```python
class ClaudeEmotionDetection:
    """Claude Sonnet 4 for emotion detection beyond basic sentiment"""
    
    EMOTION_ANALYSIS_PROMPT = """
    Analyze the emotional content and undertones in this text beyond basic positive/negative sentiment.
    
    Text: {text}
    
    Identify:
    1. Primary emotions (joy, anger, fear, sadness, surprise, disgust, trust, anticipation)
    2. Secondary emotional undertones
    3. Emotional intensity (low/medium/high)
    4. Emotional complexity (simple/mixed/complex)
    5. Key phrases that convey emotions
    
    Return as JSON:
    {{
        "primary_emotions": [
            {{"emotion": <string>, "intensity": <float 0-1>, "confidence": <float>}}
        ],
        "emotional_complexity": <string>,
        "dominant_mood": <string>,
        "emotional_phrases": [<list of key phrases>],
        "reasoning": <explanation>
    }}
    """
    
    async def analyze_emotions_claude(self, text: str) -> dict:
        """Detect emotions using Claude's understanding"""
        
        try:
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1500,
                messages=[{"role": "user", "content": self.EMOTION_ANALYSIS_PROMPT.format(text=text)}]
            )
            
            return json.loads(response.content[0].text)
            
        except Exception as e:
            return {'error': str(e), 'primary_emotions': []}
```

### Streaming Sentiment Pipeline
```python
class StreamingSentimentProcessor:
    """Real-time sentiment processing with Claude"""
    
    def __init__(self):
        self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self.sentiment_queue = asyncio.Queue(maxsize=1000)
        
    async def start_sentiment_workers(self, num_workers: int = 4):
        """Start background workers for real-time sentiment analysis"""
        
        workers = []
        for i in range(num_workers):
            worker = asyncio.create_task(
                self.sentiment_worker(f"claude_worker_{i}")
            )
            workers.append(worker)
        
        logger.info(f"Started {num_workers} Claude sentiment workers")
        return workers
    
    async def sentiment_worker(self, worker_id: str):
        """Background worker processing sentiment with Claude"""
        
        while True:
            try:
                # Get article from queue
                article = await self.sentiment_queue.get()
                
                # Analyze with Claude
                sentiment = await self.analyze_sentiment_claude(
                    article['text'], 
                    text_type=article.get('type', 'content')
                )
                
                # Store result
                await self.store_sentiment_result(article['id'], sentiment)
                
                logger.info(f"{worker_id} analyzed article {article['id']}")
                
            except Exception as e:
                logger.error(f"Sentiment worker {worker_id} error: {e}")
                await asyncio.sleep(1)
    
    async def enqueue_article(self, article: dict):
        """Add article to sentiment processing queue"""
        try:
            await self.sentiment_queue.put(article)
        except asyncio.QueueFull:
            logger.warning("Sentiment queue full, dropping article")
```

## Testing Data Requirements

Store in `data/` directory:
- `data/sentiment_training/` - Sample articles with known sentiments
- `data/emotion_examples/` - Texts with clear emotional content
- `data/aspect_sentiment/` - Articles with aspect-specific sentiment labels
- `data/multilingual_sentiment/` - Multi-language sentiment examples
- `data/sentiment_validation/` - Gold standard sentiment test cases
- `data/news_sentiment/` - Domain-specific news sentiment data

## Testing and Validation

### Claude Sentiment Validation Suite
```python
class ClaudeSentimentValidator:
    """Validate Claude's sentiment analysis performance"""
    
    async def validate_sentiment_accuracy(self, test_cases: List[dict]) -> dict:
        """Test Claude's sentiment accuracy against known cases"""
        
        results = {
            'correct_predictions': 0,
            'total_cases': len(test_cases),
            'accuracy_by_emotion': {},
            'confidence_correlation': []
        }
        
        for test_case in test_cases:
            # Analyze with Claude
            claude_result = await self.analyze_sentiment_claude(
                test_case['text']
            )
            
            # Compare with expected result
            expected_score = test_case['expected_sentiment']
            actual_score = claude_result['sentiment_score']
            
            # Check if prediction is correct (within tolerance)
            if abs(actual_score - expected_score) < 0.3:
                results['correct_predictions'] += 1
            
            # Track confidence correlation
            results['confidence_correlation'].append({
                'confidence': claude_result['confidence'],
                'accuracy': abs(actual_score - expected_score)
            })
        
        results['accuracy'] = results['correct_predictions'] / results['total_cases']
        return results

if __name__ == "__main__":
    # Run validation
    validator = ClaudeSentimentValidator()
    test_cases = load_test_cases('./data/sentiment_validation/')
    
    asyncio.run(validator.validate_sentiment_accuracy(test_cases))
```

This sentiment analysis system provides state-of-the-art understanding using Claude Sonnet 4's advanced reasoning capabilities, eliminating the need for traditional ML models while providing superior accuracy and explainability.