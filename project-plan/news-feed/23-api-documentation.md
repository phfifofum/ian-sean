# API Documentation System

## Overview
Comprehensive API documentation system with interactive OpenAPI specifications, code examples, SDKs integration guides, real-time API testing, versioning support, and developer portal for seamless integration experience.

## OpenAPI Specification

### Core API Specification
```yaml
openapi: 3.0.3
info:
  title: NewsCatcher API
  version: 2.0.0
  description: |
    Professional news aggregation and intelligence API providing access to 1M+ articles daily 
    from 90,000+ sources with advanced search, NLP analysis, and real-time streaming capabilities.
    
    ## Features
    - **Search**: Advanced boolean search with 20+ filters
    - **NLP Analysis**: Sentiment, entities, classification
    - **Real-time**: WebSocket streaming and webhooks
    - **Clustering**: Article clustering and similarity search
    - **Analytics**: Trending topics and insights
    
    ## Rate Limits
    - **Free Tier**: 1,000 requests/month
    - **Professional**: 10,000 requests/month  
    - **Enterprise**: Custom limits
    
    ## Authentication
    Include your API key in the `Authorization` header:
    ```
    Authorization: Bearer YOUR_API_KEY
    ```
  
  contact:
    name: NewsCatcher API Support
    url: https://newscatcher.com/support
    email: api-support@newscatcher.com
  
  license:
    name: Commercial License
    url: https://newscatcher.com/license
    
  termsOfService: https://newscatcher.com/terms

servers:
  - url: https://api.newscatcher.com/v2
    description: Production server
  - url: https://staging-api.newscatcher.com/v2
    description: Staging server
  - url: https://sandbox-api.newscatcher.com/v2
    description: Sandbox server (test data only)

security:
  - BearerAuth: []

paths:
  /search:
    get:
      operationId: searchArticles
      summary: Search news articles
      description: |
        Search through millions of news articles using advanced filtering and ranking.
        
        ## Query Syntax
        - **Basic**: `artificial intelligence`
        - **Phrase**: `"machine learning"`
        - **Boolean**: `AI AND (robotics OR automation)`
        - **Field-specific**: `title:(climate change) OR content:(global warming)`
        - **Proximity**: `"artificial intelligence"~10`
        
        ## Examples
        ```bash
        # Basic search
        curl "https://api.newscatcher.com/v2/search?q=artificial%20intelligence" \
          -H "Authorization: Bearer YOUR_API_KEY"
        
        # Advanced search with filters
        curl "https://api.newscatcher.com/v2/search?q=climate%20change&lang=en&countries=US,GB&from=2023/01/01" \
          -H "Authorization: Bearer YOUR_API_KEY"
        ```
      
      tags: [Search]
      
      parameters:
        - name: q
          in: query
          required: true
          description: Search query using boolean operators and field-specific syntax
          schema:
            type: string
            minLength: 1
            maxLength: 500
          example: "artificial intelligence AND (robotics OR automation)"
          
        - name: search_in
          in: query
          description: Fields to search in
          schema:
            type: string
            enum: [title, content, title_content]
            default: title_content
          example: title_content
          
        - name: sources
          in: query
          description: Comma-separated list of source domains to include
          schema:
            type: string
          example: "bbc.com,reuters.com,cnn.com"
          
        - name: not_sources
          in: query
          description: Comma-separated list of source domains to exclude
          schema:
            type: string
          example: "tabloid1.com,unreliable.com"
          
        - name: lang
          in: query
          description: Language codes (ISO 639-1) to include
          schema:
            type: string
          example: "en,es,fr"
          
        - name: not_lang
          in: query
          description: Language codes to exclude
          schema:
            type: string
          example: "zh,ar"
          
        - name: countries
          in: query
          description: Country codes (ISO 3166-1 alpha-2) to include
          schema:
            type: string
          example: "US,GB,CA"
          
        - name: from
          in: query
          description: Start date (YYYY/MM/DD format)
          schema:
            type: string
            pattern: '^\d{4}/\d{2}/\d{2}$'
          example: "2023/01/01"
          
        - name: to
          in: query
          description: End date (YYYY/MM/DD format)
          schema:
            type: string
            pattern: '^\d{4}/\d{2}/\d{2}$'
          example: "2023/12/31"
          
        - name: sort_by
          in: query
          description: Sort order for results
          schema:
            type: string
            enum: [relevancy, date, rank]
            default: relevancy
          example: date
          
        - name: page
          in: query
          description: Page number (1-based)
          schema:
            type: integer
            minimum: 1
            maximum: 100
            default: 1
          example: 1
          
        - name: page_size
          in: query
          description: Number of articles per page
          schema:
            type: integer
            minimum: 1
            maximum: 100
            default: 100
          example: 50
          
        - name: include_nlp_data
          in: query
          description: Include NLP analysis results
          schema:
            type: boolean
            default: false
          example: true
          
        - name: sentiment
          in: query
          description: Filter by sentiment
          schema:
            type: string
            enum: [positive, negative, neutral]
          example: positive
          
        - name: is_headline
          in: query
          description: Include only headline articles
          schema:
            type: boolean
          example: true
          
        - name: is_opinion
          in: query
          description: Include/exclude opinion articles
          schema:
            type: boolean
          example: false
      
      responses:
        '200':
          description: Successful search response
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SearchResponse'
              examples:
                basic_search:
                  summary: Basic search result
                  value:
                    status: ok
                    total_hits: 1523
                    page: 1
                    total_pages: 16
                    page_size: 100
                    articles:
                      - title: "AI Revolution in Healthcare"
                        link: "https://example.com/ai-healthcare"
                        published_date: "2023-01-15T10:30:00Z"
                        author: "Dr. Jane Smith"
                        clean_url: "example.com"
                        excerpt: "Artificial intelligence is transforming healthcare..."
                        language: "en"
                        country: "US"
                        sentiment: "positive"
                        sentiment_score: 0.75
                    user_input:
                      q: "artificial intelligence healthcare"
                      lang: "en"
                      page_size: 100
                      
        '400':
          description: Bad request - invalid parameters
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              example:
                error: "Invalid query parameter"
                message: "The 'q' parameter is required and cannot be empty"
                code: "MISSING_REQUIRED_PARAMETER"
                
        '401':
          description: Unauthorized - invalid or missing API key
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              example:
                error: "Unauthorized"
                message: "Invalid API key provided"
                code: "INVALID_API_KEY"
                
        '429':
          description: Rate limit exceeded
          headers:
            Retry-After:
              description: Seconds to wait before retrying
              schema:
                type: integer
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              example:
                error: "Rate limit exceeded"
                message: "You have exceeded your rate limit of 10 requests per second"
                code: "RATE_LIMIT_EXCEEDED"
                retry_after: 60

  /latest_headlines:
    get:
      operationId: getLatestHeadlines
      summary: Get latest news headlines
      description: |
        Retrieve the most recent news headlines with optional filtering.
        Updated every 5 minutes with the latest breaking news and top stories.
        
        ## Examples
        ```bash
        # Get latest headlines
        curl "https://api.newscatcher.com/v2/latest_headlines" \
          -H "Authorization: Bearer YOUR_API_KEY"
        
        # Get headlines for specific topics
        curl "https://api.newscatcher.com/v2/latest_headlines?topic=technology&lang=en" \
          -H "Authorization: Bearer YOUR_API_KEY"
        ```
      
      tags: [Headlines]
      
      parameters:
        - name: lang
          in: query
          description: Language filter
          schema:
            type: string
          example: "en"
          
        - name: countries
          in: query
          description: Country filter
          schema:
            type: string
          example: "US,GB"
          
        - name: topic
          in: query
          description: Topic category
          schema:
            type: string
            enum: [business, entertainment, general, health, science, sports, technology]
          example: technology
          
        - name: sources
          in: query
          description: Source domains to include
          schema:
            type: string
          example: "bbc.com,reuters.com"
          
        - name: page_size
          in: query
          description: Number of headlines to return
          schema:
            type: integer
            minimum: 1
            maximum: 100
            default: 50
          example: 20
      
      responses:
        '200':
          description: Latest headlines retrieved successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/HeadlinesResponse'

  /sources:
    get:
      operationId: getSources
      summary: Get available news sources
      description: |
        Retrieve information about available news sources with filtering options.
        Includes source metadata, authority scores, and coverage statistics.
        
        ## Examples
        ```bash
        # Get all English sources
        curl "https://api.newscatcher.com/v2/sources?lang=en" \
          -H "Authorization: Bearer YOUR_API_KEY"
        
        # Get high-authority business sources
        curl "https://api.newscatcher.com/v2/sources?topic=business&from_rank=1&to_rank=100" \
          -H "Authorization: Bearer YOUR_API_KEY"
        ```
      
      tags: [Sources]
      
      parameters:
        - name: lang
          in: query
          description: Filter sources by language
          schema:
            type: string
          example: "en"
          
        - name: countries
          in: query
          description: Filter sources by country
          schema:
            type: string
          example: "US,GB"
          
        - name: topic
          in: query
          description: Filter sources by topic
          schema:
            type: string
          example: technology
          
        - name: from_rank
          in: query
          description: Minimum authority rank
          schema:
            type: integer
            minimum: 1
          example: 1
          
        - name: to_rank
          in: query
          description: Maximum authority rank
          schema:
            type: integer
          example: 1000
      
      responses:
        '200':
          description: Sources retrieved successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SourcesResponse'

  /analytics/trending_topics:
    get:
      operationId: getTrendingTopics
      summary: Get trending news topics
      description: |
        Retrieve currently trending news topics based on article volume,
        growth rate, and engagement metrics.
        
        ## Examples
        ```bash
        # Get trending topics for last 24 hours
        curl "https://api.newscatcher.com/v2/analytics/trending_topics?time_period=24h" \
          -H "Authorization: Bearer YOUR_API_KEY"
        ```
      
      tags: [Analytics]
      
      parameters:
        - name: time_period
          in: query
          description: Time period for trending analysis
          schema:
            type: string
            enum: ["1h", "6h", "24h", "7d"]
            default: "24h"
          example: "24h"
          
        - name: countries
          in: query
          description: Filter by countries
          schema:
            type: string
          example: "US,GB"
          
        - name: languages
          in: query
          description: Filter by languages
          schema:
            type: string
          example: "en"
          
        - name: limit
          in: query
          description: Maximum number of trending topics
          schema:
            type: integer
            minimum: 1
            maximum: 100
            default: 20
          example: 10
      
      responses:
        '200':
          description: Trending topics retrieved successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/TrendingTopicsResponse'

  /stream:
    get:
      operationId: streamArticles
      summary: Stream articles in real-time
      description: |
        Establish WebSocket connection for real-time article streaming.
        Supports the same filtering options as the search endpoint.
        
        ## WebSocket Protocol
        1. Connect to `wss://api.newscatcher.com/v2/stream`
        2. Send subscription message with filters
        3. Receive real-time articles as they match your criteria
        
        ## Connection Example
        ```javascript
        const ws = new WebSocket('wss://api.newscatcher.com/v2/stream');
        
        ws.onopen = function() {
          ws.send(JSON.stringify({
            action: 'subscribe',
            q: 'artificial intelligence',
            lang: 'en',
            countries: 'US'
          }));
        };
        
        ws.onmessage = function(event) {
          const data = JSON.parse(event.data);
          if (data.type === 'article') {
            console.log('New article:', data.article);
          }
        };
        ```
      
      tags: [Streaming]
      
      responses:
        '101':
          description: WebSocket connection established
        '401':
          description: Unauthorized - invalid API key
        '400':
          description: Bad request - invalid subscription parameters

