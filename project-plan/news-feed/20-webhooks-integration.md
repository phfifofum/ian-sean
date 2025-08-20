# Webhooks Integration System - Development Ready

## Multi-Role Expert Analysis Summary

**Product Owner Focus**: 3 webhook types → rapid notification testing → iterate
**CTO Focus**: Local HTTP posts → queue-based delivery → cloud webhook management
**Data Engineer Focus**: Graph RAG webhook triggers based on Neo4j relationships
**AI/ML Engineer Focus**: Claude Sonnet 4 for intelligent webhook content and filtering

## Overview
Development-ready webhook system starting with simple HTTP notifications, designed for rapid iteration and intelligent content filtering through LLM-first architecture.

## Webhook Architecture

### Core Webhook Service
```python
import asyncio
import aiohttp
import hashlib
import hmac
import json
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
import logging
from urllib.parse import urlparse

class WebhookEventType(Enum):
    ARTICLE_MATCHED = "article.matched"
    BREAKING_NEWS = "breaking_news"
    TRENDING_TOPIC = "trending_topic"
    SENTIMENT_ALERT = "sentiment_alert"
    SOURCE_UPDATE = "source_update"
    CLUSTER_FORMED = "cluster_formed"

@dataclass
class WebhookEndpoint:
    id: str
    url: str
    secret: str
    active: bool
    event_types: List[WebhookEventType]
    filters: Dict[str, Any]
    retry_config: 'RetryConfig'
    headers: Dict[str, str]
    timeout: int
    created_at: datetime
    last_success: Optional[datetime] = None
    last_failure: Optional[datetime] = None
    failure_count: int = 0

@dataclass
class RetryConfig:
    max_attempts: int = 3
    initial_delay: int = 1  # seconds
    max_delay: int = 300   # 5 minutes
    backoff_multiplier: float = 2.0
    retry_codes: List[int] = None  # HTTP codes to retry
    
    def __post_init__(self):
        if self.retry_codes is None:
            self.retry_codes = [429, 500, 502, 503, 504]

class WebhookManager:
    """Main webhook management service"""
    
    def __init__(self, database_manager, signature_secret: str):
        self.db = database_manager
        self.signature_secret = signature_secret
        self.delivery_queue = asyncio.Queue()
        self.workers = []
        self.logger = logging.getLogger(__name__)
        
    async def start_webhook_workers(self, num_workers: int = 5):
        """Start webhook delivery workers"""
        for i in range(num_workers):
            worker = asyncio.create_task(self._webhook_worker(f"worker-{i}"))
            self.workers.append(worker)
        
        self.logger.info(f"Started {num_workers} webhook workers")
    
    async def stop_webhook_workers(self):
        """Stop all webhook workers"""
        for worker in self.workers:
            worker.cancel()
        
        await asyncio.gather(*self.workers, return_exceptions=True)
        self.workers.clear()
    
    async def trigger_webhooks(self, event_type: WebhookEventType, payload: Dict[str, Any]):
        """Trigger webhooks for specific event type"""
        
        # Get active webhooks for this event type
        webhooks = await self.db.get_webhooks_for_event(event_type)
        
        for webhook in webhooks:
            # Check if payload matches webhook filters
            if self._matches_filters(payload, webhook.filters):
                
                # Create webhook delivery task
                delivery_task = WebhookDeliveryTask(
                    webhook_id=webhook.id,
                    event_type=event_type,
                    payload=payload,
                    endpoint=webhook,
                    created_at=datetime.utcnow()
                )
                
                # Add to delivery queue
                await self.delivery_queue.put(delivery_task)
                
                self.logger.info(f"Queued webhook delivery for {webhook.url} - {event_type.value}")
    
    async def _webhook_worker(self, worker_id: str):
        """Worker to process webhook deliveries"""
        
        self.logger.info(f"Webhook worker {worker_id} started")
        
        while True:
            try:
                # Get next delivery task
                task = await self.delivery_queue.get()
                
                # Process the webhook delivery
                await self._deliver_webhook(task)
                
                # Mark task as done
                self.delivery_queue.task_done()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Webhook worker {worker_id} error: {e}")
                await asyncio.sleep(1)
    
    async def _deliver_webhook(self, task: WebhookDeliveryTask):
        """Deliver individual webhook with retry logic"""
        
        webhook = task.endpoint
        attempt = 0
        
        while attempt <= webhook.retry_config.max_attempts:
            try:
                # Prepare webhook payload
                webhook_payload = self._prepare_webhook_payload(task)
                
                # Calculate signature
                signature = self._calculate_signature(webhook_payload, webhook.secret)
                
                # Prepare headers
                headers = {
                    'Content-Type': 'application/json',
                    'User-Agent': 'NewsCatcher-Webhooks/1.0',
                    'X-NewsCatcher-Signature': signature,
                    'X-NewsCatcher-Event': task.event_type.value,
                    'X-NewsCatcher-Delivery': task.delivery_id,
                    'X-NewsCatcher-Timestamp': str(int(task.created_at.timestamp())),
                    **webhook.headers
                }
                
                # Make HTTP request
                timeout = aiohttp.ClientTimeout(total=webhook.timeout)
                
                async with aiohttp.ClientSession(timeout=timeout) as session:
                    async with session.post(
                        webhook.url,
                        json=webhook_payload,
                        headers=headers
                    ) as response:
                        
                        if 200 <= response.status < 300:
                            # Success
                            await self._record_webhook_success(webhook.id, task)
                            self.logger.info(f"Webhook delivered successfully to {webhook.url}")
                            return
                        
                        elif response.status in webhook.retry_config.retry_codes:
                            # Retryable error
                            attempt += 1
                            if attempt <= webhook.retry_config.max_attempts:
                                delay = self._calculate_retry_delay(attempt, webhook.retry_config)
                                self.logger.warning(f"Webhook delivery failed (status {response.status}), retrying in {delay}s")
                                await asyncio.sleep(delay)
                                continue
                        
                        # Non-retryable error
                        await self._record_webhook_failure(webhook.id, task, f"HTTP {response.status}")
                        return
                        
            except asyncio.TimeoutError:
                attempt += 1
                if attempt <= webhook.retry_config.max_attempts:
                    delay = self._calculate_retry_delay(attempt, webhook.retry_config)
                    self.logger.warning(f"Webhook timeout, retrying in {delay}s")
                    await asyncio.sleep(delay)
                    continue
                else:
                    await self._record_webhook_failure(webhook.id, task, "Timeout")
                    return
                    
            except Exception as e:
                attempt += 1
                if attempt <= webhook.retry_config.max_attempts:
                    delay = self._calculate_retry_delay(attempt, webhook.retry_config)
                    self.logger.warning(f"Webhook delivery error: {e}, retrying in {delay}s")
                    await asyncio.sleep(delay)
                    continue
                else:
                    await self._record_webhook_failure(webhook.id, task, str(e))
                    return
        
        # All retries exhausted
        await self._record_webhook_failure(webhook.id, task, "Max retries exceeded")
    
    def _prepare_webhook_payload(self, task: WebhookDeliveryTask) -> Dict[str, Any]:
        """Prepare the webhook payload"""
        
        return {
            'event_type': task.event_type.value,
            'event_id': task.delivery_id,
            'timestamp': task.created_at.isoformat(),
            'data': task.payload,
            'webhook': {
                'id': task.webhook_id,
                'url': task.endpoint.url
            }
        }
    
    def _calculate_signature(self, payload: Dict[str, Any], secret: str) -> str:
        """Calculate HMAC-SHA256 signature for webhook security"""
        
        payload_json = json.dumps(payload, sort_keys=True, separators=(',', ':'))
        signature = hmac.new(
            secret.encode('utf-8'),
            payload_json.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        return f"sha256={signature}"
    
    def _calculate_retry_delay(self, attempt: int, config: RetryConfig) -> float:
        """Calculate delay for retry with exponential backoff"""
        
        delay = config.initial_delay * (config.backoff_multiplier ** (attempt - 1))
        # Add jitter (±25%)
        jitter = delay * 0.25 * (2 * random.random() - 1)
        
        return min(delay + jitter, config.max_delay)
    
    def _matches_filters(self, payload: Dict[str, Any], filters: Dict[str, Any]) -> bool:
        """Check if payload matches webhook filters"""
        
        if not filters:
            return True
        
        # Extract article data from payload
        article_data = payload.get('article', {})
        
        # Check language filter
        if 'languages' in filters:
            article_lang = article_data.get('language')
            if article_lang not in filters['languages']:
                return False
        
        # Check country filter
        if 'countries' in filters:
            article_country = article_data.get('country')
            if article_country not in filters['countries']:
                return False
        
        # Check source filter
        if 'sources' in filters:
            article_source = article_data.get('clean_url', '')
            source_domain = urlparse(article_source).netloc
            if source_domain not in filters['sources']:
                return False
        
        # Check sentiment filter
        if 'sentiment' in filters:
            article_sentiment = article_data.get('sentiment')
            if article_sentiment != filters['sentiment']:
                return False
        
        # Check keyword filter
        if 'keywords' in filters:
            title = article_data.get('title', '').lower()
            content = article_data.get('excerpt', '').lower()
            
            required_keywords = filters['keywords']
            for keyword in required_keywords:
                if keyword.lower() not in title and keyword.lower() not in content:
                    return False
        
        return True

@dataclass
class WebhookDeliveryTask:
    webhook_id: str
    event_type: WebhookEventType
    payload: Dict[str, Any]
    endpoint: WebhookEndpoint
    created_at: datetime
    delivery_id: str = None
    
    def __post_init__(self):
        if self.delivery_id is None:
            self.delivery_id = f"{self.webhook_id}_{int(self.created_at.timestamp())}_{hash(str(self.payload))}"
```

