# Filtering and Faceting System

## Overview
Comprehensive filtering and faceted search system providing real-time aggregations, multi-dimensional filtering, and analytics capabilities for news search with sub-300ms response times.

## Faceted Search Architecture

### Core Faceting Engine
```python
class FacetedSearchEngine:
    """Main engine for faceted search and filtering"""
    
    def __init__(self, es_client):
        self.es = es_client
        self.facet_builders = {
            'sources': SourceFacetBuilder(),
            'countries': CountryFacetBuilder(), 
            'languages': LanguageFacetBuilder(),
            'themes': ThemeFacetBuilder(),
            'sentiment': SentimentFacetBuilder(),
            'date': DateFacetBuilder(),
            'entities': EntityFacetBuilder(),
            'authors': AuthorFacetBuilder()
        }
    
    async def execute_faceted_search(self, search_params: FacetedSearchParams) -> FacetedSearchResult:
        """Execute search with comprehensive faceting"""
        
        # Build base query
        base_query = await self.build_base_query(search_params.query, search_params.filters)
        
        # Add aggregations for all requested facets
        aggregations = {}
        for facet_name in search_params.requested_facets:
            if facet_name in self.facet_builders:
                facet_agg = await self.facet_builders[facet_name].build_aggregation(
                    search_params.filters
                )
                aggregations[facet_name] = facet_agg
        
        # Execute search
        es_query = {
            "query": base_query,
            "aggregations": aggregations,
            "size": search_params.size,
            "from": search_params.offset,
            "sort": self.build_sort(search_params.sort_by)
        }
        
        response = await self.es.search(
            index="news_articles_*",
            body=es_query
        )
        
        return await self.format_faceted_response(response, search_params)
```

### Advanced Facet Builders

**Source Faceting with Hierarchy**
```python
class SourceFacetBuilder:
    """Build source-based facets with hierarchical organization"""
    
    async def build_aggregation(self, existing_filters: dict = None) -> dict:
        """Build source aggregation with sub-aggregations"""
        
        # Remove source filter from aggregation context
        filtered_context = self.remove_self_filter(existing_filters, "sources")
        
        return {
            "filter": filtered_context,
            "aggregations": {
                "source_domains": {
                    "terms": {
                        "field": "source.domain",
                        "size": 100,
                        "order": {"article_count": "desc"}
                    },
                    "aggregations": {
                        "article_count": {
                            "value_count": {"field": "id"}
                        },
                        "avg_authority": {
                            "avg": {"field": "source.authority_score"}
                        },
                        "countries": {
                            "terms": {
                                "field": "source.country",
                                "size": 5
                            }
                        }
                    }
                },
                "source_tiers": {
                    "range": {
                        "field": "source.authority_score",
                        "ranges": [
                            {"key": "tier_1_premium", "from": 90},
                            {"key": "tier_2_major", "from": 75, "to": 90},
                            {"key": "tier_3_regional", "from": 60, "to": 75},
                            {"key": "tier_4_local", "from": 40, "to": 60},
                            {"key": "tier_5_emerging", "to": 40}
                        ]
                    }
                }
            }
        }
    
    async def format_source_facets(self, agg_response: dict) -> SourceFacets:
        """Format source aggregation response"""
        
        sources = []
        for bucket in agg_response["source_domains"]["buckets"]:
            source_info = SourceFacetItem(
                domain=bucket["key"],
                doc_count=bucket["doc_count"],
                avg_authority=bucket["avg_authority"]["value"],
                countries=[c["key"] for c in bucket["countries"]["buckets"][:3]]
            )
            sources.append(source_info)
        
        tiers = {}
        for bucket in agg_response["source_tiers"]["buckets"]:
            tiers[bucket["key"]] = bucket["doc_count"]
        
        return SourceFacets(
            top_sources=sources[:50],
            source_tiers=tiers,
            total_sources=len(sources)
        )
```

