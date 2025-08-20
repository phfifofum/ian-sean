# Named Entity Recognition System - Development Ready

## Multi-Role Expert Analysis Summary

**Product Owner Focus**: MVP with 50 articles → rapid entity extraction validation → iterate  
**CTO Focus**: Local files → Claude Sonnet 4 → Neo4j graph → cloud transition paths  
**Data Engineer Focus**: Graph RAG with entity-article-topic relationships in Neo4j  
**AI/ML Engineer Focus**: Claude Sonnet 4 for ALL entity recognition - no spaCy/transformers

## Overview
Development-ready NER system starting with local files and Claude Sonnet 4, designed for rapid iteration and intelligent entity understanding through LLM-first architecture.

## Local-First Development Architecture

### Service Abstraction Pattern
```python
# Abstract interface for NER transitions
class NERService:
    """Abstraction: Local files → Claude Sonnet 4 → Neo4j → cloud"""
    async def extract_entities(self, text: str) -> dict
    async def batch_extract(self, texts: List[str]) -> List[dict]
    async def store_entities(self, article_id: str, entities: dict) -> bool

# Local development implementation
class LocalNERService(NERService):
    """Claude Sonnet 4 + local file storage"""
    def __init__(self, data_path: str = "./data/entities")

# Production implementation
class GraphNERService(NERService):
    """Claude Sonnet 4 + Neo4j for production Graph RAG"""
    def __init__(self, neo4j_uri: str, anthropic_api_key: str)
```

### LLM-First Entity Recognition (Claude Sonnet 4)
```python
from anthropic import Anthropic

class ClaudeNEREngine:
    """Claude Sonnet 4 for ALL entity recognition - NO traditional NLP models"""
    
    def __init__(self):
        self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self.confidence_threshold = 0.8
        
    ENTITY_EXTRACTION_PROMPT = """
    Extract and classify named entities from this text. Identify:
    
    1. PERSON - Names of people (including titles, roles)
    2. ORGANIZATION - Companies, institutions, government bodies
    3. LOCATION - Countries, cities, regions, places
    4. EVENT - Named events, conferences, incidents
    5. PRODUCT - Brand names, products, technologies
    6. MONEY - Monetary values, currencies
    7. DATE - Dates, times, periods
    8. OTHER - Other significant entities
    
    Text: {text}
    
    Return as JSON:
    {{
        "entities": [
            {{
                "text": <entity text>,
                "type": <PERSON|ORGANIZATION|LOCATION|EVENT|PRODUCT|MONEY|DATE|OTHER>,
                "confidence": <float 0.0-1.0>,
                "context": <surrounding context>,
                "disambiguation": <additional info for disambiguation>,
                "aliases": [<possible alternative names>]
            }}
        ],
        "entity_count": <total count>,
        "processing_notes": <any relevant observations>
    }}
    """
    
    async def extract_entities_claude(self, text: str) -> dict:
        """Extract entities using Claude Sonnet 4 - handles ALL languages"""
        
        try:
            prompt = self.ENTITY_EXTRACTION_PROMPT.format(text=text[:4000])
            
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            # Parse Claude's JSON response
            import json
            result = json.loads(response.content[0].text)
            
            # Add metadata
            result['extracted_at'] = datetime.now().isoformat()
            result['model'] = 'claude-3-5-sonnet-20241022'
            result['text_length'] = len(text)
            
            # Filter by confidence threshold
            result['entities'] = [
                entity for entity in result['entities'] 
                if entity['confidence'] >= self.confidence_threshold
            ]
            
            return result
            
        except Exception as e:
            logger.error(f"Claude entity extraction failed: {e}")
            return {
                'entities': [],
                'entity_count': 0,
                'error': str(e)
            }
```

