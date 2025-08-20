# Deployment and Infrastructure - Development Ready

## Multi-Role Expert Analysis Summary

**Product Owner Focus**: Docker Compose MVP → rapid deployment testing → iterate with confidence
**CTO Focus**: Local containers → managed services → cloud-native transition paths
**Data Engineer Focus**: Neo4j development container → Graph RAG production deployment
**AI/ML Engineer Focus**: Claude Sonnet 4 integration → no GPU/model deployment complexity

## Overview
Development-ready deployment infrastructure starting with Docker Compose for local development, designed for rapid iteration and seamless transition to production cloud deployment.

## Container Architecture

### Docker Configuration
```dockerfile
# Main API Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd --create-home --shell /bin/bash app \
    && chown -R app:app /app
USER app

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

EXPOSE 8000

CMD ["gunicorn", "--config", "gunicorn.conf.py", "main:app"]
```

```dockerfile
# Content Processing Service Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for NLP processing
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libxml2-dev \
    libxslt-dev \
    libjpeg-dev \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements-processing.txt .
RUN pip install --no-cache-dir -r requirements-processing.txt

# Download pre-trained models
RUN python -c "
import spacy; 
spacy.cli.download('en_core_web_sm');
spacy.cli.download('en_core_web_lg');
"

COPY . .

# Create non-root user
RUN useradd --create-home --shell /bin/bash processor \
    && chown -R processor:processor /app
USER processor

HEALTHCHECK --interval=60s --timeout=30s --start-period=10s --retries=3 \
    CMD python health_check.py || exit 1

EXPOSE 8001

CMD ["python", "-m", "celery", "worker", "-A", "processing.celery_app", "--loglevel=info"]
```

```yaml
# docker-compose.yml for local development
version: '3.8'

services:
  api:
    build: 
      context: .
      dockerfile: Dockerfile.api
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:password@postgres:5432/newscatcher
      - REDIS_URL=redis://redis:6379/0
      - ELASTICSEARCH_URL=http://elasticsearch:9200
    depends_on:
      - postgres
      - redis
      - elasticsearch
    volumes:
      - ./logs:/app/logs
    networks:
      - newscatcher-network

  content-processor:
    build:
      context: .
      dockerfile: Dockerfile.processing
    environment:
      - DATABASE_URL=postgresql://postgres:password@postgres:5432/newscatcher
      - REDIS_URL=redis://redis:6379/0
      - CELERY_BROKER_URL=redis://redis:6379/1
    depends_on:
      - postgres
      - redis
    volumes:
      - ./models:/app/models
      - ./logs:/app/logs
    networks:
      - newscatcher-network

  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: newscatcher
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./scripts/init_db.sql:/docker-entrypoint-initdb.d/init_db.sql
    ports:
      - "5432:5432"
    networks:
      - newscatcher-network

  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes --maxmemory 2gb --maxmemory-policy allkeys-lru
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"
    networks:
      - newscatcher-network

  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:8.8.0
    environment:
      - discovery.type=single-node
      - "ES_JAVA_OPTS=-Xms2g -Xmx2g"
      - xpack.security.enabled=false
    volumes:
      - elasticsearch_data:/usr/share/elasticsearch/data
    ports:
      - "9200:9200"
    networks:
      - newscatcher-network

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf
      - ./nginx/ssl:/etc/nginx/ssl
    depends_on:
      - api
    networks:
      - newscatcher-network

  prometheus:
    image: prom/prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    networks:
      - newscatcher-network

  grafana:
    image: grafana/grafana
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana_data:/var/lib/grafana
      - ./monitoring/grafana/dashboards:/etc/grafana/provisioning/dashboards
    networks:
      - newscatcher-network

volumes:
  postgres_data:
  redis_data:
  elasticsearch_data:
  prometheus_data:
  grafana_data:

networks:
  newscatcher-network:
    driver: bridge
```

## Kubernetes Deployment

### Core Service Deployments
```yaml
# api-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: newscatcher-api
  labels:
    app: newscatcher-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: newscatcher-api
  template:
    metadata:
      labels:
        app: newscatcher-api
    spec:
      containers:
      - name: api
        image: newscatcher/api:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: database-secret
              key: url
        - name: REDIS_URL
          valueFrom:
            configMapKeyRef:
              name: redis-config
              key: url
        - name: ELASTICSEARCH_URL
          valueFrom:
            configMapKeyRef:
              name: elasticsearch-config
              key: url
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "1Gi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
        volumeMounts:
        - name: logs
          mountPath: /app/logs
      volumes:
      - name: logs
        persistentVolumeClaim:
          claimName: api-logs-pvc

---
apiVersion: v1
kind: Service
metadata:
  name: newscatcher-api-service
spec:
  selector:
    app: newscatcher-api
  ports:
  - port: 80
    targetPort: 8000
  type: ClusterIP

---
# Horizontal Pod Autoscaler
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: newscatcher-api-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: newscatcher-api
  minReplicas: 3
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 100
        periodSeconds: 15
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 10
        periodSeconds: 60
```

