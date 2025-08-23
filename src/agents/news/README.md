# News Agent System

A comprehensive LLM-first news intelligence system built with Claude Sonnet 4, implementing advanced content analysis, generation, and distribution capabilities for financial market intelligence.

## 🏗️ System Architecture

### LLM-First Intelligence Architecture
The system completely replaces traditional NLP with Claude Sonnet 4 for ALL text processing:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     LLM-FIRST NEWS INTELLIGENCE SYSTEM                     │
│                        (Claude Sonnet 4 Powered)                           │
└─────────────────────────┬───────────────────────────────────────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
┌───────▼───────┐ ┌──────▼──────┐ ┌────────▼────────┐
│ COMPREHENSIVE │ │ LINKEDIN    │ │ CONTENT         │
│ NEWS AGENT    │ │ AGENTS      │ │ SUGGESTION      │
│               │ │             │ │ AGENT           │
│ • Multi-Source│ │ • Short Form│ │                 │
│   Analysis    │ │   Posts     │ │ • Content       │
│ • Broadcast   │ │ • Long Form │ │   Optimization  │
│   Reports     │ │   Articles  │ │ • Style         │
│ • Source      │ │ • Profile-  │ │   Enhancement   │
│   Credibility │ │   Aware     │ │ • SEO           │
│ • Graph RAG   │ │   Content   │ │   Optimization  │
│   Integration │ │             │ │                 │
└───────────────┘ └─────────────┘ └─────────────────┘
        │                 │                 │
        └─────────────────┼─────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────────────────────┐
│                       UNIFIED PROCESSING LAYER                             │
│                                                                             │
│  Claude Sonnet 4 Analysis:                                                 │
│  • Content Extraction & Cleaning                                           │
│  • Entity Recognition (People, Organizations, Locations)                   │
│  • Topic Classification & Related Topics                                   │
│  • Sentiment Analysis & Bias Detection                                     │
│  • Quality & Credibility Scoring                                           │
│  • Breaking News Classification                                            │
│  • Multi-Modal Analysis (Images, Videos, Charts)                           │
│  • Source Fit Analysis                                                     │
└─────────────────────────┬───────────────────────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────────────────────┐
│                    CONTENT GENERATION & DISTRIBUTION                       │
│                                                                             │
│  Professional Output:                                                       │
│  • Broadcast-Style Reports with Clickable References                       │
│  • LinkedIn-Optimized Content (Posts & Articles)                           │
│  • Market Intelligence Summaries                                           │
│  • Content Suggestions & Optimizations                                     │
│  • Multi-Format Export (JSON, HTML, Markdown)                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 🔄 Data Flow Architecture

### 1. Content Processing Pipeline

```mermaid
graph TD
    A[Content Input] --> B[Claude Sonnet 4 Analysis]
    
    B --> C[Comprehensive Analysis]
    C --> D[Content Extraction]
    C --> E[Entity Recognition]
    C --> F[Topic Classification]
    C --> G[Sentiment Analysis]
    C --> H[Quality Assessment]
    C --> I[Multi-Modal Analysis]
    
    D --> J[Unified Content Model]
    E --> J
    F --> J
    G --> J
    H --> J
    I --> J
    
    J --> K[Graph RAG Storage]
    J --> L[Elasticsearch Index]
    
    K --> M[Relationship Discovery]
    L --> N[Content Search]
    
    M --> O[Enhanced Intelligence]
    N --> O
    
    O --> P[Agent Processing]
    P --> Q[Content Generation]
    Q --> R[Distribution]
```

### 2. Agent Orchestration Flow

```mermaid
stateDiagram-v2
    [*] --> ContentRequest: User Query/Task
    
    ContentRequest --> ComprehensiveAnalysis: News Report Request
    ContentRequest --> LinkedInGeneration: Social Content Request
    ContentRequest --> ContentSuggestion: Optimization Request
    
    ComprehensiveAnalysis --> MultiSourceSearch: Search Multiple Sources
    ComprehensiveAnalysis --> GraphAnalysis: Relationship Discovery
    
    MultiSourceSearch --> ContentAggregation: Combine Results
    GraphAnalysis --> ContentAggregation
    
    ContentAggregation --> BroadcastGeneration: Professional Report
    
    LinkedInGeneration --> ProfileAnalysis: Analyze Target Audience
    ProfileAnalysis --> ContentCreation: Generate Posts/Articles
    ContentCreation --> OptimizationCheck: SEO & Engagement
    
    ContentSuggestion --> ContentAnalysis: Analyze Input Content
    ContentAnalysis --> SuggestionGeneration: Generate Improvements
    
    BroadcastGeneration --> QualityReview: Final Review
    OptimizationCheck --> QualityReview
    SuggestionGeneration --> QualityReview
    
    QualityReview --> [*]: Content Delivered
```