components:
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT
      description: |
        API key authentication. Include your API key in the Authorization header:
        `Authorization: Bearer YOUR_API_KEY`

  schemas:
    Article:
      type: object
      required: [title, link]
      properties:
        title:
          type: string
          description: Article headline
          example: "AI Revolution in Healthcare: New Breakthroughs"
        link:
          type: string
          format: uri
          description: Original article URL
          example: "https://example.com/ai-healthcare-breakthrough"
        published_date:
          type: string
          format: date-time
          description: Article publication date
          example: "2023-01-15T10:30:00Z"
        author:
          type: string
          description: Article author
          example: "Dr. Jane Smith"
        clean_url:
          type: string
          description: Clean source domain
          example: "example.com"
        excerpt:
          type: string
          description: Article excerpt or summary
          example: "Researchers have developed new AI algorithms that can..."
        summary:
          type: string
          description: AI-generated article summary
          example: "New artificial intelligence breakthrough enables..."
        language:
          type: string
          description: Article language (ISO 639-1)
          example: "en"
        country:
          type: string
          description: Source country (ISO 3166-1 alpha-2)
          example: "US"
        topic:
          type: string
          description: Article topic category
          example: "technology"
        rank:
          type: integer
          description: Source authority rank
          example: 15
        score:
          type: number
          format: float
          description: Relevance score (0.0 to 1.0)
          example: 0.95
        sentiment:
          type: string
          enum: [positive, negative, neutral]
          description: Overall article sentiment
          example: "positive"
        sentiment_score:
          type: number
          format: float
          minimum: -1.0
          maximum: 1.0
          description: Sentiment score (-1.0 to 1.0)
          example: 0.75
        entities:
          $ref: '#/components/schemas/EntityExtractionResult'
        classification:
          $ref: '#/components/schemas/ContentClassification'
        cluster_id:
          type: string
          description: Article cluster identifier
          example: "cluster_tech_ai_2023_001"
        is_opinion:
          type: boolean
          description: Whether article is opinion/editorial
          example: false
        is_breaking:
          type: boolean
          description: Whether article is breaking news
          example: true
        _id:
          type: string
          description: Unique article identifier
          example: "article_abc123def456"

    SearchResponse:
      type: object
      required: [status, total_hits, page, total_pages, page_size, articles]
      properties:
        status:
          type: string
          enum: [ok, error]
          description: Response status
          example: "ok"
        total_hits:
          type: integer
          description: Total number of matching articles
          example: 1523
        page:
          type: integer
          description: Current page number
          example: 1
        total_pages:
          type: integer
          description: Total number of pages
          example: 16
        page_size:
          type: integer
          description: Articles per page
          example: 100
        articles:
          type: array
          items:
            $ref: '#/components/schemas/Article'
          description: Array of matching articles
        user_input:
          type: object
          description: Echo of search parameters used
          example:
            q: "artificial intelligence"
            lang: "en"
            page_size: 100

    EntityExtractionResult:
      type: object
      properties:
        persons:
          type: array
          items:
            $ref: '#/components/schemas/Entity'
          description: Extracted person names
        organizations:
          type: array
          items:
            $ref: '#/components/schemas/Entity'
          description: Extracted organization names
        locations:
          type: array
          items:
            $ref: '#/components/schemas/Entity'
          description: Extracted location names
        miscellaneous:
          type: array
          items:
            $ref: '#/components/schemas/Entity'
          description: Other extracted entities

    Entity:
      type: object
      required: [name, confidence_score]
      properties:
        name:
          type: string
          description: Entity name
          example: "Apple Inc."
        canonical_name:
          type: string
          description: Resolved/canonical entity name
          example: "Apple Inc."
        confidence_score:
          type: number
          format: float
          minimum: 0.0
          maximum: 1.0
          description: Extraction confidence (0.0 to 1.0)
          example: 0.95
        salience_score:
          type: number
          format: float
          minimum: 0.0
          maximum: 1.0
          description: Entity importance in article (0.0 to 1.0)
          example: 0.85
        sentiment_score:
          type: number
          format: float
          minimum: -1.0
          maximum: 1.0
          description: Sentiment about this entity (-1.0 to 1.0)
          example: 0.3
        knowledge_graph_id:
          type: string
          description: External knowledge base ID (Wikidata, DBpedia)
          example: "Q312"

    ContentClassification:
      type: object
      properties:
        iptc_subject_codes:
          type: array
          items:
            type: string
          description: IPTC subject classification codes
          example: ["20000364", "20000486"]
        iab_categories:
          type: array
          items:
            type: string
          description: IAB content categories
          example: ["Technology & Computing", "Artificial Intelligence"]
        themes:
          type: array
          items:
            type: string
          description: Custom theme classifications
          example: ["Healthcare Technology", "Medical AI", "Digital Health"]
        confidence_scores:
          type: object
          additionalProperties:
            type: number
            format: float
          description: Confidence scores for each classification
          example:
            iptc: 0.89
            iab: 0.92
            themes: 0.87

    ErrorResponse:
      type: object
      required: [error, message, code]
      properties:
        error:
          type: string
          description: Error type
          example: "Bad Request"
        message:
          type: string
          description: Detailed error message
          example: "The 'q' parameter is required and cannot be empty"
        code:
          type: string
          description: Machine-readable error code
          example: "MISSING_REQUIRED_PARAMETER"
        details:
          type: object
          description: Additional error details
          additionalProperties: true
        request_id:
          type: string
          description: Unique request identifier for support
          example: "req_abc123def456"

    TrendingTopicsResponse:
      type: object
      properties:
        status:
          type: string
          example: "ok"
        trends:
          type: array
          items:
            $ref: '#/components/schemas/TrendingTopic'
        time_period:
          type: string
          example: "24h"
        generated_at:
          type: string
          format: date-time
          example: "2023-01-15T14:30:00Z"

    TrendingTopic:
      type: object
      properties:
        topic:
          type: string
          description: Trending topic name
          example: "Artificial Intelligence"
        articles_count:
          type: integer
          description: Number of articles mentioning this topic
          example: 1247
        growth_rate:
          type: number
          format: float
          description: Growth rate compared to previous period
          example: 2.34
        sentiment_distribution:
          type: object
          properties:
            positive:
              type: integer
              example: 512
            negative:
              type: integer
              example: 123
            neutral:
              type: integer
              example: 612
        representative_articles:
          type: array
          items:
            $ref: '#/components/schemas/Article'
          description: Sample articles for this topic