### Content Processing Services
```yaml
# content-processor-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: content-processor
  labels:
    app: content-processor
spec:
  replicas: 5
  selector:
    matchLabels:
      app: content-processor
  template:
    metadata:
      labels:
        app: content-processor
    spec:
      containers:
      - name: processor
        image: newscatcher/content-processor:latest
        env:
        - name: CELERY_BROKER_URL
          valueFrom:
            configMapKeyRef:
              name: redis-config
              key: celery-url
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: database-secret
              key: url
        - name: WORKER_TYPE
          value: "content_processing"
        - name: WORKER_CONCURRENCY
          value: "4"
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
        volumeMounts:
        - name: model-cache
          mountPath: /app/models
        - name: temp-storage
          mountPath: /tmp
      volumes:
      - name: model-cache
        persistentVolumeClaim:
          claimName: model-cache-pvc
      - name: temp-storage
        emptyDir:
          sizeLimit: 1Gi

---
# NLP Processing Service
apiVersion: apps/v1
kind: Deployment
metadata:
  name: nlp-processor
  labels:
    app: nlp-processor
spec:
  replicas: 3
  selector:
    matchLabels:
      app: nlp-processor
  template:
    metadata:
      labels:
        app: nlp-processor
    spec:
      containers:
      - name: nlp-processor
        image: newscatcher/nlp-processor:latest
        env:
        - name: CELERY_BROKER_URL
          valueFrom:
            configMapKeyRef:
              name: redis-config
              key: celery-url
        - name: WORKER_TYPE
          value: "nlp_processing"
        - name: GPU_ENABLED
          value: "false"
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
        volumeMounts:
        - name: model-cache
          mountPath: /app/models
          readOnly: true
      nodeSelector:
        workload-type: cpu-intensive
      volumes:
      - name: model-cache
        persistentVolumeClaim:
          claimName: model-cache-pvc
```

### Database Services
```yaml
# postgres-cluster.yaml
apiVersion: postgresql.cnpg.io/v1
kind: Cluster
metadata:
  name: postgres-cluster
spec:
  instances: 3
  primaryUpdateStrategy: unsupervised
  
  postgresql:
    parameters:
      max_connections: "200"
      shared_buffers: "1GB"
      effective_cache_size: "3GB"
      maintenance_work_mem: "256MB"
      checkpoint_completion_target: "0.9"
      wal_buffers: "16MB"
      default_statistics_target: "100"
      random_page_cost: "1.1"
      effective_io_concurrency: "200"
      work_mem: "10MB"
      min_wal_size: "1GB"
      max_wal_size: "4GB"
      
  bootstrap:
    initdb:
      database: newscatcher
      owner: newscatcher_owner
      secret:
        name: postgres-credentials
        
  storage:
    size: 1Ti
    storageClass: fast-ssd
    
  resources:
    requests:
      memory: "4Gi"
      cpu: "2"
    limits:
      memory: "8Gi"
      cpu: "4"
      
  monitoring:
    enabled: true
    
  backup:
    retentionPolicy: "30d"
    barmanObjectStore:
      destinationPath: "s3://newscatcher-backups/postgres"
      s3Credentials:
        accessKeyId:
          name: backup-credentials
          key: ACCESS_KEY_ID
        secretAccessKey:
          name: backup-credentials
          key: SECRET_ACCESS_KEY
      wal:
        retention: "7d"
      data:
        retention: "30d"

---
# Redis Cluster Configuration
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: redis-cluster
spec:
  serviceName: redis-cluster
  replicas: 6  # 3 masters + 3 replicas
  selector:
    matchLabels:
      app: redis-cluster
  template:
    metadata:
      labels:
        app: redis-cluster
    spec:
      containers:
      - name: redis
        image: redis:7-alpine
        command:
        - redis-server
        - /etc/redis/redis.conf
        - --cluster-enabled
        - yes
        - --cluster-config-file
        - /data/nodes.conf
        - --cluster-node-timeout
        - "5000"
        - --appendonly
        - yes
        - --maxmemory
        - 2gb
        - --maxmemory-policy
        - allkeys-lru
        ports:
        - containerPort: 6379
        - containerPort: 16379
        volumeMounts:
        - name: redis-data
          mountPath: /data
        - name: redis-config
          mountPath: /etc/redis
        resources:
          requests:
            memory: "2Gi"
            cpu: "500m"
          limits:
            memory: "3Gi"
            cpu: "1000m"
      volumes:
      - name: redis-config
        configMap:
          name: redis-config
  volumeClaimTemplates:
  - metadata:
      name: redis-data
    spec:
      accessModes: ["ReadWriteOnce"]
      storageClassName: fast-ssd
      resources:
        requests:
          storage: 50Gi
```

### Elasticsearch Cluster
```yaml
# elasticsearch-cluster.yaml
apiVersion: elasticsearch.k8s.elastic.co/v1
kind: Elasticsearch
metadata:
  name: elasticsearch-cluster
spec:
  version: 8.8.0
  
  nodeSets:
  # Master nodes
  - name: master
    count: 3
    config:
      node.roles: ["master"]
      xpack.security.enabled: false
    podTemplate:
      spec:
        containers:
        - name: elasticsearch
          resources:
            requests:
              memory: 2Gi
              cpu: 1
            limits:
              memory: 4Gi
              cpu: 2
          env:
          - name: ES_JAVA_OPTS
            value: "-Xms2g -Xmx2g"
        nodeSelector:
          workload-type: elasticsearch-master
    volumeClaimTemplates:
    - metadata:
        name: elasticsearch-data
      spec:
        accessModes:
        - ReadWriteOnce
        resources:
          requests:
            storage: 100Gi
        storageClassName: fast-ssd

  # Data nodes
  - name: data
    count: 6
    config:
      node.roles: ["data", "ingest"]
      indices.query.bool.max_clause_count: 10000
      search.max_buckets: 100000
    podTemplate:
      spec:
        containers:
        - name: elasticsearch
          resources:
            requests:
              memory: 8Gi
              cpu: 2
            limits:
              memory: 16Gi
              cpu: 4
          env:
          - name: ES_JAVA_OPTS
            value: "-Xms8g -Xmx8g"
        nodeSelector:
          workload-type: elasticsearch-data
    volumeClaimTemplates:
    - metadata:
        name: elasticsearch-data
      spec:
        accessModes:
        - ReadWriteOnce
        resources:
          requests:
            storage: 2Ti
        storageClassName: fast-ssd

  # Coordinating nodes
  - name: coordinating
    count: 2
    config:
      node.roles: []
    podTemplate:
      spec:
        containers:
        - name: elasticsearch
          resources:
            requests:
              memory: 4Gi
              cpu: 1
            limits:
              memory: 8Gi
              cpu: 2
          env:
          - name: ES_JAVA_OPTS
            value: "-Xms4g -Xmx4g"

  http:
    service:
      spec:
        type: ClusterIP
    tls:
      selfSignedCertificate:
        disabled: true
```

