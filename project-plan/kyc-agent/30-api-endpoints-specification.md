# API Endpoints Specification

## Overview

The KYC Platform API provides comprehensive RESTful endpoints for all system functionality, enabling integration with external systems, supporting the customer portal and staff dashboard, and facilitating agent coordination. This specification defines all API endpoints with detailed request/response schemas, authentication requirements, and integration patterns.

## API Architecture and Standards

### RESTful API Design Principles
**API Design Standards**:
- **Resource-Based URLs**: Clear, hierarchical resource naming conventions
- **HTTP Verb Usage**: Proper HTTP methods (GET, POST, PUT, DELETE, PATCH)
- **Status Code Standards**: Consistent HTTP status code usage across all endpoints
- **Content Negotiation**: Support for JSON and XML response formats
- **Versioning Strategy**: URL-based versioning for backward compatibility
- **Error Handling**: Standardized error response format with detailed messaging

**API Base Configuration**:
```typescript
interface APIConfiguration {
  baseURL: 'https://api.kyc-platform.com';
  version: 'v1';
  contentType: 'application/json';
  authenticationMethods: ['OAuth2', 'API_Key', 'JWT'];
  rateLimiting: {
    default: '1000_requests_per_hour';
    premium: '10000_requests_per_hour';
    enterprise: 'unlimited_with_fair_use';
  };
  responseFormats: ['JSON', 'XML'];
  compression: ['gzip', 'deflate'];
}
```

### Authentication and Authorization
**Security Framework**:
- **OAuth 2.0**: Primary authentication method with PKCE for public clients
- **JWT Tokens**: Stateless authentication with configurable expiration
- **API Keys**: Service-to-service authentication with scoped permissions
- **Role-Based Access Control**: Granular permissions based on user roles
- **Rate Limiting**: Configurable rate limits per endpoint and user type
- **IP Whitelisting**: Optional IP-based access restrictions

**Authentication Endpoints**:
```yaml
# Authentication and authorization endpoints
/auth/oauth/authorize:
  post:
    summary: "Initiate OAuth2 authorization flow"
    requestBody:
      required: true
      content:
        application/json:
          schema:
            type: object
            required: [client_id, response_type, scope]
            properties:
              client_id:
                type: string
                description: "OAuth2 client identifier"
              response_type:
                type: string
                enum: [code, token]
              scope:
                type: string
                description: "Requested permissions"
              redirect_uri:
                type: string
                format: uri
              state:
                type: string
                description: "CSRF protection parameter"

/auth/oauth/token:
  post:
    summary: "Exchange authorization code for access token"
    requestBody:
      required: true
      content:
        application/json:
          schema:
            type: object
            required: [grant_type, code, client_id]
            properties:
              grant_type:
                type: string
                enum: [authorization_code, refresh_token]
              code:
                type: string
                description: "Authorization code from authorize endpoint"
              client_id:
                type: string
              client_secret:
                type: string
              redirect_uri:
                type: string
    responses:
      200:
        description: "Access token issued successfully"
        content:
          application/json:
            schema:
              type: object
              properties:
                access_token:
                  type: string
                token_type:
                  type: string
                  example: "Bearer"
                expires_in:
                  type: integer
                  example: 3600
                refresh_token:
                  type: string
                scope:
                  type: string
```

## Customer Management API