**Geographic Faceting**
```python
class GeographicFacetBuilder:
    """Build location-based facets with geographic hierarchy"""
    
    async def build_aggregation(self, existing_filters: dict = None) -> dict:
        """Build comprehensive geographic aggregation"""
        
        return {
            "countries": {
                "terms": {
                    "field": "geographic.countries",
                    "size": 50
                },
                "aggregations": {
                    "cities": {
                        "terms": {
                            "field": "geographic.cities",
                            "size": 10
                        }
                    },
                    "avg_sentiment": {
                        "avg": {"field": "sentiment.content"}
                    }
                }
            },
            "regions": {
                "terms": {
                    "field": "geographic.regions", 
                    "size": 20
                }
            },
            "geographic_distribution": {
                "geo_distance": {
                    "field": "geographic.coordinates",
                    "origin": "40.7128,-74.0060",  # NYC as reference
                    "ranges": [
                        {"key": "local", "to": 100},
                        {"key": "regional", "from": 100, "to": 500},
                        {"key": "national", "from": 500, "to": 2000},
                        {"key": "international", "from": 2000}
                    ]
                }
            }
        }
```

**Temporal Faceting**
```python
class DateFacetBuilder:
    """Build time-based facets with flexible intervals"""
    
    async def build_aggregation(self, existing_filters: dict = None) -> dict:
        """Build comprehensive date aggregations"""
        
        return {
            "date_histogram": {
                "date_histogram": {
                    "field": "published_date",
                    "calendar_interval": self.determine_optimal_interval(existing_filters),
                    "min_doc_count": 1,
                    "format": "yyyy-MM-dd"
                },
                "aggregations": {
                    "hourly_breakdown": {
                        "date_histogram": {
                            "field": "published_date",
                            "fixed_interval": "1h",
                            "format": "HH"
                        }
                    }
                }
            },
            "time_ranges": {
                "date_range": {
                    "field": "published_date",
                    "ranges": [
                        {"key": "last_hour", "from": "now-1h"},
                        {"key": "last_24h", "from": "now-24h"},
                        {"key": "last_week", "from": "now-7d"},
                        {"key": "last_month", "from": "now-30d"},
                        {"key": "last_year", "from": "now-365d"}
                    ]
                }
            },
            "publication_patterns": {
                "date_histogram": {
                    "field": "published_date",
                    "calendar_interval": "hour",
                    "format": "HH"
                }
            }
        }
    
    def determine_optimal_interval(self, filters: dict) -> str:
        """Determine optimal date histogram interval based on date range"""
        
        if not filters or "date_range" not in filters:
            return "day"
        
        date_range = filters["date_range"]
        if "from" in date_range and "to" in date_range:
            start_date = datetime.fromisoformat(date_range["from"])
            end_date = datetime.fromisoformat(date_range["to"])
            duration = (end_date - start_date).days
            
            if duration <= 1:
                return "hour"
            elif duration <= 7:
                return "day"
            elif duration <= 30:
                return "day"
            elif duration <= 365:
                return "week"
            else:
                return "month"
        
        return "day"
```

## Advanced Filtering Implementation