```

### Interactive Documentation
```html
<!DOCTYPE html>
<html>
<head>
    <title>NewsCatcher API Documentation</title>
    <meta charset="utf-8"/>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <link rel="stylesheet" type="text/css" href="https://unpkg.com/swagger-ui-dist@4.15.5/swagger-ui.css" />
    <style>
        html {
            box-sizing: border-box;
            overflow: -moz-scrollbars-vertical;
            overflow-y: scroll;
        }
        *, *:before, *:after {
            box-sizing: inherit;
        }
        body {
            margin:0;
            background: #fafafa;
        }
        
        /* Custom styling for NewsCatcher branding */
        .swagger-ui .topbar {
            background-color: #1a365d;
        }
        
        .swagger-ui .topbar .download-url-wrapper {
            display: none;
        }
        
        .custom-logo {
            height: 40px;
            width: auto;
        }
        
        .api-playground {
            margin: 20px 0;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 8px;
            border-left: 4px solid #1a365d;
        }
        
        .code-example {
            background: #2d3748;
            color: #e2e8f0;
            padding: 15px;
            border-radius: 6px;
            font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
            overflow-x: auto;
        }
    </style>
</head>

<body>
    <div id="swagger-ui"></div>
    
    <!-- Custom API playground section -->
    <div class="api-playground">
        <h3>🚀 Try the API Now</h3>
        <p>Test the NewsCatcher API directly from your browser:</p>
        
        <div class="code-example">
            <div>
                <strong>1. Set your API key:</strong><br>
                <input type="text" id="api-key" placeholder="Enter your API key here" style="width: 300px; padding: 8px; margin: 10px 0;">
            </div>
            
            <div style="margin: 20px 0;">
                <strong>2. Try a search:</strong><br>
                <input type="text" id="search-query" placeholder="artificial intelligence" value="artificial intelligence" style="width: 300px; padding: 8px; margin: 10px 0;">
                <button onclick="executeSearch()" style="padding: 8px 16px; background: #1a365d; color: white; border: none; border-radius: 4px; cursor: pointer;">Search</button>
            </div>
            
            <div>
                <strong>3. Results:</strong>
                <pre id="search-results" style="background: #1a202c; color: #e2e8f0; padding: 15px; border-radius: 6px; max-height: 400px; overflow-y: auto; margin-top: 10px;">