### Webhook Event Handlers
```python
class WebhookEventHandlers:
    """Handle different types of webhook events"""
    
    def __init__(self, webhook_manager: WebhookManager):
        self.webhook_manager = webhook_manager
        self.logger = logging.getLogger(__name__)
    
    async def handle_new_article(self, article: ProcessedArticle):
        """Handle new article and trigger relevant webhooks"""
        
        # Article matched webhook
        await self.webhook_manager.trigger_webhooks(
            WebhookEventType.ARTICLE_MATCHED,
            {
                'article': {
                    'id': article.id,
                    'title': article.title,
                    'link': article.link,
                    'published_date': article.published_date.isoformat() if article.published_date else None,
                    'author': article.author,
                    'clean_url': article.clean_url,
                    'excerpt': article.excerpt,
                    'summary': article.summary,
                    'language': article.language,
                    'country': article.country,
                    'sentiment': article.sentiment,
                    'sentiment_score': article.sentiment_score,
                    'entities': asdict(article.entities) if article.entities else None,
                    'classification': asdict(article.classification) if hasattr(article, 'classification') else None
                },
                'matched_queries': article.matched_queries if hasattr(article, 'matched_queries') else [],
                'processing_time_ms': article.processing_time_ms if hasattr(article, 'processing_time_ms') else 0
            }
        )
        
        # Check if this is breaking news
        if hasattr(article, 'is_breaking') and article.is_breaking:
            await self.handle_breaking_news(article)
    
    async def handle_breaking_news(self, article: ProcessedArticle):
        """Handle breaking news alerts"""
        
        await self.webhook_manager.trigger_webhooks(
            WebhookEventType.BREAKING_NEWS,
            {
                'article': {
                    'id': article.id,
                    'title': article.title,
                    'link': article.link,
                    'published_date': article.published_date.isoformat() if article.published_date else None,
                    'clean_url': article.clean_url,
                    'excerpt': article.excerpt,
                    'urgency_score': getattr(article, 'urgency_score', 0.0),
                    'impact_score': getattr(article, 'impact_score', 0.0)
                },
                'alert_type': 'breaking_news',
                'detected_at': datetime.utcnow().isoformat(),
                'confidence_score': getattr(article, 'breaking_confidence', 0.0)
            }
        )
    
    async def handle_trending_topic(self, trending_data: Dict[str, Any]):
        """Handle trending topic detection"""
        
        await self.webhook_manager.trigger_webhooks(
            WebhookEventType.TRENDING_TOPIC,
            {
                'topic': trending_data['topic'],
                'article_count': trending_data['article_count'],
                'growth_rate': trending_data['growth_rate'],
                'time_window': trending_data['time_window'],
                'representative_articles': trending_data.get('representative_articles', []),
                'sentiment_distribution': trending_data.get('sentiment_distribution', {}),
                'geographic_distribution': trending_data.get('geographic_distribution', {}),
                'detected_at': datetime.utcnow().isoformat()
            }
        )
    
    async def handle_sentiment_alert(self, sentiment_data: Dict[str, Any]):
        """Handle sentiment-based alerts"""
        
        await self.webhook_manager.trigger_webhooks(
            WebhookEventType.SENTIMENT_ALERT,
            {
                'query': sentiment_data['query'],
                'sentiment_type': sentiment_data['sentiment_type'],  # 'positive', 'negative', 'neutral'
                'sentiment_score': sentiment_data['sentiment_score'],
                'threshold_crossed': sentiment_data['threshold_crossed'],
                'article_count': sentiment_data['article_count'],
                'time_window': sentiment_data['time_window'],
                'sample_articles': sentiment_data.get('sample_articles', []),
                'previous_sentiment': sentiment_data.get('previous_sentiment'),
                'detected_at': datetime.utcnow().isoformat()
            }
        )
    
    async def handle_cluster_formation(self, cluster_data: Dict[str, Any]):
        """Handle new article cluster formation"""
        
        await self.webhook_manager.trigger_webhooks(
            WebhookEventType.CLUSTER_FORMED,
            {
                'cluster_id': cluster_data['cluster_id'],
                'article_count': cluster_data['article_count'],
                'representative_article': cluster_data['representative_article'],
                'cluster_themes': cluster_data['themes'],
                'coherence_score': cluster_data['coherence_score'],
                'geographic_focus': cluster_data.get('geographic_focus'),
                'time_span': cluster_data['time_span'],
                'formation_speed': cluster_data.get('formation_speed'),  # How quickly cluster formed
                'detected_at': datetime.utcnow().isoformat()
            }
        )
```