### Customer Onboarding Endpoints
**Customer Lifecycle Management**:
```yaml
/api/v1/customers:
  post:
    summary: "Create new customer application"
    security:
      - OAuth2: [customer:create]
    requestBody:
      required: true
      content:
        application/json:
          schema:
            type: object
            required: [email, first_name, last_name, customer_type]
            properties:
              email:
                type: string
                format: email
              first_name:
                type: string
                maxLength: 100
              last_name:
                type: string
                maxLength: 100
              customer_type:
                type: string
                enum: [individual, corporate]
              phone:
                type: string
                pattern: '^\+[1-9]\d{1,14}$'
              date_of_birth:
                type: string
                format: date
              nationality:
                type: string
                maxLength: 3
              address:
                $ref: '#/components/schemas/Address'
              business_info:
                $ref: '#/components/schemas/BusinessInfo'
    responses:
      201:
        description: "Customer created successfully"
        content:
          application/json:
            schema:
              type: object
              properties:
                customer_id:
                  type: string
                  format: uuid
                status:
                  type: string
                  enum: [pending, in_review, approved, rejected]
                created_at:
                  type: string
                  format: date-time
                next_steps:
                  type: array
                  items:
                    type: string

  get:
    summary: "List customers with filtering and pagination"
    security:
      - OAuth2: [customer:read]
    parameters:
      - name: status
        in: query
        schema:
          type: string
          enum: [pending, in_review, approved, rejected]
      - name: customer_type
        in: query
        schema:
          type: string
          enum: [individual, corporate]
      - name: created_after
        in: query
        schema:
          type: string
          format: date-time
      - name: risk_level
        in: query
        schema:
          type: string
          enum: [low, medium, high]
      - name: page
        in: query
        schema:
          type: integer
          minimum: 1
          default: 1
      - name: limit
        in: query
        schema:
          type: integer
          minimum: 1
          maximum: 100
          default: 20
    responses:
      200:
        description: "Customer list retrieved successfully"
        content:
          application/json:
            schema:
              type: object
              properties:
                customers:
                  type: array
                  items:
                    $ref: '#/components/schemas/CustomerSummary'
                pagination:
                  $ref: '#/components/schemas/PaginationInfo'
                filters_applied:
                  type: object
                total_count:
                  type: integer

/api/v1/customers/{customer_id}:
  get:
    summary: "Get customer details"
    security:
      - OAuth2: [customer:read]
    parameters:
      - name: customer_id
        in: path
        required: true
        schema:
          type: string
          format: uuid
    responses:
      200:
        description: "Customer details retrieved"
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CustomerDetail'
      404:
        description: "Customer not found"
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ErrorResponse'

  put:
    summary: "Update customer information"
    security:
      - OAuth2: [customer:update]
    parameters:
      - name: customer_id
        in: path
        required: true
        schema:
          type: string
          format: uuid
    requestBody:
      required: true
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/CustomerUpdateRequest'
    responses:
      200:
        description: "Customer updated successfully"
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CustomerDetail'
```

### Document Management Endpoints
**Document Upload and Verification**:
```yaml
/api/v1/customers/{customer_id}/documents:
  post:
    summary: "Upload customer documents"
    security:
      - OAuth2: [document:upload]
    parameters:
      - name: customer_id
        in: path
        required: true
        schema:
          type: string
          format: uuid
    requestBody:
      required: true
      content:
        multipart/form-data:
          schema:
            type: object
            required: [document_type, file]
            properties:
              document_type:
                type: string
                enum: [identity_document, address_proof, financial_statement, business_registration]
              file:
                type: string
                format: binary
              document_subtype:
                type: string
                enum: [passport, drivers_license, national_id, utility_bill, bank_statement]
              country_of_issue:
                type: string
                maxLength: 3
              expiry_date:
                type: string
                format: date
    responses:
      201:
        description: "Document uploaded successfully"
        content:
          application/json:
            schema:
              type: object
              properties:
                document_id:
                  type: string
                  format: uuid
                status:
                  type: string
                  enum: [uploaded, processing, verified, rejected]
                upload_timestamp:
                  type: string
                  format: date-time
                verification_provider:
                  type: string
                expected_processing_time:
                  type: integer
                  description: "Expected processing time in minutes"

  get:
    summary: "List customer documents"
    security:
      - OAuth2: [document:read]
    parameters:
      - name: customer_id
        in: path
        required: true
        schema:
          type: string
          format: uuid
      - name: document_type
        in: query
        schema:
          type: string
      - name: status
        in: query
        schema:
          type: string
          enum: [uploaded, processing, verified, rejected]
    responses:
      200:
        description: "Document list retrieved"
        content:
          application/json:
            schema:
              type: object
              properties:
                documents:
                  type: array
                  items:
                    $ref: '#/components/schemas/DocumentSummary'

/api/v1/customers/{customer_id}/documents/{document_id}:
  get:
    summary: "Get document details and status"
    security:
      - OAuth2: [document:read]
    parameters:
      - name: customer_id
        in: path
        required: true
        schema:
          type: string
          format: uuid
      - name: document_id
        in: path
        required: true
        schema:
          type: string
          format: uuid
    responses:
      200:
        description: "Document details retrieved"
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/DocumentDetail'

  delete:
    summary: "Delete uploaded document"
    security:
      - OAuth2: [document:delete]
    parameters:
      - name: customer_id
        in: path
        required: true
        schema:
          type: string
          format: uuid
      - name: document_id
        in: path
        required: true
        schema:
          type: string
          format: uuid
    responses:
      204:
        description: "Document deleted successfully"
      404:
        description: "Document not found"
```