Click "Search" to see results here...
                </pre>
            </div>
        </div>
    </div>

    <script src="https://unpkg.com/swagger-ui-dist@4.15.5/swagger-ui-bundle.js"></script>
    <script src="https://unpkg.com/swagger-ui-dist@4.15.5/swagger-ui-standalone-preset.js"></script>
    <script>
        window.onload = function() {
            // Initialize Swagger UI
            const ui = SwaggerUIBundle({
                url: '/openapi.yaml',
                dom_id: '#swagger-ui',
                deepLinking: true,
                presets: [
                    SwaggerUIBundle.presets.apis,
                    SwaggerUIStandalonePreset
                ],
                plugins: [
                    SwaggerUIBundle.plugins.DownloadUrl
                ],
                layout: "StandaloneLayout",
                defaultModelsExpandDepth: 2,
                defaultModelExpandDepth: 2,
                docExpansion: "list",
                filter: true,
                showRequestHeaders: true,
                showCommonExtensions: true,
                tryItOutEnabled: true
            });
            
            window.ui = ui;
        }
        
        // Interactive API testing
        async function executeSearch() {
            const apiKey = document.getElementById('api-key').value;
            const query = document.getElementById('search-query').value;
            const resultsDiv = document.getElementById('search-results');
            
            if (!apiKey) {
                resultsDiv.textContent = 'Please enter your API key first.';
                return;
            }
            
            if (!query) {
                resultsDiv.textContent = 'Please enter a search query.';
                return;
            }
            
            resultsDiv.textContent = 'Searching...';
            
            try {
                const response = await fetch(`https://api.newscatcher.com/v2/search?q=${encodeURIComponent(query)}&page_size=5`, {
                    headers: {
                        'Authorization': `Bearer ${apiKey}`,
                        'Content-Type': 'application/json'
                    }
                });
                
                if (!response.ok) {
                    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                }
                
                const data = await response.json();
                resultsDiv.textContent = JSON.stringify(data, null, 2);
                
            } catch (error) {
                resultsDiv.textContent = `Error: ${error.message}`;
            }
        }
    </script>
</body>
</html>
```

## SDK Documentation Generator

### Automatic Code Examples
```python
class DocumentationGenerator:
    """Generate comprehensive API documentation with code examples"""
    
    def __init__(self, openapi_spec: Dict[str, Any]):
        self.spec = openapi_spec
        self.examples = {}
        
    def generate_code_examples(self) -> Dict[str, Dict[str, str]]:
        """Generate code examples for all endpoints in multiple languages"""
        
        examples = {}
        
        for path, methods in self.spec['paths'].items():
            for method, operation in methods.items():
                if method.upper() in ['GET', 'POST', 'PUT', 'DELETE']:
                    operation_id = operation.get('operationId', f"{method}_{path.replace('/', '_')}")
                    
                    examples[operation_id] = {
                        'curl': self._generate_curl_example(path, method, operation),
                        'python': self._generate_python_example(path, method, operation),
                        'javascript': self._generate_javascript_example(path, method, operation),
                        'php': self._generate_php_example(path, method, operation),
                        'ruby': self._generate_ruby_example(path, method, operation),
                        'go': self._generate_go_example(path, method, operation)
                    }
        
        return examples
    
    def _generate_curl_example(self, path: str, method: str, operation: Dict) -> str:
        """Generate cURL example"""
        
        # Build query parameters
        params = []
        required_params = []
        
        for param in operation.get('parameters', []):
            if param.get('required', False):
                example_value = param.get('example', 'REQUIRED_VALUE')
                required_params.append(f"{param['name']}={example_value}")
            else:
                example_value = param.get('example', 'optional_value')
                params.append(f"# Optional: {param['name']}={example_value}")
        
        query_string = '&'.join(required_params) if required_params else ''
        
        curl_command = f'''curl -X {method.upper()} "https://api.newscatcher.com/v2{path}'''
        
        if query_string:
            curl_command += f'?{query_string}'
        
        curl_command += '''" \\
  -H "Authorization: Bearer YOUR_API_KEY" \\
  -H "Content-Type: application/json"'''
        
        if params:
            curl_command += f'\n\n# {chr(10).join(params)}'
        
        return curl_command
    
    def _generate_python_example(self, path: str, method: str, operation: Dict) -> str:
        """Generate Python SDK example"""
        
        operation_id = operation.get('operationId', 'unknown_operation')
        
        # Extract required parameters
        required_params = []
        optional_params = []
        
        for param in operation.get('parameters', []):
            param_name = param['name']
            example_value = param.get('example', 'example_value')
            
            if isinstance(example_value, str) and example_value not in ['true', 'false']:
                example_value = f'"{example_value}"'
            
            if param.get('required', False):
                required_params.append(f'{param_name}={example_value}')
            else:
                optional_params.append(f'# {param_name}={example_value}')
        
        # Generate function call
        params_str = ', '.join(required_params) if required_params else ''
        
        python_example = f'''import asyncio
from newscatcher import NewsCatcherClient

async def main():
    async with NewsCatcherClient(api_key="YOUR_API_KEY") as client:
        '''
        
        if operation_id == 'searchArticles':
            python_example += f'''results = await client.search({params_str})
        
        print(f"Found {{results.total_hits}} articles")
        for article in results.articles[:5]:
            print(f"- {{article.title}}")'''
        
        elif operation_id == 'getLatestHeadlines':
            python_example += f'''headlines = await client.get_latest_headlines({params_str})
        
        print(f"Latest {{len(headlines.articles)}} headlines:")
        for article in headlines.articles:
            print(f"- {{article.title}}")'''
        
        else:
            python_example += f'''response = await client.{operation_id.lower()}({params_str})
        print(response)'''
        
        if optional_params:
            python_example += f'\n\n        # Optional parameters:\n        # {chr(10).join(f"        # {p}" for p in optional_params)}'
        
        python_example += '''

if __name__ == "__main__":
    asyncio.run(main())'''
        
        return python_example
    
    def _generate_javascript_example(self, path: str, method: str, operation: Dict) -> str:
        """Generate JavaScript SDK example"""
        
        operation_id = operation.get('operationId', 'unknown_operation')
        
        # Build parameters object
        required_params = {}
        optional_params = {}
        
        for param in operation.get('parameters', []):
            param_name = param['name']
            example_value = param.get('example', 'example_value')
            
            if param.get('required', False):
                required_params[param_name] = example_value
            else:
                optional_params[param_name] = example_value
        
        params_obj = json.dumps(required_params, indent=2) if required_params else '{}'
        
        js_example = f'''const {{ NewsCatcherClient }} = require('@newscatcher/sdk');

const client = new NewsCatcherClient({{
  apiKey: 'YOUR_API_KEY'
}});

async function example() {{
  try {{'''
        
        if operation_id == 'searchArticles':
            js_example += f'''
    const results = await client.search({params_obj});
    
    console.log(`Found ${{results.total_hits}} articles`);
    results.articles.slice(0, 5).forEach(article => {{
      console.log(`- ${{article.title}}`);
    }});'''
        
        elif operation_id == 'getLatestHeadlines':
            js_example += f'''
    const headlines = await client.getLatestHeadlines({params_obj});
    
    console.log(`Latest ${{headlines.articles.length}} headlines:`);
    headlines.articles.forEach(article => {{
      console.log(`- ${{article.title}}`);
    }});'''
        
        else:
            js_example += f'''
    const response = await client.{operation_id}({params_obj});
    console.log(response);'''
        
        js_example += '''
  } catch (error) {
    console.error('Error:', error.message);
  }
}

example();'''
        
        if optional_params:
            js_example += f'\n\n// Optional parameters:\n// {json.dumps(optional_params, indent=2)}'
        
        return js_example