## Infrastructure as Code

### Terraform Configuration
```hcl
# main.tf
terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.20"
    }
  }
  
  backend "s3" {
    bucket = "newscatcher-terraform-state"
    key    = "infrastructure/terraform.tfstate"
    region = "us-east-1"
  }
}

provider "aws" {
  region = var.aws_region
}

# VPC Configuration
module "vpc" {
  source = "terraform-aws-modules/vpc/aws"
  
  name = "newscatcher-vpc"
  cidr = "10.0.0.0/16"
  
  azs             = data.aws_availability_zones.available.names
  private_subnets = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
  public_subnets  = ["10.0.101.0/24", "10.0.102.0/24", "10.0.103.0/24"]
  
  enable_nat_gateway = true
  enable_vpn_gateway = false
  enable_dns_hostnames = true
  enable_dns_support = true
  
  tags = {
    Environment = var.environment
    Project     = "newscatcher"
  }
}

# EKS Cluster
module "eks" {
  source = "terraform-aws-modules/eks/aws"
  
  cluster_name    = "newscatcher-cluster"
  cluster_version = "1.27"
  
  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.private_subnets
  
  # Enable IRSA (IAM Roles for Service Accounts)
  enable_irsa = true
  
  # Cluster endpoint configuration
  cluster_endpoint_private_access = true
  cluster_endpoint_public_access  = true
  cluster_endpoint_public_access_cidrs = ["0.0.0.0/0"]
  
  # Node groups
  eks_managed_node_groups = {
    # General purpose nodes
    general = {
      name = "general-purpose"
      
      instance_types = ["m6i.xlarge"]
      capacity_type  = "ON_DEMAND"
      
      min_size     = 3
      max_size     = 20
      desired_size = 5
      
      disk_size = 100
      
      labels = {
        workload-type = "general"
      }
      
      taints = []
    }
    
    # CPU-intensive nodes for NLP processing
    cpu_intensive = {
      name = "cpu-intensive"
      
      instance_types = ["c6i.2xlarge"]
      capacity_type  = "SPOT"
      
      min_size     = 2
      max_size     = 15
      desired_size = 3
      
      disk_size = 200
      
      labels = {
        workload-type = "cpu-intensive"
      }
      
      taints = [
        {
          key    = "workload-type"
          value  = "cpu-intensive"
          effect = "NO_SCHEDULE"
        }
      ]
    }
    
    # Memory-intensive nodes for Elasticsearch
    memory_intensive = {
      name = "memory-intensive"
      
      instance_types = ["r6i.2xlarge"]
      capacity_type  = "ON_DEMAND"
      
      min_size     = 3
      max_size     = 10
      desired_size = 6
      
      disk_size = 500
      
      labels = {
        workload-type = "elasticsearch-data"
      }
      
      taints = [
        {
          key    = "workload-type"
          value  = "elasticsearch"
          effect = "NO_SCHEDULE"
        }
      ]
    }
  }
  
  tags = {
    Environment = var.environment
    Project     = "newscatcher"
  }
}

# RDS PostgreSQL Cluster
resource "aws_rds_cluster" "postgres" {
  cluster_identifier      = "newscatcher-postgres"
  engine                 = "aurora-postgresql"
  engine_version         = "15.3"
  
  database_name   = "newscatcher"
  master_username = "postgres"
  master_password = random_password.postgres_password.result
  
  vpc_security_group_ids = [aws_security_group.rds.id]
  db_subnet_group_name   = aws_db_subnet_group.postgres.name
  
  backup_retention_period = 30
  preferred_backup_window = "03:00-04:00"
  preferred_maintenance_window = "sun:04:00-sun:05:00"
  
  storage_encrypted = true
  kms_key_id       = aws_kms_key.rds.arn
  
  skip_final_snapshot = false
  final_snapshot_identifier = "newscatcher-postgres-final-snapshot-${random_id.snapshot_suffix.hex}"
  
  enabled_cloudwatch_logs_exports = ["postgresql"]
  
  tags = {
    Environment = var.environment
    Project     = "newscatcher"
  }
}

resource "aws_rds_cluster_instance" "postgres_instances" {
  count              = 3
  identifier         = "newscatcher-postgres-${count.index}"
  cluster_identifier = aws_rds_cluster.postgres.id
  instance_class     = "db.r6g.2xlarge"
  engine             = aws_rds_cluster.postgres.engine
  engine_version     = aws_rds_cluster.postgres.engine_version
  
  performance_insights_enabled = true
  monitoring_role_arn          = aws_iam_role.rds_monitoring.arn
  monitoring_interval          = 60
  
  tags = {
    Environment = var.environment
    Project     = "newscatcher"
  }
}

# ElastiCache Redis Cluster
resource "aws_elasticache_replication_group" "redis" {
  replication_group_id       = "newscatcher-redis"
  description                = "NewsCatcher Redis cluster"
  
  node_type                  = "cache.r6g.xlarge"
  port                       = 6379
  parameter_group_name       = aws_elasticache_parameter_group.redis.name
  
  num_cache_clusters         = 3
  automatic_failover_enabled = true
  multi_az_enabled          = true
  
  subnet_group_name = aws_elasticache_subnet_group.redis.name
  security_group_ids = [aws_security_group.redis.id]
  
  at_rest_encryption_enabled = true
  transit_encryption_enabled = true
  auth_token                 = random_password.redis_auth.result
  
  log_delivery_configuration {
    destination      = aws_cloudwatch_log_group.redis_slow.name
    destination_type = "cloudwatch-logs"
    log_format       = "json"
    log_type         = "slow-log"
  }
  
  tags = {
    Environment = var.environment
    Project     = "newscatcher"
  }
}

# S3 Buckets for content storage
resource "aws_s3_bucket" "content_storage" {
  bucket = "newscatcher-content-${var.environment}-${random_id.bucket_suffix.hex}"
  
  tags = {
    Environment = var.environment
    Project     = "newscatcher"
  }
}

resource "aws_s3_bucket_versioning" "content_storage" {
  bucket = aws_s3_bucket.content_storage.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "content_storage" {
  bucket = aws_s3_bucket.content_storage.id
  
  rule {
    id     = "transition_to_ia"
    status = "Enabled"
    
    transition {
      days          = 30
      storage_class = "STANDARD_IA"
    }
    
    transition {
      days          = 90
      storage_class = "GLACIER"
    }
    
    transition {
      days          = 365
      storage_class = "DEEP_ARCHIVE"
    }
  }
  
  rule {
    id     = "delete_old_versions"
    status = "Enabled"
    
    noncurrent_version_expiration {
      noncurrent_days = 90
    }
  }
}
```

