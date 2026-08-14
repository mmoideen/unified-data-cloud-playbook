# Runbook: Production Deployment

## Deployment Architecture

```
┌─────────────────┐
│   VPC           │
│  ┌───────────┐  │
│  │ RDS       │  │  PostgreSQL (Multi-AZ)
│  │ PostgreSQL│  │
│  └─────┬─────┘  │
│        │        │
│  ┌─────▼─────┐  │
│  │ ECS/Fargate│  │  MCP Servers (Employee, Finance, Analytics)
│  │ MCP Servers│  │
│  └─────┬─────┘  │
│        │        │
│  ┌─────▼─────┐  │
│  │ ALB       │  │  Application Load Balancer
│  └───────────┘  │
└─────────────────┘
```

## Prerequisites

- AWS account with appropriate permissions
- Terraform 1.6+
- AWS CLI configured
- Docker for building container images
- ECR repository for container images

## Deployment Steps

### 1. Infrastructure Provisioning

```bash
# Navigate to Terraform directory
cd infra/terraform/examples/aws

# Initialize Terraform
terraform init

# Create terraform.tfvars
cat > terraform.tfvars <<EOF
environment = "production"
aws_region = "us-east-1"
database_name = "unified_data_cloud_prod"
database_instance_class = "db.r6g.xlarge"
database_allocated_storage = 500
mcp_server_count = 3
mcp_server_cpu = 2048
mcp_server_memory = 4096
enable_multi_az = true
enable_backup = true
backup_retention_period = 30
EOF

# Review plan
terraform plan

# Apply infrastructure
terraform apply
```

### 2. Database Migration

```bash
# Export database connection from Terraform output
export DB_HOST=$(terraform output -raw database_endpoint)
export DB_NAME=$(terraform output -raw database_name)
export DB_USER=$(terraform output -raw database_username)
export DB_PASSWORD=$(terraform output -raw database_password)

# Run initialization script
psql "host=$DB_HOST dbname=$DB_NAME user=$DB_USER password=$DB_PASSWORD" < infra/docker/init-db.sql

# Run dbt migrations
cd models
dbt run --profiles-dir . --target prod
dbt test --profiles-dir . --target prod
```

### 3. Container Image Build and Push

```bash
# Login to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com

# Build images for each MCP server
docker build -t udc-employee-server -f infra/docker/Dockerfile.employee .
docker build -t udc-finance-server -f infra/docker/Dockerfile.finance .
docker build -t udc-analytics-server -f infra/docker/Dockerfile.analytics .

# Tag images
docker tag udc-employee-server:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/udc-employee-server:latest
docker tag udc-finance-server:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/udc-finance-server:latest
docker tag udc-analytics-server:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/udc-analytics-server:latest

# Push images
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/udc-employee-server:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/udc-finance-server:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/udc-analytics-server:latest
```

### 4. Deploy MCP Servers

```bash
# Update ECS services to use new images
aws ecs update-service \
  --cluster udc-cluster \
  --service employee-server \
  --force-new-deployment

aws ecs update-service \
  --cluster udc-cluster \
  --service finance-server \
  --force-new-deployment

aws ecs update-service \
  --cluster udc-cluster \
  --service analytics-server \
  --force-new-deployment

# Monitor deployment
aws ecs wait services-stable --cluster udc-cluster --services employee-server finance-server analytics-server
```

### 5. Smoke Tests

```bash
# Test employee server
curl -X POST https://mcp.yourcompany.com/employee \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"tool":"search_employees","arguments":{"limit":5}}'

# Test finance server
curl -X POST https://mcp.yourcompany.com/finance \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"tool":"get_budget_variance","arguments":{"fiscal_year":2024}}'

# Test analytics server
curl -X POST https://mcp.yourcompany.com/analytics \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"tool":"get_employee_insights","arguments":{"limit":10}}'
```

## Environment-Specific Configuration

### Production