## 📋 Component Overview

### News Agents

#### 1. Comprehensive News Agent (`comprehensive_news_agent.py`)
- **Purpose**: Professional news analysis and broadcast report generation
- **Key Features**:
  - Multi-source content aggregation
  - Source differentiation (direct matches vs. graph-related)
  - Professional broadcast-style reporting
  - Clickable references with full URLs
  - Graph RAG integration for enhanced discovery
  - Breaking news classification
  - Source credibility assessment

**Core Capabilities**:
```python
# Professional report generation
report = await agent.generate_news_report(query="precious metals market")

# Source differentiation
direct_matches = report["direct_sources"]     # Title/content matches
related_articles = report["graph_related"]    # Relationship discoveries
```

#### 2. LinkedIn Short Form Agent (`linkedin_short_form_agent.py`)
- **Purpose**: LinkedIn post generation optimized for engagement
- **Key Features**:
  - Platform-specific content optimization
  - Engagement-focused writing
  - Hashtag optimization
  - Call-to-action generation
  - Audience targeting
  - Character limit optimization

#### 3. LinkedIn Long Form Agent (`linkedin_long_form_agent.py`)
- **Purpose**: LinkedIn article generation for thought leadership
- **Key Features**:
  - Professional article structure
  - SEO optimization
  - Industry expertise demonstration
  - Data-driven insights
  - Professional tone and formatting
  - Extended content development

#### 4. Prompt Suggestion Agent (`prompt_suggestion_agent.py`)
- **Purpose**: Content optimization and enhancement suggestions
- **Key Features**:
  - Content analysis and improvement suggestions
  - Style enhancement recommendations
  - SEO optimization advice
  - Engagement improvement tips
  - Target audience alignment
  - Content structure optimization

### Intelligence Processing

All agents leverage the unified intelligence service that provides:

#### Comprehensive Content Analysis
- **Content Extraction**: Clean, readable text from raw HTML/RSS
- **Entity Recognition**: People, organizations, locations with confidence scoring
- **Topic Classification**: Main topics and related themes
- **Sentiment Analysis**: Emotional tone assessment (-1 to 1 scale)
- **Quality Assessment**: Content credibility and reliability scoring
- **Bias Detection**: Political or ideological bias indicators
- **Breaking News**: Time-sensitive content identification

#### Multi-Modal Analysis
- **Image Analysis**: Claude Vision integration for image understanding
- **Video Processing**: Platform detection and content analysis
- **Chart Analysis**: Financial chart and data visualization understanding
- **Media Relevance**: How multimedia content relates to text

#### Advanced Features
- **Source Fit Analysis**: How well content matches original source authority
- **Entity Connections**: Relationship mapping between mentioned entities
- **Credibility Indicators**: Factors supporting or undermining credibility
- **Content Metrics**: Reading time, word count, complexity assessment

## 🚀 Usage Examples

### 1. Professional News Report Generation
```python
from src.agents.news import ComprehensiveNewsAgent

# Initialize with services
agent = ComprehensiveNewsAgent(
    content_storage=elasticsearch_service,
    intelligence_service=claude_service,
    graph_service=neo4j_service
)

# Generate comprehensive report
report = await agent.generate_news_report(
    query="Federal Reserve interest rate decisions impact on gold prices"
)

# Professional broadcast-style output with clickable references
print(report["formatted_report"])
```

### 2. LinkedIn Content Generation
```python
from src.agents.news import LinkedInShortFormAgent, LinkedInLongFormAgent

# Short form post
short_agent = LinkedInShortFormAgent()
post = await short_agent.generate_linkedin_post(
    topic="Market volatility insights",
    tone="professional",
    target_audience="financial_professionals"
)

# Long form article
long_agent = LinkedInLongFormAgent()
article = await long_agent.generate_linkedin_article(
    topic="The Future of Digital Assets",
    expertise_level="thought_leadership",
    word_count=1200
)
```

### 3. Content Optimization
```python
from src.agents.news import PromptSuggestionAgent

agent = PromptSuggestionAgent()
suggestions = await agent.analyze_and_suggest(
    content="Your existing content here...",
    optimization_goals=["engagement", "seo", "readability"]
)

print(suggestions["improvement_recommendations"])
```

## 🔧 Configuration

### Environment Variables
```bash
# Claude API Configuration
ANTHROPIC_API_KEY=your_anthropic_key

# Content Processing Limits
NEWS_AGENT_ELASTICSEARCH_LIMIT=50
COMPREHENSIVE_REPORT_MAX_ARTICLES=20

# LinkedIn Optimization
LINKEDIN_POST_MAX_CHARS=3000
LINKEDIN_ARTICLE_MAX_WORDS=1500

# Quality Thresholds
MIN_CONTENT_QUALITY_SCORE=60
MIN_CREDIBILITY_SCORE=70
BIAS_DETECTION_THRESHOLD=0.3
```