### Webhook Configuration API
```python
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel, HttpUrl, validator
from typing import Optional, List, Dict, Any

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

class CreateWebhookRequest(BaseModel):
    url: HttpUrl
    event_types: List[WebhookEventType]
    filters: Optional[Dict[str, Any]] = {}
    headers: Optional[Dict[str, str]] = {}
    timeout: Optional[int] = 30
    retry_config: Optional[RetryConfig] = None
    
    @validator('url')
    def validate_url(cls, v):
        parsed = urlparse(str(v))
        if parsed.scheme not in ['http', 'https']:
            raise ValueError('URL must use HTTP or HTTPS')
        return v
    
    @validator('event_types')
    def validate_event_types(cls, v):
        if not v:
            raise ValueError('At least one event type is required')
        return v

class UpdateWebhookRequest(BaseModel):
    url: Optional[HttpUrl] = None
    event_types: Optional[List[WebhookEventType]] = None
    filters: Optional[Dict[str, Any]] = None
    headers: Optional[Dict[str, str]] = None
    timeout: Optional[int] = None
    active: Optional[bool] = None
    retry_config: Optional[RetryConfig] = None

class WebhookResponse(BaseModel):
    id: str
    url: str
    active: bool
    event_types: List[WebhookEventType]
    filters: Dict[str, Any]
    headers: Dict[str, str]
    timeout: int
    retry_config: RetryConfig
    created_at: datetime
    last_success: Optional[datetime]
    last_failure: Optional[datetime]
    failure_count: int
    success_count: int

@router.post("/", response_model=WebhookResponse)
async def create_webhook(
    request: CreateWebhookRequest,
    user_id: str = Depends(get_current_user_id),
    webhook_service: WebhookService = Depends(get_webhook_service)
):
    """Create a new webhook endpoint"""
    
    # Validate webhook URL accessibility
    await webhook_service.validate_webhook_url(str(request.url))
    
    # Generate secret for signature verification
    secret = webhook_service.generate_webhook_secret()
    
    # Create webhook
    webhook = WebhookEndpoint(
        id=f"webhook_{int(time.time())}_{hash(str(request.url))}",
        url=str(request.url),
        secret=secret,
        active=True,
        event_types=request.event_types,
        filters=request.filters or {},
        retry_config=request.retry_config or RetryConfig(),
        headers=request.headers or {},
        timeout=request.timeout or 30,
        created_at=datetime.utcnow()
    )
    
    # Save to database
    await webhook_service.create_webhook(user_id, webhook)
    
    # Test webhook with sample payload
    await webhook_service.test_webhook(webhook.id)
    
    return WebhookResponse(
        id=webhook.id,
        url=webhook.url,
        active=webhook.active,
        event_types=webhook.event_types,
        filters=webhook.filters,
        headers=webhook.headers,
        timeout=webhook.timeout,
        retry_config=webhook.retry_config,
        created_at=webhook.created_at,
        last_success=webhook.last_success,
        last_failure=webhook.last_failure,
        failure_count=webhook.failure_count,
        success_count=0
    )

@router.get("/", response_model=List[WebhookResponse])
async def list_webhooks(
    user_id: str = Depends(get_current_user_id),
    webhook_service: WebhookService = Depends(get_webhook_service)
):
    """List all webhooks for the user"""
    
    webhooks = await webhook_service.get_user_webhooks(user_id)
    
    webhook_responses = []
    for webhook in webhooks:
        stats = await webhook_service.get_webhook_statistics(webhook.id)
        
        webhook_responses.append(WebhookResponse(
            id=webhook.id,
            url=webhook.url,
            active=webhook.active,
            event_types=webhook.event_types,
            filters=webhook.filters,
            headers=webhook.headers,
            timeout=webhook.timeout,
            retry_config=webhook.retry_config,
            created_at=webhook.created_at,
            last_success=webhook.last_success,
            last_failure=webhook.last_failure,
            failure_count=webhook.failure_count,
            success_count=stats.success_count
        ))
    
    return webhook_responses

@router.put("/{webhook_id}", response_model=WebhookResponse)
async def update_webhook(
    webhook_id: str,
    request: UpdateWebhookRequest,
    user_id: str = Depends(get_current_user_id),
    webhook_service: WebhookService = Depends(get_webhook_service)
):
    """Update webhook configuration"""
    
    # Verify ownership
    webhook = await webhook_service.get_webhook(webhook_id, user_id)
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    # Validate new URL if provided
    if request.url:
        await webhook_service.validate_webhook_url(str(request.url))
    
    # Update webhook
    updated_webhook = await webhook_service.update_webhook(webhook_id, request.dict(exclude_unset=True))
    
    return WebhookResponse.from_webhook(updated_webhook)

@router.delete("/{webhook_id}")
async def delete_webhook(
    webhook_id: str,
    user_id: str = Depends(get_current_user_id),
    webhook_service: WebhookService = Depends(get_webhook_service)
):
    """Delete a webhook"""
    
    success = await webhook_service.delete_webhook(webhook_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    return {"message": "Webhook deleted successfully"}

@router.post("/{webhook_id}/test")
async def test_webhook(
    webhook_id: str,
    background_tasks: BackgroundTasks,
    user_id: str = Depends(get_current_user_id),
    webhook_service: WebhookService = Depends(get_webhook_service)
):
    """Test webhook with sample payload"""
    
    webhook = await webhook_service.get_webhook(webhook_id, user_id)
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    # Add test task to background
    background_tasks.add_task(webhook_service.test_webhook, webhook_id)
    
    return {"message": "Test webhook delivery initiated"}

@router.get("/{webhook_id}/logs")
async def get_webhook_logs(
    webhook_id: str,
    limit: int = 100,
    offset: int = 0,
    user_id: str = Depends(get_current_user_id),
    webhook_service: WebhookService = Depends(get_webhook_service)
):
    """Get webhook delivery logs"""
    
    webhook = await webhook_service.get_webhook(webhook_id, user_id)
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    logs = await webhook_service.get_webhook_logs(webhook_id, limit, offset)
    
    return {
        'webhook_id': webhook_id,
        'logs': logs,
        'total_count': await webhook_service.get_webhook_log_count(webhook_id)
    }

@router.get("/{webhook_id}/stats")
async def get_webhook_statistics(
    webhook_id: str,
    time_range: str = "7d",
    user_id: str = Depends(get_current_user_id),
    webhook_service: WebhookService = Depends(get_webhook_service)
):
    """Get webhook delivery statistics"""
    
    webhook = await webhook_service.get_webhook(webhook_id, user_id)
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    stats = await webhook_service.get_detailed_webhook_statistics(webhook_id, time_range)
    
    return stats
```

