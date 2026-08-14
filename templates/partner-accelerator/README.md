# Partner Accelerator Template

## Overview

This template accelerates partner deployments of the unified data cloud. Fork this repository, customize for your client's domain, and deploy in days.

## Customization Checklist

### 1. Schema Customization

**Replace HCM/Finance schemas with client domain**:

```bash
# Example: Retail domain (products, inventory, sales)
cp packages/schemas/employee.py packages/schemas/product.py

# Edit product.py to define:
# - Product model (SKU, name, category, price)
# - Inventory model (warehouse, quantity, reorder_point)
# - Sales model (transaction, customer, revenue)
```

**Update dbt models**:

```bash
# Rename and adapt models
mv models/models/hcm models/models/retail
mv models/models/finance models/models/sales

# Update dbt_project.yml to reference new model paths
```

### 2. Source System Integration

**Configure extractors for client data sources**:

```python
# pipelines/extract/client_api_extractor.py
class ClientAPIExtractor(BaseExtractor):
    def __init__(self, api_url: str, api_key: str):
        self.api_url = api_url
        self.api_key = api_key

    async def extract(self) -> pd.DataFrame:
        # Fetch data from client API
        response = await httpx.get(
            f"{self.api_url}/products",
            headers={"Authorization": f"Bearer {self.api_key}"}
        )
        return pd.DataFrame(response.json())
```

### 3. MCP Server Customization

**Adapt MCP servers for client use cases**:

```bash
# Rename servers
mv mcp_servers/employee mcp_servers/product
mv mcp_servers/finance mcp_servers/sales

# Update tool definitions in mcp_servers/product/server.py
# - get_product(sku)
# - search_products(query, category)
# - get_inventory_status(warehouse_id)
```

### 4. Data Quality Rules

**Configure quality checks for client data**:

```python
# Add client-specific quality checks
validator.add_check(
    DataQualityCheck(
        check_id="product_price_positive",
        check_type=QualityCheckType.VALIDITY,
        table_name="products",
        column_name="price",
        rule="price > 0",
        threshold=1.0,
        severity="ERROR",
        description="Product price must be positive"
    )
)
```

### 5. Infrastructure Configuration

**Update Terraform variables**:

```bash
# infra/terraform/examples/aws/terraform.tfvars
environment = "client-prod"
aws_region = "eu-west-1"  # Client region
database_name = "client_data_cloud"
database_instance_class = "db.r6g.2xlarge"  # Scale for client
enable_multi_az = true
```

## Deployment Guide

### Phase 1: Local Development (Week 1)

```bash
# 1. Fork repository
git clone <forked-repo>
cd unified-data-cloud-playbook

# 2. Customize schemas
# ... edit packages/schemas/

# 3. Test locally
make docker-up
make install-dev
make seed  # Use client sample data
make dbt-build
make test
```

### Phase 2: Staging Deployment (Week 2)

```bash
# 1. Provision staging infrastructure
cd infra/terraform/examples/aws
terraform workspace new staging
terraform apply -var-file="staging.tfvars"

# 2. Deploy dbt models
cd models
dbt run --profiles-dir . --target staging
dbt test --profiles-dir . --target staging

# 3. Deploy MCP servers
# Build and push Docker images
# Update ECS task definitions
```

### Phase 3: Production Deployment (Week 3)

```bash
# 1. Provision production infrastructure
terraform workspace new production
terraform apply -var-file="production.tfvars"

# 2. Migrate production data
python scripts/migrate_production_data.py

# 3. Deploy MCP servers
# Deploy with blue-green strategy

# 4. Smoke tests
python scripts/production_smoke_tests.py
```

## Customization Examples

### Example 1: Healthcare Domain

**Entities**: Patients, Providers, Claims, Diagnoses

```python
# packages/schemas/patient.py
class Patient(BaseModel):
    patient_id: UUID
    medical_record_number: str
    date_of_birth: date
    gender: str
    primary_provider_id: UUID
    insurance_id: Optional[str]
    # ... HIPAA-compliant fields
```

**MCP Server**: Patient lookup, appointment history, claim status

**Compliance**: HIPAA audit logging, PHI encryption

### Example 2: E-commerce Domain

**Entities**: Products, Orders, Customers, Inventory

```python
# packages/schemas/order.py
class Order(BaseModel):
    order_id: UUID
    customer_id: UUID
    order_date: datetime
    total_amount: Decimal
    status: OrderStatus
    items: list[OrderItem]
```

**MCP Server**: Order tracking, inventory availability, customer insights

**Integrations**: Shopify, Stripe, ShipStation APIs

### Example 3: Financial Services Domain

**Entities**: Accounts, Transactions, Customers, Investments

```python
# packages/schemas/account.py
class Account(BaseModel):
    account_id: UUID
    account_number: str
    account_type: AccountType
    balance: Decimal
    customer_id: UUID
    opened_date: date
    status: AccountStatus
```

**MCP Server**: Account balance, transaction history, fraud detection insights

**Compliance**: SOX controls, PCI DSS, audit trails

## Success Metrics

Track these metrics during partner deployment:

- **Time to First Query**: Days from kickoff to first successful MCP query
- **Data Quality Score**: Percentage of quality checks passing
- **Schema Coverage**: Percentage of client entities modeled
- **Agent Adoption**: Number of agent tool invocations per day
- **Pipeline Reliability**: Percentage of successful pipeline runs

Target: 80% of deployments complete within 4 weeks.

## Support

- **Technical Questions**: Create issue in GitHub repo
- **Customization Guidance**: Review docs/patterns/
- **Deployment Issues**: Check docs/runbooks/
- **Architecture Decisions**: Review docs/adr/
