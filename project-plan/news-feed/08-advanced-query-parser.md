# Advanced Query Parser

## Overview
Sophisticated query parsing engine that supports Boolean operators, phrase matching, field-specific search, proximity operators (NEAR), and advanced filtering with parentheses grouping and operator precedence.

## Query Parser Architecture

### Supported Query Syntax
```
Basic Search: "artificial intelligence"
Boolean: AI AND technology OR "machine learning"
Phrases: "climate change" AND policy
Field Search: title:"breaking news" OR content:politics
Proximity: climate NEAR/3 change
Exclusion: technology NOT cryptocurrency
Grouping: (AI OR ML) AND (ethics OR regulation)
```

## Core Parser Implementation

### Required Libraries
```python
# Parsing and grammar
pyparsing==3.1.1            # Grammar-based parsing
ply==3.11                   # Python Lex-Yacc
lark==1.1.7                 # Modern parsing toolkit

# Text processing
regex==2023.8.8             # Advanced regex support
unidecode==1.3.6            # Unicode normalization
```

### Query Grammar Definition
```python
from lark import Lark, Transformer, v_args

# Grammar definition for news search queries
QUERY_GRAMMAR = """
    ?start: expression

    ?expression: or_expr

    ?or_expr: and_expr
           | or_expr "OR" and_expr   -> or_op

    ?and_expr: not_expr
            | and_expr "AND" not_expr -> and_op
            | and_expr not_expr       -> implicit_and

    ?not_expr: proximity_expr
            | "NOT" not_expr         -> not_op

    ?proximity_expr: primary_expr
                  | primary_expr "NEAR" "/" NUMBER primary_expr  -> near_op
                  | primary_expr "NEAR" primary_expr             -> near_default

    ?primary_expr: term
                | "(" expression ")"

    ?term: field_search
        | phrase
        | word

    field_search: FIELD ":" (phrase | word)
    phrase: ESCAPED_STRING
    word: WORD

    FIELD: ("title" | "content" | "author" | "summary" | "source")
    WORD: /[^\s"()]+/
    ESCAPED_STRING: /"[^"]*"/
    NUMBER: /\d+/

    %import common.WS
    %ignore WS
"""

class QueryTransformer(Transformer):
    """Transform parsed query tree into search objects"""
    
    @v_args(inline=True)
    def or_op(self, left, right):
        return BooleanQuery(operator="OR", left=left, right=right)
    
    @v_args(inline=True) 
    def and_op(self, left, right):
        return BooleanQuery(operator="AND", left=left, right=right)
    
    @v_args(inline=True)
    def implicit_and(self, left, right):
        return BooleanQuery(operator="AND", left=left, right=right)
    
    @v_args(inline=True)
    def not_op(self, expr):
        return NotQuery(expression=expr)
    
    @v_args(inline=True)
    def near_op(self, left, distance, right):
        return ProximityQuery(
            left_term=left, 
            right_term=right, 
            distance=int(distance)
        )
    
    @v_args(inline=True)
    def near_default(self, left, right):
        return ProximityQuery(
            left_term=left, 
            right_term=right, 
            distance=5  # Default distance
        )
    
    @v_args(inline=True)
    def field_search(self, field, term):
        return FieldQuery(field=str(field), term=term)
    
    @v_args(inline=True)
    def phrase(self, text):
        return PhraseQuery(text=text.strip('"'))
    
    @v_args(inline=True)
    def word(self, text):
        return TermQuery(text=str(text))
```