### Multi-Dimensional Filter Engine
```python
class MultiDimensionalFilterEngine:
    """Handle complex multi-dimensional filtering"""
    
    async def build_complex_filter(self, filter_request: ComplexFilterRequest) -> dict:
        """Build Elasticsearch filter from complex filter request"""
        
        must_filters = []
        must_not_filters = []
        should_filters = []
        
        # Process each filter dimension
        for dimension, criteria in filter_request.filters.items():
            dimension_filter = await self.build_dimension_filter(dimension, criteria)
            
            if criteria.get("exclude", False):
                must_not_filters.append(dimension_filter)
            elif criteria.get("optional", False):
                should_filters.append(dimension_filter)
            else:
                must_filters.append(dimension_filter)
        
        # Build range filters
        for field, range_criteria in filter_request.ranges.items():
            range_filter = self.build_range_filter(field, range_criteria)
            must_filters.append(range_filter)
        
        # Build existence filters
        for field in filter_request.must_exist:
            must_filters.append({"exists": {"field": field}})
        
        for field in filter_request.must_not_exist:
            must_not_filters.append({"exists": {"field": field}})
        
        return {
            "bool": {
                "must": must_filters,
                "must_not": must_not_filters,
                "should": should_filters,
                "minimum_should_match": len(should_filters) if should_filters else 0
            }
        }
    
    async def build_dimension_filter(self, dimension: str, criteria: dict) -> dict:
        """Build filter for specific dimension"""
        
        if dimension == "sentiment":
            return self.build_sentiment_filter(criteria)
        elif dimension == "entities":
            return self.build_entity_filter(criteria)
        elif dimension == "geographic":
            return self.build_geographic_filter(criteria)
        elif dimension == "source_quality":
            return self.build_source_quality_filter(criteria)
        elif dimension == "content_type":
            return self.build_content_type_filter(criteria)
        else:
            return self.build_generic_filter(dimension, criteria)
    
    def build_sentiment_filter(self, criteria: dict) -> dict:
        """Build sentiment-based filter"""
        
        sentiment_ranges = {
            "very_positive": {"from": 0.6},
            "positive": {"from": 0.2, "to": 0.6},
            "neutral": {"from": -0.2, "to": 0.2},
            "negative": {"from": -0.6, "to": -0.2},
            "very_negative": {"to": -0.6}
        }
        
        if "range" in criteria:
            range_filter = sentiment_ranges.get(criteria["range"])
            if range_filter:
                return {"range": {"sentiment.content": range_filter}}
        
        if "min_score" in criteria or "max_score" in criteria:
            range_criteria = {}
            if "min_score" in criteria:
                range_criteria["gte"] = criteria["min_score"]
            if "max_score" in criteria:
                range_criteria["lte"] = criteria["max_score"]
            
            return {"range": {"sentiment.content": range_criteria}}
        
        return {"match_all": {}}
```

### Real-Time Facet Updates
```python
class RealTimeFacetManager:
    """Manage real-time facet updates as new articles arrive"""
    
    def __init__(self):
        self.facet_cache = FacetCacheManager()
        self.update_queue = asyncio.Queue()
        
    async def update_facets_for_new_article(self, article: EnrichedArticle):
        """Update facet counts when new article is indexed"""
        
        # Identify which facets need updating
        affected_facets = self.identify_affected_facets(article)
        
        # Queue updates
        for facet_type in affected_facets:
            update_task = FacetUpdateTask(
                facet_type=facet_type,
                article_id=article.id,
                operation="increment",
                metadata=self.extract_facet_metadata(article, facet_type)
            )
            await self.update_queue.put(update_task)
    
    async def process_facet_updates(self):
        """Background worker to process facet updates"""
        
        while True:
            try:
                # Collect batch of updates
                batch = []
                batch_start = time.time()
                
                while len(batch) < 100 and (time.time() - batch_start) < 5:
                    try:
                        update = await asyncio.wait_for(
                            self.update_queue.get(), timeout=1.0
                        )
                        batch.append(update)
                    except asyncio.TimeoutError:
                        break
                
                if batch:
                    await self.apply_facet_updates(batch)
                
            except Exception as e:
                logger.error(f"Facet update processing failed: {e}")
                await asyncio.sleep(1)
    
    async def apply_facet_updates(self, updates: List[FacetUpdateTask]):
        """Apply batch of facet updates"""
        
        # Group updates by facet type
        grouped_updates = defaultdict(list)
        for update in updates:
            grouped_updates[update.facet_type].append(update)
        
        # Process each facet type
        for facet_type, facet_updates in grouped_updates.items():
            try:
                await self.facet_builders[facet_type].apply_updates(facet_updates)
                
                # Invalidate related caches
                await self.facet_cache.invalidate_facet_cache(facet_type)
                
            except Exception as e:
                logger.error(f"Failed to update {facet_type} facets: {e}")
```