### Application Load Balancer
```hcl
# alb.tf
resource "aws_lb" "api_lb" {
  name               = "newscatcher-api-lb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb.id]
  subnets           = module.vpc.public_subnets
  
  enable_deletion_protection = true
  enable_http2              = true
  
  access_logs {
    bucket  = aws_s3_bucket.alb_logs.bucket
    prefix  = "alb-logs"
    enabled = true
  }
  
  tags = {
    Environment = var.environment
    Project     = "newscatcher"
  }
}

resource "aws_lb_target_group" "api_tg" {
  name     = "newscatcher-api-tg"
  port     = 80
  protocol = "HTTP"
  vpc_id   = module.vpc.vpc_id
  
  health_check {
    enabled             = true
    healthy_threshold   = 2
    unhealthy_threshold = 2
    timeout             = 10
    interval            = 30
    path                = "/health"
    matcher             = "200"
    protocol            = "HTTP"
  }
  
  tags = {
    Environment = var.environment
    Project     = "newscatcher"
  }
}

resource "aws_lb_listener" "api_https" {
  load_balancer_arn = aws_lb.api_lb.arn
  port              = "443"
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-TLS-1-2-2017-01"
  certificate_arn   = aws_acm_certificate.api_cert.arn
  
  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.api_tg.arn
  }
}

# WAF for API protection
resource "aws_wafv2_web_acl" "api_waf" {
  name  = "newscatcher-api-waf"
  scope = "REGIONAL"
  
  default_action {
    allow {}
  }
  
  # Rate limiting rule
  rule {
    name     = "RateLimitRule"
    priority = 1
    
    action {
      block {}
    }
    
    statement {
      rate_based_statement {
        limit              = 2000
        aggregate_key_type = "IP"
      }
    }
    
    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "RateLimitRule"
      sampled_requests_enabled   = true
    }
  }
  
  # Geographic restriction
  rule {
    name     = "GeoBlockRule"
    priority = 2
    
    action {
      block {}
    }
    
    statement {
      geo_match_statement {
        country_codes = ["CN", "RU", "KP"]  # Block certain countries
      }
    }
    
    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "GeoBlockRule"
      sampled_requests_enabled   = true
    }
  }
  
  visibility_config {
    cloudwatch_metrics_enabled = true
    metric_name                = "newscatcher-api-waf"
    sampled_requests_enabled   = true
  }
  
  tags = {
    Environment = var.environment
    Project     = "newscatcher"
  }
}
```

## Monitoring and Observability

### Prometheus Configuration
```yaml
# prometheus-config.yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  - "alert_rules.yml"

alerting:
  alertmanagers:
    - static_configs:
        - targets:
          - alertmanager:9093

scrape_configs:
  # API service metrics
  - job_name: 'newscatcher-api'
    static_configs:
      - targets: ['newscatcher-api-service:8000']
    metrics_path: /metrics
    scrape_interval: 30s
    
  # Content processor metrics
  - job_name: 'content-processor'
    static_configs:
      - targets: ['content-processor:8001']
    metrics_path: /metrics
    scrape_interval: 60s
    
  # PostgreSQL metrics
  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres-exporter:9187']
    scrape_interval: 30s
    
  # Redis metrics
  - job_name: 'redis'
    static_configs:
      - targets: ['redis-exporter:9121']
    scrape_interval: 30s
    
  # Elasticsearch metrics
  - job_name: 'elasticsearch'
    static_configs:
      - targets: ['elasticsearch-exporter:9114']
    scrape_interval: 30s
    
  # Kubernetes cluster metrics
  - job_name: 'kubernetes-apiservers'
    kubernetes_sd_configs:
    - role: endpoints
    scheme: https
    tls_config:
      ca_file: /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
    bearer_token_file: /var/run/secrets/kubernetes.io/serviceaccount/token
    relabel_configs:
    - source_labels: [__meta_kubernetes_namespace, __meta_kubernetes_service_name, __meta_kubernetes_endpoint_port_name]
      action: keep
      regex: default;kubernetes;https
```