### Webhook Security and Validation
```python
class WebhookSecurity:
    """Handle webhook security and validation"""
    
    @staticmethod
    def generate_secret() -> str:
        """Generate cryptographically secure webhook secret"""
        import secrets
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def verify_signature(payload: str, signature: str, secret: str) -> bool:
        """Verify webhook signature"""
        
        if not signature.startswith('sha256='):
            return False
        
        expected_signature = hmac.new(
            secret.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        provided_signature = signature[7:]  # Remove 'sha256=' prefix
        
        return hmac.compare_digest(expected_signature, provided_signature)
    
    @staticmethod
    async def validate_webhook_url(url: str) -> bool:
        """Validate that webhook URL is accessible and safe"""
        
        parsed_url = urlparse(url)
        
        # Security checks
        if parsed_url.scheme not in ['http', 'https']:
            raise ValueError("Webhook URL must use HTTP or HTTPS")
        
        if parsed_url.hostname in ['localhost', '127.0.0.1', '0.0.0.0']:
            raise ValueError("Webhook URL cannot point to localhost")
        
        # Check if URL is accessible
        try:
            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.head(url) as response:
                    if response.status >= 400:
                        raise ValueError(f"Webhook URL returned status {response.status}")
            
            return True
            
        except aiohttp.ClientError as e:
            raise ValueError(f"Webhook URL is not accessible: {e}")

class WebhookFilter:
    """Advanced filtering for webhook triggers"""
    
    @staticmethod
    def create_language_filter(languages: List[str]) -> Dict[str, Any]:
        """Create language-based filter"""
        return {'languages': languages}
    
    @staticmethod
    def create_country_filter(countries: List[str]) -> Dict[str, Any]:
        """Create country-based filter"""
        return {'countries': countries}
    
    @staticmethod
    def create_source_filter(sources: List[str]) -> Dict[str, Any]:
        """Create source-based filter"""
        return {'sources': sources}
    
    @staticmethod
    def create_keyword_filter(keywords: List[str], match_all: bool = True) -> Dict[str, Any]:
        """Create keyword-based filter"""
        return {
            'keywords': keywords,
            'keyword_match_type': 'all' if match_all else 'any'
        }
    
    @staticmethod
    def create_sentiment_filter(sentiment: str, threshold: Optional[float] = None) -> Dict[str, Any]:
        """Create sentiment-based filter"""
        filter_dict = {'sentiment': sentiment}
        if threshold is not None:
            filter_dict['sentiment_threshold'] = threshold
        return filter_dict
    
    @staticmethod
    def create_composite_filter(**filter_kwargs) -> Dict[str, Any]:
        """Create composite filter combining multiple criteria"""
        return {k: v for k, v in filter_kwargs.items() if v is not None}
```