### Query AST Classes
```python
from abc import ABC, abstractmethod

class QueryNode(ABC):
    """Base class for query AST nodes"""
    
    @abstractmethod
    async def to_elasticsearch_query(self) -> dict:
        """Convert to Elasticsearch query"""
        pass
    
    @abstractmethod
    def get_terms(self) -> List[str]:
        """Extract all search terms"""
        pass

class TermQuery(QueryNode):
    """Single term query"""
    
    def __init__(self, text: str):
        self.text = text
    
    async def to_elasticsearch_query(self) -> dict:
        return {
            "multi_match": {
                "query": self.text,
                "fields": ["title^3", "content^1", "summary^2"],
                "type": "best_fields"
            }
        }
    
    def get_terms(self) -> List[str]:
        return [self.text]

class PhraseQuery(QueryNode):
    """Exact phrase query"""
    
    def __init__(self, text: str):
        self.text = text
    
    async def to_elasticsearch_query(self) -> dict:
        return {
            "multi_match": {
                "query": self.text,
                "fields": ["title^3", "content^1", "summary^2"],
                "type": "phrase"
            }
        }
    
    def get_terms(self) -> List[str]:
        return [self.text]

class FieldQuery(QueryNode):
    """Field-specific search query"""
    
    def __init__(self, field: str, term: QueryNode):
        self.field = field
        self.term = term
    
    async def to_elasticsearch_query(self) -> dict:
        field_mapping = {
            "title": "title",
            "content": "content", 
            "author": "author",
            "summary": "summary",
            "source": "source.name"
        }
        
        es_field = field_mapping.get(self.field, self.field)
        term_query = await self.term.to_elasticsearch_query()
        
        # Extract the query from multi_match if needed
        if "multi_match" in term_query:
            query_text = term_query["multi_match"]["query"]
            if isinstance(self.term, PhraseQuery):
                return {"match_phrase": {es_field: query_text}}
            else:
                return {"match": {es_field: query_text}}
        
        return term_query
    
    def get_terms(self) -> List[str]:
        return self.term.get_terms()

class BooleanQuery(QueryNode):
    """Boolean operation query (AND, OR)"""
    
    def __init__(self, operator: str, left: QueryNode, right: QueryNode):
        self.operator = operator
        self.left = left
        self.right = right
    
    async def to_elasticsearch_query(self) -> dict:
        left_query = await self.left.to_elasticsearch_query()
        right_query = await self.right.to_elasticsearch_query()
        
        if self.operator == "AND":
            return {
                "bool": {
                    "must": [left_query, right_query]
                }
            }
        elif self.operator == "OR":
            return {
                "bool": {
                    "should": [left_query, right_query],
                    "minimum_should_match": 1
                }
            }
    
    def get_terms(self) -> List[str]:
        return self.left.get_terms() + self.right.get_terms()

class ProximityQuery(QueryNode):
    """NEAR proximity search query"""
    
    def __init__(self, left_term: QueryNode, right_term: QueryNode, distance: int = 5):
        self.left_term = left_term
        self.right_term = right_term
        self.distance = distance
    
    async def to_elasticsearch_query(self) -> dict:
        left_text = self.left_term.get_terms()[0]
        right_text = self.right_term.get_terms()[0]
        
        return {
            "span_near": {
                "clauses": [
                    {"span_term": {"content": left_text}},
                    {"span_term": {"content": right_text}}
                ],
                "slop": self.distance,
                "in_order": False
            }
        }
    
    def get_terms(self) -> List[str]:
        return self.left_term.get_terms() + self.right_term.get_terms()

class NotQuery(QueryNode):
    """Negation query (NOT operator)"""
    
    def __init__(self, expression: QueryNode):
        self.expression = expression
    
    async def to_elasticsearch_query(self) -> dict:
        expr_query = await self.expression.to_elasticsearch_query()
        
        return {
            "bool": {
                "must_not": [expr_query]
            }
        }
    
    def get_terms(self) -> List[str]:
        return self.expression.get_terms()
```