## Specialized Facet Implementations

### Entity-Based Faceting
```python
class EntityFacetBuilder:
    """Build facets based on extracted entities"""
    
    async def build_aggregation(self, existing_filters: dict = None) -> dict:
        """Build entity-based aggregation"""
        
        return {
            "entities": {
                "nested": {
                    "path": "entities"
                },
                "aggregations": {
                    "person_entities": {
                        "terms": {
                            "field": "entities.persons",
                            "size": 50,
                            "order": {"entity_score": "desc"}
                        },
                        "aggregations": {
                            "entity_score": {
                                "avg": {"field": "entities.person_scores"}
                            },
                            "recent_mentions": {
                                "date_histogram": {
                                    "field": "published_date",
                                    "calendar_interval": "day",
                                    "format": "yyyy-MM-dd"
                                }
                            }
                        }
                    },
                    "organization_entities": {
                        "terms": {
                            "field": "entities.organizations",
                            "size": 50
                        },
                        "aggregations": {
                            "sentiment_distribution": {
                                "histogram": {
                                    "field": "sentiment.content",
                                    "interval": 0.2,
                                    "min_doc_count": 1
                                }
                            }
                        }
                    },
                    "location_entities": {
                        "terms": {
                            "field": "entities.locations",
                            "size": 50
                        },
                        "aggregations": {
                            "geographic_context": {
                                "terms": {
                                    "field": "geographic.countries"
                                }
                            }
                        }
                    }
                }
            }
        }
    
    async def format_entity_facets(self, agg_response: dict) -> EntityFacets:
        """Format entity aggregation response"""
        
        entities_agg = agg_response["entities"]
        
        persons = []
        for bucket in entities_agg["person_entities"]["buckets"]:
            person_facet = PersonFacet(
                name=bucket["key"],
                mention_count=bucket["doc_count"],
                avg_score=bucket["entity_score"]["value"],
                recent_activity=self.format_activity_timeline(
                    bucket["recent_mentions"]["buckets"]
                )
            )
            persons.append(person_facet)
        
        organizations = []
        for bucket in entities_agg["organization_entities"]["buckets"]:
            org_facet = OrganizationFacet(
                name=bucket["key"],
                mention_count=bucket["doc_count"],
                sentiment_distribution=self.format_sentiment_distribution(
                    bucket["sentiment_distribution"]["buckets"]
                )
            )
            organizations.append(org_facet)
        
        locations = []
        for bucket in entities_agg["location_entities"]["buckets"]:
            location_facet = LocationFacet(
                name=bucket["key"],
                mention_count=bucket["doc_count"],
                associated_countries=self.extract_country_associations(
                    bucket["geographic_context"]["buckets"]
                )
            )
            locations.append(location_facet)
        
        return EntityFacets(
            persons=persons,
            organizations=organizations,
            locations=locations
        )
```

### Sentiment Analysis Faceting
```python
class SentimentFacetBuilder:
    """Build sentiment-based facets and distributions"""
    
    async def build_aggregation(self, existing_filters: dict = None) -> dict:
        """Build sentiment aggregation with multiple dimensions"""
        
        return {
            "sentiment_ranges": {
                "range": {
                    "field": "sentiment.content",
                    "ranges": [
                        {"key": "very_negative", "to": -0.6},
                        {"key": "negative", "from": -0.6, "to": -0.2},
                        {"key": "neutral", "from": -0.2, "to": 0.2},
                        {"key": "positive", "from": 0.2, "to": 0.6},
                        {"key": "very_positive", "from": 0.6}
                    ]
                },
                "aggregations": {
                    "avg_word_count": {
                        "avg": {"field": "word_count"}
                    },
                    "top_sources": {
                        "terms": {
                            "field": "source.domain",
                            "size": 5
                        }
                    }
                }
            },
            "sentiment_by_topic": {
                "terms": {
                    "field": "topics.theme",
                    "size": 20
                },
                "aggregations": {
                    "avg_sentiment": {
                        "avg": {"field": "sentiment.content"}
                    },
                    "sentiment_histogram": {
                        "histogram": {
                            "field": "sentiment.content",
                            "interval": 0.1,
                            "min_doc_count": 1
                        }
                    }
                }
            },
            "title_vs_content_sentiment": {
                "scripted_metric": {
                    "init_script": "state.correlations = []",
                    "map_script": """
                        if (doc['sentiment.title'].size() > 0 && doc['sentiment.content'].size() > 0) {
                            state.correlations.add([
                                doc['sentiment.title'].value, 
                                doc['sentiment.content'].value
                            ]);
                        }
                    """,
                    "combine_script": "return state.correlations",
                    "reduce_script": """
                        List all_correlations = [];
                        for (state in states) {
                            all_correlations.addAll(state);
                        }
                        return all_correlations;
                    """
                }
            }
        }
```