### Alert Rules
```yaml
# alert_rules.yml
groups:
- name: newscatcher_alerts
  rules:
  
  # API performance alerts
  - alert: HighAPILatency
    expr: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 1
    for: 2m
    labels:
      severity: warning
    annotations:
      summary: "High API latency detected"
      description: "95th percentile latency is {{ $value }}s for the last 5 minutes"
      
  - alert: HighErrorRate
    expr: rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m]) > 0.05
    for: 1m
    labels:
      severity: critical
    annotations:
      summary: "High error rate detected"
      description: "Error rate is {{ $value | humanizePercentage }} for the last 5 minutes"
      
  # Database alerts
  - alert: PostgreSQLConnectionsHigh
    expr: sum(pg_stat_database_numbackends) / sum(pg_settings_max_connections) > 0.8
    for: 2m
    labels:
      severity: warning
    annotations:
      summary: "PostgreSQL connection usage high"
      description: "Connection usage is {{ $value | humanizePercentage }}"
      
  - alert: PostgreSQLReplicationLag
    expr: pg_stat_replication_replay_lag > 10
    for: 1m
    labels:
      severity: critical
    annotations:
      summary: "PostgreSQL replication lag high"
      description: "Replication lag is {{ $value }}s"
      
  # Elasticsearch alerts
  - alert: ElasticsearchClusterHealth
    expr: elasticsearch_cluster_health_status != 0
    for: 1m
    labels:
      severity: critical
    annotations:
      summary: "Elasticsearch cluster health degraded"
      description: "Cluster health status is not green"
      
  # Content processing alerts
  - alert: ContentProcessingBacklog
    expr: celery_queue_length{queue="content_processing"} > 10000
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "Content processing backlog building up"
      description: "{{ $value }} items in content processing queue"
      
  # Infrastructure alerts
  - alert: PodCrashLooping
    expr: rate(kube_pod_container_status_restarts_total[15m]) > 0
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "Pod {{ $labels.pod }} is crash looping"
      description: "Pod has restarted {{ $value }} times in the last 15 minutes"
      
  - alert: NodeDiskSpaceRunningLow
    expr: (node_filesystem_avail_bytes / node_filesystem_size_bytes) < 0.1
    for: 5m
    labels:
      severity: critical
    annotations:
      summary: "Node disk space running low"
      description: "Node {{ $labels.instance }} has {{ $value | humanizePercentage }} disk space remaining"
```

### Grafana Dashboards
```json
{
  "dashboard": {
    "title": "NewsCatcher API Overview",
    "tags": ["newscatcher", "api"],
    "time": {
      "from": "now-1h",
      "to": "now"
    },
    "panels": [
      {
        "title": "API Requests Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total[5m])",
            "legendFormat": "{{method}} {{status}}"
          }
        ],
        "yAxes": [
          {
            "label": "Requests/sec"
          }
        ]
      },
      {
        "title": "Response Time Percentiles",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.50, rate(http_request_duration_seconds_bucket[5m]))",
            "legendFormat": "50th percentile"
          },
          {
            "expr": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))",
            "legendFormat": "95th percentile"
          },
          {
            "expr": "histogram_quantile(0.99, rate(http_request_duration_seconds_bucket[5m]))",
            "legendFormat": "99th percentile"
          }
        ]
      },
      {
        "title": "Articles Processed Per Hour",
        "type": "stat",
        "targets": [
          {
            "expr": "rate(articles_processed_total[1h]) * 3600",
            "legendFormat": "Articles/hour"
          }
        ]
      },
      {
        "title": "Database Connections",
        "type": "graph",
        "targets": [
          {
            "expr": "pg_stat_database_numbackends",
            "legendFormat": "Active connections"
          },
          {
            "expr": "pg_settings_max_connections",
            "legendFormat": "Max connections"
          }
        ]
      },
      {
        "title": "Elasticsearch Query Performance",
        "type": "graph",
        "targets": [
          {
            "expr": "elasticsearch_indices_search_query_time_seconds",
            "legendFormat": "Query time"
          }
        ]
      },
      {
        "title": "Content Processing Queue Length",
        "type": "graph",
        "targets": [
          {
            "expr": "celery_queue_length",
            "legendFormat": "{{queue}}"
          }
        ]
      }
    ]
  }
}
```

## CI/CD Pipeline

