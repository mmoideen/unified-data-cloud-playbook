# ADR 003: Data Governance Model

**Status**: Accepted

**Date**: 2024-01-25

**Deciders**: Platform Architecture Team, Compliance Team, Data Engineering Team

## Context

Unified data cloud consolidates employee PII, financial data, and AI predictions. We must define governance policies for data quality, security, privacy, and lineage. We evaluated three governance approaches:

1. **Reactive governance**: Address issues as they arise
2. **Centralized data governance team**: Dedicated team owns all policies
3. **Federated governance with automated enforcement**: Domain teams own policies, platform enforces them

## Decision

We will implement federated data governance with automated enforcement at pipeline boundaries.

## Governance Framework

### Domains and Ownership

**HCM Domain (Owner: HR Technology Team)**
- Entities: employees, departments, skills, performance reviews
- Data classification: PII (email, salary, SSN)
- Retention: 7 years post-termination (legal requirement)
- Access: HR team, managers (filtered by reporting hierarchy)

**Finance Domain (Owner: Finance Systems Team)**
- Entities: transactions, budgets, cost centers, vendors
- Data classification: Confidential (financial statements), Internal (budgets)
- Retention: 7 years (SOX compliance)
- Access: Finance team, department heads (filtered by department)

**AI Domain (Owner: Data Science Team)**
- Entities: predictions, insights, model artifacts, training data
- Data classification: Derived data (no direct PII)
- Retention: 2 years (model reproducibility)
- Access: Data science team, product managers

### Quality Standards

**All domains must enforce**:
1. **Completeness**: Primary keys and required fields must be non-null (100% pass rate)
2. **Uniqueness**: Primary keys must be unique (100% pass rate)
3. **Validity**: Data types and constraints match schema (99% pass rate)
4. **Consistency**: Foreign key relationships are valid (99% pass rate)
5. **Timeliness**: Data is refreshed within SLA (varies by domain)

**Enforcement mechanism**: Quality gates in pipelines. Failed checks block data load.

### Security and Privacy

**Data Classification Levels**:
- **Public**: Company name, department names (no access controls)
- **Internal**: Aggregated metrics, department budgets (authenticated users)
- **Confidential**: Individual salaries, financial statements (role-based access)
- **PII**: SSN, bank accounts (encrypt at rest, limited access, audit all reads)

**Access Control Model**:
- MCP servers enforce API key authentication.
- Database uses row-level security (RLS) for multi-tenant filtering.
- Service accounts follow least privilege (read-only for MCP servers).

**Privacy Controls**:
- PII fields flagged in data catalog (dbt column tags: `pii: true`).
- Automated PII scanning in CI. PRs adding PII columns require compliance review.
- Data masking for non-production environments (email becomes `user***@company.com`).

### Lineage and Observability

**Lineage Tracking**:
- Pipeline orchestrator captures source-to-target lineage in graph database.
- dbt auto-generates model lineage.
- MCP servers log which agent queried which table.

**Lineage Use Cases**:
- Impact analysis: "If I change employees table, what breaks?"
- Root cause analysis: "Where did this bad data come from?"
- Compliance: "Which systems have access to SSN data?"

**Observability Requirements**:
- All pipelines emit structured logs (JSON format).
- Metrics: pipeline success rate, data freshness, quality check pass rate.
- Alerts: pipeline failure, quality gate failure, SLA breach.

## Policy Enforcement Automation

### Pipeline Checkpoints

**Pre-Extract**:
- Validate source credentials and connectivity.
- Check source data freshness (no stale data ingestion).

**Post-Extract**:
- Schema validation (columns match expected schema).
- Row count sanity check (sudden drops trigger alert).

**Post-Transform**:
- Quality gate execution (completeness, uniqueness, validity checks).
- PII scanning (ensure PII is not leaking into non-PII tables).

**Pre-Load**:
- Final schema validation against target table.
- Authorization check (does service account have write access?).

**Post-Load**:
- Lineage update (record source-to-target mapping).
- Audit log entry (who loaded what when).

### Compliance Automation

**SOX Controls**:
- No manual edits to financial tables (all changes via pipelines).
- Audit trail for all financial data modifications.
- Separation of duties (different service accounts for read vs. write).

**GDPR/Privacy Controls**:
- Right to erasure: soft delete flag (is_deleted) + purge job after retention period.
- Data portability: export tool generates employee data package.
- Consent tracking: capture legal basis for processing PII.

## Consequences

### Positive

- Domain teams retain autonomy. Central platform provides guardrails, not gatekeeping.
- Automated enforcement prevents governance violations (shift-left approach).
- Lineage tracking accelerates incident response and impact analysis.
- Compliance requirements are codified, not documented in wikis.

### Negative

- Federated governance requires strong platform capabilities. Weak platform means inconsistent governance.
- Quality gate failures block pipelines. Overly strict rules cause operational toil.
- Lineage tracking adds storage and compute cost (5-10% overhead).

### Mitigation Strategies

**Platform Investment**:
- Prioritize platform quality gates, lineage tracking, and access controls in roadmap.
- Allocate 20% of engineering capacity to platform improvements.

**Pragmatic Quality Thresholds**:
- Start with 95% pass rate for non-critical checks. Tighten to 99% over time.
- Allow temporary waivers for quality gates during incidents (require approval + TTL).

**Lineage Cost Optimization**:
- Retain detailed lineage for 90 days. Archive to cold storage after.
- Aggregate lineage for visualization (no need to store every row-level dependency).

## Open Questions

**How do we handle cross-domain analytics?**
- Example: "What is the ROI of training programs?" requires HCM (training cost) + Finance (budget) + AI (performance predictions).
- Answer: Mart layer joins domains with explicit lineage to sources. Governance follows most restrictive domain.

**What happens when domain teams disagree on data definitions?**
- Example: HR defines "tenure" as hire_date to today. Finance defines it as hire_date to termination_date.
- Answer: Data council (cross-functional group) arbitrates. Canonical definition goes in data dictionary.

## References

- [Data Mesh Principles](https://martinfowler.com/articles/data-mesh-principles.html)
- [dbt Data Governance Guide](https://docs.getdbt.com/blog/data-governance-dbt)
- [GDPR Compliance Checklist](https://gdpr.eu/checklist/)
- [SOX IT Controls](https://www.aicpa.org/interestareas/frc/assuranceadvisoryservices/sorhome)