### Local Development Storage (SQLite)
```sql
-- Start simple, iterate fast
CREATE TABLE entity_extractions (
    id INTEGER PRIMARY KEY,
    article_id TEXT NOT NULL,
    entity_text TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    confidence REAL NOT NULL,
    context TEXT,
    disambiguation TEXT,
    aliases TEXT, -- JSON array
    position_start INTEGER,
    position_end INTEGER,
    model_used TEXT DEFAULT 'claude-3-5-sonnet-20241022',
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    graph_relationships TEXT -- Future Neo4j preparation
);

CREATE INDEX idx_entity_article ON entity_extractions(article_id);
CREATE INDEX idx_entity_type ON entity_extractions(entity_type);
CREATE INDEX idx_entity_text ON entity_extractions(entity_text);
```

### Production Graph Schema (Neo4j)
```cypher
// Claude-powered entity nodes with rich relationships
CREATE CONSTRAINT entity_id FOR (e:Entity) REQUIRE e.id IS UNIQUE;

// Core entity types
CREATE (:Person {
    id: 'person_001',
    name: 'John Smith',
    canonical_name: 'John Smith',
    aliases: ['J. Smith', 'John S.'],
    confidence: 0.95,
    disambiguation: 'CEO of TechCorp',
    first_mentioned: datetime('2024-01-15T10:30:00Z'),
    mention_count: 15
});

CREATE (:Organization {
    id: 'org_001',
    name: 'TechCorp',
    canonical_name: 'TechCorp Inc.',
    aliases: ['TechCorp Inc', 'TechCorp Ltd'],
    type: 'company',
    confidence: 0.98
});

CREATE (:Location {
    id: 'loc_001',
    name: 'New York',
    canonical_name: 'New York City',
    country: 'United States',
    coordinates: [40.7128, -74.0060],
    confidence: 0.99
});

// Rich relationships for Graph RAG
(:Article)-[:MENTIONS]->(e:Entity)
(:Entity)-[:CO_OCCURS_WITH]->(e2:Entity)
(:Person)-[:WORKS_FOR]->(o:Organization)
(:Organization)-[:LOCATED_IN]->(l:Location)
(:Event)-[:INVOLVES]->(p:Person)
(:Event)-[:TAKES_PLACE_IN]->(l:Location)
```

## MVP Development Workflow
```python
# 10-minute MVP - Local entity extraction with Claude
async def quick_ner_mvp():
    """
    Rapid MVP development workflow:
    1. Read 20 articles from ./data/articles/
    2. Extract entities with Claude Sonnet 4
    3. Store in local SQLite
    4. Generate entity dashboard
    """
    
    # Initialize services
    ner_service = LocalNERService("./data/entities")
    
    # Load sample articles
    articles = load_sample_articles("./data/articles", limit=20)
    
    # Quick entity extraction
    all_entities = []
    
    for article in articles:
        print(f"Extracting entities: {article['title'][:50]}...")
        
        # Extract from title and content
        title_entities = await ner_service.extract_entities(article['title'])
        content_preview = ' '.join(article['content'].split()[:1000])  # First 1000 words
        content_entities = await ner_service.extract_entities(content_preview)
        
        # Combine and deduplicate
        combined_entities = combine_entity_extractions(
            title_entities, content_entities
        )
        
        # Store results
        await ner_service.store_entities(article['id'], combined_entities)
        
        all_entities.extend(combined_entities['entities'])
        
        print(f"✓ Found {combined_entities['entity_count']} entities")
    
    # Generate entity analysis dashboard
    generate_entity_dashboard("./data/entity_dashboard.html", all_entities)
    print(f"\n🎯 MVP Complete! Extracted {len(all_entities)} total entities")
    print("View results: ./data/entity_dashboard.html")

def combine_entity_extractions(title_entities, content_entities):
    """Combine and deduplicate entity extractions"""
    
    all_entities = title_entities['entities'] + content_entities['entities']
    
    # Simple deduplication by entity text (case-insensitive)
    seen_entities = {}
    unique_entities = []
    
    for entity in all_entities:
        key = entity['text'].lower()
        if key not in seen_entities:
            seen_entities[key] = entity
            unique_entities.append(entity)
        else:
            # Update confidence to maximum
            if entity['confidence'] > seen_entities[key]['confidence']:
                seen_entities[key] = entity
                unique_entities = [e for e in unique_entities if e['text'].lower() != key]
                unique_entities.append(entity)
    
    return {
        'entities': unique_entities,
        'entity_count': len(unique_entities),
        'combined_from': ['title', 'content']
    }

def generate_entity_dashboard(output_path: str, entities: List[dict]):
    """Generate entity analysis dashboard"""
    
    # Analyze entities
    entity_stats = analyze_entity_statistics(entities)
    
    html = f"""
    <html>
    <head><title>Entity Recognition Dashboard</title></head>
    <body>
    <h1>🏷️ Claude Entity Recognition Results</h1>
    
    <h2>📊 Entity Statistics</h2>
    <ul>
        <li>Total Entities: {len(entities)}</li>
        <li>People: {entity_stats['PERSON']}</li>
        <li>Organizations: {entity_stats['ORGANIZATION']}</li>
        <li>Locations: {entity_stats['LOCATION']}</li>
        <li>Other Types: {sum(v for k, v in entity_stats.items() if k not in ['PERSON', 'ORGANIZATION', 'LOCATION'])}</li>
    </ul>
    
    <div id="entity-list">Loading entity details...</div>
    
    <script>
        // Interactive entity browser
        // Implementation details...
    </script>
    </body>
    </html>
    """
    
    with open(output_path, 'w') as f:
        f.write(html)

def analyze_entity_statistics(entities: List[dict]) -> dict:
    """Analyze entity type distribution"""
    stats = {}
    for entity in entities:
        entity_type = entity['type']
        stats[entity_type] = stats.get(entity_type, 0) + 1
    return stats

# Run the MVP
if __name__ == "__main__":
    import asyncio
    asyncio.run(quick_ner_mvp())
```

