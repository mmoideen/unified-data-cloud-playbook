# ADR 001: Why dbt for Data Transformations

**Status**: Accepted

**Date**: 2024-01-15

**Deciders**: Platform Architecture Team

## Context

We need a transformation layer that converts raw source data into analytics-ready models. The transformation layer must support version control, testing, documentation, and lineage tracking. We evaluated three approaches:

1. **SQL stored procedures**: Direct database transformations
2. **Apache Spark**: Distributed processing framework
3. **dbt (data build tool)**: SQL-based transformation framework

## Decision

We will use dbt for all data transformations in the unified data cloud.

## Rationale

### Why dbt wins

**Version Control as First-Class Citizen**
- dbt models are SQL files in Git. Every transformation has full version history.
- Rollback is `git revert`. No special database migration tooling required.
- Code review applies to data transformations. PRs show exact SQL changes.

**Built-in Testing Framework**
- Schema tests (unique, not_null, relationships) prevent data quality issues.
- Custom data tests validate business logic (budget sum equals detail, org hierarchy has no cycles).
- Tests run in CI. Bad transformations never reach production.

**Automatic Documentation Generation**
- `dbt docs generate` creates searchable lineage graphs and column-level metadata.
- Stakeholders see data flow without reading SQL.
- Documentation lives with code. No separate wiki to maintain.

**Incremental Build Efficiency**
- `dbt run --select state:modified+` rebuilds only changed models and downstream dependencies.
- Full warehouse rebuild takes hours. Incremental rebuild takes minutes.
- Enables rapid iteration during development.

**Mature Ecosystem**
- dbt-expectations package provides 50+ prebuilt data quality tests.
- dbt-utils offers macros for common patterns (surrogate keys, date spines, pivots).
- Active community, extensive documentation, proven at scale (Gitlab, Spotify, JetBlue).

### Why not stored procedures

- No version control integration. Migrations are manual scripts.
- No testing framework. Quality checks are separate scripts.
- No automatic documentation. Lineage requires reverse engineering.
- Vendor lock-in. PostgreSQL procedures do not port to Snowflake or BigQuery.

### Why not Spark

- Overkill for mid-market scale (1K-10K employees, 1-10M transactions/year).
- Adds operational complexity (cluster management, memory tuning, job orchestration).
- Requires JVM expertise. Python team has SQL skills.
- Cost: Spark cluster runs 24/7. PostgreSQL is sufficient and cheaper.

## Consequences

### Positive

- Transformation logic is version controlled, tested, and documented by default.
- New analytics engineers onboard quickly. SQL is universal. dbt syntax is intuitive.
- Data quality issues surface in CI before production deployment.
- Lineage visualization accelerates root cause analysis during incidents.

### Negative

- Learning curve for team unfamiliar with dbt (1-2 weeks for proficiency).
- dbt is not a general-purpose programming language. Complex logic requires macros or Python models.
- Incremental models require careful design. Incorrect incremental logic causes data drift.

### Mitigation Strategies

**Training Investment**
- Allocate 2 weeks for team to complete dbt Fundamentals course.
- Pair program on first 3 models to establish patterns.

**Complexity Boundary**
- Use SQL models for transformations (90% of use cases).
- Use Python models (dbt 1.3+) for ML feature engineering or complex parsing.
- Extract very complex logic into separate pipeline stages (not dbt).

**Incremental Model Governance**
- Require peer review for all incremental models.
- Document incremental strategy in model description.
- Run full-refresh weekly to detect drift.

## References

- [dbt Documentation](https://docs.getdbt.com/)
- [Why Fishtown Analytics Built dbt](https://www.getdbt.com/blog/we-the-analysts/)
- [dbt Best Practices Guide](https://docs.getdbt.com/guides/best-practices)