### Agent Configuration
```python
# Content quality filters
QUALITY_FILTERS = {
    "min_word_count": 50,
    "max_duplicate_similarity": 0.8,
    "min_credibility_score": 70,
    "exclude_low_quality": True
}

# Generation parameters
GENERATION_CONFIG = {
    "temperature": 0.7,
    "max_tokens": 4000,
    "top_p": 0.9,
    "frequency_penalty": 0.1
}
```

## 📊 Output Formats

### Professional Broadcast Report
```json
{
    "report_title": "Federal Reserve Policy Impact Analysis",
    "executive_summary": "...",
    "direct_sources": [
        {
            "title": "Fed Raises Rates by 0.25%",
            "source": "Reuters",
            "credibility": 95,
            "url": "https://reuters.com/article/...",
            "relevance": "direct_match"
        }
    ],
    "graph_related": [
        {
            "title": "Gold Prices Fluctuate",
            "source": "Bloomberg",
            "relationship": "entity_connection",
            "connection_strength": 0.85
        }
    ],
    "key_insights": [...],
    "market_implications": [...],
    "clickable_references": [...]
}
```

### LinkedIn Content
```json
{
    "content_type": "linkedin_post",
    "text": "Professional post content...",
    "hashtags": ["#FinTech", "#MarketInsights"],
    "engagement_score": 87,
    "seo_keywords": [...],
    "call_to_action": "What's your take on these market changes?",
    "target_metrics": {
        "estimated_reach": 5000,
        "engagement_potential": "high"
    }
}
```

## 🔍 Advanced Features

### Graph RAG Integration
- **Relationship Discovery**: Find related content through entity and topic relationships
- **Source Authority Weighting**: Prioritize content from high-authority sources
- **Cross-Reference Analysis**: Identify supporting or contradicting information
- **Trend Analysis**: Detect emerging patterns across multiple sources

### Multi-Source Intelligence
- **Source Differentiation**: Clearly separate direct matches from relationship discoveries
- **Credibility Assessment**: Evaluate source reliability and content accuracy
- **Bias Detection**: Identify political, ideological, or commercial bias
- **Authority Scoring**: Weight content based on source reputation

### Content Optimization
- **Audience Targeting**: Tailor content for specific professional audiences
- **Platform Optimization**: Format content for LinkedIn's algorithm preferences
- **SEO Enhancement**: Include relevant keywords and metadata
- **Engagement Optimization**: Structure content for maximum interaction

## 🧪 Testing and Validation

### Content Quality Assurance
- **Fact Verification**: Cross-reference information across multiple sources
- **Bias Assessment**: Evaluate content neutrality and perspective balance
- **Readability Analysis**: Ensure appropriate complexity for target audience
- **Professional Standards**: Maintain broadcast-quality reporting standards

### Performance Metrics
- **Response Time**: Content generation speed benchmarks
- **Quality Scores**: Automated assessment of output quality
- **Engagement Prediction**: Estimated social media performance
- **Accuracy Validation**: Fact-checking and source verification

## 🔒 Security and Compliance

### Content Security
- **Source Verification**: Validate content origin and authenticity
- **Copyright Compliance**: Ensure proper attribution and fair use
- **Privacy Protection**: Handle sensitive information appropriately
- **Professional Standards**: Maintain journalistic integrity

### API Security
- **Rate Limiting**: Prevent API abuse and cost overruns
- **Content Filtering**: Block inappropriate or harmful content
- **Access Control**: Secure API endpoints and user authentication
- **Audit Logging**: Track all content generation and modifications

## 🚀 Future Enhancements

### Planned Features
- **Real-Time Processing**: Live news feed integration and instant analysis
- **Multi-Language Support**: Content generation in multiple languages
- **Video Content**: Integration with video analysis and generation
- **Advanced Personalization**: AI-driven content customization

### Integration Roadmap
- **CMS Integration**: Direct publishing to content management systems
- **Social Media APIs**: Automated posting to LinkedIn and other platforms
- **Analytics Dashboard**: Comprehensive performance tracking and optimization
- **Collaboration Tools**: Multi-user content creation and review workflows

---

## 📞 Support

For technical support or questions about the News Agent System:

- **Documentation**: Refer to individual agent documentation files
- **API Reference**: Check service layer documentation in `../../services/news/`
- **Examples**: See usage examples in test files and documentation
- **Issues**: Report bugs and feature requests via issue tracker

---

*This News Agent System represents a cutting-edge approach to AI-powered content intelligence and generation, leveraging Claude Sonnet 4's advanced capabilities for professional-grade news analysis and content creation.*