## Graph RAG Integration
```python
class GraphNERRAG:
    """Graph RAG for entity recognition using Neo4j"""
    
    def __init__(self, neo4j_driver, claude_client):
        self.neo4j = neo4j_driver
        self.claude = claude_client
    
    async def extract_with_graph_context(self, article_text: str, 
                                       article_id: str) -> dict:
        """Entity extraction with graph context"""
        
        # Get related entities from graph
        context = await self.get_entity_context(article_id)
        
        # Enhanced prompt with graph context
        enhanced_prompt = f"""
        Extract entities with contextual understanding:
        
        Article Text: {article_text}
        
        Related Context from Knowledge Graph:
        - Known entities in similar articles: {context['related_entities']}
        - Topics covered: {context['topics']}
        - Geographic region: {context['locations']}
        
        Pay special attention to:
        1. Variations of known entities
        2. Related organizations or people
        3. Geographic context clues
        
        Extract and classify entities with this context in mind.
        """
        
        response = await self.claude.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=2000,
            messages=[{"role": "user", "content": enhanced_prompt}]
        )
        
        # Store results with graph relationships
        result = json.loads(response.content[0].text)
        await self.store_entities_in_graph(article_id, result)
        
        return result
    
    async def store_entities_in_graph(self, article_id: str, extraction_result: dict):
        """Store entity extraction results in Neo4j graph"""
        
        for entity in extraction_result['entities']:
            # Create or match entity
            entity_query = """
            MERGE (e:Entity {canonical_name: $name, type: $type})
            ON CREATE SET 
                e.id = randomUUID(),
                e.first_mentioned = datetime(),
                e.mention_count = 1,
                e.confidence = $confidence
            ON MATCH SET 
                e.mention_count = e.mention_count + 1,
                e.confidence = CASE WHEN $confidence > e.confidence 
                              THEN $confidence ELSE e.confidence END
            
            WITH e
            MATCH (a:Article {id: $article_id})
            MERGE (a)-[r:MENTIONS]->(e)
            ON CREATE SET r.context = $context, r.position = $position
            
            RETURN e.id as entity_id
            """
            
            async with self.neo4j.session() as session:
                result = await session.run(entity_query,
                    name=entity['text'],
                    type=entity['type'],
                    confidence=entity['confidence'],
                    article_id=article_id,
                    context=entity.get('context', ''),
                    position=entity.get('position_start', 0)
                )
                
                entity_id = await result.single()
                
                # Create co-occurrence relationships
                await self.create_cooccurrence_relationships(
                    article_id, entity_id['entity_id']
                )
    
    async def create_cooccurrence_relationships(self, article_id: str, entity_id: str):
        """Create co-occurrence relationships between entities in same article"""
        
        query = """
        MATCH (a:Article {id: $article_id})-[:MENTIONS]->(e1:Entity)
        MATCH (a)-[:MENTIONS]->(e2:Entity)
        WHERE e1.id = $entity_id AND e2.id <> $entity_id
        MERGE (e1)-[r:CO_OCCURS_WITH]-(e2)
        ON CREATE SET r.frequency = 1, r.first_seen = datetime()
        ON MATCH SET r.frequency = r.frequency + 1
        """
        
        async with self.neo4j.session() as session:
            await session.run(query, article_id=article_id, entity_id=entity_id)
```