## Case Management API

### Case Lifecycle Management
**Investigation and Compliance Cases**:
```yaml
/api/v1/cases:
  post:
    summary: "Create new investigation case"
    security:
      - OAuth2: [case:create]
    requestBody:
      required: true
      content:
        application/json:
          schema:
            type: object
            required: [customer_id, case_type, priority]
            properties:
              customer_id:
                type: string
                format: uuid
              case_type:
                type: string
                enum: [onboarding, transaction_monitoring, periodic_review, investigation]
              priority:
                type: string
                enum: [low, medium, high, critical]
              description:
                type: string
                maxLength: 1000
              assigned_to:
                type: string
                format: uuid
              due_date:
                type: string
                format: date-time
              tags:
                type: array
                items:
                  type: string
    responses:
      201:
        description: "Case created successfully"
        content:
          application/json:
            schema:
              type: object
              properties:
                case_id:
                  type: string
                  format: uuid
                case_number:
                  type: string
                status:
                  type: string
                  enum: [open, in_progress, pending_review, closed]
                created_at:
                  type: string
                  format: date-time
                estimated_completion:
                  type: string
                  format: date-time

  get:
    summary: "List cases with filtering"
    security:
      - OAuth2: [case:read]
    parameters:
      - name: status
        in: query
        schema:
          type: string
          enum: [open, in_progress, pending_review, closed]
      - name: case_type
        in: query
        schema:
          type: string
      - name: priority
        in: query
        schema:
          type: string
      - name: assigned_to
        in: query
        schema:
          type: string
          format: uuid
      - name: customer_id
        in: query
        schema:
          type: string
          format: uuid
      - name: created_after
        in: query
        schema:
          type: string
          format: date-time
      - name: due_before
        in: query
        schema:
          type: string
          format: date-time
    responses:
      200:
        description: "Case list retrieved"
        content:
          application/json:
            schema:
              type: object
              properties:
                cases:
                  type: array
                  items:
                    $ref: '#/components/schemas/CaseSummary'
                pagination:
                  $ref: '#/components/schemas/PaginationInfo'

/api/v1/cases/{case_id}:
  get:
    summary: "Get case details"
    security:
      - OAuth2: [case:read]
    parameters:
      - name: case_id
        in: path
        required: true
        schema:
          type: string
          format: uuid
    responses:
      200:
        description: "Case details retrieved"
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CaseDetail'

  put:
    summary: "Update case information"
    security:
      - OAuth2: [case:update]
    parameters:
      - name: case_id
        in: path
        required: true
        schema:
          type: string
          format: uuid
    requestBody:
      required: true
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/CaseUpdateRequest'
    responses:
      200:
        description: "Case updated successfully"

/api/v1/cases/{case_id}/actions:
  post:
    summary: "Add action or note to case"
    security:
      - OAuth2: [case:update]
    parameters:
      - name: case_id
        in: path
        required: true
        schema:
          type: string
          format: uuid
    requestBody:
      required: true
      content:
        application/json:
          schema:
            type: object
            required: [action_type, description]
            properties:
              action_type:
                type: string
                enum: [note, status_change, assignment, escalation, resolution]
              description:
                type: string
              attachments:
                type: array
                items:
                  type: string
                  format: uuid
    responses:
      201:
        description: "Action added successfully"
```