## Dynamic Filter Interface

### Filter Combination Engine
```python
class FilterCombinationEngine:
    """Intelligently combine multiple filters"""
    
    async def combine_filters(self, filter_combinations: List[FilterGroup]) -> dict:
        """Combine multiple filter groups with logical operators"""
        
        combined_query = {"bool": {"must": [], "should": [], "must_not": []}}
        
        for filter_group in filter_combinations:
            group_query = await self.build_filter_group(filter_group)
            
            if filter_group.operator == "AND":
                combined_query["bool"]["must"].append(group_query)
            elif filter_group.operator == "OR":
                combined_query["bool"]["should"].append(group_query)
            elif filter_group.operator == "NOT":
                combined_query["bool"]["must_not"].append(group_query)
        
        # Set minimum_should_match if we have should clauses
        if combined_query["bool"]["should"]:
            combined_query["bool"]["minimum_should_match"] = 1
        
        return combined_query
    
    async def build_filter_group(self, filter_group: FilterGroup) -> dict:
        """Build Elasticsearch query for filter group"""
        
        if len(filter_group.filters) == 1:
            return await self.build_single_filter(filter_group.filters[0])
        
        # Multiple filters in group
        group_query = {"bool": {filter_group.inner_operator.lower(): []}}
        
        for filter_item in filter_group.filters:
            filter_query = await self.build_single_filter(filter_item)
            group_query["bool"][filter_group.inner_operator.lower()].append(filter_query)
        
        return group_query
    
    async def build_single_filter(self, filter_item: FilterItem) -> dict:
        """Build single filter query"""
        
        if filter_item.filter_type == "term":
            return {"term": {filter_item.field: filter_item.value}}
        
        elif filter_item.filter_type == "terms":
            return {"terms": {filter_item.field: filter_item.values}}
        
        elif filter_item.filter_type == "range":
            return {"range": {filter_item.field: filter_item.range_criteria}}
        
        elif filter_item.filter_type == "exists":
            return {"exists": {"field": filter_item.field}}
        
        elif filter_item.filter_type == "geo_distance":
            return {
                "geo_distance": {
                    "distance": filter_item.distance,
                    filter_item.field: filter_item.location
                }
            }
        
        elif filter_item.filter_type == "nested":
            return {
                "nested": {
                    "path": filter_item.path,
                    "query": await self.build_single_filter(filter_item.nested_filter)
                }
            }
        
        else:
            raise ValueError(f"Unsupported filter type: {filter_item.filter_type}")
```

