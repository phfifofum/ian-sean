# News Master Supervisor

A comprehensive LLM-first news intelligence system built with LangGraph supervisor architecture.

## Overview

The News Master Supervisor follows the same architectural pattern as the KYC workflows, using a master supervisor to route requests to specialized worker agents. No subgraphs are needed - the master supervisor manages workflow completion and routes directly to worker nodes.

## Architecture

```
┌─────────────────────────────────────────┐
│          News Master Supervisor         │
│         (LLM-driven routing)            │
└─────────────┬───────────────────────────┘
              │
              ▼
┌─────────────┴───────────────────────────┐
│            Worker Agents                │
├─────────────┬───────────────────────────┤
│ Comprehensive │ LinkedIn    │ Short Form │ Daily Crawl │
│ News Agent    │ Long Form   │ Agent      │ Agent       │
│               │ Agent       │            │             │
└─────────────┴───────────────────────────┘
```

## Available Agents

### 1. Comprehensive News Agent
- **Purpose**: Deep research, multi-source analysis, comprehensive reports
- **Use Cases**: Research queries, detailed analysis, investigative reports
- **Output**: Comprehensive reports with sources and analysis

### 2. LinkedIn Long Form Agent  
- **Purpose**: Professional LinkedIn content generation
- **Use Cases**: Professional posts, thought leadership content
- **Output**: LinkedIn posts, engagement strategies, hashtag suggestions

### 3. Short Form Agent
- **Purpose**: Quick summaries, bullet points, brief updates
- **Use Cases**: Daily digests, key takeaways, executive summaries
- **Output**: Concise summaries with key points

### 4. Daily Crawl Agent
- **Purpose**: Automated content collection and trending analysis
- **Use Cases**: Daily content processing, trend detection, alerts
- **Output**: Crawl results, trending topics, content alerts

## Quick Start

```python
from agents.news_new import create_news_master_workflow, create_news_request

# Create workflow
workflow = create_news_master_workflow()

# Example 1: Research Request
request = create_news_request(
    request_type="research_query",
    user_query="What are the latest trends in gold market volatility?",
    content_format="comprehensive_report",
    search_keywords=["gold", "volatility", "market trends"]
)

result = await workflow.ainvoke(request)
```

## Request Types

### Research Query
```python
request = create_news_request(
    request_type="research_query",
    user_query="Your research question",
    content_format="comprehensive_report",
    search_keywords=["keyword1", "keyword2"],
    priority="high"
)
```

### LinkedIn Content Generation
```python
request = create_news_request(
    request_type="content_generation",
    user_query="Content topic",
    content_format="linkedin_post",
    target_audience="professionals",
    word_count=400,
    tone="professional"
)
```

### Short Form Summary
```python
request = create_news_request(
    request_type="content_generation",
    user_query="Topic to summarize",
    content_format="short_summary",
    word_count=150
)
```

### Daily Processing
```python
request = create_news_request(
    request_type="daily_processing",
    time_range="today",
    source_types=["rss", "website_monitor"]
)
```

## Shared State Schema

The `NewsMasterState` includes:

### Core Workflow
- `request_type`: Type of news request
- `user_query`: User's query or topic
- `workflow_status`: Current workflow status
- `assigned_agent`: Current agent handling request

### Agent Statuses
- `comprehensive_agent_status`
- `linkedin_agent_status`
- `short_form_agent_status`
- `daily_crawl_agent_status`

### Content Parameters
- `content_format`: Output format needed
- `target_audience`: Content audience
- `word_count`: Target word count
- `search_keywords`: Keywords for search

### Results
- `comprehensive_report`: Research results
- `linkedin_content`: LinkedIn post content
- `short_content`: Short-form content
- `crawl_results`: Daily crawl results

## Routing Logic

The master supervisor uses LLM-driven routing with these rules:

1. **research_query** → **comprehensive_news_agent**
2. **content_generation** + **linkedin_post** → **linkedin_long_form_agent**
3. **content_generation** + **short_summary** → **short_form_agent**
4. **daily_processing** → **daily_crawl_agent**

## Testing

### Run Basic Test
```bash
cd src/agents/news_new
python news_workflows.py
```

### Run All Test Scenarios
```bash
python test_scenarios.py
```

### Run Usage Examples
```bash
python usage_examples.py
```

## Integration with Existing System

The news supervisor can be integrated with the main FastAPI application:

```python
from agents.news_new import create_news_master_workflow, create_news_request

# In your FastAPI route
@app.post("/api/news/process")
async def process_news_request(request_data: dict):
    workflow = create_news_master_workflow()
    
    request = create_news_request(
        request_type=request_data["type"],
        user_query=request_data["query"],
        **request_data.get("parameters", {})
    )
    
    result = await workflow.ainvoke(request)
    return result
```

## Key Features

✅ **LangGraph Architecture**: Uses modern LangGraph patterns with Command routing
✅ **Shared State**: Single state schema, no subgraphs needed
✅ **LLM-Driven Routing**: Intelligent request routing based on content and intent
✅ **Modular Workers**: Each agent specializes in specific content types
✅ **Completion Detection**: Automatic workflow completion based on agent status
✅ **Error Handling**: Graceful error handling and status reporting
✅ **Extensible**: Easy to add new agents and request types

## Files

- `news_workflows.py`: Main supervisor and workflow implementation
- `test_scenarios.py`: Comprehensive test suite
- `usage_examples.py`: Simple usage examples
- `__init__.py`: Module exports
- `README.md`: This documentation

## Next Steps

1. **Integration**: Connect to main FastAPI application
2. **UI**: Add frontend interface for news requests
3. **Monitoring**: Add workflow monitoring and analytics
4. **Caching**: Implement result caching for efficiency
5. **Scheduling**: Add automated daily processing schedules