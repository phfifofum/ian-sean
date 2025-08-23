# Elasticsearch Indices

## Overview

Elasticsearch serves as the primary document storage and search engine for the KYC system, providing full-text search, document analysis, and real-time analytics capabilities. The system stores verification documents, communication records, investigation files, and audit logs with optimized search and retrieval performance.

## Index Architecture Strategy

### Index Organization Principles
**Time-Based Indices**: Transaction and communication data partitioned by time
**Entity-Based Indices**: Customer and case documents organized by entity type  
**Search-Optimized**: Field mapping optimized for agent query patterns
**Compliance-Ready**: Audit trails and regulatory reporting support

### Data Distribution Pattern
- **Document Storage**: Customer verification docs, investigation files, reports
- **Communication Records**: Email, SMS, WhatsApp message content and metadata
- **Search Analytics**: Full-text search across all document types
- **Audit Logs**: Complete system activity trails with search capabilities

## Core Index Definitions

### Customer Documents Index
```json
{
  "settings": {
    "number_of_shards": 2,
    "number_of_replicas": 1,
    "analysis": {
      "analyzer": {
        "kyc_text_analyzer": {
          "type": "custom",
          "tokenizer": "standard",
          "filter": [
            "lowercase",
            "stop",
            "kyc_synonyms"
          ]
        },
        "customer_name_analyzer": {
          "type": "custom", 
          "tokenizer": "keyword",
          "filter": ["lowercase", "trim"]
        }
      },
      "filter": {
        "kyc_synonyms": {
          "type": "synonym",
          "synonyms": [
            "ID,identification,identity document",
            "PEP,politically exposed person",
            "AML,anti money laundering",
            "CDD,customer due diligence"
          ]
        }
      }
    }
  },
  "mappings": {
    "properties": {
      "document_id": {
        "type": "keyword"
      },
      "customer_id": {
        "type": "keyword"
      },
      "customer_number": {
        "type": "keyword"
      },
      "customer_name": {
        "type": "text",
        "analyzer": "customer_name_analyzer",
        "fields": {
          "keyword": {
            "type": "keyword"
          }
        }
      },
      "document_type": {
        "type": "keyword"
      },
      "document_category": {
        "type": "keyword"
      },
      "verification_service": {
        "type": "keyword"
      },
      "verification_status": {
        "type": "keyword"
      },
      "document_content": {
        "type": "text",
        "analyzer": "kyc_text_analyzer"
      },
      "extracted_data": {
        "type": "object",
        "properties": {
          "document_number": {"type": "keyword"},
          "expiry_date": {"type": "date"},
          "issue_date": {"type": "date"},
          "issuing_country": {"type": "keyword"},
          "document_holder_name": {
            "type": "text",
            "analyzer": "customer_name_analyzer"
          }
        }
      },
      "onfido_data": {
        "type": "object",
        "properties": {
          "applicant_id": {"type": "keyword"},
          "check_id": {"type": "keyword"},
          "report_id": {"type": "keyword"},
          "result": {"type": "keyword"},
          "sub_result": {"type": "keyword"},
          "breakdown": {"type": "object"}
        }
      },
      "sumsub_data": {
        "type": "object", 
        "properties": {
          "applicant_id": {"type": "keyword"},
          "inspection_id": {"type": "keyword"},
          "review_result": {"type": "keyword"},
          "review_status": {"type": "keyword"},
          "rejection_labels": {"type": "keyword"}
        }
      },
      "risk_indicators": {
        "type": "keyword"
      },
      "compliance_flags": {
        "type": "keyword"
      },
      "processing_timestamp": {
        "type": "date"
      },
      "created_timestamp": {
        "type": "date"
      },
      "updated_timestamp": {
        "type": "date"
      }
    }
  }
}
```