### Advanced Query Parser
```python
class AdvancedQueryParser:
    """Main query parser with error handling and optimization"""
    
    def __init__(self):
        self.parser = Lark(QUERY_GRAMMAR, parser='lalr')
        self.transformer = QueryTransformer()
        self.query_optimizer = QueryOptimizer()
        
    async def parse_query(self, query_string: str) -> ParsedQuery:
        """Parse query string into executable search query"""
        
        try:
            # Preprocess query string
            cleaned_query = self.preprocess_query(query_string)
            
            # Parse with grammar
            parse_tree = self.parser.parse(cleaned_query)
            
            # Transform to query objects
            query_ast = self.transformer.transform(parse_tree)
            
            # Optimize query
            optimized_ast = await self.query_optimizer.optimize_query_ast(query_ast)
            
            # Convert to Elasticsearch query
            es_query = await optimized_ast.to_elasticsearch_query()
            
            return ParsedQuery(
                original_query=query_string,
                cleaned_query=cleaned_query,
                ast=optimized_ast,
                elasticsearch_query=es_query,
                terms=optimized_ast.get_terms()
            )
            
        except Exception as e:
            # Handle parsing errors gracefully
            logger.warning(f"Query parsing failed: {e}")
            return await self.create_fallback_query(query_string)
    
    def preprocess_query(self, query: str) -> str:
        """Clean and normalize query string"""
        
        # Normalize quotes
        query = re.sub(r'[""''`]', '"', query)
        
        # Normalize operators (case-insensitive)
        query = re.sub(r'\b(and|AND)\b', 'AND', query)
        query = re.sub(r'\b(or|OR)\b', 'OR', query)
        query = re.sub(r'\b(not|NOT)\b', 'NOT', query)
        query = re.sub(r'\b(near|NEAR)\b', 'NEAR', query)
        
        # Handle unmatched quotes
        quote_count = query.count('"')
        if quote_count % 2 == 1:
            query += '"'  # Add closing quote
        
        # Normalize whitespace
        query = ' '.join(query.split())
        
        return query
    
    async def create_fallback_query(self, query_string: str) -> ParsedQuery:
        """Create simple fallback query when parsing fails"""
        
        # Remove operators and treat as simple text search
        simple_text = re.sub(r'\b(AND|OR|NOT|NEAR)\b', '', query_string)
        simple_text = ' '.join(simple_text.split())
        
        fallback_ast = TermQuery(simple_text)
        es_query = await fallback_ast.to_elasticsearch_query()
        
        return ParsedQuery(
            original_query=query_string,
            cleaned_query=simple_text,
            ast=fallback_ast,
            elasticsearch_query=es_query,
            terms=[simple_text],
            is_fallback=True
        )
```

## Query Optimization Engine

### Query AST Optimizer
```python
class QueryOptimizer:
    """Optimize parsed query trees for performance"""
    
    async def optimize_query_ast(self, ast: QueryNode) -> QueryNode:
        """Apply various optimization strategies to query AST"""
        
        # Apply optimizations in order
        optimized = ast
        optimized = self.optimize_boolean_operations(optimized)
        optimized = self.optimize_field_queries(optimized)
        optimized = await self.optimize_term_expansion(optimized)
        optimized = self.remove_redundant_operations(optimized)
        
        return optimized
    
    def optimize_boolean_operations(self, ast: QueryNode) -> QueryNode:
        """Optimize boolean operations for performance"""
        
        if isinstance(ast, BooleanQuery):
            # Optimize AND operations - put most selective terms first
            if ast.operator == "AND":
                left_selectivity = self.estimate_term_selectivity(ast.left)
                right_selectivity = self.estimate_term_selectivity(ast.right)
                
                # Put more selective term first
                if right_selectivity < left_selectivity:
                    ast.left, ast.right = ast.right, ast.left
            
            # Recursively optimize sub-expressions
            ast.left = self.optimize_boolean_operations(ast.left)
            ast.right = self.optimize_boolean_operations(ast.right)
        
        return ast
    
    def estimate_term_selectivity(self, query_node: QueryNode) -> float:
        """Estimate how selective a query term is (lower = more selective)"""
        
        terms = query_node.get_terms()
        if not terms:
            return 1.0
        
        # Longer phrases are generally more selective
        avg_term_length = sum(len(term.split()) for term in terms) / len(terms)
        selectivity = 1.0 / (1.0 + avg_term_length)
        
        return selectivity
    
    async def optimize_term_expansion(self, ast: QueryNode) -> QueryNode:
        """Expand terms with synonyms when beneficial"""
        
        if isinstance(ast, TermQuery):
            # Check if term should be expanded with synonyms
            synonyms = await self.get_synonyms(ast.text)
            
            if synonyms and len(synonyms) <= 3:  # Don't over-expand
                # Create OR query with original term and synonyms
                or_clauses = [TermQuery(ast.text)]
                for synonym in synonyms:
                    or_clauses.append(TermQuery(synonym))
                
                # Build OR tree
                result = or_clauses[0]
                for clause in or_clauses[1:]:
                    result = BooleanQuery("OR", result, clause)
                
                return result
        
        elif isinstance(ast, BooleanQuery):
            ast.left = await self.optimize_term_expansion(ast.left)
            ast.right = await self.optimize_term_expansion(ast.right)
        
        return ast
