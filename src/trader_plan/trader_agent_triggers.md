# Trader Agent Trigger System

**Document ID**: trader-triggers  
**Version**: 1.0  
**Last Updated**: 2025-09-07  
**Department**: AI Agent Automation  

## Overview

This document defines the comprehensive trigger system for the Trader Deep Agent, enabling event-driven automation across all customer service touchpoints. The system monitors multiple channels and automatically activates appropriate agent workflows based on business events.

## Trigger Categories

### 1. Email Triggers (Primary Channel)
**Activation**: IMAP monitoring with real-time webhook support

#### Customer Communication Triggers
- **New Inquiry Email**: `trigger: customer_inquiry`
  - SOP: 01_email_inquiry_response  
  - Priority: Standard (4-hour response)
  - Required Agents: database, market_research, email
  - Context: Customer profile, inquiry type, product interest

- **Payment Confirmation Email**: `trigger: payment_notification`
  - SOP: 03_payment_processing
  - Priority: High (2-hour processing)
  - Required Agents: database, compliance, fulfillment, email
  - Context: Payment amount, method, order reference

- **Delivery Confirmation Email**: `trigger: delivery_confirmed`
  - SOP: 06_post_delivery_followup
  - Priority: Standard (24-hour follow-up)
  - Required Agents: database, email
  - Context: Delivery date, carrier, customer satisfaction

- **Complaint Email**: `trigger: customer_complaint`
  - SOP: 07_customer_service_escalation
  - Priority: High (immediate response)
  - Required Agents: escalation, database, email
  - Context: Issue severity, customer history, complaint type

#### Escalation Keyword Triggers
- **Legal Threat Keywords**: `trigger: legal_escalation`
  - Keywords: "lawyer", "attorney", "lawsuit", "legal action"
  - Priority: Critical (30-minute response)
  - Action: Immediate management notification + SOP-07

- **Media Threat Keywords**: `trigger: media_escalation`
  - Keywords: "social media", "review", "complaint site", "BBB"
  - Priority: Critical (30-minute response)
  - Action: PR team notification + damage control

- **Fraud Alert Keywords**: `trigger: fraud_alert`
  - Keywords: "fraud", "scam", "chargeback", "dispute"
  - Priority: Critical (immediate processing)
  - Action: Compliance team + payment processor notification

### 2. Database Triggers (System Events)
**Activation**: Database change detection with event streaming

#### Order Lifecycle Triggers
- **New Order Created**: `trigger: order_created`
  - Source: orders.db INSERT event
  - SOP: 02_order_processing
  - Priority: High (immediate verification)
  - Required Agents: database, compliance, email
  - Context: Order details, customer profile, payment method

- **Payment Received**: `trigger: payment_received`
  - Source: payments.db status change to "confirmed"
  - SOP: 03_payment_processing + 04_inventory_allocation
  - Priority: High (same-day processing)
  - Required Agents: database, fulfillment, email
  - Context: Payment verification, inventory availability

- **Order Shipped**: `trigger: order_shipped`
  - Source: fulfillment.db status change to "shipped"
  - SOP: 05_shipping_fulfillment notification
  - Priority: Standard (immediate notification)
  - Required Agents: email, database
  - Context: Tracking number, carrier, estimated delivery

- **KYC Status Change**: `trigger: kyc_update`
  - Source: compliance.db kyc_status field change
  - SOP: Compliance workflow activation
  - Priority: High (regulatory requirement)
  - Required Agents: compliance, database, email
  - Context: KYC level, documentation status, risk score

#### Inventory Triggers
- **Low Stock Alert**: `trigger: low_inventory`
  - Source: inventory.db quantity < threshold
  - Action: Procurement notification + customer waitlist activation
  - Priority: Standard (daily processing)
  - Required Agents: database, email
  - Context: Product type, current quantity, reorder level

- **Price Change**: `trigger: price_update`
  - Source: pricing.db price modification
  - Action: Customer notification for watchlist items
  - Priority: Standard (market hours)
  - Required Agents: market_research, database, email
  - Context: Price delta, affected customers, market context

### 3. System Triggers (Scheduled & Threshold)
**Activation**: Cron scheduling with conditional logic

#### Time-Based Triggers
- **Daily Market Open**: `trigger: market_open`
  - Schedule: 9:00 AM EST weekdays
  - Action: Price updates + market analysis
  - Required Agents: market_research, database
  - Context: Overnight news, price gaps, market sentiment

- **End of Business Day**: `trigger: eob_processing`
  - Schedule: 6:00 PM EST weekdays  
  - Action: Daily reconciliation + follow-ups
  - Required Agents: database, email, fulfillment
  - Context: Pending orders, outstanding payments, shipping confirmations

- **Weekly Customer Review**: `trigger: weekly_followup`
  - Schedule: Every Monday 10:00 AM
  - SOP: 06_post_delivery_followup relationship building
  - Required Agents: database, email, market_research
  - Context: Recent deliveries, customer satisfaction, market updates

#### Threshold-Based Triggers
- **Large Order Alert**: `trigger: large_order`
  - Threshold: Order value > $25,000
  - SOP: 07_customer_service_escalation (same-day)
  - Priority: High (management approval required)
  - Required Agents: escalation, compliance, database
  - Context: Customer verification, order details, risk assessment

- **High-Risk Customer Alert**: `trigger: risk_alert`
  - Threshold: Risk score > 75 or suspicious activity detected
  - Action: Enhanced due diligence + compliance review
  - Priority: Critical (immediate processing)
  - Required Agents: compliance, database, escalation
  - Context: Risk factors, transaction history, regulatory requirements

