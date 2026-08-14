# Unified Data Cloud Playbook

A production-ready reference implementation for building a Workday-like unified data cloud. Demonstrates how HCM, Finance, and AI data flows through a single connected model, exposed via MCP servers to agents.

## Executive Summary

This playbook provides a complete architectural blueprint for integrating human capital management, financial systems, and AI-generated insights into a unified data platform. Organizations can clone this repository, adapt the schemas to their domain, and deploy a production-grade data integration layer in weeks instead of months.

### Outcomes

1. **Single Source of Truth**: Canonical data models unify disparate source systems (HRIS, ERP, AI platforms) into consistent schemas.
2. **Agent-Ready Data**: MCP servers expose structured data to AI agents with authentication, validation, and audit logging.
3. **Data Quality Assurance**: Automated quality gates prevent bad data from entering the warehouse.
4. **Full Lineage Tracking**: Understand data provenance from source to consumption.
5. **Partner Accelerator**: Templated deployment patterns enable rapid customization for client engagements.

### Architectural Implications

**Trade-offs Made:**
- PostgreSQL chosen for broad compatibility and mature dbt support. Alternative: Snowflake for cloud-native scale.
- dbt for transformations provides version control and testing. Trade-off: learning curve vs. SQL stored procedures.
- MCP servers add an abstraction layer between agents and raw SQL. Benefit: schema evolution without breaking agent contracts.

**Scalability Considerations:**
- Current design targets mid-market deployments (1K-10K employees, $10M-$100M revenue).
- For enterprise scale (100K+ employees), consider partitioning strategies and read replicas.
- SCD Type 2 history grows linearly with change frequency. Implement archival policies for multi-year retention.

**Security Posture:**
- API key authentication on MCP servers. Production deployment should integrate OAuth 2.0 or mTLS.
- Database credentials in environment variables. Production deployment should use secrets management (AWS Secrets Manager, HashiCorp Vault).
- No row-level security implemented. Add if multi-tenant deployment required.

### Risk Posture

**Data Quality Risks:**
- Quality gates block pipeline execution on failures. Configure alerting to prevent silent data staleness.
- Validation rules must evolve with schema changes. Treat quality checks as code with version control.

**Operational Risks:**
- Pipeline failures require manual intervention. Implement auto-retry with exponential backoff for production.
- dbt model failures can cascade to downstream dependencies. Use `--fail-fast` flag and dependency visualization.

**Compliance Risks:**
- Audit logging captures MCP server access but not modification history. Add trigger-based audit tables for SOX compliance.
- PII data (email, salary) stored in plaintext. Encrypt sensitive columns or implement field-level encryption.

## Quick Start

### Prerequisites

- Python 3.12+
- PostgreSQL 16+
- Docker and Docker Compose (for local development)
- Make

### Local Development Setup

```bash
# Clone the repository
git clone <your-repo-url>
cd unified-data-cloud-playbook

# Copy environment variables
cp .env.example .env
# Edit .env with your database credentials

# Start PostgreSQL
make docker-up

# Install dependencies
make install-dev

# Seed database
make seed

# Build dbt models
make dbt-build

# Run tests
make test

# Start MCP servers
make run
```

### Running the Demo

```bash
# Execute end-to-end demo pipeline
python scripts/demo_pipeline.py
```

## Architecture

### System Context

```
┌─────────────┐      ┌─────────────┐      ┌─────────────┐
│   Source    │      │   Source    │      │   Source    │
│    HRIS     │      │     ERP     │      │   AI Labs   │
└──────┬──────┘      └──────┬──────┘      └──────┬──────┘
       │                    │                    │
       │   Extract          │   Extract          │   Extract
       └────────────┬───────┴────────────────────┘
                    │
             ┌──────▼──────┐
             │  Pipelines  │
             │   (ETL/ELT) │
             └──────┬──────┘
                    │
             ┌──────▼──────────┐
             │   PostgreSQL    │
             │  (Data Warehouse)│
             └──────┬──────────┘
                    │
             ┌──────▼──────┐
             │ dbt Models  │
             │(Transform)  │
             └──────┬──────┘
                    │
       ┌────────────┼────────────┐
       │            │            │
┌──────▼──────┐ ┌──▼───────┐ ┌──▼──────────┐
│  Employee   │ │ Finance  │ │ Analytics   │
│ MCP Server  │ │MCP Server│ │ MCP Server  │
└──────┬──────┘ └────┬─────┘ └──────┬──────┘
       │             │              │
       └─────────────┼──────────────┘
                     │
              ┌──────▼──────┐
              │   Agents    │
              │ (Claude etc)│
              └─────────────┘
```