## HITL (Human-in-the-Loop) API

### Review Queue Management
**Human Review Workflow**:
```yaml
/api/v1/hitl/queue:
  get:
    summary: "Get HITL review queue"
    security:
      - OAuth2: [hitl:read]
    parameters:
      - name: review_type
        in: query
        schema:
          type: string
          enum: [customer_approval, risk_override, investigation_review, communication_approval]
      - name: priority
        in: query
        schema:
          type: string
          enum: [low, medium, high, critical]
      - name: assigned_to_me
        in: query
        schema:
          type: boolean
      - name: status
        in: query
        schema:
          type: string
          enum: [pending, in_review, completed]
    responses:
      200:
        description: "Review queue retrieved"
        content:
          application/json:
            schema:
              type: object
              properties:
                review_items:
                  type: array
                  items:
                    $ref: '#/components/schemas/HITLReviewItem'
                queue_statistics:
                  type: object
                  properties:
                    total_pending:
                      type: integer
                    average_wait_time:
                      type: integer
                    sla_compliance:
                      type: number

/api/v1/hitl/reviews/{review_id}:
  get:
    summary: "Get detailed review information"
    security:
      - OAuth2: [hitl:read]
    parameters:
      - name: review_id
        in: path
        required: true
        schema:
          type: string
          format: uuid
    responses:
      200:
        description: "Review details retrieved"
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/HITLReviewDetail'

  put:
    summary: "Submit review decision"
    security:
      - OAuth2: [hitl:decide]
    parameters:
      - name: review_id
        in: path
        required: true
        schema:
          type: string
          format: uuid
    requestBody:
      required: true
      content:
        application/json:
          schema:
            type: object
            required: [decision, reasoning]
            properties:
              decision:
                type: string
                enum: [approve, reject, escalate, request_more_info]
              reasoning:
                type: string
                minLength: 10
                maxLength: 1000
              conditions:
                type: array
                items:
                  type: string
              follow_up_required:
                type: boolean
              escalation_reason:
                type: string
    responses:
      200:
        description: "Decision recorded successfully"
        content:
          application/json:
            schema:
              type: object
              properties:
                decision_id:
                  type: string
                  format: uuid
                status:
                  type: string
                next_steps:
                  type: array
                  items:
                    type: string
```

## Agent Coordination API