### Communication Records Index
```json
{
  "settings": {
    "number_of_shards": 3,
    "number_of_replicas": 1,
    "analysis": {
      "analyzer": {
        "communication_analyzer": {
          "type": "custom",
          "tokenizer": "standard",
          "filter": [
            "lowercase",
            "stop",
            "asciifolding"
          ]
        }
      }
    }
  },
  "mappings": {
    "properties": {
      "communication_id": {
        "type": "keyword"
      },
      "customer_id": {
        "type": "keyword"
      },
      "case_id": {
        "type": "keyword"
      },
      "communication_type": {
        "type": "keyword"
      },
      "direction": {
        "type": "keyword"
      },
      "channel": {
        "type": "keyword"
      },
      "subject": {
        "type": "text",
        "analyzer": "communication_analyzer"
      },
      "content": {
        "type": "text",
        "analyzer": "communication_analyzer"
      },
      "sender": {
        "type": "keyword"
      },
      "recipient": {
        "type": "keyword"
      },
      "status": {
        "type": "keyword"
      },
      "priority": {
        "type": "keyword"
      },
      "template_used": {
        "type": "keyword"
      },
      "approval_status": {
        "type": "keyword"
      },
      "approved_by": {
        "type": "keyword"
      },
      "sent_timestamp": {
        "type": "date"
      },
      "delivered_timestamp": {
        "type": "date"
      },
      "read_timestamp": {
        "type": "date"
      },
      "response_required": {
        "type": "boolean"
      },
      "response_received": {
        "type": "boolean"
      },
      "language": {
        "type": "keyword"
      },
      "created_timestamp": {
        "type": "date"
      }
    }
  }
}
```

### Investigation Cases Index
```json
{
  "settings": {
    "number_of_shards": 2,
    "number_of_replicas": 1,
    "analysis": {
      "analyzer": {
        "investigation_analyzer": {
          "type": "custom",
          "tokenizer": "standard", 
          "filter": [
            "lowercase",
            "stop",
            "porter_stem"
          ]
        }
      }
    }
  },
  "mappings": {
    "properties": {
      "case_id": {
        "type": "keyword"
      },
      "case_number": {
        "type": "keyword"
      },
      "case_title": {
        "type": "text",
        "analyzer": "investigation_analyzer"
      },
      "case_description": {
        "type": "text",
        "analyzer": "investigation_analyzer"
      },
      "case_type": {
        "type": "keyword"
      },
      "case_category": {
        "type": "keyword"
      },
      "priority": {
        "type": "keyword"
      },
      "status": {
        "type": "keyword"
      },
      "customer_ids": {
        "type": "keyword"
      },
      "customer_names": {
        "type": "text",
        "analyzer": "customer_name_analyzer"
      },
      "assigned_to": {
        "type": "keyword"
      },
      "assigned_team": {
        "type": "keyword"
      },
      "investigation_summary": {
        "type": "text",
        "analyzer": "investigation_analyzer"
      },
      "evidence_summary": {
        "type": "text",
        "analyzer": "investigation_analyzer"
      },
      "suspicious_activity_indicators": {
        "type": "keyword"
      },
      "transaction_ids": {
        "type": "keyword"
      },
      "total_transaction_amount": {
        "type": "scaled_float",
        "scaling_factor": 100
      },
      "transaction_count": {
        "type": "integer"
      },
      "sar_required": {
        "type": "boolean"
      },
      "sar_submitted": {
        "type": "boolean"
      },
      "regulatory_deadline": {
        "type": "date"
      },
      "created_timestamp": {
        "type": "date"
      },
      "updated_timestamp": {
        "type": "date"
      },
      "closed_timestamp": {
        "type": "date"
      }
    }
  }
}
```