### Smart Filter Suggestions
```python
class FilterSuggestionEngine:
    """Suggest relevant filters based on search context"""
    
    async def suggest_filters(self, current_query: str, current_filters: dict) -> List[FilterSuggestion]:
        """Suggest additional filters that might be relevant"""
        
        suggestions = []
        
        # Analyze query terms to suggest relevant filters
        query_terms = self.extract_query_terms(current_query)
        
        # Suggest source filters based on query content
        relevant_sources = await self.suggest_relevant_sources(query_terms)
        if relevant_sources:
            suggestions.append(FilterSuggestion(
                filter_type="sources",
                suggested_values=relevant_sources[:10],
                reason="Sources frequently covering this topic",
                confidence=0.8
            ))
        
        # Suggest time filters for trending topics
        if await self.is_trending_topic(query_terms):
            suggestions.append(FilterSuggestion(
                filter_type="date_range",
                suggested_values={"from": "now-24h"},
                reason="This appears to be a trending topic",
                confidence=0.9
            ))
        
        # Suggest geographic filters based on location entities
        mentioned_locations = self.extract_location_mentions(current_query)
        if mentioned_locations:
            suggestions.append(FilterSuggestion(
                filter_type="countries",
                suggested_values=mentioned_locations,
                reason="Geographic focus detected in query",
                confidence=0.85
            ))
        
        # Suggest entity filters
        entity_suggestions = await self.suggest_entity_filters(query_terms)
        suggestions.extend(entity_suggestions)
        
        return suggestions
    
    async def suggest_relevant_sources(self, query_terms: List[str]) -> List[str]:
        """Suggest news sources relevant to query terms"""
        
        # Find sources that frequently cover these topics
        source_relevance = await self.es.search(
            index="news_articles_*",
            body={
                "query": {
                    "multi_match": {
                        "query": " ".join(query_terms),
                        "fields": ["title", "content"]
                    }
                },
                "aggregations": {
                    "relevant_sources": {
                        "terms": {
                            "field": "source.domain",
                            "size": 20,
                            "order": {"avg_relevance": "desc"}
                        },
                        "aggregations": {
                            "avg_relevance": {
                                "avg": {"script": "_score"}
                            }
                        }
                    }
                },
                "size": 0
            }
        )
        
        return [
            bucket["key"] 
            for bucket in source_relevance["aggregations"]["relevant_sources"]["buckets"]
            if bucket["avg_relevance"]["value"] > 1.0
        ]
```

## Analytics and Reporting

### Search Analytics Dashboard
```python
class SearchAnalyticsDashboard:
    """Generate analytics from search and filter usage"""
    
    async def generate_search_analytics(self, time_range: str = "24h") -> SearchAnalytics:
        """Generate comprehensive search analytics"""
        
        # Get search patterns
        search_patterns = await self.analyze_search_patterns(time_range)
        
        # Get filter usage statistics
        filter_usage = await self.analyze_filter_usage(time_range)
        
        # Get facet interaction patterns
        facet_interactions = await self.analyze_facet_interactions(time_range)
        
        # Performance metrics
        performance_metrics = await self.get_performance_metrics(time_range)
        
        return SearchAnalytics(
            time_range=time_range,
            total_searches=search_patterns.total_searches,
            unique_queries=search_patterns.unique_queries,
            most_popular_filters=filter_usage.most_popular,
            filter_combinations=filter_usage.combinations,
            facet_click_rates=facet_interactions.click_rates,
            avg_response_time=performance_metrics.avg_response_time,
            slow_queries=performance_metrics.slow_queries
        )
    
    async def analyze_filter_usage(self, time_range: str) -> FilterUsageAnalytics:
        """Analyze how users interact with filters"""
        
        # This would typically query your application logs
        # Simulated implementation:
        
        filter_stats = await self.query_filter_logs(time_range)
        
        # Calculate filter popularity
        filter_popularity = Counter()
        filter_combinations = Counter()
        
        for search_session in filter_stats:
            for filter_used in search_session.filters:
                filter_popularity[filter_used.type] += 1
            
            # Track filter combinations
            if len(search_session.filters) > 1:
                combo = tuple(sorted([f.type for f in search_session.filters]))
                filter_combinations[combo] += 1
        
        return FilterUsageAnalytics(
            most_popular=filter_popularity.most_common(10),
            combinations=filter_combinations.most_common(5),
            total_filtered_searches=len([s for s in filter_stats if s.filters])
        )
```

