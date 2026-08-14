# Runbook: Local Development Setup

## Prerequisites

Ensure you have the following installed:

- Python 3.12 or higher
- PostgreSQL 16 or higher (or Docker for containerized setup)
- Git
- Make
- Docker and Docker Compose (for containerized setup)

## Quick Start (Docker)

```bash
# 1. Clone the repository
git clone <repository-url>
cd unified-data-cloud-playbook

# 2. Copy environment configuration
cp .env.example .env

# 3. Start PostgreSQL in Docker
make docker-up

# Wait for PostgreSQL to be healthy (check with docker ps)

# 4. Install Python dependencies
make install-dev

# 5. Seed the database with sample data
make seed

# 6. Build dbt models
make dbt-build

# 7. Run tests
make test

# 8. Start MCP servers
make run
```

## Detailed Setup Steps

### Step 1: Environment Configuration

Edit `.env` file with your configuration:

```bash
# Database
DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_NAME=unified_data_cloud
DATABASE_USER=udc_user
DATABASE_PASSWORD=changeme_in_production

# MCP Servers
MCP_EMPLOYEE_SERVER_PORT=8100
MCP_FINANCE_SERVER_PORT=8101
MCP_ANALYTICS_SERVER_PORT=8102
MCP_AUTH_ENABLED=true
MCP_API_KEY=your_api_key_here

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json
```

### Step 2: Database Setup

**Option A: Docker (Recommended)**

```bash
cd infra/docker
docker-compose up -d
```

Access pgAdmin at http://localhost:5050
- Email: admin@unified-data-cloud.local
- Password: admin

**Option B: Local PostgreSQL**

```bash
# Create database
createdb unified_data_cloud

# Create user
psql -c "CREATE USER udc_user WITH PASSWORD 'changeme_in_production';"

# Grant permissions
psql -c "GRANT ALL PRIVILEGES ON DATABASE unified_data_cloud TO udc_user;"

# Run initialization script
psql unified_data_cloud < infra/docker/init-db.sql
```

### Step 3: Python Environment

```bash
# Create virtual environment
python3.12 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e ".[dev,dbt,quality]"

# Verify installation
python -c "import pydantic; print(pydantic.__version__)"
dbt --version
```

### Step 4: Seed Database

```bash
# Run seed script
python scripts/seed_database.py

# Verify data loaded
psql unified_data_cloud -c "SELECT COUNT(*) FROM employees;"
```

Expected output: 7 employees

### Step 5: Build dbt Models

```bash
# Navigate to models directory
cd models

# Install dbt packages
dbt deps --profiles-dir .

# Run dbt build (test + run)
dbt build --profiles-dir .

# Generate documentation
dbt docs generate --profiles-dir .
dbt docs serve --profiles-dir .
```

Access dbt docs at http://localhost:8080

### Step 6: Run Tests

```bash
# Run all tests
pytest

# Run with coverage report
pytest --cov=packages --cov=mcp_servers --cov=pipelines --cov-report=html

# View coverage report
open htmlcov/index.html
```

### Step 7: Start MCP Servers

```bash
# Start all servers (runs in background)
make run

# Or start individually for debugging
python -m mcp_servers.employee
python -m mcp_servers.finance
python -m mcp_servers.analytics
```

## Verification

### Test MCP Server Connectivity

```python
# test_mcp_connection.py
import asyncio
from mcp import ClientSession
from mcp.client.stdio import stdio_client

async def test_employee_server():
    async with stdio_client(
        command="python",
        args=["-m", "mcp_servers.employee"]
    ) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print(f"Available tools: {[t.name for t in tools]}")

asyncio.run(test_employee_server())
```

Expected output: `['get_employee', 'search_employees', 'get_org_hierarchy']`

### Test Database Connectivity

```bash
psql unified_data_cloud -c "SELECT full_name, job_title FROM hcm.employees LIMIT 5;"
```

### Test dbt Models

```bash
cd models
dbt test --profiles-dir .
```

All tests should pass.

## Troubleshooting

### PostgreSQL Connection Refused

**Symptom**: `psycopg2.OperationalError: could not connect to server`

**Solution**:
```bash
# Check PostgreSQL is running
docker ps | grep postgres

# Check PostgreSQL logs
docker logs udc-postgres

# Restart PostgreSQL
docker-compose restart postgres
```

### dbt Profile Not Found

**Symptom**: `dbt Runtime Error: Could not find profile named 'unified_data_cloud'`

**Solution**:
```bash
# Verify profiles.yml exists
ls models/profiles.yml

# Specify profiles directory explicitly
dbt run --profiles-dir models/
```

### Permission Denied on Database

**Symptom**: `permission denied for schema hcm`

**Solution**:
```bash
# Reconnect to database and grant permissions
psql unified_data_cloud -c "GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA hcm TO udc_user;"
psql unified_data_cloud -c "ALTER DEFAULT PRIVILEGES IN SCHEMA hcm GRANT ALL ON TABLES TO udc_user;"
```

### Import Errors in Python

**Symptom**: `ModuleNotFoundError: No module named 'packages'`

**Solution**:
```bash
# Reinstall in editable mode
pip install -e .

# Verify PYTHONPATH
echo $PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
```

## Daily Development Workflow

```bash
# 1. Pull latest changes
git pull origin main

# 2. Activate virtual environment
source venv/bin/activate

# 3. Install any new dependencies
pip install -e ".[dev,dbt,quality]"

# 4. Update dbt packages if packages.yml changed
cd models && dbt deps --profiles-dir .

# 5. Run quality checks before committing
make lint
make typecheck
make test

# 6. Build dbt models
make dbt-build

# 7. Commit and push
git add .
git commit -m "Your commit message"
git push origin feature-branch
```

## Cleanup

```bash
# Stop MCP servers
pkill -f "python -m mcp_servers"

# Stop PostgreSQL
make docker-down

# Remove virtual environment
deactivate
rm -rf venv

# Clean build artifacts
make clean
```