### Transaction Monitoring Alerts Index
```json
{
  "settings": {
    "number_of_shards": 3,
    "number_of_replicas": 1,
    "index.lifecycle.name": "alerts_policy",
    "index.lifecycle.rollover_alias": "alerts"
  },
  "mappings": {
    "properties": {
      "alert_id": {
        "type": "keyword"
      },
      "alert_reference": {
        "type": "keyword"  
      },
      "alert_type": {
        "type": "keyword"
      },
      "severity": {
        "type": "keyword"
      },
      "customer_id": {
        "type": "keyword"
      },
      "customer_name": {
        "type": "text",
        "analyzer": "customer_name_analyzer"
      },
      "customer_risk_score": {
        "type": "integer"
      },
      "transaction_id": {
        "type": "keyword"
      },
      "transaction_amount": {
        "type": "scaled_float",
        "scaling_factor": 100
      },
      "transaction_currency": {
        "type": "keyword"
      },
      "threshold_rule": {
        "type": "keyword"
      },
      "threshold_value": {
        "type": "scaled_float",
        "scaling_factor": 100
      },
      "actual_value": {
        "type": "scaled_float",
        "scaling_factor": 100
      },
      "alert_description": {
        "type": "text",
        "analyzer": "kyc_text_analyzer"
      },
      "risk_indicators": {
        "type": "keyword"
      },
      "status": {
        "type": "keyword"
      },
      "assigned_to": {
        "type": "keyword"
      },
      "false_positive": {
        "type": "boolean"
      },
      "investigation_case_id": {
        "type": "keyword"
      },
      "resolution_action": {
        "type": "keyword"
      },
      "created_timestamp": {
        "type": "date"
      },
      "resolved_timestamp": {
        "type": "date"
      }
    }
  }
}
```

### Audit Logs Index Template
```json
{
  "index_patterns": ["audit_logs-*"],
  "template": {
    "settings": {
      "number_of_shards": 1,
      "number_of_replicas": 1,
      "index.lifecycle.name": "audit_policy",
      "index.lifecycle.rollover_alias": "audit_logs"
    },
    "mappings": {
      "properties": {
        "log_id": {
          "type": "keyword"
        },
        "timestamp": {
          "type": "date"
        },
        "user_id": {
          "type": "keyword"
        },
        "user_type": {
          "type": "keyword"
        },
        "action": {
          "type": "keyword"
        },
        "resource_type": {
          "type": "keyword"
        },
        "resource_id": {
          "type": "keyword"
        },
        "operation": {
          "type": "keyword"
        },
        "result": {
          "type": "keyword"
        },
        "ip_address": {
          "type": "ip"
        },
        "user_agent": {
          "type": "text"
        },
        "session_id": {
          "type": "keyword"
        },
        "details": {
          "type": "object"
        },
        "before_values": {
          "type": "object"
        },
        "after_values": {
          "type": "object"
        },
        "compliance_flag": {
          "type": "boolean"
        }
      }
    }
  }
}
```

## Search Query Patterns for Agents

### Customer Document Search
```json
{
  "query": {
    "bool": {
      "must": [
        {"term": {"customer_id": "customer_uuid"}},
        {"terms": {"document_type": ["passport", "driving_license", "utility_bill"]}}
      ],
      "filter": [
        {"term": {"verification_status": "verified"}},
        {"range": {"created_timestamp": {"gte": "now-1y"}}}
      ]
    }
  },
  "sort": [
    {"processing_timestamp": {"order": "desc"}}
  ]
}
```

### Investigation Case Search
```json
{
  "query": {
    "bool": {
      "must": [
        {"multi_match": {
          "query": "suspicious transaction pattern",
          "fields": ["case_title^2", "case_description", "investigation_summary"]
        }}
      ],
      "filter": [
        {"terms": {"status": ["open", "investigating"]}},
        {"term": {"sar_required": true}},
        {"range": {"created_timestamp": {"gte": "now-30d"}}}
      ]
    }
  },
  "highlight": {
    "fields": {
      "case_description": {},
      "investigation_summary": {}
    }
  }
}
```

### Communication History Search
```json
{
  "query": {
    "bool": {
      "must": [
        {"term": {"customer_id": "customer_uuid"}}
      ],
      "should": [
        {"match": {"content": "document request"}},
        {"match": {"subject": "verification required"}}
      ]
    }
  },
  "sort": [
    {"sent_timestamp": {"order": "desc"}}
  ],
  "size": 50
}
```