### Agent Status and Management
**Agent Orchestration Endpoints**:
```yaml
/api/v1/agents/status:
  get:
    summary: "Get overall agent system status"
    security:
      - OAuth2: [agent:read]
    responses:
      200:
        description: "Agent status retrieved"
        content:
          application/json:
            schema:
              type: object
              properties:
                supervisor_agent:
                  $ref: '#/components/schemas/AgentStatus'
                swarms:
                  type: object
                  properties:
                    onboarding:
                      $ref: '#/components/schemas/SwarmStatus'
                    monitoring:
                      $ref: '#/components/schemas/SwarmStatus'
                    investigation:
                      $ref: '#/components/schemas/SwarmStatus'
                    communication:
                      $ref: '#/components/schemas/SwarmStatus'
                system_health:
                  type: object
                  properties:
                    overall_health:
                      type: string
                      enum: [healthy, degraded, critical]
                    active_workflows:
                      type: integer
                    average_response_time:
                      type: number
                    error_rate:
                      type: number

/api/v1/agents/{agent_id}/workflows:
  post:
    summary: "Trigger agent workflow"
    security:
      - OAuth2: [agent:execute]
    parameters:
      - name: agent_id
        in: path
        required: true
        schema:
          type: string
    requestBody:
      required: true
      content:
        application/json:
          schema:
            type: object
            required: [workflow_type, input_data]
            properties:
              workflow_type:
                type: string
                enum: [customer_onboarding, transaction_analysis, risk_assessment, investigation]
              input_data:
                type: object
              priority:
                type: string
                enum: [low, medium, high, critical]
              callback_url:
                type: string
                format: uri
    responses:
      202:
        description: "Workflow initiated successfully"
        content:
          application/json:
            schema:
              type: object
              properties:
                workflow_id:
                  type: string
                  format: uuid
                status:
                  type: string
                  enum: [queued, processing, completed, failed]
                estimated_completion:
                  type: string
                  format: date-time

/api/v1/workflows/{workflow_id}:
  get:
    summary: "Get workflow status and results"
    security:
      - OAuth2: [workflow:read]
    parameters:
      - name: workflow_id
        in: path
        required: true
        schema:
          type: string
          format: uuid
    responses:
      200:
        description: "Workflow status retrieved"
        content:
          application/json:
            schema:
              type: object
              properties:
                workflow_id:
                  type: string
                  format: uuid
                status:
                  type: string
                  enum: [queued, processing, completed, failed, cancelled]
                progress:
                  type: integer
                  minimum: 0
                  maximum: 100
                current_step:
                  type: string
                results:
                  type: object
                error_details:
                  type: object
                execution_log:
                  type: array
                  items:
                    type: object
```

## Transaction Monitoring API

### Transaction Analysis and Alerts
**Transaction Monitoring Endpoints**:
```yaml
/api/v1/transactions:
  post:
    summary: "Submit transaction for monitoring"
    security:
      - OAuth2: [transaction:submit]
    requestBody:
      required: true
      content:
        application/json:
          schema:
            type: object
            required: [customer_id, transaction_type, amount, currency]
            properties:
              customer_id:
                type: string
                format: uuid
              transaction_type:
                type: string
                enum: [purchase, sale, storage, delivery, transfer]
              amount:
                type: number
                format: decimal
              currency:
                type: string
                maxLength: 3
              metal_type:
                type: string
                enum: [gold, silver, platinum, palladium, rhodium]
              counterparty_info:
                type: object
              transaction_date:
                type: string
                format: date-time
              reference_number:
                type: string
    responses:
      201:
        description: "Transaction submitted for monitoring"
        content:
          application/json:
            schema:
              type: object
              properties:
                transaction_id:
                  type: string
                  format: uuid
                monitoring_status:
                  type: string
                  enum: [processing, completed, flagged]
                risk_score:
                  type: number
                alerts_generated:
                  type: array
                  items:
                    $ref: '#/components/schemas/TransactionAlert'

/api/v1/alerts:
  get:
    summary: "Get transaction monitoring alerts"
    security:
      - OAuth2: [alert:read]
    parameters:
      - name: alert_type
        in: query
        schema:
          type: string
          enum: [threshold_breach, pattern_anomaly, sanctions_hit]
      - name: severity
        in: query
        schema:
          type: string
          enum: [low, medium, high, critical]
      - name: status
        in: query
        schema:
          type: string
          enum: [open, investigating, resolved, false_positive]
      - name: customer_id
        in: query
        schema:
          type: string
          format: uuid
    responses:
      200:
        description: "Alerts retrieved"
        content:
          application/json:
            schema:
              type: object
              properties:
                alerts:
                  type: array
                  items:
                    $ref: '#/components/schemas/TransactionAlert'
                summary:
                  type: object
                  properties:
                    total_alerts:
                      type: integer
                    open_alerts:
                      type: integer
                    high_priority_alerts:
                      type: integer

/api/v1/alerts/{alert_id}/resolution:
  post:
    summary: "Resolve transaction alert"
    security:
      - OAuth2: [alert:resolve]
    parameters:
      - name: alert_id
        in: path
        required: true
        schema:
          type: string
          format: uuid
    requestBody:
      required: true
      content:
        application/json:
          schema:
            type: object
            required: [resolution_type, notes]
            properties:
              resolution_type:
                type: string
                enum: [false_positive, legitimate, escalated, sar_filed]
              notes:
                type: string
              resolved_by:
                type: string
                format: uuid
              follow_up_required:
                type: boolean
    responses:
      200:
        description: "Alert resolved successfully"
```