```

### Field-Specific Query Handler
```python
class FieldQueryProcessor:
    """Handle field-specific search queries"""
    
    FIELD_MAPPINGS = {
        "title": {
            "es_field": "title",
            "boost": 3.0,
            "analyzer": "news_text_analyzer"
        },
        "content": {
            "es_field": "content", 
            "boost": 1.0,
            "analyzer": "news_text_analyzer"
        },
        "author": {
            "es_field": "author",
            "boost": 2.0,
            "analyzer": "keyword"
        },
        "summary": {
            "es_field": "summary",
            "boost": 2.5,
            "analyzer": "news_text_analyzer"
        },
        "source": {
            "es_field": "source.name",
            "boost": 1.5,
            "analyzer": "keyword"
        }
    }
    
    async def build_field_query(self, field: str, term: str, query_type: str = "match") -> dict:
        """Build optimized field-specific query"""
        
        field_config = self.FIELD_MAPPINGS.get(field)
        if not field_config:
            raise ValueError(f"Unsupported field: {field}")
        
        es_field = field_config["es_field"]
        boost = field_config["boost"]
        
        if query_type == "phrase":
            return {
                "match_phrase": {
                    es_field: {
                        "query": term,
                        "boost": boost
                    }
                }
            }
        elif query_type == "prefix":
            return {
                "prefix": {
                    f"{es_field}.keyword": {
                        "value": term,
                        "boost": boost
                    }
                }
            }
        else:  # match
            return {
                "match": {
                    es_field: {
                        "query": term,
                        "boost": boost,
                        "operator": "and"
                    }
                }
            }
    
    async def build_cross_field_query(self, term: str, fields: List[str] = None) -> dict:
        """Build query that searches across multiple fields"""
        
        if not fields:
            fields = ["title^3", "content^1", "summary^2", "author^1.5"]
        
        return {
            "multi_match": {
                "query": term,
                "fields": fields,
                "type": "cross_fields",
                "operator": "and",
                "tie_breaker": 0.3
            }
        }
```

## Advanced Search Features

### Fuzzy Search and Spell Correction
```python
class FuzzySearchEngine:
    """Handle typos and fuzzy matching"""
    
    async def build_fuzzy_query(self, term: str, fuzziness: str = "AUTO") -> dict:
        """Build fuzzy search query with auto-fuzziness"""
        
        return {
            "multi_match": {
                "query": term,
                "fields": ["title^3", "content^1", "summary^2"],
                "fuzziness": fuzziness,
                "prefix_length": 2,
                "max_expansions": 50
            }
        }
    
    async def suggest_corrections(self, query: str) -> List[SpellingSuggestion]:
        """Generate spelling suggestions for search terms"""
        
        suggest_body = {
            "suggest": {
                "text": query,
                "title_suggest": {
                    "term": {
                        "field": "title",
                        "size": 5,
                        "sort": "frequency"
                    }
                },
                "content_suggest": {
                    "phrase": {
                        "field": "content",
                        "size": 3,
                        "gram_size": 3,
                        "direct_generator": [{
                            "field": "content",
                            "suggest_mode": "missing",
                            "min_word_length": 4
                        }]
                    }
                }
            }
        }
        
        response = await self.es.search(
            index="news_articles_*",
            body=suggest_body
        )
        
        return self.format_suggestions(response["suggest"])
```

### Autocomplete and Search-as-You-Type
```python
class AutocompleteEngine:
    """Provide real-time search suggestions"""
    
    async def get_completions(self, partial_query: str, limit: int = 10) -> List[CompletionSuggestion]:
        """Get autocomplete suggestions for partial query"""
        
        completion_body = {
            "suggest": {
                "title_completion": {
                    "prefix": partial_query,
                    "completion": {
                        "field": "title.autocomplete",
                        "size": limit,
                        "contexts": {
                            "language": ["en", "es", "fr"],  # Configurable
                            "category": ["news", "business", "technology"]
                        }
                    }
                }
            }
        }
        
        response = await self.es.search(
            index="news_articles_*",
            body=completion_body
        )
        
        suggestions = []
        for option in response["suggest"]["title_completion"][0]["options"]:
            suggestions.append(CompletionSuggestion(
                text=option["text"],
                score=option["_score"],
                source_info=option["_source"]
            ))
        
        return suggestions
    
    async def build_search_as_you_type_index(self):
        """Create specialized index for search-as-you-type"""
        
        mapping = {
            "properties": {
                "title_suggest": {
                    "type": "search_as_you_type",
                    "doc_values": False,
                    "max_shingle_size": 3
                },
                "popular_terms": {
                    "type": "completion",
                    "contexts": [
                        {
                            "name": "category",
                            "type": "category"
                        },
                        {
                            "name": "language", 
                            "type": "category"
                        }
                    ]
                }
            }
        }
        
        await self.es.indices.create(
            index="news_autocomplete",
            body={"mappings": mapping}
        )