### Webhook Dashboard and Monitoring
```python
class WebhookDashboard:
    """Dashboard for webhook monitoring and management"""
    
    def __init__(self, webhook_service: WebhookService):
        self.webhook_service = webhook_service
    
    async def get_dashboard_data(self, user_id: str, time_range: str = "24h") -> Dict[str, Any]:
        """Get comprehensive dashboard data"""
        
        # Get all user webhooks
        webhooks = await self.webhook_service.get_user_webhooks(user_id)
        
        # Calculate overall statistics
        total_webhooks = len(webhooks)
        active_webhooks = len([w for w in webhooks if w.active])
        
        # Get delivery statistics
        delivery_stats = await self._calculate_delivery_statistics(webhooks, time_range)
        
        # Get recent activity
        recent_deliveries = await self._get_recent_deliveries(webhooks, limit=50)
        
        # Get webhook health status
        webhook_health = await self._assess_webhook_health(webhooks)
        
        # Get event type distribution
        event_distribution = await self._get_event_type_distribution(webhooks, time_range)
        
        return {
            'summary': {
                'total_webhooks': total_webhooks,
                'active_webhooks': active_webhooks,
                'inactive_webhooks': total_webhooks - active_webhooks,
                'total_deliveries': delivery_stats['total_deliveries'],
                'successful_deliveries': delivery_stats['successful_deliveries'],
                'failed_deliveries': delivery_stats['failed_deliveries'],
                'success_rate': delivery_stats['success_rate'],
                'average_response_time': delivery_stats['average_response_time']
            },
            'webhook_health': webhook_health,
            'event_distribution': event_distribution,
            'recent_deliveries': recent_deliveries,
            'performance_metrics': await self._get_performance_metrics(webhooks, time_range)
        }
    
    async def _calculate_delivery_statistics(self, webhooks: List[WebhookEndpoint], 
                                           time_range: str) -> Dict[str, Any]:
        """Calculate delivery statistics for time range"""
        
        stats = {
            'total_deliveries': 0,
            'successful_deliveries': 0,
            'failed_deliveries': 0,
            'success_rate': 0.0,
            'average_response_time': 0.0
        }
        
        total_response_time = 0
        response_time_count = 0
        
        for webhook in webhooks:
            webhook_stats = await self.webhook_service.get_webhook_statistics(
                webhook.id, time_range
            )
            
            stats['total_deliveries'] += webhook_stats.total_deliveries
            stats['successful_deliveries'] += webhook_stats.successful_deliveries
            stats['failed_deliveries'] += webhook_stats.failed_deliveries
            
            if webhook_stats.average_response_time > 0:
                total_response_time += webhook_stats.average_response_time
                response_time_count += 1
        
        if stats['total_deliveries'] > 0:
            stats['success_rate'] = stats['successful_deliveries'] / stats['total_deliveries']
        
        if response_time_count > 0:
            stats['average_response_time'] = total_response_time / response_time_count
        
        return stats
    
    async def _assess_webhook_health(self, webhooks: List[WebhookEndpoint]) -> List[Dict[str, Any]]:
        """Assess health status of each webhook"""
        
        health_assessments = []
        
        for webhook in webhooks:
            # Calculate health score based on recent performance
            recent_stats = await self.webhook_service.get_webhook_statistics(webhook.id, "24h")
            
            health_score = 1.0
            health_issues = []
            
            # Check success rate
            if recent_stats.total_deliveries > 0:
                success_rate = recent_stats.successful_deliveries / recent_stats.total_deliveries
                if success_rate < 0.9:
                    health_score *= success_rate
                    health_issues.append(f"Low success rate: {success_rate:.2%}")
            
            # Check response time
            if recent_stats.average_response_time > 10000:  # 10 seconds
                health_score *= 0.8
                health_issues.append(f"Slow response time: {recent_stats.average_response_time/1000:.1f}s")
            
            # Check consecutive failures
            if webhook.failure_count > 5:
                health_score *= 0.5
                health_issues.append(f"High failure count: {webhook.failure_count}")
            
            # Check last successful delivery
            if webhook.last_success:
                hours_since_success = (datetime.utcnow() - webhook.last_success).total_seconds() / 3600
                if hours_since_success > 24:
                    health_score *= 0.7
                    health_issues.append(f"No success in {hours_since_success:.1f} hours")
            
            # Determine health status
            if health_score >= 0.9:
                status = "healthy"
            elif health_score >= 0.7:
                status = "warning"
            else:
                status = "critical"
            
            health_assessments.append({
                'webhook_id': webhook.id,
                'url': webhook.url,
                'status': status,
                'health_score': health_score,
                'issues': health_issues,
                'recommendations': self._generate_health_recommendations(webhook, health_issues)
            })
        
        return health_assessments
    
    def _generate_health_recommendations(self, webhook: WebhookEndpoint, 
                                       issues: List[str]) -> List[str]:
        """Generate recommendations for improving webhook health"""
        
        recommendations = []
        
        if any('success rate' in issue for issue in issues):
            recommendations.append("Check webhook endpoint implementation for proper status codes")
            recommendations.append("Verify webhook URL is accessible and responding correctly")
        
        if any('response time' in issue for issue in issues):
            recommendations.append("Optimize webhook endpoint performance")
            recommendations.append("Consider increasing timeout value")
        
        if any('failure count' in issue for issue in issues):
            recommendations.append("Investigate webhook endpoint logs")
            recommendations.append("Consider adjusting retry configuration")
        
        if any('No success' in issue for issue in issues):
            recommendations.append("Verify webhook endpoint is still active")
            recommendations.append("Test webhook connectivity")
        
        return recommendations

@router.get("/{webhook_id}/test")
async def test_webhook_endpoint(
    webhook_id: str,
    background_tasks: BackgroundTasks,
    user_id: str = Depends(get_current_user_id),
    webhook_service: WebhookService = Depends(get_webhook_service)
):
    """Test webhook with sample payload"""
    
    webhook = await webhook_service.get_webhook(webhook_id, user_id)
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    # Create test payload
    test_payload = {
        'event_type': 'test',
        'timestamp': datetime.utcnow().isoformat(),
        'data': {
            'message': 'This is a test webhook delivery',
            'webhook_id': webhook_id,
            'test_id': f"test_{int(time.time())}"
        }
    }
    
    # Queue test delivery
    background_tasks.add_task(
        webhook_service.send_test_webhook,
        webhook_id,
        test_payload
    )
    
    return {"message": "Test webhook delivery initiated"}
```