## Development Environment Setup
```bash
#!/bin/bash
# setup_ner_dev.sh - Local development environment

echo "🚀 Setting up Claude NER Development Environment..."

# Create virtual environment
python -m venv ner_venv
source ner_venv/bin/activate

# Install minimal dependencies
pip install anthropic sqlite3 neo4j python-dotenv asyncio

# Create data directories
mkdir -p data/articles
mkdir -p data/entities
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

echo "✅ Environment ready! Run: python quick_ner_mvp.py"
```

## Quick Start Development
```python
# quick_start_ner.py - 30-minute development guide
"""
🎯 QUICK START: Claude Named Entity Recognition (30 minutes)

1. Environment Setup (5 min)
2. Basic Entity Extraction (10 min) 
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

# Step 2: Basic Entity Extraction (10 minutes)
async def basic_entity_extraction(client):
    test_texts = [
        "Apple CEO Tim Cook announced the new iPhone at the event in Cupertino.",
        "Microsoft and Google are competing in the cloud computing market.",
        "The meeting between President Biden and Prime Minister Johnson in London was successful."
    ]
    
    for text in test_texts:
        result = await extract_entities_with_claude(client, text)
        print(f"Text: {text}")
        print(f"Entities found: {result.get('entity_count', 0)}")
        for entity in result.get('entities', []):
            print(f"  - {entity['text']} ({entity['type']}) - {entity['confidence']:.2f}")
        print("---")

# Step 3: Batch Processing (10 minutes)
async def batch_entity_processing(client):
    articles = load_sample_articles('./data/articles/', limit=5)
    
    all_entities = []
    for article in articles:
        entities = await extract_entities_with_claude(client, article['content'][:2000])
        all_entities.extend(entities.get('entities', []))
    
    print(f"📊 Processed {len(articles)} articles")
    print(f"🏷️ Found {len(all_entities)} total entities")
    
    # Analyze entity types
    entity_types = {}
    for entity in all_entities:
        entity_types[entity['type']] = entity_types.get(entity['type'], 0) + 1
    
    print("Entity distribution:")
    for entity_type, count in sorted(entity_types.items()):
        print(f"  {entity_type}: {count}")
    
    return all_entities

# Step 4: Graph Integration (5 minutes)
def setup_graph_integration():
    print("🔗 Graph integration ready for advanced features")
    print("Next: Connect Neo4j for entity relationship mapping")
    return True

if __name__ == '__main__':
    import asyncio
    
    async def quick_start():
        client = setup_environment()
        if client:
            await basic_entity_extraction(client)
            await batch_entity_processing(client)
            setup_graph_integration()
            print("\n🎉 Quick start complete!")
    
    asyncio.run(quick_start())
```

## Research and Learning Tasks