### Alert Pattern Analysis
```json
{
  "query": {
    "bool": {
      "must": [
        {"term": {"alert_type": "threshold_breach"}},
        {"range": {"transaction_amount": {"gte": 10000}}}
      ],
      "filter": [
        {"term": {"status": "open"}},
        {"range": {"created_timestamp": {"gte": "now-7d"}}}
      ]
    }
  },
  "aggs": {
    "customers_by_risk": {
      "terms": {
        "field": "customer_risk_score",
        "size": 10
      }
    },
    "amounts_over_time": {
      "date_histogram": {
        "field": "created_timestamp",
        "calendar_interval": "day"
      },
      "aggs": {
        "total_amount": {
          "sum": {"field": "transaction_amount"}
        }
      }
    }
  }
}
```

## Index Lifecycle Management

### Rollover Policies
```json
{
  "policy": {
    "phases": {
      "hot": {
        "actions": {
          "rollover": {
            "max_size": "10GB",
            "max_age": "30d",
            "max_docs": 1000000
          },
          "set_priority": {
            "priority": 100
          }
        }
      },
      "warm": {
        "min_age": "7d",
        "actions": {
          "allocate": {
            "number_of_replicas": 0
          },
          "set_priority": {
            "priority": 50
          }
        }
      },
      "cold": {
        "min_age": "90d", 
        "actions": {
          "allocate": {
            "number_of_replicas": 0,
            "include": {},
            "exclude": {},
            "require": {
              "box_type": "cold"
            }
          },
          "set_priority": {
            "priority": 0
          }
        }
      },
      "delete": {
        "min_age": "2555d"
      }
    }
  }
}
```

### Snapshot and Restore Configuration
```json
{
  "type": "fs",
  "settings": {
    "location": "/backup/elasticsearch",
    "compress": true,
    "max_snapshot_bytes_per_sec": "40mb",
    "max_restore_bytes_per_sec": "40mb"
  }
}
```

## Performance Optimization

### Index Templates and Aliases
```json
{
  "index_templates": [
    {
      "name": "kyc_template",
      "index_patterns": ["customer_docs-*", "communications-*", "cases-*"],
      "template": {
        "settings": {
          "index.refresh_interval": "30s",
          "index.number_of_shards": 2,
          "index.number_of_replicas": 1,
          "index.max_result_window": 50000
        }
      }
    }
  ]
}
```

### Search Performance Tuning
```json
{
  "persistent": {
    "indices.queries.cache.size": "20%",
    "indices.fielddata.cache.size": "30%", 
    "indices.requests.cache.size": "5%"
  }
}
```

## Agent Integration Patterns

### Python Client Integration
```python
from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk, scan

class KYCElasticsearchService:
    def __init__(self, hosts, api_key=None):
        self.es = Elasticsearch(
            hosts=hosts,
            api_key=api_key,
            timeout=30,
            max_retries=3,
            retry_on_timeout=True
        )
    
    def search_customer_documents(self, customer_id, doc_types=None):
        """Search customer documents for agent analysis"""
        query = {
            "bool": {
                "must": [{"term": {"customer_id": customer_id}}],
                "filter": []
            }
        }
        
        if doc_types:
            query["bool"]["filter"].append({
                "terms": {"document_type": doc_types}
            })
            
        return self.es.search(
            index="customer_documents",
            body={"query": query},
            size=100
        )
    
    def index_verification_result(self, doc_data):
        """Index Onfido/Sumsub verification results"""
        return self.es.index(
            index="customer_documents",
            body=doc_data,
            refresh='wait_for'
        )
    
    def search_investigation_cases(self, search_terms, filters=None):
        """Full-text search across investigation cases"""
        query = {
            "bool": {
                "must": [
                    {"multi_match": {
                        "query": search_terms,
                        "fields": [
                            "case_title^3",
                            "case_description^2", 
                            "investigation_summary"
                        ],
                        "type": "best_fields"
                    }}
                ]
            }
        }
        
        if filters:
            query["bool"]["filter"] = filters
            
        return self.es.search(
            index="investigation_cases",
            body={
                "query": query,
                "highlight": {
                    "fields": {
                        "case_description": {},
                        "investigation_summary": {}
                    }
                }
            }
        )
```