### Webhook Analytics and Insights
```python
class WebhookAnalytics:
    """Analytics and insights for webhook performance"""
    
    def __init__(self, database_manager):
        self.db = database_manager
    
    async def generate_webhook_report(self, webhook_id: str, 
                                    time_range: str = "30d") -> Dict[str, Any]:
        """Generate comprehensive webhook performance report"""
        
        # Get webhook details
        webhook = await self.db.get_webhook(webhook_id)
        if not webhook:
            raise ValueError("Webhook not found")
        
        # Get delivery logs
        logs = await self.db.get_webhook_logs(webhook_id, time_range)
        
        # Calculate performance metrics
        performance_metrics = self._calculate_performance_metrics(logs)
        
        # Analyze delivery patterns
        delivery_patterns = self._analyze_delivery_patterns(logs)
        
        # Identify common failure reasons
        failure_analysis = self._analyze_failures(logs)
        
        # Generate recommendations
        recommendations = self._generate_performance_recommendations(
            performance_metrics, delivery_patterns, failure_analysis
        )
        
        return {
            'webhook_id': webhook_id,
            'webhook_url': webhook.url,
            'report_period': time_range,
            'generated_at': datetime.utcnow().isoformat(),
            'performance_metrics': performance_metrics,
            'delivery_patterns': delivery_patterns,
            'failure_analysis': failure_analysis,
            'recommendations': recommendations,
            'event_type_breakdown': self._analyze_event_types(logs),
            'response_time_distribution': self._analyze_response_times(logs)
        }
    
    def _calculate_performance_metrics(self, logs: List[WebhookDeliveryLog]) -> Dict[str, Any]:
        """Calculate key performance metrics"""
        
        if not logs:
            return {
                'total_deliveries': 0,
                'success_rate': 0.0,
                'average_response_time': 0.0,
                'p95_response_time': 0.0,
                'p99_response_time': 0.0
            }
        
        successful_logs = [log for log in logs if log.success]
        response_times = [log.response_time_ms for log in successful_logs if log.response_time_ms]
        
        metrics = {
            'total_deliveries': len(logs),
            'successful_deliveries': len(successful_logs),
            'failed_deliveries': len(logs) - len(successful_logs),
            'success_rate': len(successful_logs) / len(logs),
            'average_response_time': sum(response_times) / len(response_times) if response_times else 0
        }
        
        # Calculate percentiles
        if response_times:
            sorted_times = sorted(response_times)
            metrics['p95_response_time'] = sorted_times[int(len(sorted_times) * 0.95)]
            metrics['p99_response_time'] = sorted_times[int(len(sorted_times) * 0.99)]
        else:
            metrics['p95_response_time'] = 0
            metrics['p99_response_time'] = 0
        
        return metrics
    
    def _analyze_delivery_patterns(self, logs: List[WebhookDeliveryLog]) -> Dict[str, Any]:
        """Analyze delivery timing patterns"""
        
        if not logs:
            return {}
        
        # Group by hour of day
        hourly_distribution = {}
        for log in logs:
            hour = log.created_at.hour
            hourly_distribution[hour] = hourly_distribution.get(hour, 0) + 1
        
        # Group by day of week
        daily_distribution = {}
        for log in logs:
            day = log.created_at.strftime('%A')
            daily_distribution[day] = daily_distribution.get(day, 0) + 1
        
        # Calculate peak delivery times
        peak_hour = max(hourly_distribution.items(), key=lambda x: x[1])[0] if hourly_distribution else None
        peak_day = max(daily_distribution.items(), key=lambda x: x[1])[0] if daily_distribution else None
        
        return {
            'hourly_distribution': hourly_distribution,
            'daily_distribution': daily_distribution,
            'peak_delivery_hour': peak_hour,
            'peak_delivery_day': peak_day,
            'delivery_frequency': len(logs) / 24 if logs else 0  # Deliveries per hour
        }
    
    def _analyze_failures(self, logs: List[WebhookDeliveryLog]) -> Dict[str, Any]:
        """Analyze webhook delivery failures"""
        
        failed_logs = [log for log in logs if not log.success]
        
        if not failed_logs:
            return {
                'total_failures': 0,
                'common_failure_reasons': [],
                'failure_rate_by_time': {},
                'consecutive_failures': 0
            }
        
        # Count failure reasons
        failure_reasons = {}
        for log in failed_logs:
            reason = log.error_message or "Unknown error"
            failure_reasons[reason] = failure_reasons.get(reason, 0) + 1
        
        # Sort by frequency
        common_failures = sorted(failure_reasons.items(), key=lambda x: x[1], reverse=True)
        
        # Calculate consecutive failures from end
        consecutive_failures = 0
        for log in reversed(logs):
            if not log.success:
                consecutive_failures += 1
            else:
                break
        
        return {
            'total_failures': len(failed_logs),
            'failure_rate': len(failed_logs) / len(logs),
            'common_failure_reasons': common_failures[:5],
            'consecutive_failures': consecutive_failures,
            'first_failure_date': failed_logs[0].created_at.isoformat() if failed_logs else None,
            'last_failure_date': failed_logs[-1].created_at.isoformat() if failed_logs else None
        }
```