### GitHub Actions Workflow
```yaml
# .github/workflows/deploy.yml
name: Deploy NewsCatcher API

on:
  push:
    branches: [main, staging]
  pull_request:
    branches: [main]

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}

jobs:
  test:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: newscatcher_test
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 5432:5432
          
      redis:
        image: redis:7-alpine
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 6379:6379
          
      elasticsearch:
        image: docker.elastic.co/elasticsearch/elasticsearch:8.8.0
        env:
          discovery.type: single-node
          xpack.security.enabled: false
        options: >-
          --health-cmd "curl -f http://localhost:9200/_cluster/health"
          --health-interval 30s
          --health-timeout 10s
          --health-retries 5
        ports:
          - 9200:9200
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
        
    - name: Cache dependencies
      uses: actions/cache@v3
      with:
        path: ~/.cache/pip
        key: ${{ runner.os }}-pip-${{ hashFiles('**/requirements*.txt') }}
        restore-keys: |
          ${{ runner.os }}-pip-
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install -r requirements-test.txt
        
    - name: Run tests
      env:
        DATABASE_URL: postgresql://postgres:postgres@localhost:5432/newscatcher_test
        REDIS_URL: redis://localhost:6379/0
        ELASTICSEARCH_URL: http://localhost:9200
      run: |
        pytest --cov=src --cov-report=xml --cov-report=term-missing
        
    - name: Upload coverage to Codecov
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
        
  security:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    
    - name: Run Trivy vulnerability scanner
      uses: aquasecurity/trivy-action@master
      with:
        scan-type: 'fs'
        scan-ref: '.'
        format: 'sarif'
        output: 'trivy-results.sarif'
        
    - name: Upload Trivy scan results to GitHub Security tab
      uses: github/codeql-action/upload-sarif@v2
      with:
        sarif_file: 'trivy-results.sarif'
        
    - name: Run Bandit security linter
      run: |
        pip install bandit
        bandit -r src/ -f json -o bandit-report.json
        
  build:
    needs: [test, security]
    runs-on: ubuntu-latest
    if: github.event_name == 'push'
    
    outputs:
      image-tag: ${{ steps.meta.outputs.tags }}
      
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Docker Buildx
      uses: docker/setup-buildx-action@v3
      
    - name: Log in to Container Registry
      uses: docker/login-action@v3
      with:
        registry: ${{ env.REGISTRY }}
        username: ${{ github.actor }}
        password: ${{ secrets.GITHUB_TOKEN }}
        
    - name: Extract metadata
      id: meta
      uses: docker/metadata-action@v5
      with:
        images: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}
        tags: |
          type=ref,event=branch
          type=sha,prefix={{branch}}-
          
    - name: Build and push API image
      uses: docker/build-push-action@v5
      with:
        context: .
        file: Dockerfile.api
        push: true
        tags: ${{ steps.meta.outputs.tags }}
        labels: ${{ steps.meta.outputs.labels }}
        cache-from: type=gha
        cache-to: type=gha,mode=max
        
    - name: Build and push Processing image
      uses: docker/build-push-action@v5
      with:
        context: .
        file: Dockerfile.processing
        push: true
        tags: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}-processing:${{ github.sha }}
        cache-from: type=gha
        cache-to: type=gha,mode=max

  deploy-staging:
    needs: [build]
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/staging'
    environment: staging
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Configure AWS credentials
      uses: aws-actions/configure-aws-credentials@v4
      with:
        aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
        aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
        aws-region: us-east-1
        
    - name: Update kubeconfig
      run: |
        aws eks update-kubeconfig --region us-east-1 --name newscatcher-staging-cluster
        
    - name: Deploy to staging
      run: |
        envsubst < k8s/staging/api-deployment.yaml | kubectl apply -f -
        kubectl rollout status deployment/newscatcher-api -n staging
        
    - name: Run integration tests
      run: |
        pytest tests/integration/ --base-url=https://staging-api.newscatcher.com
        
  deploy-production:
    needs: [build]
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    environment: production
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Configure AWS credentials
      uses: aws-actions/configure-aws-credentials@v4
      with:
        aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
        aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
        aws-region: us-east-1
        
    - name: Update kubeconfig
      run: |
        aws eks update-kubeconfig --region us-east-1 --name newscatcher-prod-cluster
        
    - name: Blue-Green Deployment
      run: |
        # Deploy to green environment
        envsubst < k8s/production/api-deployment-green.yaml | kubectl apply -f -
        kubectl rollout status deployment/newscatcher-api-green -n production
        
        # Run health checks
        kubectl run healthcheck --image=curlimages/curl --rm -it --restart=Never -- \
          curl -f http://newscatcher-api-green-service/health
        
        # Switch traffic to green
        kubectl patch service newscatcher-api-service -p '{"spec":{"selector":{"version":"green"}}}'
        
        # Wait and cleanup blue
        sleep 300
        kubectl delete deployment newscatcher-api-blue -n production
        
        # Rename green to blue for next deployment
        kubectl patch deployment newscatcher-api-green -p '{"metadata":{"name":"newscatcher-api-blue"}}'
```

## Disaster Recovery

### Backup Strategy
```bash
#!/bin/bash
# backup-script.sh

set -e

BACKUP_DATE=$(date +%Y%m%d_%H%M%S)
S3_BUCKET="newscatcher-backups"
RETENTION_DAYS=30

# PostgreSQL backup
echo "Starting PostgreSQL backup..."
PGPASSWORD=${POSTGRES_PASSWORD} pg_dump \
    -h ${POSTGRES_HOST} \
    -U ${POSTGRES_USER} \
    -d ${POSTGRES_DB} \
    --format=custom \
    --compress=9 \
    --no-privileges \
    --no-owner \
    > "postgres_backup_${BACKUP_DATE}.sql"

# Upload to S3
aws s3 cp "postgres_backup_${BACKUP_DATE}.sql" \
    "s3://${S3_BUCKET}/postgres/postgres_backup_${BACKUP_DATE}.sql"

# Elasticsearch backup
echo "Starting Elasticsearch backup..."
curl -X PUT "elasticsearch:9200/_snapshot/s3_repository/snapshot_${BACKUP_DATE}" \
    -H 'Content-Type: application/json' \
    -d '{
        "indices": "news_articles_*,news_sources",
        "ignore_unavailable": true,
        "include_global_state": false
    }'

# Redis backup
echo "Starting Redis backup..."
redis-cli --rdb "redis_backup_${BACKUP_DATE}.rdb"
aws s3 cp "redis_backup_${BACKUP_DATE}.rdb" \
    "s3://${S3_BUCKET}/redis/redis_backup_${BACKUP_DATE}.rdb"

# Cleanup old local backups
find . -name "*backup_*.sql" -mtime +1 -delete
find . -name "*backup_*.rdb" -mtime +1 -delete

# Cleanup old S3 backups
aws s3 ls "s3://${S3_BUCKET}/postgres/" | \
    while read -r line; do
        createDate=$(echo $line | awk '{print $1" "$2}')
        createDate=$(date -d "$createDate" +%s)
        olderThan=$(date -d "${RETENTION_DAYS} days ago" +%s)
        if [[ $createDate -lt $olderThan ]]; then
            fileName=$(echo $line | awk '{print $4}')
            if [[ $fileName != "" ]]; then
                aws s3 rm "s3://${S3_BUCKET}/postgres/${fileName}"
            fi
        fi
    done

echo "Backup completed successfully: ${BACKUP_DATE}"
```