### Agent Query Optimization
```python
class AgentQueryBuilder:
    @staticmethod
    def build_customer_context_query(customer_id):
        """Build comprehensive customer context query for agents"""
        return {
            "query": {
                "bool": {
                    "should": [
                        {
                            "has_child": {
                                "type": "document",
                                "query": {"term": {"customer_id": customer_id}}
                            }
                        },
                        {
                            "has_child": {
                                "type": "communication", 
                                "query": {"term": {"customer_id": customer_id}}
                            }
                        },
                        {
                            "has_child": {
                                "type": "case",
                                "query": {"term": {"customer_ids": customer_id}}
                            }
                        }
                    ]
                }
            },
            "aggs": {
                "document_types": {
                    "children": {"type": "document"},
                    "aggs": {
                        "types": {"terms": {"field": "document_type"}}
                    }
                },
                "recent_communications": {
                    "children": {"type": "communication"},
                    "aggs": {
                        "recent": {
                            "date_range": {
                                "field": "created_timestamp",
                                "ranges": [{"from": "now-30d"}]
                            }
                        }
                    }
                }
            }
        }
```

## Security and Compliance

### Role-Based Access Control
```json
{
  "roles": {
    "kyc_investigation_agent": {
      "indices": {
        "customer_documents": ["read"],
        "investigation_cases": ["read", "write"],
        "communications": ["read"], 
        "audit_logs": ["read"]
      },
      "applications": [],
      "run_as": []
    },
    "kyc_onboarding_agent": {
      "indices": {
        "customer_documents": ["read", "write"],
        "communications": ["read"],
        "audit_logs": ["write"]
      }
    },
    "kyc_supervisor": {
      "indices": {
        "*": ["all"]
      }
    }
  }
}
```

### Field-Level Security
```json
{
  "mappings": {
    "properties": {
      "customer_ssn": {
        "type": "keyword",
        "doc_values": false,
        "index": false
      },
      "customer_phone": {
        "type": "keyword",
        "fields": {
          "masked": {
            "type": "keyword",
            "value": "***-***-{last_4_digits}"
          }
        }
      }
    }
  }
}
```

### Audit Integration
```python
def log_search_activity(user_id, query, results_count):
    """Log all search activities for compliance"""
    audit_doc = {
        "timestamp": datetime.utcnow(),
        "user_id": user_id,
        "action": "search",
        "resource_type": "elasticsearch",
        "query_hash": hashlib.sha256(str(query).encode()).hexdigest(),
        "results_count": results_count,
        "compliance_flag": True
    }
    
    es.index(
        index=f"audit_logs-{datetime.now().strftime('%Y.%m')}",
        body=audit_doc
    )
```

## Monitoring and Alerting

### Index Health Monitoring
```json
{
  "trigger": {
    "schedule": {
      "interval": "5m"
    }
  },
  "input": {
    "http": {
      "request": {
        "host": "localhost",
        "port": 9200,
        "path": "/_cluster/health"
      }
    }
  },
  "condition": {
    "compare": {
      "payload.status": {
        "not_eq": "green"
      }
    }
  },
  "actions": {
    "send_alert": {
      "webhook": {
        "url": "https://alerts.company.com/elasticsearch",
        "body": "Elasticsearch cluster health is {{payload.status}}"
      }
    }
  }
}
```

### Query Performance Monitoring
```python
def monitor_slow_queries():
    """Monitor and alert on slow queries"""
    slow_query_threshold = 1000  # milliseconds
    
    query = {
        "query": {
            "bool": {
                "must": [
                    {"range": {"took": {"gte": slow_query_threshold}}},
                    {"range": {"@timestamp": {"gte": "now-5m"}}}
                ]
            }
        }
    }
    
    results = es.search(index="elasticsearch_slow_query_log", body=query)
    
    if results['hits']['total']['value'] > 0:
        send_performance_alert(results['hits']['hits'])
```

This comprehensive Elasticsearch configuration provides the search and document storage foundation needed for the KYC system's agent operations, compliance requirements, and performance optimization.