```

## Query Performance Optimization

### Query Caching System
```python
class QueryCacheManager:
    """Intelligent caching for search queries"""
    
    def __init__(self, redis_client):
        self.redis = redis_client
        self.cache_ttl = {
            "simple": 300,      # 5 minutes
            "complex": 600,     # 10 minutes  
            "aggregation": 900  # 15 minutes
        }
    
    async def get_cached_result(self, query_hash: str) -> Optional[dict]:
        """Retrieve cached search result"""
        
        cached_data = await self.redis.get(f"search:{query_hash}")
        if cached_data:
            return json.loads(cached_data)
        return None
    
    async def cache_search_result(self, query_hash: str, result: dict, query_complexity: str):
        """Cache search result with appropriate TTL"""
        
        ttl = self.cache_ttl.get(query_complexity, 300)
        
        await self.redis.setex(
            f"search:{query_hash}",
            ttl,
            json.dumps(result, default=str)
        )
    
    def calculate_query_hash(self, query: dict, filters: dict = None) -> str:
        """Generate hash for query caching"""
        
        # Create deterministic hash from query components
        query_str = json.dumps(query, sort_keys=True)
        if filters:
            query_str += json.dumps(filters, sort_keys=True)
        
        return hashlib.sha256(query_str.encode()).hexdigest()[:16]
    
    def determine_query_complexity(self, query: dict) -> str:
        """Determine query complexity for caching strategy"""
        
        # Count query components
        component_count = 0
        
        def count_components(obj):
            nonlocal component_count
            if isinstance(obj, dict):
                component_count += len(obj)
                for value in obj.values():
                    count_components(value)
            elif isinstance(obj, list):
                component_count += len(obj)
                for item in obj:
                    count_components(item)
        
        count_components(query)
        
        if component_count > 20:
            return "complex"
        elif component_count > 10:
            return "medium"
        else:
            return "simple"
```

### Query Performance Analyzer
```python
class QueryPerformanceAnalyzer:
    """Analyze and optimize query performance"""
    
    async def analyze_query_performance(self, query: dict) -> PerformanceAnalysis:
        """Analyze query for performance bottlenecks"""
        
        analysis = PerformanceAnalysis()
        
        # Check for expensive operations
        if self.has_wildcard_queries(query):
            analysis.add_warning("Wildcard queries can be slow")
            analysis.suggest_optimization("Consider using prefix queries instead")
        
        if self.has_regex_queries(query):
            analysis.add_warning("Regex queries are expensive")
            analysis.suggest_optimization("Use term queries with preprocessing")
        
        if self.has_deep_pagination(query):
            analysis.add_warning("Deep pagination is slow")
            analysis.suggest_optimization("Use search_after for deep pagination")
        
        # Check aggregation complexity
        if "aggregations" in query:
            agg_analysis = self.analyze_aggregations(query["aggregations"])
            analysis.merge(agg_analysis)
        
        # Estimate query cost
        estimated_cost = self.estimate_query_cost(query)
        analysis.estimated_cost = estimated_cost
        
        if estimated_cost > 100:
            analysis.add_warning("High-cost query detected")
            analysis.suggest_optimization("Consider adding more selective filters")
        
        return analysis
    
    def estimate_query_cost(self, query: dict) -> float:
        """Estimate relative cost of query execution"""
        
        cost = 0.0
        
        def analyze_node(node):
            nonlocal cost
            
            if isinstance(node, dict):
                for key, value in node.items():
                    if key == "wildcard":
                        cost += 10
                    elif key == "regexp":
                        cost += 15
                    elif key == "fuzzy":
                        cost += 5
                    elif key == "range":
                        cost += 2
                    elif key == "term":
                        cost += 1
                    elif key == "match":
                        cost += 2
                    elif key == "bool":
                        cost += 1
                    
                    analyze_node(value)
            
            elif isinstance(node, list):
                for item in node:
                    analyze_node(item)
        
        analyze_node(query)
        return cost