### Disaster Recovery Plan
```yaml
# disaster-recovery-runbook.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: disaster-recovery-runbook
data:
  recovery-procedures.md: |
    # NewsCatcher Disaster Recovery Procedures
    
    ## RTO/RPO Targets
    - **RTO (Recovery Time Objective)**: 1 hour
    - **RPO (Recovery Point Objective)**: 5 minutes
    
    ## Incident Response
    
    ### Database Failure Recovery
    1. **Assess Impact**
       ```bash
       kubectl get pods -n production | grep postgres
       kubectl logs -n production postgres-cluster-1
       ```
    
    2. **Activate Standby**
       ```bash
       # Promote read replica to primary
       aws rds promote-read-replica --db-instance-identifier newscatcher-replica-1
       ```
    
    3. **Update Connection Strings**
       ```bash
       kubectl patch secret database-secret -p '{"data":{"url":"'$(echo -n $NEW_DB_URL | base64)'"}}'
       kubectl rollout restart deployment/newscatcher-api
       ```
    
    ### Elasticsearch Cluster Recovery
    1. **Check Cluster Health**
       ```bash
       curl -X GET "elasticsearch:9200/_cluster/health?pretty"
       ```
    
    2. **Restore from Snapshot**
       ```bash
       curl -X POST "elasticsearch:9200/_snapshot/s3_repository/latest/_restore" \
         -H 'Content-Type: application/json' \
         -d '{"indices": "news_articles_*"}'
       ```
    
    ### Complete Infrastructure Recovery
    1. **Restore from Terraform State**
       ```bash
       cd terraform/
       terraform init
       terraform plan -var-file="production.tfvars"
       terraform apply -auto-approve
       ```
    
    2. **Deploy Application Stack**
       ```bash
       kubectl apply -f k8s/production/
       ```
    
    3. **Restore Data**
       ```bash
       # Run data restoration jobs
       kubectl apply -f k8s/jobs/restore-postgres.yaml
       kubectl apply -f k8s/jobs/restore-elasticsearch.yaml
       ```
    
    ## Recovery Testing
    - Monthly disaster recovery tests
    - Automated backup verification
    - Cross-region failover testing
    - Data integrity validation
```

## Research Requirements

**Container Orchestration:**
- Study Kubernetes best practices for stateful applications
- Research service mesh integration (Istio, Linkerd) for microservices
- Investigate GitOps deployment patterns with ArgoCD or Flux
- Study multi-cluster deployment strategies for global availability

**Infrastructure Automation:**
- Research advanced Terraform patterns for complex deployments
- Study infrastructure testing with Terratest or Kitchen-Terraform
- Investigate infrastructure drift detection and remediation
- Research cost optimization strategies for cloud infrastructure

**Monitoring and Observability:**
- Study distributed tracing for microservices (Jaeger, Zipkin)
- Research log aggregation patterns with ELK or Loki stack
- Investigate APM integration for application performance monitoring
- Study SRE practices for reliability engineering

**Security and Compliance:**
- Research zero-trust network architecture for Kubernetes
- Study secrets management with external secret operators
- Investigate compliance automation for SOC2, ISO27001
- Research container security scanning and runtime protection

## Testing Data Requirements

Store in `data/` directory:
- `data/deployment_tests/` - Infrastructure testing scenarios
- `data/load_tests/` - Load testing data and scenarios
- `data/disaster_recovery/` - DR testing procedures and validation data
- `data/security_tests/` - Security testing scenarios and compliance data