- **Payment Timeout**: `trigger: payment_overdue`
  - Threshold: 48 hours since order confirmation
  - SOP: 03_payment_processing follow-up
  - Priority: Standard (automated reminder)
  - Required Agents: database, email
  - Context: Order details, payment instructions, customer contact

### 4. External API Triggers (Third-Party Events)
**Activation**: Webhook endpoints and API polling

#### Payment Processor Webhooks
- **Payment Confirmed**: `trigger: payment_webhook`
  - Source: Bank wire confirmation, ACH cleared, check deposited
  - Action: Order processing activation
  - Priority: High (immediate processing)
  - Required Agents: database, fulfillment, email

- **Payment Failed**: `trigger: payment_failed`
  - Source: Insufficient funds, failed ACH, bounced check
  - Action: Customer notification + order hold
  - Priority: High (same-day contact)
  - Required Agents: database, email

#### Shipping Carrier Webhooks  
- **Package Delivered**: `trigger: delivery_confirmed`
  - Source: FedEx, UPS, USPS delivery confirmation
  - SOP: 06_post_delivery_followup
  - Priority: Standard (24-hour follow-up)
  - Required Agents: database, email
  - Context: Delivery time, signature, customer satisfaction survey

- **Delivery Exception**: `trigger: delivery_problem`
  - Source: Failed delivery, damaged package, refused delivery
  - SOP: 05_shipping_fulfillment exception handling
  - Priority: High (immediate resolution)
  - Required Agents: fulfillment, database, email
  - Context: Exception type, retry options, customer communication

### 5. Market Data Triggers (Intelligence-Driven)
**Activation**: News intelligence system integration

#### Price Movement Triggers
- **Significant Price Change**: `trigger: price_spike`
  - Threshold: >3% precious metals price movement
  - Action: Customer notification + opportunity analysis
  - Priority: High (market hours only)
  - Required Agents: market_research, database, email
  - Context: Price driver analysis, customer watchlists, buying opportunities

- **Breaking News Impact**: `trigger: news_impact`
  - Source: News intelligence system sentiment analysis
  - Threshold: High-impact news affecting precious metals
  - Action: Customer education + market context
  - Priority: Standard (educational follow-up)
  - Required Agents: market_research, email
  - Context: News summary, market implications, customer interests

## Trigger Configuration

### Event Monitoring Infrastructure
```yaml
trigger_monitors:
  email:
    type: "imap_monitor"
    server: "imap.company.com"
    folder: "INBOX"
    check_interval: 60  # seconds
    
  database:
    type: "change_stream"
    databases: ["orders", "payments", "customers", "compliance"]
    batch_size: 10
    
  scheduler:
    type: "cron"
    timezone: "America/New_York"
    
  webhooks:
    type: "fastapi_endpoints"
    base_path: "/webhooks/"
    authentication: "api_key"
```

### Priority Processing
```yaml
priority_levels:
  critical:
    max_response_time: "30m"
    concurrent_limit: 5
    escalation_required: true
    
  high: 
    max_response_time: "2h"
    concurrent_limit: 10
    management_notify: true
    
  standard:
    max_response_time: "4h"
    concurrent_limit: 20
    batch_processing: allowed
```

### Context Enrichment
```yaml
context_sources:
  customer_profile:
    - transaction_history
    - communication_preferences  
    - risk_assessment
    - satisfaction_scores
    
  market_context:
    - current_prices
    - recent_news_sentiment
    - volatility_indicators
    - trading_volume
    
  operational_context:
    - inventory_levels
    - fulfillment_capacity
    - staff_availability
    - system_health
```

## Implementation Architecture

### 1. Trigger Detection System
```python
class TriggerDetectionSystem:
    def __init__(self):
        self.email_monitor = IMAPTriggerMonitor()
        self.db_monitor = DatabaseChangeStreamMonitor() 
        self.scheduler = CronTriggerScheduler()
        self.webhook_server = WebhookTriggerServer()
        
    async def start_monitoring(self):
        await asyncio.gather(
            self.email_monitor.start(),
            self.db_monitor.start(),
            self.scheduler.start(),
            self.webhook_server.start()
        )
```

### 2. Event Processing Pipeline
```python
class TriggerProcessor:
    async def process_trigger(self, trigger_event: TriggerEvent):
        # 1. Enrich with context
        context = await self.enrich_context(trigger_event)
        
        # 2. Determine priority
        priority = self.calculate_priority(context)
        
        # 3. Queue for processing
        await self.queue_manager.enqueue(context, priority)
        
        # 4. Activate trader agent
        await self.activate_trader_agent(context)
```

### 3. Trigger Response Templates
```python
trigger_responses = {
    "customer_inquiry": {
        "acknowledgment": "auto_response_template.md",
        "sop_reference": "01_email_inquiry_response",
        "max_response_time": "4h"
    },
    "payment_received": {
        "confirmation": "payment_confirmed_template.md", 
        "next_steps": "inventory_allocation_workflow",
        "max_processing_time": "2h"
    }
}
```

## Monitoring and Analytics

### Trigger Performance Metrics
- **Response Time**: Time from trigger to first action
- **Resolution Time**: Time from trigger to completion
- **Escalation Rate**: Percentage of triggers requiring human intervention
- **Customer Satisfaction**: Post-resolution satisfaction scores
- **False Positive Rate**: Triggers that didn't require action

### Business Intelligence
- **Peak Trigger Times**: When most customer activity occurs
- **Trigger Correlation**: Which events tend to occur together
- **Seasonal Patterns**: How triggers vary by time of year
- **Customer Behavior**: How different customer segments generate triggers

This trigger system ensures comprehensive automation coverage while maintaining the flexibility to handle exception cases and evolving business requirements.