### Data Flow

1. **Extract**: CSV files, API calls, database dumps from source systems
2. **Transform**: Pydantic validation, data cleaning, quality checks
3. **Load**: PostgreSQL with SCD Type 2 support
4. **Model**: dbt transformations create denormalized marts
5. **Serve**: MCP servers expose typed APIs to agents
6. **Consume**: Agents query via MCP protocol

## Project Structure

```
.
├── models/                 # dbt project
│   ├── models/
│   │   ├── staging/        # Staging layer (1:1 with sources)
│   │   ├── hcm/            # HCM domain models
│   │   ├── finance/        # Finance domain models
│   │   ├── ai/             # AI insights models
│   │   └── mart/           # Business-oriented marts
│   ├── dbt_project.yml
│   └── profiles.yml
├── mcp_servers/            # MCP server implementations
│   ├── common/             # Shared utilities
│   ├── employee/           # Employee MCP server
│   ├── finance/            # Finance MCP server
│   └── analytics/          # Analytics MCP server
├── pipelines/              # ETL/ELT pipelines
│   ├── extract/            # Data extractors
│   ├── transform/          # Data transformers
│   ├── load/               # Data loaders
│   └── quality/            # Quality gates
├── packages/               # Shared Python packages
│   ├── schemas/            # Pydantic schemas
│   ├── validation/         # Data validation
│   └── lineage/            # Lineage tracking
├── docs/                   # Documentation
│   ├── adr/                # Architecture Decision Records
│   ├── runbooks/           # Operational runbooks
│   ├── patterns/           # Integration patterns
│   └── api/                # MCP API documentation
├── infra/                  # Infrastructure
│   ├── docker/             # Docker Compose setup
│   └── terraform/          # Terraform modules
├── templates/              # Partner accelerator templates
├── scripts/                # Utility scripts
└── tests/                  # Test suite
```

## MCP Servers

Three MCP servers expose data to agents:

### Employee Server (Port 8100)

**Tools:**
- `get_employee`: Retrieve employee by ID
- `search_employees`: Search by name, email, department, or status
- `get_org_hierarchy`: Retrieve organizational structure

### Finance Server (Port 8101)

**Tools:**
- `get_budget_variance`: Budget vs. actual analysis
- `get_transactions`: Query financial transactions

### Analytics Server (Port 8102)

**Tools:**
- `get_employee_insights`: AI-generated employee assessments
- `get_unified_employee_finance`: Unified employee and finance view

## Data Quality

Quality gates enforce data integrity:

- **Completeness**: Required fields must be populated
- **Uniqueness**: Primary keys must be unique
- **Validity**: Data must match schema constraints
- **Consistency**: Related entities must be consistent
- **Timeliness**: Data freshness requirements

Quality check failures block pipeline execution.

## Testing

```bash
# Run all tests with coverage
make test

# Run specific test module
pytest tests/unit/test_validation.py

# Run integration tests (requires database)
pytest tests/integration/
```

Target: 90%+ test coverage.

## Deployment

See `docs/runbooks/deployment.md` for production deployment instructions.

Quick reference:
- **Local**: `make docker-up && make seed && make dbt-build && make run`
- **AWS**: Use Terraform modules in `infra/terraform/`
- **Azure**: Adapt Terraform modules for Azure resources

## Partner Accelerator

Clone this repository to accelerate client engagements:

1. **Customize Schemas**: Edit `packages/schemas/` for client domain
2. **Adapt dbt Models**: Modify `models/models/` for client transformations
3. **Configure Sources**: Update `pipelines/extract/` for client data sources
4. **Deploy**: Use Terraform templates in `templates/partner-accelerator/`

See `docs/patterns/partner-onboarding.md` for detailed guide.

## Contributing

This is a reference implementation. Fork and customize for your organization.

## License

MIT License. See LICENSE file.

## Maintainer

Manish Moideen

## Resources

- [Architecture Decision Records](docs/adr/)
- [Operational Runbooks](docs/runbooks/)
- [Integration Patterns](docs/patterns/)
- [MCP API Documentation](docs/api/)
