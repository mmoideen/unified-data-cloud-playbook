# Integration Pattern: Data Contracts

## Overview

Data contracts define explicit agreements between data producers and consumers. They specify schema, quality expectations, SLAs, and ownership. This pattern prevents breaking changes and ensures consumer trust.

## Problem Statement

Without contracts:
- Producers change schemas without notice, breaking downstream consumers.
- Consumers have no quality guarantees. Bad data causes incorrect analytics.
- No clear ownership. Incident response is chaotic.
- Implicit dependencies. Impact analysis is guesswork.

## Solution: Formal Data Contracts

### Contract Components

1. **Schema Definition**: Column names, types, constraints
2. **Quality SLA**: Freshness, completeness, accuracy thresholds
3. **Ownership**: Producer team, contact information
4. **Versioning**: Semantic versioning for schema changes
5. **Deprecation Policy**: Notice period for breaking changes

### Implementation

#### Contract Definition (YAML)

```yaml
# contracts/hcm/employees_v1.yml
version: 1.0.0
owner: hr-technology-team@company.com
description: Employee master data
domain: hcm

schema:
  columns:
    - name: employee_id
      type: uuid
      constraints:
        - not_null
        - unique
      description: Unique identifier for employee

    - name: email
      type: string
      constraints:
        - not_null
        - format: email
      pii: true
      description: Employee email address

    - name: hire_date
      type: date
      constraints:
        - not_null
      description: Date employee was hired

    - name: salary
      type: decimal(10,2)
      constraints:
        - not_null
        - min: 0
      confidential: true
      description: Annual salary in USD

quality_sla:
  freshness:
    warning_after: {hours: 25}
    error_after: {hours: 49}

  completeness:
    required_columns: [employee_id, email, hire_date]
    threshold: 1.0

  uniqueness:
    keys: [employee_id]
    threshold: 1.0

consumers:
  - team: finance-systems
    use_case: Payroll processing
    criticality: high

  - team: data-science
    use_case: Attrition prediction
    criticality: medium

deprecation_policy:
  notice_period_days: 90
  breaking_change_process: RFC + stakeholder approval
```

#### Contract Validation (Python)

```python
# packages/contracts/validator.py
from pathlib import Path
from typing import Any
import yaml
from pydantic import BaseModel, Field
from packages.validation.validator import DataValidator

class DataContract(BaseModel):
    version: str
    owner: str
    description: str
    domain: str
    schema: dict[str, Any]
    quality_sla: dict[str, Any]
    consumers: list[dict[str, str]]
    deprecation_policy: dict[str, Any]

class ContractValidator:
    def load_contract(self, contract_path: Path) -> DataContract:
        """Load and validate contract definition."""
        with open(contract_path) as f:
            contract_data = yaml.safe_load(f)
        return DataContract(**contract_data)

    def validate_against_contract(
        self,
        df: pd.DataFrame,
        contract: DataContract
    ) -> tuple[bool, list[str]]:
        """Validate DataFrame against contract."""
        errors = []

        # Schema validation
        expected_columns = {col['name'] for col in contract.schema['columns']}
        actual_columns = set(df.columns)

        missing = expected_columns - actual_columns
        if missing:
            errors.append(f"Missing columns: {missing}")

        # Type validation
        for col_spec in contract.schema['columns']:
            col_name = col_spec['name']
            if col_name in df.columns:
                # Validate type matches contract
                # (Implementation depends on type mapping)
                pass

        # Quality SLA validation
        completeness = contract.quality_sla.get('completeness', {})
        required_cols = completeness.get('required_columns', [])
        for col in required_cols:
            null_count = df[col].isnull().sum()
            if null_count > 0:
                errors.append(f"Column {col} has {null_count} nulls")

        return len(errors) == 0, errors
```

#### Contract Enforcement in Pipelines