## Reporting and Analytics API

### Business Intelligence Endpoints
**Reporting and Analytics**:
```yaml
/api/v1/reports:
  get:
    summary: "List available reports"
    security:
      - OAuth2: [report:read]
    responses:
      200:
        description: "Available reports listed"
        content:
          application/json:
            schema:
              type: object
              properties:
                reports:
                  type: array
                  items:
                    type: object
                    properties:
                      report_id:
                        type: string
                      report_name:
                        type: string
                      description:
                        type: string
                      category:
                        type: string
                      parameters:
                        type: array
                        items:
                          $ref: '#/components/schemas/ReportParameter'

/api/v1/reports/{report_id}/generate:
  post:
    summary: "Generate specific report"
    security:
      - OAuth2: [report:generate]
    parameters:
      - name: report_id
        in: path
        required: true
        schema:
          type: string
    requestBody:
      required: true
      content:
        application/json:
          schema:
            type: object
            properties:
              parameters:
                type: object
              output_format:
                type: string
                enum: [json, csv, pdf, excel]
              delivery_method:
                type: string
                enum: [api_response, email, download_link]
    responses:
      202:
        description: "Report generation initiated"
        content:
          application/json:
            schema:
              type: object
              properties:
                job_id:
                  type: string
                  format: uuid
                estimated_completion:
                  type: string
                  format: date-time

/api/v1/analytics/dashboard:
  get:
    summary: "Get dashboard analytics data"
    security:
      - OAuth2: [analytics:read]
    parameters:
      - name: dashboard_type
        in: query
        schema:
          type: string
          enum: [operational, compliance, performance, customer]
      - name: time_range
        in: query
        schema:
          type: string
          enum: [1d, 7d, 30d, 90d, 1y]
    responses:
      200:
        description: "Dashboard data retrieved"
        content:
          application/json:
            schema:
              type: object
              properties:
                metrics:
                  type: object
                charts:
                  type: array
                  items:
                    $ref: '#/components/schemas/ChartData'
                kpis:
                  type: array
                  items:
                    $ref: '#/components/schemas/KPIData'
```

## Data Schemas