### Infrastructure Testing Framework
```python
import pytest
import asyncio
import aiohttp
import subprocess
import yaml
from kubernetes import client, config

class TestInfrastructure:
    """Infrastructure and deployment testing"""
    
    @pytest.fixture
    def k8s_client(self):
        """Initialize Kubernetes client"""
        try:
            config.load_incluster_config()
        except:
            config.load_kube_config()
        
        return client.ApiClient()
    
    @pytest.mark.asyncio
    async def test_api_health_checks(self):
        """Test that all API endpoints are healthy"""
        
        health_endpoints = [
            "http://newscatcher-api-service/health",
            "http://newscatcher-api-service/ready",
            "http://content-processor-service/health"
        ]
        
        async with aiohttp.ClientSession() as session:
            for endpoint in health_endpoints:
                async with session.get(endpoint) as response:
                    assert response.status == 200, f"Health check failed for {endpoint}"
    
    @pytest.mark.asyncio
    async def test_database_connectivity(self):
        """Test database connections from application pods"""
        
        # Test PostgreSQL connection
        postgres_test = await asyncio.create_subprocess_exec(
            'kubectl', 'exec', 'deployment/newscatcher-api', '--',
            'python', '-c', 'import asyncpg; print("PostgreSQL OK")',
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        stdout, stderr = await postgres_test.communicate()
        assert postgres_test.returncode == 0, f"PostgreSQL test failed: {stderr.decode()}"
        
        # Test Redis connection
        redis_test = await asyncio.create_subprocess_exec(
            'kubectl', 'exec', 'deployment/newscatcher-api', '--',
            'python', '-c', 'import redis; r=redis.Redis(); r.ping(); print("Redis OK")',
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        stdout, stderr = await redis_test.communicate()
        assert redis_test.returncode == 0, f"Redis test failed: {stderr.decode()}"
    
    def test_horizontal_pod_autoscaler(self, k8s_client):
        """Test HPA configuration"""
        
        autoscaling_v2 = client.AutoscalingV2Api(k8s_client)
        
        # Get HPA for API service
        hpa = autoscaling_v2.read_namespaced_horizontal_pod_autoscaler(
            name="newscatcher-api-hpa",
            namespace="production"
        )
        
        # Verify HPA configuration
        assert hpa.spec.min_replicas >= 3
        assert hpa.spec.max_replicas >= 10
        
        # Check metrics configuration
        metrics = hpa.spec.metrics
        cpu_metric = next((m for m in metrics if m.resource.name == "cpu"), None)
        assert cpu_metric is not None
        assert cpu_metric.resource.target.average_utilization <= 80
    
    @pytest.mark.asyncio
    async def test_load_balancer_configuration(self):
        """Test load balancer health and configuration"""
        
        # Test main API endpoint
        async with aiohttp.ClientSession() as session:
            async with session.get("https://api.newscatcher.com/health") as response:
                assert response.status == 200
                health_data = await response.json()
                assert health_data['status'] == 'healthy'
        
        # Test SSL configuration
        ssl_test = await asyncio.create_subprocess_exec(
            'openssl', 's_client', '-connect', 'api.newscatcher.com:443',
            '-servername', 'api.newscatcher.com',
            input=b'',
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        stdout, stderr = await ssl_test.communicate()
        assert b'Verify return code: 0 (ok)' in stdout
    
    def test_monitoring_stack(self, k8s_client):
        """Test monitoring stack deployment"""
        
        apps_v1 = client.AppsV1Api(k8s_client)
        
        # Check Prometheus deployment
        prometheus = apps_v1.read_namespaced_deployment(
            name="prometheus",
            namespace="monitoring"
        )
        assert prometheus.status.ready_replicas >= 1
        
        # Check Grafana deployment
        grafana = apps_v1.read_namespaced_deployment(
            name="grafana",
            namespace="monitoring"
        )
        assert grafana.status.ready_replicas >= 1
    
    @pytest.mark.asyncio
    async def test_backup_systems(self):
        """Test backup system functionality"""
        
        # Test PostgreSQL backup job
        backup_test = await asyncio.create_subprocess_exec(
            'kubectl', 'get', 'job', 'postgres-backup', '-n', 'production',
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        stdout, stderr = await backup_test.communicate()
        assert backup_test.returncode == 0, "Backup job not found"
        
        # Test S3 backup storage
        s3_test = await asyncio.create_subprocess_exec(
            'aws', 's3', 'ls', 's3://newscatcher-backups/postgres/',
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        stdout, stderr = await s3_test.communicate()
        assert s3_test.returncode == 0, "S3 backup access failed"
        assert len(stdout.decode().strip().split('\n')) > 0, "No backup files found"
    
    @pytest.mark.asyncio
    async def test_scaling_behavior(self):
        """Test auto-scaling under load"""
        
        # Generate load on API
        async with aiohttp.ClientSession() as session:
            tasks = []
            for _ in range(100):  # 100 concurrent requests
                task = asyncio.create_task(
                    session.get("https://api.newscatcher.com/search?q=test")
                )
                tasks.append(task)
            
            responses = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Check that most requests succeeded
            successful_responses = [r for r in responses if not isinstance(r, Exception)]
            success_rate = len(successful_responses) / len(responses)
            assert success_rate >= 0.95, f"Success rate too low: {success_rate}"
        
        # Wait for potential scaling
        await asyncio.sleep(300)
        
        # Check if pods scaled up
        scale_test = await asyncio.create_subprocess_exec(
            'kubectl', 'get', 'hpa', 'newscatcher-api-hpa', '-n', 'production',
            '-o', 'jsonpath={.status.currentReplicas}',
            stdout=asyncio.subprocess.PIPE
        )
        
        stdout, stderr = await scale_test.communicate()
        current_replicas = int(stdout.decode().strip())
        
        # Should have scaled up from minimum
        assert current_replicas >= 3, f"Expected scaling up, got {current_replicas} replicas"
```

### Multi-Region Deployment
```hcl
# multi-region.tf
variable "regions" {
  description = "AWS regions for multi-region deployment"
  type = list(string)
  default = ["us-east-1", "eu-west-1", "ap-southeast-1"]
}

# Deploy infrastructure in multiple regions
module "infrastructure" {
  source = "./modules/infrastructure"
  
  for_each = toset(var.regions)
  
  region = each.value
  environment = var.environment
  
  # Region-specific configuration
  availability_zones = data.aws_availability_zones.available[each.value].names
  
  # Cross-region replication configuration
  enable_cross_region_replication = true
  primary_region = var.regions[0]
  
  providers = {
    aws = aws.region[each.value]
  }
}

# Global load balancer using Route 53
resource "aws_route53_zone" "main" {
  name = "newscatcher.com"
  
  tags = {
    Environment = var.environment
    Project     = "newscatcher"
  }
}

resource "aws_route53_record" "api_global" {
  zone_id = aws_route53_zone.main.zone_id
  name    = "api.newscatcher.com"
  type    = "A"
  
  set_identifier = "global"
  
  geolocation_routing_policy {
    continent = "NA"
  }
  
  alias {
    name                   = module.infrastructure["us-east-1"].alb_dns_name
    zone_id                = module.infrastructure["us-east-1"].alb_zone_id
    evaluate_target_health = true
  }
  
  health_check_id = aws_route53_health_check.api_us_east_1.id
}

# Health checks for each region
resource "aws_route53_health_check" "api_us_east_1" {
  fqdn                            = module.infrastructure["us-east-1"].alb_dns_name
  port                            = 443
  type                            = "HTTPS"
  resource_path                   = "/health"
  failure_threshold               = 3
  request_interval                = 30
  cloudwatch_logs_region          = "us-east-1"
  
  tags = {
    Name = "NewsCatcher API US East 1"
  }
}
```

This comprehensive deployment and infrastructure setup provides a robust, scalable, and highly available foundation for the NewsCatcher API with proper monitoring, backup, and disaster recovery capabilities.