```python
# pipelines/orchestrator.py (enhanced)
class Pipeline:
    def __init__(
        self,
        name: str,
        contract_path: Optional[Path] = None,
        # ... other parameters
    ):
        self.contract = None
        if contract_path:
            validator = ContractValidator()
            self.contract = validator.load_contract(contract_path)

    async def run(self, table_name: str, schema: str = "public") -> dict[str, Any]:
        # ... extract and transform steps

        # Validate against contract before loading
        if self.contract:
            is_valid, errors = self.contract_validator.validate_against_contract(
                transformed_df,
                self.contract
            )

            if not is_valid:
                raise ValueError(f"Contract violation: {errors}")

        # ... quality gate and load steps
```

## Contract Versioning

### Semantic Versioning Rules

- **Major version (1.0.0 → 2.0.0)**: Breaking changes
  - Remove column
  - Change column type
  - Change primary key

- **Minor version (1.0.0 → 1.1.0)**: Backward-compatible additions
  - Add new column
  - Relax constraint (e.g., nullable → not null)

- **Patch version (1.0.0 → 1.0.1)**: Non-functional changes
  - Update description
  - Fix typos
  - Clarify documentation

### Breaking Change Process

1. **RFC (Request for Comments)**: Producer proposes breaking change
2. **Consumer Impact Analysis**: Identify all affected consumers
3. **Stakeholder Approval**: All high-criticality consumers must approve
4. **Dual-Run Period**: Publish both old and new versions for 90 days
5. **Deprecation Notice**: Send automated alerts to consumers
6. **Migration Support**: Producer assists consumers with migration
7. **Cutover**: Retire old version after notice period

### Example: Adding a Column (Minor Version)

```yaml
# Before (1.0.0)
schema:
  columns:
    - name: employee_id
      type: uuid

# After (1.1.0)
schema:
  columns:
    - name: employee_id
      type: uuid
    - name: department_id  # New column
      type: uuid
      constraints:
        - nullable  # Nullable to avoid breaking existing consumers
```

### Example: Changing a Column Type (Major Version)

```yaml
# Before (1.0.0)
schema:
  columns:
    - name: hire_date
      type: string  # Legacy: "2024-01-15"

# After (2.0.0)
schema:
  columns:
    - name: hire_date
      type: date  # New: proper date type
```

Consumers must update their code to handle `date` instead of `string`.

## Contract Monitoring

### Automated Checks

```python
# scripts/contract_monitor.py
def monitor_contract_compliance():
    """Run contract validation on production data."""
    for contract_file in Path("contracts").glob("**/*.yml"):
        contract = ContractValidator().load_contract(contract_file)

        # Query production data
        df = query_table(contract.domain, contract.table_name)

        # Validate
        is_valid, errors = validate_against_contract(df, contract)

        if not is_valid:
            send_alert(
                severity="ERROR",
                message=f"Contract violation in {contract.table_name}",
                errors=errors,
                owner=contract.owner
            )
```

### Metrics

Track and alert on:
- Contract validation success rate (target: 100%)
- SLA breaches (freshness, completeness, uniqueness)
- Schema drift (columns added/removed without contract update)
- Consumer count (understand blast radius)

## Benefits

1. **Prevents Breaking Changes**: Producers cannot change schema without consumer approval.
2. **Quality Guarantees**: Consumers trust data meets SLA.
3. **Clear Ownership**: Incidents route to correct team.
4. **Self-Service Discovery**: Consumers can find and understand data via contracts.
5. **Automated Validation**: CI blocks contract violations before production.

## Trade-offs

**Pros**:
- High confidence in data quality
- Reduced incident response time
- Better collaboration between teams

**Cons**:
- Overhead to maintain contract files
- Slower iteration (breaking changes require approval)
- Tooling investment (contract validation, monitoring)

## References

- [Data Contracts at GoCardless](https://gocardless.com/blog/data-contracts/)
- [Data Mesh: Delivering Data-Driven Value at Scale](https://www.oreilly.com/library/view/data-mesh/9781492092384/)
- [dbt Contracts](https://docs.getdbt.com/docs/collaborate/govern/model-contracts)