```

## Error Handling and Validation

### Query Validation System
```python
class QueryValidator:
    """Validate queries before execution"""
    
    MAX_CLAUSE_COUNT = 1000
    MAX_QUERY_LENGTH = 10000
    MAX_WILDCARD_EXPANSIONS = 1000
    
    async def validate_query(self, query: dict) -> ValidationResult:
        """Comprehensive query validation"""
        
        validation_result = ValidationResult()
        
        # Check query size limits
        query_str = json.dumps(query)
        if len(query_str) > self.MAX_QUERY_LENGTH:
            validation_result.add_error(f"Query too long: {len(query_str)} characters")
        
        # Count clauses to prevent clause explosion
        clause_count = self.count_query_clauses(query)
        if clause_count > self.MAX_CLAUSE_COUNT:
            validation_result.add_error(f"Too many clauses: {clause_count}")
        
        # Validate date ranges
        date_errors = self.validate_date_ranges(query)
        validation_result.errors.extend(date_errors)
        
        # Check for potential security issues
        security_issues = self.check_query_security(query)
        validation_result.warnings.extend(security_issues)
        
        return validation_result
    
    def count_query_clauses(self, query: dict) -> int:
        """Count total number of query clauses"""
        
        clause_count = 0
        
        def count_clauses(obj):
            nonlocal clause_count
            
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if key in ["must", "should", "must_not", "filter"]:
                        if isinstance(value, list):
                            clause_count += len(value)
                        else:
                            clause_count += 1
                    count_clauses(value)
            elif isinstance(obj, list):
                for item in obj:
                    count_clauses(item)
        
        count_clauses(query)
        return clause_count
```

### Error Recovery Strategies
```python
class QueryErrorHandler:
    """Handle and recover from query errors"""
    
    async def handle_query_error(self, error: Exception, original_query: str) -> RecoveryResult:
        """Attempt to recover from query execution errors"""
        
        if "parsing_exception" in str(error).lower():
            # Try to fix parsing errors
            return await self.fix_parsing_error(original_query, error)
        
        elif "too_many_clauses" in str(error).lower():
            # Simplify query to reduce clause count
            return await self.simplify_complex_query(original_query)
        
        elif "timeout" in str(error).lower():
            # Optimize query for speed
            return await self.optimize_for_speed(original_query)
        
        else:
            # Generic fallback
            return await self.create_safe_fallback(original_query)
    
    async def fix_parsing_error(self, query: str, error: Exception) -> RecoveryResult:
        """Attempt to fix query parsing errors"""
        
        fixes_attempted = []
        
        # Fix 1: Remove problematic characters
        fixed_query = re.sub(r'[^\w\s"():]', ' ', query)
        fixes_attempted.append("Removed special characters")
        
        # Fix 2: Balance parentheses
        open_parens = fixed_query.count('(')
        close_parens = fixed_query.count(')')
        if open_parens > close_parens:
            fixed_query += ')' * (open_parens - close_parens)
            fixes_attempted.append("Balanced parentheses")
        
        # Fix 3: Fix unmatched quotes
        quote_count = fixed_query.count('"')
        if quote_count % 2 == 1:
            fixed_query += '"'
            fixes_attempted.append("Fixed unmatched quotes")
        
        return RecoveryResult(
            recovered_query=fixed_query,
            recovery_method="parsing_error_fix",
            fixes_applied=fixes_attempted,
            confidence=0.8
        )
```

## Advanced Query Features

### Semantic Search Integration
```python
class SemanticQueryExpander:
    """Expand queries using semantic understanding"""
    
    def __init__(self):
        self.embeddings_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.concept_embeddings = ConceptEmbeddingsStore()
    
    async def expand_query_semantically(self, query: str) -> ExpandedQuery:
        """Expand query with semantically related terms"""
        
        # Generate embedding for query
        query_embedding = self.embeddings_model.encode([query])
        
        # Find related concepts
        related_concepts = await self.concept_embeddings.find_similar(
            query_embedding[0], limit=10, threshold=0.7
        )
        
        # Build expanded query
        expanded_terms = [query]
        for concept in related_concepts:
            if concept.similarity > 0.8:
                expanded_terms.append(concept.term)
        
        # Create OR query with boosting
        if len(expanded_terms) > 1:
            should_clauses = []
            for i, term in enumerate(expanded_terms):
                boost = 1.0 - (i * 0.1)  # Decrease boost for related terms
                should_clauses.append({
                    "multi_match": {
                        "query": term,
                        "fields": ["title^3", "content^1"],
                        "boost": boost
                    }
                })
            
            return {
                "bool": {
                    "should": should_clauses,
                    "minimum_should_match": 1
                }
            }
        
        return {"multi_match": {"query": query, "fields": ["title^3", "content^1"]}}