```bash
# .env.production
DATABASE_HOST=<rds-endpoint>
DATABASE_PORT=5432
DATABASE_NAME=unified_data_cloud_prod
DATABASE_USER=<from-secrets-manager>
DATABASE_PASSWORD=<from-secrets-manager>

MCP_AUTH_ENABLED=true
MCP_API_KEY=<from-secrets-manager>

LOG_LEVEL=INFO
LOG_FORMAT=json

ENABLE_AUDIT_LOGGING=true
ENABLE_DATA_LINEAGE=true
ENABLE_SCD_TYPE_2=true
```

### Staging

```bash
# .env.staging
DATABASE_HOST=<staging-rds-endpoint>
DATABASE_PORT=5432
DATABASE_NAME=unified_data_cloud_staging
DATABASE_USER=<from-secrets-manager>
DATABASE_PASSWORD=<from-secrets-manager>

MCP_AUTH_ENABLED=true
MCP_API_KEY=<staging-api-key>

LOG_LEVEL=DEBUG
LOG_FORMAT=json

ENABLE_AUDIT_LOGGING=true
ENABLE_DATA_LINEAGE=true
ENABLE_SCD_TYPE_2=false
```

## Rollback Procedure

### Rolling Back Infrastructure

```bash
# Revert to previous Terraform state
terraform apply -auto-approve \
  -var-file="terraform.tfvars" \
  -target="aws_ecs_service.mcp_servers"
```

### Rolling Back Database Migrations

```bash
# Identify migration to rollback to
dbt ls --select state:modified --state ./target

# Rollback dbt models
# Note: dbt does not support automated rollback
# Manually restore from RDS snapshot or rerun previous dbt version

# Restore from snapshot
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier udc-restore-$(date +%Y%m%d) \
  --db-snapshot-identifier <snapshot-id>
```

### Rolling Back Container Images

```bash
# Deploy previous image tag
aws ecs update-service \
  --cluster udc-cluster \
  --service employee-server \
  --task-definition employee-server:PREVIOUS_VERSION

# Monitor rollback
aws ecs wait services-stable --cluster udc-cluster --services employee-server
```

## Monitoring and Alerts

### CloudWatch Dashboards

Create dashboards for:
- MCP Server Request Rate
- MCP Server Error Rate
- MCP Server Latency (p50, p99, p99.9)
- Database Connections
- Database CPU and Memory
- Pipeline Success Rate

### Critical Alerts

```bash
# High error rate
aws cloudwatch put-metric-alarm \
  --alarm-name mcp-high-error-rate \
  --metric-name Errors \
  --namespace AWS/ECS \
  --statistic Sum \
  --period 300 \
  --threshold 10 \
  --comparison-operator GreaterThanThreshold

# Database CPU high
aws cloudwatch put-metric-alarm \
  --alarm-name rds-high-cpu \
  --metric-name CPUUtilization \
  --namespace AWS/RDS \
  --statistic Average \
  --period 300 \
  --threshold 80 \
  --comparison-operator GreaterThanThreshold
```

## Disaster Recovery

### RDS Backup Strategy

- Automated daily snapshots (retained 30 days)
- Transaction logs backed up every 5 minutes
- Cross-region replication to us-west-2
- Point-in-time recovery window: 30 days

### Recovery Time Objective (RTO)

- **Target RTO**: 4 hours
- **Target RPO**: 5 minutes

### Recovery Procedure

```bash
# 1. Restore RDS from snapshot
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier udc-dr-instance \
  --db-snapshot-identifier <latest-snapshot>

# 2. Update DNS to point to DR region
# (Manual step via Route 53 or automated failover)

# 3. Deploy MCP servers in DR region
terraform apply -var="aws_region=us-west-2"

# 4. Verify functionality
./scripts/smoke_tests.sh
```

## Post-Deployment Checklist

- [ ] All smoke tests pass
- [ ] CloudWatch dashboards show healthy metrics
- [ ] No critical alerts triggered
- [ ] Database connections stable
- [ ] MCP servers responding within SLA (p99 < 500ms)
- [ ] dbt tests pass on production data
- [ ] Audit logging capturing events
- [ ] Lineage tracking operational
- [ ] Backup jobs running successfully
- [ ] Documentation updated with deployment details