**Next Development Steps:**
1. **Study Claude's entity reasoning** - How does Claude handle ambiguous entities?
2. **Entity relationship mapping** - Connect entities through graph relationships
3. **Multi-language entity extraction** - Test Claude's cross-language NER capabilities
4. **Entity disambiguation** - Handle entities with same names but different contexts
5. **Temporal entity tracking** - How entities evolve and change over time

**Learning Resources:**
- Claude API documentation for NER patterns
- Knowledge graph construction with Neo4j
- Entity linking and disambiguation techniques
- News domain entity recognition challenges

## Cloud Transition Architecture

### Phase 1: Local Development (Current)
```
┌─────────────────────────────────────┐
│     Local Development Stack        │
│                                     │
│  📁 ./data/articles/               │
│  🤖 Claude Sonnet 4 API            │
│  💾 SQLite entity storage          │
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
│  📈 Graph-enhanced entities         │
│  🎯 Context-aware extraction        │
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

### Claude-Powered Entity Disambiguation
```python
class ClaudeEntityDisambiguation:
    """Claude Sonnet 4 for entity disambiguation - no knowledge bases needed"""
    
    DISAMBIGUATION_PROMPT = """
    Disambiguate these potentially ambiguous entities using context clues:
    
    Text: {text}
    
    Ambiguous entities to resolve:
    {entities}
    
    For each entity, determine:
    1. The most likely specific referent
    2. Additional context that helps identify them
    3. Confidence in this disambiguation
    4. Alternative interpretations if any
    
    Return as JSON:
    {{
        "disambiguated_entities": [
            {{
                "original_text": <string>,
                "disambiguated_name": <string>,
                "entity_type": <string>,
                "disambiguation_reason": <explanation>,
                "confidence": <float>,
                "alternatives": [<list of other possibilities>]
            }}
        ]
    }}
    """
    
    async def disambiguate_entities_claude(self, text: str, entities: List[str]) -> dict:
        """Disambiguate entities using Claude's contextual understanding"""
        
        try:
            entities_list = "\n".join([f"- {entity}" for entity in entities])
            prompt = self.DISAMBIGUATION_PROMPT.format(
                text=text[:4000],
                entities=entities_list
            )
            
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return json.loads(response.content[0].text)
            
        except Exception as e:
            logger.error(f"Claude entity disambiguation failed: {e}")
            return {'disambiguated_entities': [], 'error': str(e)}
```

### Entity Relationship Extraction
```python
class ClaudeEntityRelationships:
    """Extract relationships between entities using Claude"""
    
    RELATIONSHIP_PROMPT = """
    Analyze the relationships between entities mentioned in this text:
    
    Text: {text}
    
    Entities found: {entities}
    
    Identify relationships such as:
    - Person works for Organization
    - Organization located in Location
    - Person related to Person (family, colleague, etc.)
    - Organization partners with Organization
    - Event involves Person/Organization/Location
    
    Return as JSON:
    {{
        "relationships": [
            {{
                "entity1": <string>,
                "entity2": <string>,
                "relationship_type": <string>,
                "confidence": <float>,
                "evidence": <supporting text from article>
            }}
        ]
    }}
    """
    
    async def extract_relationships_claude(self, text: str, entities: List[dict]) -> dict:
        """Extract relationships between entities using Claude"""
        
        try:
            entity_list = [f"{e['text']} ({e['type']})" for e in entities]
            entities_str = ", ".join(entity_list)
            
            prompt = self.RELATIONSHIP_PROMPT.format(
                text=text[:4000],
                entities=entities_str
            )
            
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return json.loads(response.content[0].text)
            
        except Exception as e:
            logger.error(f"Claude relationship extraction failed: {e}")
            return {'relationships': [], 'error': str(e)}