### Facet Performance Monitoring
```python
class FacetPerformanceMonitor:
    """Monitor facet calculation performance"""
    
    async def monitor_facet_performance(self) -> FacetPerformanceReport:
        """Monitor facet calculation performance"""
        
        # Test each facet type
        facet_tests = {}
        
        for facet_name, builder in self.facet_builders.items():
            start_time = time.time()
            
            try:
                # Execute facet aggregation
                test_query = {
                    "query": {"range": {"published_date": {"gte": "now-24h"}}},
                    "aggregations": {
                        facet_name: await builder.build_aggregation()
                    },
                    "size": 0
                }
                
                response = await self.es.search(
                    index="news_articles_*",
                    body=test_query
                )
                
                execution_time = (time.time() - start_time) * 1000
                
                facet_tests[facet_name] = FacetPerformanceResult(
                    execution_time_ms=execution_time,
                    success=True,
                    bucket_count=self.count_facet_buckets(response["aggregations"][facet_name]),
                    error=None
                )
                
            except Exception as e:
                facet_tests[facet_name] = FacetPerformanceResult(
                    execution_time_ms=0,
                    success=False,
                    bucket_count=0,
                    error=str(e)
                )
        
        return FacetPerformanceReport(
            facet_results=facet_tests,
            overall_avg_time=np.mean([
                r.execution_time_ms for r in facet_tests.values() if r.success
            ]),
            success_rate=sum(1 for r in facet_tests.values() if r.success) / len(facet_tests)
        )
```

## Advanced Aggregation Patterns

### Nested Aggregations for Complex Analysis
```python
class NestedAggregationBuilder:
    """Build complex nested aggregations for deep analytics"""
    
    async def build_topic_sentiment_timeline(self) -> dict:
        """Build aggregation showing sentiment trends by topic over time"""
        
        return {
            "topic_sentiment_timeline": {
                "terms": {
                    "field": "topics.theme",
                    "size": 10
                },
                "aggregations": {
                    "timeline": {
                        "date_histogram": {
                            "field": "published_date",
                            "calendar_interval": "day"
                        },
                        "aggregations": {
                            "avg_sentiment": {
                                "avg": {"field": "sentiment.content"}
                            },
                            "sentiment_distribution": {
                                "histogram": {
                                    "field": "sentiment.content",
                                    "interval": 0.2
                                }
                            },
                            "volume_change": {
                                "derivative": {
                                    "buckets_path": "_count"
                                }
                            }
                        }
                    }
                }
            }
        }
    
    async def build_source_authority_analysis(self) -> dict:
        """Analyze source authority impact on article metrics"""
        
        return {
            "authority_analysis": {
                "range": {
                    "field": "source.authority_score",
                    "ranges": [
                        {"key": "tier_1", "from": 90},
                        {"key": "tier_2", "from": 75, "to": 90},
                        {"key": "tier_3", "from": 60, "to": 75},
                        {"key": "tier_4", "from": 40, "to": 60},
                        {"key": "tier_5", "to": 40}
                    ]
                },
                "aggregations": {
                    "avg_word_count": {
                        "avg": {"field": "word_count"}
                    },
                    "avg_sentiment": {
                        "avg": {"field": "sentiment.content"}
                    },
                    "publication_frequency": {
                        "date_histogram": {
                            "field": "published_date",
                            "calendar_interval": "hour"
                        }
                    },
                    "topic_distribution": {
                        "terms": {
                            "field": "topics.theme",
                            "size": 10
                        }
                    }
                }
            }
        }
```