### Core Data Models
**Schema Definitions**:
```yaml
components:
  schemas:
    Address:
      type: object
      required: [street, city, country]
      properties:
        street:
          type: string
          maxLength: 200
        city:
          type: string
          maxLength: 100
        state_province:
          type: string
          maxLength: 100
        postal_code:
          type: string
          maxLength: 20
        country:
          type: string
          maxLength: 3
          pattern: '^[A-Z]{2,3}$'
    
    BusinessInfo:
      type: object
      properties:
        company_name:
          type: string
          maxLength: 200
        registration_number:
          type: string
        incorporation_country:
          type: string
          maxLength: 3
        business_type:
          type: string
          enum: [corporation, partnership, llc, sole_proprietorship]
        industry:
          type: string
        annual_revenue:
          type: number
          format: decimal
        employee_count:
          type: integer
    
    CustomerDetail:
      type: object
      properties:
        customer_id:
          type: string
          format: uuid
        email:
          type: string
          format: email
        first_name:
          type: string
        last_name:
          type: string
        customer_type:
          type: string
          enum: [individual, corporate]
        status:
          type: string
          enum: [pending, in_review, approved, rejected]
        risk_score:
          type: integer
          minimum: 0
          maximum: 100
        risk_level:
          type: string
          enum: [low, medium, high]
        onboarding_stage:
          type: string
        verification_status:
          type: object
        address:
          $ref: '#/components/schemas/Address'
        business_info:
          $ref: '#/components/schemas/BusinessInfo'
        created_at:
          type: string
          format: date-time
        updated_at:
          type: string
          format: date-time
    
    ErrorResponse:
      type: object
      required: [error, message]
      properties:
        error:
          type: string
          enum: [validation_error, authentication_error, authorization_error, not_found, internal_error, rate_limited]
        message:
          type: string
        details:
          type: object
        error_code:
          type: string
        timestamp:
          type: string
          format: date-time
        request_id:
          type: string
          format: uuid
    
    PaginationInfo:
      type: object
      properties:
        page:
          type: integer
          minimum: 1
        limit:
          type: integer
          minimum: 1
          maximum: 100
        total_count:
          type: integer
        total_pages:
          type: integer
        has_next:
          type: boolean
        has_previous:
          type: boolean
```

## WebSocket API

### Real-Time Updates
**WebSocket Event Streams**:
```yaml
# WebSocket connection endpoint
ws://api.kyc-platform.com/v1/ws

# Authentication via query parameter or connection headers
ws://api.kyc-platform.com/v1/ws?token={jwt_token}

# Event types and payloads
events:
  customer_status_update:
    payload:
      customer_id: string
      old_status: string
      new_status: string
      timestamp: datetime
  
  case_assignment:
    payload:
      case_id: string
      assigned_to: string
      assigned_by: string
      timestamp: datetime
  
  alert_generated:
    payload:
      alert_id: string
      customer_id: string
      alert_type: string
      severity: string
      timestamp: datetime
  
  workflow_completed:
    payload:
      workflow_id: string
      workflow_type: string
      status: string
      results: object
      timestamp: datetime

# Subscription management
subscribe:
  event_types: [customer_status_update, case_assignment]
  filters:
    customer_ids: [uuid1, uuid2]
    case_types: [onboarding, investigation]

unsubscribe:
  event_types: [alert_generated]
```

## Error Handling and Status Codes

### Standardized Error Responses
**HTTP Status Code Usage**:
- **200 OK**: Successful GET, PUT, PATCH requests
- **201 Created**: Successful POST requests that create resources
- **202 Accepted**: Asynchronous operations initiated
- **204 No Content**: Successful DELETE requests
- **400 Bad Request**: Invalid request syntax or parameters
- **401 Unauthorized**: Missing or invalid authentication
- **403 Forbidden**: Insufficient permissions
- **404 Not Found**: Resource does not exist
- **409 Conflict**: Resource conflict (duplicate, constraint violation)
- **422 Unprocessable Entity**: Valid request with semantic errors
- **429 Too Many Requests**: Rate limit exceeded
- **500 Internal Server Error**: Server-side error
- **503 Service Unavailable**: Temporary service unavailability

### Rate Limiting and Quotas
**API Usage Management**:
```yaml
rate_limits:
  default_user:
    requests_per_hour: 1000
    requests_per_minute: 100
    burst_capacity: 20
  
  premium_user:
    requests_per_hour: 10000
    requests_per_minute: 1000
    burst_capacity: 100
  
  service_account:
    requests_per_hour: unlimited
    requests_per_minute: 5000
    burst_capacity: 500

headers:
  X-RateLimit-Limit: "1000"
  X-RateLimit-Remaining: "999"
  X-RateLimit-Reset: "1609459200"
  X-RateLimit-Retry-After: "60"
```

This comprehensive API specification provides all necessary endpoints for full platform functionality while maintaining consistency, security, and developer-friendly design principles.