### Real-Time Webhook Testing
```python
class WebhookTester:
    """Test webhook endpoints in real-time"""
    
    def __init__(self, webhook_manager: WebhookManager):
        self.webhook_manager = webhook_manager
        self.logger = logging.getLogger(__name__)
    
    async def test_webhook_endpoint(self, webhook_id: str) -> WebhookTestResult:
        """Test webhook endpoint with sample payloads"""
        
        webhook = await self.webhook_manager.get_webhook(webhook_id)
        if not webhook:
            raise ValueError("Webhook not found")
        
        test_results = []
        
        # Test each supported event type
        for event_type in webhook.event_types:
            test_payload = self._generate_test_payload(event_type)
            
            start_time = time.time()
            
            try:
                # Attempt delivery
                success = await self._test_single_delivery(webhook, event_type, test_payload)
                response_time = (time.time() - start_time) * 1000  # Convert to ms
                
                test_results.append(WebhookEventTestResult(
                    event_type=event_type,
                    success=success,
                    response_time_ms=response_time,
                    error_message=None
                ))
                
            except Exception as e:
                response_time = (time.time() - start_time) * 1000
                
                test_results.append(WebhookEventTestResult(
                    event_type=event_type,
                    success=False,
                    response_time_ms=response_time,
                    error_message=str(e)
                ))
        
        # Calculate overall test result
        successful_tests = len([r for r in test_results if r.success])
        overall_success = successful_tests == len(test_results)
        average_response_time = sum(r.response_time_ms for r in test_results) / len(test_results)
        
        return WebhookTestResult(
            webhook_id=webhook_id,
            webhook_url=webhook.url,
            overall_success=overall_success,
            tests_passed=successful_tests,
            total_tests=len(test_results),
            average_response_time=average_response_time,
            individual_results=test_results,
            tested_at=datetime.utcnow()
        )
    
    def _generate_test_payload(self, event_type: WebhookEventType) -> Dict[str, Any]:
        """Generate appropriate test payload for event type"""
        
        base_timestamp = datetime.utcnow().isoformat()
        
        if event_type == WebhookEventType.ARTICLE_MATCHED:
            return {
                'article': {
                    'id': 'test_article_123',
                    'title': 'Test Article for Webhook Validation',
                    'link': 'https://example.com/test-article',
                    'published_date': base_timestamp,
                    'author': 'Test Author',
                    'clean_url': 'example.com',
                    'excerpt': 'This is a test article excerpt for webhook testing.',
                    'language': 'en',
                    'country': 'US',
                    'sentiment': 'neutral',
                    'sentiment_score': 0.0
                },
                'matched_queries': ['test query'],
                'processing_time_ms': 150
            }
        
        elif event_type == WebhookEventType.BREAKING_NEWS:
            return {
                'article': {
                    'id': 'breaking_test_456',
                    'title': 'TEST: Breaking News Alert',
                    'link': 'https://example.com/breaking-test',
                    'published_date': base_timestamp,
                    'clean_url': 'example.com',
                    'excerpt': 'This is a test breaking news alert.',
                    'urgency_score': 0.95,
                    'impact_score': 0.85
                },
                'alert_type': 'breaking_news',
                'detected_at': base_timestamp,
                'confidence_score': 0.92
            }
        
        elif event_type == WebhookEventType.TRENDING_TOPIC:
            return {
                'topic': 'test trending topic',
                'article_count': 25,
                'growth_rate': 2.5,
                'time_window': '1h',
                'representative_articles': [
                    {
                        'title': 'Test Trending Article 1',
                        'link': 'https://example.com/trending-1'
                    }
                ],
                'sentiment_distribution': {
                    'positive': 10,
                    'negative': 5,
                    'neutral': 10
                },
                'detected_at': base_timestamp
            }
        
        # Add more event types as needed
        return {'test': True, 'event_type': event_type.value, 'timestamp': base_timestamp}
    
    async def _test_single_delivery(self, webhook: WebhookEndpoint, 
                                  event_type: WebhookEventType, 
                                  test_payload: Dict[str, Any]) -> bool:
        """Test single webhook delivery"""
        
        # Create test delivery task
        task = WebhookDeliveryTask(
            webhook_id=webhook.id,
            event_type=event_type,
            payload=test_payload,
            endpoint=webhook,
            created_at=datetime.utcnow()
        )
        
        # Prepare payload
        webhook_payload = {
            'event_type': event_type.value,
            'event_id': f"test_{task.delivery_id}",
            'timestamp': task.created_at.isoformat(),
            'data': test_payload,
            'webhook': {
                'id': webhook.id,
                'url': webhook.url
            },
            'is_test': True
        }
        
        # Calculate signature
        signature = self.webhook_manager._calculate_signature(webhook_payload, webhook.secret)
        
        # Prepare headers
        headers = {
            'Content-Type': 'application/json',
            'User-Agent': 'NewsCatcher-Webhooks-Test/1.0',
            'X-NewsCatcher-Signature': signature,
            'X-NewsCatcher-Event': event_type.value,
            'X-NewsCatcher-Delivery': task.delivery_id,
            'X-NewsCatcher-Timestamp': str(int(task.created_at.timestamp())),
            'X-NewsCatcher-Test': 'true',
            **webhook.headers
        }
        
        # Make test request
        timeout = aiohttp.ClientTimeout(total=webhook.timeout)
        
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                webhook.url,
                json=webhook_payload,
                headers=headers
            ) as response:
                
                return 200 <= response.status < 300

@dataclass
class WebhookTestResult:
    webhook_id: str
    webhook_url: str
    overall_success: bool
    tests_passed: int
    total_tests: int
    average_response_time: float
    individual_results: List['WebhookEventTestResult']
    tested_at: datetime

@dataclass
class WebhookEventTestResult:
    event_type: WebhookEventType
    success: bool
    response_time_ms: float
    error_message: Optional[str]
```

## Research Requirements

**Webhook Best Practices:**
- Study webhook security patterns and signature verification methods
- Research optimal retry strategies and backoff algorithms
- Investigate webhook reliability patterns in production systems
- Study webhook payload design and versioning strategies

**Real-Time Delivery:**
- Research high-throughput webhook delivery architectures
- Study event-driven architectures for news distribution
- Investigate message queue patterns for webhook reliability
- Research webhook delivery monitoring and alerting systems

**Security and Compliance:**
- Study webhook signature verification best practices
- Research rate limiting for webhook endpoints
- Investigate webhook URL validation and security checks
- Study GDPR compliance for webhook data delivery

**Performance and Scalability:**
- Research distributed webhook delivery systems
- Study webhook batching strategies for high-volume scenarios
- Investigate webhook delivery optimization techniques
- Research webhook endpoint load balancing patterns

## Testing Data Requirements

Store in `data/` directory:
- `data/webhook_tests/` - Webhook test scenarios and mock endpoints
- `data/webhook_payloads/` - Sample webhook payloads for different events
- `data/webhook_failures/` - Common failure scenarios and responses
- `data/webhook_performance/` - Performance testing data and benchmarks