```

### Documentation Portal
```react
// DocumentationPortal.tsx
import React, { useState, useEffect } from 'react';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';

interface ApiEndpoint {
  path: string;
  method: string;
  summary: string;
  description: string;
  parameters: Parameter[];
  examples: Record<string, string>;
}

interface Parameter {
  name: string;
  required: boolean;
  type: string;
  description: string;
  example?: any;
}

const DocumentationPortal: React.FC = () => {
  const [endpoints, setEndpoints] = useState<ApiEndpoint[]>([]);
  const [selectedEndpoint, setSelectedEndpoint] = useState<ApiEndpoint | null>(null);
  const [selectedLanguage, setSelectedLanguage] = useState('curl');
  const [apiKey, setApiKey] = useState('');

  useEffect(() => {
    // Load API specification and generate examples
    fetch('/api/documentation/endpoints')
      .then(response => response.json())
      .then(data => setEndpoints(data));
  }, []);

  const handleTryItOut = async (endpoint: ApiEndpoint, parameters: Record<string, any>) => {
    if (!apiKey) {
      alert('Please enter your API key first');
      return;
    }

    const queryParams = new URLSearchParams();
    Object.entries(parameters).forEach(([key, value]) => {
      if (value) queryParams.append(key, value);
    });

    try {
      const response = await fetch(`https://api.newscatcher.com/v2${endpoint.path}?${queryParams}`, {
        headers: {
          'Authorization': `Bearer ${apiKey}`,
          'Content-Type': 'application/json'
        }
      });

      const data = await response.json();
      
      // Display results in a modal or results panel
      console.log('API Response:', data);
      
    } catch (error) {
      console.error('API Error:', error);
    }
  };

  return (
    <div className="documentation-portal">
      <header className="portal-header">
        <h1>NewsCatcher API Documentation</h1>
        <div className="api-key-input">
          <label>API Key:</label>
          <input
            type="password"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder="Enter your API key to test endpoints"
          />
        </div>
      </header>

      <div className="portal-content">
        <nav className="endpoints-nav">
          <h3>API Endpoints</h3>
          {endpoints.map((endpoint, index) => (
            <div
              key={index}
              className={`endpoint-item ${selectedEndpoint === endpoint ? 'selected' : ''}`}
              onClick={() => setSelectedEndpoint(endpoint)}
            >
              <span className={`method method-${endpoint.method.toLowerCase()}`}>
                {endpoint.method.toUpperCase()}
              </span>
              <span className="path">{endpoint.path}</span>
              <span className="summary">{endpoint.summary}</span>
            </div>
          ))}
        </nav>

        <main className="endpoint-details">
          {selectedEndpoint && (
            <>
              <div className="endpoint-header">
                <h2>
                  <span className={`method method-${selectedEndpoint.method.toLowerCase()}`}>
                    {selectedEndpoint.method.toUpperCase()}
                  </span>
                  {selectedEndpoint.path}
                </h2>
                <p>{selectedEndpoint.description}</p>
              </div>

              <div className="parameters-section">
                <h3>Parameters</h3>
                <table className="parameters-table">
                  <thead>
                    <tr>
                      <th>Name</th>
                      <th>Type</th>
                      <th>Required</th>
                      <th>Description</th>
                      <th>Example</th>
                    </tr>
                  </thead>
                  <tbody>
                    {selectedEndpoint.parameters.map((param, index) => (
                      <tr key={index}>
                        <td><code>{param.name}</code></td>
                        <td>{param.type}</td>
                        <td>{param.required ? '✓' : ''}</td>
                        <td>{param.description}</td>
                        <td><code>{param.example}</code></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="examples-section">
                <h3>Code Examples</h3>
                <div className="language-tabs">
                  {Object.keys(selectedEndpoint.examples).map(lang => (
                    <button
                      key={lang}
                      className={`tab ${selectedLanguage === lang ? 'active' : ''}`}
                      onClick={() => setSelectedLanguage(lang)}
                    >
                      {lang}
                    </button>
                  ))}
                </div>
                
                <SyntaxHighlighter
                  language={selectedLanguage === 'curl' ? 'bash' : selectedLanguage}
                  style={vscDarkPlus}
                  customStyle={{ borderRadius: '8px', fontSize: '14px' }}
                >
                  {selectedEndpoint.examples[selectedLanguage] || 'Example not available'}
                </SyntaxHighlighter>
              </div>

              <div className="try-it-section">
                <h3>Try It Out</h3>
                <ApiTester endpoint={selectedEndpoint} apiKey={apiKey} onExecute={handleTryItOut} />
              </div>
            </>
          )}
        </main>
      </div>
    </div>
  );
};

// Interactive API testing component
const ApiTester: React.FC<{
  endpoint: ApiEndpoint;
  apiKey: string;
  onExecute: (endpoint: ApiEndpoint, params: Record<string, any>) => void;
}> = ({ endpoint, apiKey, onExecute }) => {
  const [parameters, setParameters] = useState<Record<string, any>>({});

  const handleParameterChange = (paramName: string, value: any) => {
    setParameters(prev => ({
      ...prev,
      [paramName]: value
    }));
  };

  return (
    <div className="api-tester">
      <div className="parameter-inputs">
        {endpoint.parameters.map((param, index) => (
          <div key={index} className="parameter-input">
            <label>
              {param.name}
              {param.required && <span className="required">*</span>}
            </label>
            <input
              type="text"
              placeholder={String(param.example || `Enter ${param.name}`)}
              value={parameters[param.name] || ''}
              onChange={(e) => handleParameterChange(param.name, e.target.value)}
            />
            <small>{param.description}</small>
          </div>
        ))}
      </div>
      
      <button
        className="execute-button"
        onClick={() => onExecute(endpoint, parameters)}
        disabled={!apiKey}
      >
        Execute Request
      </button>
    </div>
  );
};

export default DocumentationPortal;
```

### Advanced Documentation Features
```python
class AdvancedDocumentationFeatures:
    """Advanced features for API documentation"""
    
    def generate_postman_collection(self, openapi_spec: Dict) -> Dict:
        """Generate Postman collection from OpenAPI spec"""
        
        collection = {
            "info": {
                "name": "NewsCatcher API",
                "description": "Professional news API collection",
                "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
            },
            "auth": {
                "type": "bearer",
                "bearer": [
                    {
                        "key": "token",
                        "value": "{{API_KEY}}",
                        "type": "string"
                    }
                ]
            },
            "variable": [
                {
                    "key": "baseUrl",
                    "value": "https://api.newscatcher.com/v2",
                    "type": "string"
                },
                {
                    "key": "API_KEY",
                    "value": "YOUR_API_KEY_HERE",
                    "type": "string"
                }
            ],
            "item": []
        }
        
        # Convert each endpoint to Postman request
        for path, methods in openapi_spec['paths'].items():
            folder = {
                "name": path.split('/')[1].title(),
                "item": []
            }
            
            for method, operation in methods.items():
                if method.upper() in ['GET', 'POST', 'PUT', 'DELETE']:
                    request = self._create_postman_request(path, method, operation)
                    folder["item"].append(request)
            
            if folder["item"]:
                collection["item"].append(folder)
        
        return collection
    
    def _create_postman_request(self, path: str, method: str, operation: Dict) -> Dict:
        """Create individual Postman request"""
        
        request = {
            "name": operation.get('summary', f'{method.upper()} {path}'),
            "request": {
                "method": method.upper(),
                "header": [
                    {
                        "key": "Content-Type",
                        "value": "application/json"
                    }
                ],
                "url": {
                    "raw": f"{{{{baseUrl}}}}{path}",
                    "host": ["{{baseUrl}}"],
                    "path": path.split('/')[1:],
                    "query": []
                },
                "description": operation.get('description', '')
            },
            "response": []
        }
        
        # Add query parameters
        for param in operation.get('parameters', []):
            if param.get('in') == 'query':
                query_param = {
                    "key": param['name'],
                    "value": str(param.get('example', '')),
                    "description": param.get('description', ''),
                    "disabled": not param.get('required', False)
                }
                request["request"]["url"]["query"].append(query_param)
        
        return request
    
    def generate_insomnia_collection(self, openapi_spec: Dict) -> Dict:
        """Generate Insomnia collection from OpenAPI spec"""
        
        resources = []
        
        # Environment
        environment = {
            "_type": "environment",
            "_id": "env_base",
            "name": "Base Environment",
            "data": {
                "baseUrl": "https://api.newscatcher.com/v2",
                "apiKey": "YOUR_API_KEY_HERE"
            }
        }
        resources.append(environment)
        
        # Convert endpoints
        for path, methods in openapi_spec['paths'].items():
            for method, operation in methods.items():
                if method.upper() in ['GET', 'POST', 'PUT', 'DELETE']:
                    request = {
                        "_type": "request",
                        "_id": f"req_{operation.get('operationId', hash(f'{method}{path}'))}",
                        "name": operation.get('summary', f'{method.upper()} {path}'),
                        "url": f"{{{{ _.baseUrl }}}}{path}",
                        "method": method.upper(),
                        "headers": [
                            {
                                "name": "Authorization",
                                "value": "Bearer {{ _.apiKey }}"
                            },
                            {
                                "name": "Content-Type", 
                                "value": "application/json"
                            }
                        ],
                        "parameters": [],
                        "description": operation.get('description', '')
                    }
                    
                    # Add query parameters
                    for param in operation.get('parameters', []):
                        if param.get('in') == 'query':
                            request["parameters"].append({
                                "name": param['name'],
                                "value": str(param.get('example', '')),
                                "description": param.get('description', ''),
                                "disabled": not param.get('required', False)
                            })
                    
                    resources.append(request)
        
        return {
            "_type": "export",
            "__export_format": 4,
            "resources": resources
        }

    def generate_sdk_quickstart_guides(self) -> Dict[str, str]:
        """Generate quickstart guides for each SDK"""
        
        guides = {}
        
        # Python SDK Guide
        guides['python'] = '''
# NewsCatcher Python SDK Quick Start

## Installation
```bash
pip install newscatcher-python-sdk
```

## Basic Usage
```python
import asyncio
from newscatcher import NewsCatcherClient

async def main():
    # Initialize client
    async with NewsCatcherClient(api_key="YOUR_API_KEY") as client:
        
        # Basic search
        results = await client.search("artificial intelligence")
        print(f"Found {results.total_hits} articles")
        
        # Advanced search with filters
        advanced_results = await client.search(
            q="climate change",
            lang="en",
            countries="US,GB",
            from_date="2023/01/01",
            sentiment="negative",
            page_size=50
        )
        
        # Get latest headlines
        headlines = await client.get_latest_headlines(
            topic="technology",
            lang="en"
        )
        
        # Stream real-time articles
        async for article in client.stream_articles("breaking news"):
            print(f"Breaking: {article.title}")

if __name__ == "__main__":
    asyncio.run(main())
```

## Advanced Features
```python
# Bulk search
queries = ["AI", "machine learning", "robotics"]
results = await client.bulk_search(queries)

# Analytics
analytics = NewsAnalytics(client)
trending = await analytics.get_trending_topics("7d")
sentiment_analysis = await analytics.get_sentiment_analysis("electric vehicles")
```
'''
        
        # JavaScript SDK Guide
        guides['javascript'] = '''
# NewsCatcher JavaScript SDK Quick Start

## Installation
```bash
npm install @newscatcher/sdk
```

## Basic Usage
```javascript
const { NewsCatcherClient } = require('@newscatcher/sdk');

const client = new NewsCatcherClient({
  apiKey: 'YOUR_API_KEY'
});

async function example() {
  try {
    // Basic search
    const results = await client.search({
      q: 'artificial intelligence',
      lang: 'en',
      page_size: 50
    });
    
    console.log(`Found ${results.total_hits} articles`);
    
    // Advanced search with builder pattern
    const SearchBuilder = client.createSearchBuilder();
    const advancedResults = await SearchBuilder
      .query('climate change')
      .fromSources(['bbc.com', 'reuters.com'])
      .inLanguage('en')
      .sentiment('negative')
      .lastDays(30)
      .execute();
    
    // Get latest headlines
    const headlines = await client.getLatestHeadlines({
      topic: 'technology',
      countries: 'US,GB'
    });
    
    // Real-time streaming
    const stream = client.createArticleStream({
      q: 'breaking news',
      lang: 'en'
    });
    
    stream.on('article', (article) => {
      console.log(`New article: ${article.title}`);
    });
    
    stream.start();
    
  } catch (error) {
    console.error('Error:', error);
  }
}

example();
```

## Browser Usage
```html
<script src="https://cdn.jsdelivr.net/npm/@newscatcher/sdk@1.0.0/dist/browser.min.js"></script>
<script>
  const client = new NewsCatcher.BrowserClient({
    apiKey: 'YOUR_API_KEY'
  });
  
  client.search({ q: 'technology', lang: 'en' })
    .then(results => console.log(results))
    .catch(error => console.error(error));
</script>
```
'''
        
        return guides
```

## Research Requirements

**Documentation Best Practices:**
- Study API documentation design patterns and user experience
- Research interactive documentation tools and frameworks
- Investigate documentation-as-code approaches and automation
- Study API versioning documentation strategies

**Developer Experience:**
- Research SDK documentation generation from OpenAPI specs
- Study code example generation and maintenance strategies
- Investigate developer onboarding flow optimization
- Research API testing and playground integration

**Documentation Automation:**
- Study automated documentation generation from code comments
- Research API specification validation and testing
- Investigate documentation deployment and hosting strategies
- Study multi-language documentation maintenance

**Community and Support:**
- Research developer community building around APIs
- Study support ticket integration with documentation
- Investigate user feedback collection and documentation improvement
- Research documentation analytics and usage tracking

## Testing Data Requirements

Store in `data/` directory:
- `data/documentation_tests/` - Documentation testing scenarios and validation
- `data/api_examples/` - Comprehensive API usage examples and responses
- `data/sdk_examples/` - SDK integration examples for different platforms
- `data/specification_tests/` - OpenAPI specification validation data

### Documentation Testing Framework
```python
import pytest
import requests
import yaml
import json
from jsonschema import validate, ValidationError
from openapi_spec_validator import validate_spec

class TestAPIDocumentation:
    """Test API documentation accuracy and completeness"""
    
    @pytest.fixture
    def openapi_spec(self):
        """Load OpenAPI specification"""
        with open('docs/openapi.yaml', 'r') as f:
            return yaml.safe_load(f)
    
    def test_openapi_spec_validity(self, openapi_spec):
        """Test that OpenAPI specification is valid"""
        
        try:
            validate_spec(openapi_spec)
        except Exception as e:
            pytest.fail(f"OpenAPI specification is invalid: {e}")
    
    def test_all_endpoints_documented(self, openapi_spec):
        """Test that all API endpoints are documented"""
        
        # Get actual API endpoints
        response = requests.get('https://api.newscatcher.com/v2/docs/endpoints')
        actual_endpoints = response.json()
        
        documented_endpoints = set()
        for path, methods in openapi_spec['paths'].items():
            for method in methods.keys():
                documented_endpoints.add(f"{method.upper()} {path}")
        
        actual_endpoint_set = set(f"{ep['method']} {ep['path']}" for ep in actual_endpoints)
        
        missing_docs = actual_endpoint_set - documented_endpoints
        assert not missing_docs, f"Undocumented endpoints: {missing_docs}"
        
        extra_docs = documented_endpoints - actual_endpoint_set
        assert not extra_docs, f"Documented but non-existent endpoints: {extra_docs}"
    
    def test_example_responses_valid(self, openapi_spec):
        """Test that example responses match their schemas"""
        
        for path, methods in openapi_spec['paths'].items():
            for method, operation in methods.items():
                for status_code, response_spec in operation.get('responses', {}).items():
                    content = response_spec.get('content', {})
                    
                    for media_type, media_spec in content.items():
                        schema = media_spec.get('schema')
                        examples = media_spec.get('examples', {})
                        
                        if schema and examples:
                            for example_name, example_data in examples.items():
                                try:
                                    validate(instance=example_data.get('value'), schema=schema)
                                except ValidationError as e:
                                    pytest.fail(f"Invalid example '{example_name}' for {method.upper()} {path}: {e}")
    
    @pytest.mark.integration
    def test_code_examples_executable(self, openapi_spec):
        """Test that code examples actually work"""
        
        # Test Python examples
        python_examples = self._extract_python_examples(openapi_spec)
        
        for endpoint, example_code in python_examples.items():
            # Validate Python syntax
            try:
                compile(example_code, f'<{endpoint}>', 'exec')
            except SyntaxError as e:
                pytest.fail(f"Python example for {endpoint} has syntax error: {e}")
        
        # Test JavaScript examples
        js_examples = self._extract_javascript_examples(openapi_spec)
        
        for endpoint, example_code in js_examples.items():
            # Basic JavaScript validation (could use Node.js for full validation)
            assert 'await' in example_code or 'then(' in example_code, \
                f"JavaScript example for {endpoint} should use async patterns"
    
    def test_documentation_completeness(self, openapi_spec):
        """Test documentation completeness"""
        
        for path, methods in openapi_spec['paths'].items():
            for method, operation in methods.items():
                # Check required fields
                assert 'summary' in operation, f"Missing summary for {method.upper()} {path}"
                assert 'description' in operation, f"Missing description for {method.upper()} {path}"
                assert 'tags' in operation, f"Missing tags for {method.upper()} {path}"
                
                # Check parameters documentation
                for param in operation.get('parameters', []):
                    assert 'description' in param, f"Missing description for parameter {param['name']}"
                    assert 'example' in param or 'schema' in param, \
                        f"Missing example for parameter {param['name']}"
                
                # Check response documentation
                responses = operation.get('responses', {})
                assert '200' in responses or '201' in responses, \
                    f"Missing success response for {method.upper()} {path}"
                
                for status, response in responses.items():
                    if status.startswith('2'):  # Success responses
                        assert 'description' in response, \
                            f"Missing description for {status} response in {method.upper()} {path}"
    
    def _extract_python_examples(self, spec: Dict) -> Dict[str, str]:
        """Extract Python code examples from specification"""
        examples = {}
        
        for path, methods in spec['paths'].items():
            for method, operation in methods.items():
                description = operation.get('description', '')
                # Extract Python code blocks
                import re
                python_blocks = re.findall(r'```python\n(.*?)\n```', description, re.DOTALL)
                if python_blocks:
                    examples[f"{method.upper()} {path}"] = python_blocks[0]
        
        return examples
    
    def _extract_javascript_examples(self, spec: Dict) -> Dict[str, str]:
        """Extract JavaScript code examples from specification"""
        examples = {}
        
        for path, methods in spec['paths'].items():
            for method, operation in methods.items():
                description = operation.get('description', '')
                # Extract JavaScript code blocks
                import re
                js_blocks = re.findall(r'```javascript\n(.*?)\n```', description, re.DOTALL)
                if js_blocks:
                    examples[f"{method.upper()} {path}"] = js_blocks[0]
        
        return examples

class DocumentationMetrics:
    """Track documentation usage and effectiveness"""
    
    def __init__(self, analytics_db):
        self.analytics_db = analytics_db
    
    async def track_documentation_usage(self, user_id: str, page: str, 
                                      action: str, metadata: Dict = None):
        """Track documentation page visits and interactions"""
        
        await self.analytics_db.log_event({
            'event_type': 'documentation_usage',
            'user_id': user_id,
            'page': page,
            'action': action,  # 'view', 'try_it_out', 'copy_example', 'download_collection'
            'metadata': metadata or {},
            'timestamp': datetime.utcnow(),
            'user_agent': metadata.get('user_agent') if metadata else None
        })
    
    async def generate_documentation_analytics(self, time_range: str = "30d") -> Dict:
        """Generate documentation usage analytics"""
        
        analytics = await self.analytics_db.query_events(
            event_type='documentation_usage',
            time_range=time_range
        )
        
        # Most visited pages
        page_visits = {}
        for event in analytics:
            page = event['page']
            page_visits[page] = page_visits.get(page, 0) + 1
        
        # Most copied examples
        example_copies = {}
        for event in analytics:
            if event['action'] == 'copy_example':
                language = event['metadata'].get('language', 'unknown')
                example_copies[language] = example_copies.get(language, 0) + 1
        
        # Try-it-out usage
        tryit_usage = len([e for e in analytics if e['action'] == 'try_it_out'])
        
        return {
            'total_page_views': len(analytics),
            'unique_visitors': len(set(e['user_id'] for e in analytics if e['user_id'])),
            'most_visited_pages': sorted(page_visits.items(), key=lambda x: x[1], reverse=True)[:10],
            'most_copied_examples': sorted(example_copies.items(), key=lambda x: x[1], reverse=True),
            'try_it_out_usage': tryit_usage,
            'bounce_rate': self._calculate_bounce_rate(analytics),
            'average_session_duration': self._calculate_avg_session_duration(analytics)
        }
    
    def _calculate_bounce_rate(self, analytics: List[Dict]) -> float:
        """Calculate documentation bounce rate"""
        
        user_sessions = {}
        for event in analytics:
            user_id = event['user_id'] or event.get('session_id', 'anonymous')
            if user_id not in user_sessions:
                user_sessions[user_id] = []
            user_sessions[user_id].append(event)
        
        # Count single-page sessions
        single_page_sessions = 0
        for user_id, events in user_sessions.items():
            unique_pages = set(event['page'] for event in events)
            if len(unique_pages) == 1:
                single_page_sessions += 1
        
        return single_page_sessions / len(user_sessions) if user_sessions else 0
    
    def _calculate_avg_session_duration(self, analytics: List[Dict]) -> float:
        """Calculate average documentation session duration"""
        
        user_sessions = {}
        for event in analytics:
            user_id = event['user_id'] or event.get('session_id', 'anonymous')
            if user_id not in user_sessions:
                user_sessions[user_id] = []
            user_sessions[user_id].append(event['timestamp'])
        
        session_durations = []
        for user_id, timestamps in user_sessions.items():
            if len(timestamps) > 1:
                duration = (max(timestamps) - min(timestamps)).total_seconds()
                session_durations.append(duration)
        
        return sum(session_durations) / len(session_durations) if session_durations else 0
```

This comprehensive API documentation system provides developers with all the tools, examples, and guidance needed to successfully integrate with the NewsCatcher API across multiple platforms and programming languages.