```

### Streaming Entity Pipeline
```python
class StreamingEntityProcessor:
    """Real-time entity processing with Claude"""
    
    def __init__(self):
        self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self.entity_queue = asyncio.Queue(maxsize=1000)
        
    async def start_entity_workers(self, num_workers: int = 4):
        """Start background workers for real-time entity extraction"""
        
        workers = []
        for i in range(num_workers):
            worker = asyncio.create_task(
                self.entity_worker(f"claude_ner_worker_{i}")
            )
            workers.append(worker)
        
        logger.info(f"Started {num_workers} Claude NER workers")
        return workers
    
    async def entity_worker(self, worker_id: str):
        """Background worker processing entity extraction with Claude"""
        
        while True:
            try:
                # Get article from queue
                article = await self.entity_queue.get()
                
                # Extract entities with Claude
                entities = await self.extract_entities_claude(article['text'])
                
                # Store results
                await self.store_entity_results(article['id'], entities)
                
                logger.info(f"{worker_id} extracted {entities['entity_count']} entities from article {article['id']}")
                
            except Exception as e:
                logger.error(f"Entity worker {worker_id} error: {e}")
                await asyncio.sleep(1)
    
    async def enqueue_article(self, article: dict):
        """Add article to entity processing queue"""
        try:
            await self.entity_queue.put(article)
        except asyncio.QueueFull:
            logger.warning("Entity queue full, dropping article")
```

## Testing Data Requirements

Store in `data/` directory:
- `data/ner_training/` - Sample articles with labeled entities
- `data/entity_examples/` - Clear examples of different entity types
- `data/disambiguation_cases/` - Ambiguous entity examples
- `data/multilingual_entities/` - Multi-language entity examples
- `data/entity_relationships/` - Examples of entity relationships
- `data/news_entities/` - Domain-specific news entity data

## Testing and Validation

### Claude NER Validation Suite
```python
class ClaudeNERValidator:
    """Validate Claude's entity recognition performance"""
    
    async def validate_ner_accuracy(self, test_cases: List[dict]) -> dict:
        """Test Claude's NER accuracy against labeled data"""
        
        results = {
            'total_entities_expected': 0,
            'total_entities_found': 0,
            'correct_extractions': 0,
            'precision_by_type': {},
            'recall_by_type': {}
        }
        
        for test_case in test_cases:
            # Extract entities with Claude
            claude_result = await self.extract_entities_claude(test_case['text'])
            
            # Compare with expected entities
            expected_entities = test_case['expected_entities']
            found_entities = claude_result.get('entities', [])
            
            # Calculate precision and recall
            for entity_type in ['PERSON', 'ORGANIZATION', 'LOCATION', 'OTHER']:
                expected_of_type = [e for e in expected_entities if e['type'] == entity_type]
                found_of_type = [e for e in found_entities if e['type'] == entity_type]
                
                # Simple matching by text (can be improved with fuzzy matching)
                expected_texts = {e['text'].lower() for e in expected_of_type}
                found_texts = {e['text'].lower() for e in found_of_type}
                
                correct = len(expected_texts & found_texts)
                precision = correct / len(found_texts) if found_texts else 0
                recall = correct / len(expected_texts) if expected_texts else 0
                
                if entity_type not in results['precision_by_type']:
                    results['precision_by_type'][entity_type] = []
                    results['recall_by_type'][entity_type] = []
                
                results['precision_by_type'][entity_type].append(precision)
                results['recall_by_type'][entity_type].append(recall)
            
            results['total_entities_expected'] += len(expected_entities)
            results['total_entities_found'] += len(found_entities)
        
        # Calculate averages
        for entity_type in results['precision_by_type']:
            results['precision_by_type'][entity_type] = np.mean(results['precision_by_type'][entity_type])
            results['recall_by_type'][entity_type] = np.mean(results['recall_by_type'][entity_type])
        
        return results

if __name__ == "__main__":
    # Run validation
    validator = ClaudeNERValidator()
    test_cases = load_test_cases('./data/ner_validation/')
    
    asyncio.run(validator.validate_ner_accuracy(test_cases))
```

This Named Entity Recognition system leverages Claude Sonnet 4's advanced language understanding to extract, disambiguate, and relate entities with superior accuracy and contextual awareness compared to traditional NLP models.