### Webhook Testing Framework
```python
import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from aiohttp.test_utils import make_mocked_request

class TestWebhookSystem:
    """Comprehensive webhook system test suite"""
    
    @pytest.fixture
    def webhook_manager(self):
        mock_db = AsyncMock()
        return WebhookManager(mock_db, signature_secret="test_secret")
    
    @pytest.fixture
    def sample_webhook(self):
        return WebhookEndpoint(
            id="test_webhook_123",
            url="https://example.com/webhook",
            secret="test_secret_key",
            active=True,
            event_types=[WebhookEventType.ARTICLE_MATCHED],
            filters={'languages': ['en']},
            retry_config=RetryConfig(max_attempts=3),
            headers={},
            timeout=30,
            created_at=datetime.utcnow()
        )
    
    @pytest.mark.asyncio
    async def test_webhook_delivery_success(self, webhook_manager, sample_webhook):
        """Test successful webhook delivery"""
        
        # Mock successful HTTP response
        with patch('aiohttp.ClientSession.post') as mock_post:
            mock_response = Mock()
            mock_response.status = 200
            mock_post.return_value.__aenter__.return_value = mock_response
            
            task = WebhookDeliveryTask(
                webhook_id=sample_webhook.id,
                event_type=WebhookEventType.ARTICLE_MATCHED,
                payload={'test': 'data'},
                endpoint=sample_webhook,
                created_at=datetime.utcnow()
            )
            
            await webhook_manager._deliver_webhook(task)
            
            # Verify request was made
            mock_post.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_webhook_retry_logic(self, webhook_manager, sample_webhook):
        """Test webhook retry mechanism"""
        
        # Mock failing then successful HTTP response
        with patch('aiohttp.ClientSession.post') as mock_post:
            # First call fails, second succeeds
            mock_responses = [
                Mock(status=500),  # Server error - should retry
                Mock(status=200)   # Success
            ]
            
            mock_post.return_value.__aenter__.side_effect = mock_responses
            
            task = WebhookDeliveryTask(
                webhook_id=sample_webhook.id,
                event_type=WebhookEventType.ARTICLE_MATCHED,
                payload={'test': 'data'},
                endpoint=sample_webhook,
                created_at=datetime.utcnow()
            )
            
            await webhook_manager._deliver_webhook(task)
            
            # Verify retry occurred
            assert mock_post.call_count == 2
    
    @pytest.mark.asyncio
    async def test_signature_verification(self, webhook_manager):
        """Test webhook signature generation and verification"""
        
        payload = {'test': 'data', 'timestamp': '2023-01-01T10:00:00Z'}
        secret = 'test_secret_key'
        
        signature = webhook_manager._calculate_signature(payload, secret)
        
        # Verify signature format
        assert signature.startswith('sha256=')
        assert len(signature) == 71  # sha256= + 64 hex chars
        
        # Verify signature is deterministic
        signature2 = webhook_manager._calculate_signature(payload, secret)
        assert signature == signature2
    
    def test_filter_matching(self, webhook_manager):
        """Test webhook filter matching logic"""
        
        # Test language filter
        payload = {
            'article': {
                'language': 'en',
                'country': 'US',
                'sentiment': 'positive'
            }
        }
        
        # Should match language filter
        filters = {'languages': ['en', 'es']}
        assert webhook_manager._matches_filters(payload, filters) == True
        
        # Should not match language filter
        filters = {'languages': ['fr', 'de']}
        assert webhook_manager._matches_filters(payload, filters) == False
        
        # Test composite filters
        filters = {
            'languages': ['en'],
            'countries': ['US'],
            'sentiment': 'positive'
        }
        assert webhook_manager._matches_filters(payload, filters) == True
        
        # One filter fails
        filters = {
            'languages': ['en'],
            'countries': ['UK'],  # Different country
            'sentiment': 'positive'
        }
        assert webhook_manager._matches_filters(payload, filters) == False
    
    @pytest.mark.asyncio
    async def test_webhook_queue_processing(self, webhook_manager, sample_webhook):
        """Test webhook queue processing"""
        
        # Add multiple tasks to queue
        tasks = []
        for i in range(5):
            task = WebhookDeliveryTask(
                webhook_id=sample_webhook.id,
                event_type=WebhookEventType.ARTICLE_MATCHED,
                payload={'test': f'data_{i}'},
                endpoint=sample_webhook,
                created_at=datetime.utcnow()
            )
            tasks.append(task)
            await webhook_manager.delivery_queue.put(task)
        
        # Mock successful deliveries
        with patch.object(webhook_manager, '_deliver_webhook', return_value=None) as mock_deliver:
            # Start workers
            await webhook_manager.start_webhook_workers(num_workers=2)
            
            # Wait for queue to be processed
            await webhook_manager.delivery_queue.join()
            
            # Stop workers
            await webhook_manager.stop_webhook_workers()
            
            # Verify all tasks were processed
            assert mock_deliver.call_count == 5
    
    @pytest.mark.asyncio
    async def test_webhook_analytics(self):
        """Test webhook analytics generation"""
        
        mock_db = AsyncMock()
        analytics = WebhookAnalytics(mock_db)
        
        # Mock delivery logs
        mock_logs = [
            WebhookDeliveryLog(
                id="log_1",
                webhook_id="webhook_123",
                success=True,
                response_time_ms=150,
                created_at=datetime.utcnow() - timedelta(hours=1)
            ),
            WebhookDeliveryLog(
                id="log_2",
                webhook_id="webhook_123",
                success=False,
                error_message="Connection timeout",
                created_at=datetime.utcnow() - timedelta(minutes=30)
            ),
            WebhookDeliveryLog(
                id="log_3",
                webhook_id="webhook_123",
                success=True,
                response_time_ms=200,
                created_at=datetime.utcnow() - timedelta(minutes=10)
            )
        ]
        
        mock_db.get_webhook_logs.return_value = mock_logs
        mock_db.get_webhook.return_value = Mock(id="webhook_123", url="https://example.com/webhook")
        
        report = await analytics.generate_webhook_report("webhook_123", "24h")
        
        # Verify report structure
        assert report['webhook_id'] == "webhook_123"
        assert report['performance_metrics']['total_deliveries'] == 3
        assert report['performance_metrics']['success_rate'] == 2/3
        assert 'failure_analysis' in report
        assert 'recommendations' in report
```

This webhook integration system provides reliable, secure, and scalable real-time notifications for news applications with comprehensive monitoring and management capabilities.