### Real-Time Trending Analysis
```python
class TrendingAnalyzer:
    """Identify trending topics and entities in real-time"""
    
    async def identify_trending_topics(self, time_window: str = "1h") -> List[TrendingTopic]:
        """Identify topics trending in specified time window"""
        
        # Compare current period with previous period
        current_period = f"now-{time_window}"
        previous_period = f"now-{time_window}||+{time_window}"
        
        trending_query = {
            "aggregations": {
                "current_topics": {
                    "filter": {"range": {"published_date": {"gte": current_period}}},
                    "aggregations": {
                        "topics": {
                            "terms": {
                                "field": "topics.theme",
                                "size": 50
                            }
                        }
                    }
                },
                "previous_topics": {
                    "filter": {
                        "range": {
                            "published_date": {
                                "gte": previous_period,
                                "lt": current_period
                            }
                        }
                    },
                    "aggregations": {
                        "topics": {
                            "terms": {
                                "field": "topics.theme",
                                "size": 50
                            }
                        }
                    }
                }
            },
            "size": 0
        }
        
        response = await self.es.search(
            index="news_articles_*",
            body=trending_query
        )
        
        return self.calculate_trending_scores(response["aggregations"])
    
    def calculate_trending_scores(self, agg_data: dict) -> List[TrendingTopic]:
        """Calculate trending scores from aggregation data"""
        
        current_counts = {
            bucket["key"]: bucket["doc_count"]
            for bucket in agg_data["current_topics"]["topics"]["buckets"]
        }
        
        previous_counts = {
            bucket["key"]: bucket["doc_count"]
            for bucket in agg_data["previous_topics"]["topics"]["buckets"]
        }
        
        trending_topics = []
        
        for topic, current_count in current_counts.items():
            previous_count = previous_counts.get(topic, 0)
            
            # Calculate trend score
            if previous_count == 0:
                trend_score = float('inf') if current_count > 5 else 0
            else:
                trend_score = (current_count - previous_count) / previous_count
            
            # Only include significantly trending topics
            if trend_score > 0.5 and current_count > 3:
                trending_topics.append(TrendingTopic(
                    topic=topic,
                    current_count=current_count,
                    previous_count=previous_count,
                    trend_score=trend_score,
                    velocity="rising" if trend_score > 1.0 else "growing"
                ))
        
        return sorted(trending_topics, key=lambda x: x.trend_score, reverse=True)[:20]
```

## Research Requirements

**Faceted Search Optimization:**
- Study faceted search UI/UX best practices
- Research aggregation performance tuning in Elasticsearch
- Investigate real-time facet updating strategies
- Study memory optimization for faceted search

**Filter Interface Design:**
- Research progressive filter disclosure patterns
- Study filter dependency and mutual exclusion
- Investigate dynamic filter generation
- Research accessibility in filter interfaces

**Analytics and Insights:**
- Study search analytics and user behavior patterns
- Research trending topic detection algorithms
- Investigate search result click-through optimization
- Study A/B testing frameworks for search interfaces

## Testing Strategy

Store test data in `data/` directory:
- `data/filter_test_cases/` - Complex filter combinations
- `data/facet_validation/` - Expected facet results
- `data/trending_simulation/` - Data for trending algorithm testing
- `data/performance_filters/` - Filter performance benchmarks

### Filter Integration Tests
```python
class FilterIntegrationTests:
    """Test filter combinations and edge cases"""
    
    async def test_filter_combinations(self) -> TestReport:
        """Test various filter combinations"""
        
        test_cases = [
            # Basic filters
            {"sources": ["bbc.com", "cnn.com"]},
            {"countries": ["US", "UK"]},
            {"date_range": {"from": "2024-01-01", "to": "2024-01-31"}},
            
            # Complex combinations
            {
                "sources": ["reuters.com"], 
                "sentiment": {"min": 0.2},
                "entities": {"persons": ["Biden", "Trump"]}
            },
            
            # Edge cases
            {"date_range": {"from": "2030-01-01"}},  # Future date
            {"sentiment": {"min": 2.0}},  # Invalid sentiment range
            {"sources": ["nonexistent.com"]},  # Non-existent source
        ]
        
        results = []
        for test_case in test_cases:
            result = await self.execute_filter_test(test_case)
            results.append(result)
        
        return TestReport(results)
```

This filtering and faceting system provides comprehensive search refinement capabilities while maintaining high performance for real-time news search applications.