```

### Personalized Search
```python
class PersonalizedSearchEngine:
    """Provide personalized search results based on user preferences"""
    
    async def build_personalized_query(self, base_query: dict, user_profile: UserProfile) -> dict:
        """Enhance query with personalization"""
        
        personalized_query = copy.deepcopy(base_query)
        
        # Add user preference boosting
        if user_profile.preferred_sources:
            source_boost = {
                "terms": {
                    "source.domain": user_profile.preferred_sources,
                    "boost": 1.5
                }
            }
            
            if "bool" not in personalized_query:
                personalized_query = {"bool": {"must": [personalized_query]}}
            
            if "should" not in personalized_query["bool"]:
                personalized_query["bool"]["should"] = []
            
            personalized_query["bool"]["should"].append(source_boost)
        
        # Add topic preferences
        if user_profile.preferred_topics:
            topic_boost = {
                "terms": {
                    "topics.theme": user_profile.preferred_topics,
                    "boost": 1.3
                }
            }
            personalized_query["bool"]["should"].append(topic_boost)
        
        # Add language preferences
        if user_profile.preferred_languages:
            lang_boost = {
                "terms": {
                    "language": user_profile.preferred_languages,
                    "boost": 1.2
                }
            }
            personalized_query["bool"]["should"].append(lang_boost)
        
        return personalized_query
```

## Research Requirements

**Query Parsing Techniques:**
- Study advanced parsing algorithms for search queries
- Research operator precedence in search languages
- Investigate natural language query understanding
- Study query intent classification

**Elasticsearch Advanced Features:**
- Research Elasticsearch percolate queries for alerting
- Study machine learning features in Elasticsearch
- Investigate graph analytics capabilities
- Research security features and query auditing

**Search Relevance:**
- Study learning-to-rank algorithms
- Research click-through rate optimization
- Investigate A/B testing for search algorithms
- Study personalization in information retrieval

## Testing and Validation

### Query Testing Framework
```python
class QueryTestSuite:
    """Comprehensive testing for query parsing and execution"""
    
    TEST_QUERIES = [
        # Basic queries
        "artificial intelligence",
        '"climate change"',
        "title:election",
        
        # Boolean queries
        "AI AND technology",
        "climate OR environment",
        "election NOT fraud",
        
        # Complex queries
        '(AI OR "artificial intelligence") AND (ethics OR regulation)',
        'title:"breaking news" AND content:politics',
        'climate NEAR/5 change AND policy',
        
        # Edge cases
        'unclosed quote "test',
        '((unbalanced parens',
        'AND OR NOT',  # Invalid syntax
        '',  # Empty query
        'a' * 1000,  # Very long query
    ]
    
    async def run_query_tests(self) -> TestReport:
        """Run comprehensive query testing suite"""
        
        results = []
        
        for query in self.TEST_QUERIES:
            try:
                start_time = time.time()
                
                # Parse query
                parsed = await self.parser.parse_query(query)
                
                # Execute search
                search_result = await self.es_client.search(
                    index="news_articles_*",
                    body=parsed.elasticsearch_query
                )
                
                execution_time = (time.time() - start_time) * 1000
                
                results.append(QueryTestResult(
                    query=query,
                    success=True,
                    execution_time_ms=execution_time,
                    result_count=search_result["hits"]["total"]["value"],
                    error=None
                ))
                
            except Exception as e:
                results.append(QueryTestResult(
                    query=query,
                    success=False,
                    execution_time_ms=0,
                    result_count=0,
                    error=str(e)
                ))
        
        return TestReport(
            total_tests=len(self.TEST_QUERIES),
            passed_tests=sum(1 for r in results if r.success),
            failed_tests=sum(1 for r in results if not r.success),
            avg_execution_time=np.mean([r.execution_time_ms for r in results if r.success]),
            test_results=results
        )
```

## Testing Data Requirements

Store in `data/` directory:
- `data/query_examples/` - Complex query test cases
- `data/parsing_tests/` - Query parsing validation data  
- `data/performance_queries/` - Performance benchmarking queries
- `data/elasticsearch_configs/` - ES configuration templates
- `data/synonym_lists/` - Domain-specific synonym files

This advanced query parser provides the foundation for a powerful, flexible news search API that can handle complex user queries while maintaining high performance.