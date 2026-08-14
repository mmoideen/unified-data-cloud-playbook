# ADR 002: Why MCP Protocol for Agent Data Access

**Status**: Accepted

**Date**: 2024-01-20

**Deciders**: Platform Architecture Team, AI Integration Team

## Context

AI agents need structured access to employee, finance, and analytics data. We evaluated four approaches:

1. **Direct SQL access**: Agents query PostgreSQL directly
2. **REST API**: Traditional HTTP API with JSON responses
3. **GraphQL**: Flexible query language for agents
4. **MCP (Model Context Protocol)**: Anthropic's standard for agent-tool integration

## Decision

We will expose all data to agents via MCP servers. Each domain (Employee, Finance, Analytics) gets a dedicated MCP server with typed tool definitions.

## Rationale

### Why MCP wins

**Purpose-Built for Agent Interactions**
- MCP defines a standard protocol for tools, resources, and prompts that agents understand natively.
- Tool schemas (JSON Schema) are machine-readable. Agents can discover capabilities without human documentation.
- Supports streaming responses for large result sets.

**Type Safety End-to-End**
- Pydantic models define request/response schemas.
- JSON Schema auto-generated from Pydantic models.
- Claude validates inputs before calling tools. Invalid requests rejected at protocol level.
- Compile-time safety: schema changes break tests, not production.

**Built-in Context Management**
- MCP servers can provide resources (static data) and prompts (reusable instructions).
- Agent receives just-in-time context without prompt stuffing.
- Example: "Get budget variance for department X" automatically includes department metadata.

**Authentication and Audit Trail**
- API key authentication built into protocol.
- Every tool invocation logged with user context.
- Supports OAuth 2.0 flow for production deployments.

**Observability**
- MCP inspector tool shows real-time tool calls, parameters, and responses.
- Structured logs for every request/response pair.
- Metrics: tool invocation counts, latency percentiles, error rates.

**Ecosystem Momentum**
- Anthropic-backed standard. Claude has first-class support.
- Growing ecosystem of MCP servers (Brave Search, GitHub, Slack, etc.).
- Interoperability: agents switch between servers without custom integration.

### Why not direct SQL

- Security risk: SQL injection, full database access, accidental data deletion.
- No type checking. Agents generate brittle string SQL that breaks on schema changes.
- No audit logging. Cannot trace which agent queried which data.
- Violates least privilege. Agents should query data, not administrate database.

### Why not REST API

- REST requires agents to learn custom endpoint conventions per API.
- No standard for tool discovery. Agents need human-written documentation.
- JSON responses lack semantic types (is "2024-01-15" a date or string?).
- Versioning is manual (v1, v2 endpoints). MCP tool names are semantic.

### Why not GraphQL

- GraphQL is flexible but complex. Agents must learn schema introspection syntax.
- Overfetching risk: agents may request unbounded joins.
- No built-in authentication standard. Must add custom auth layer.
- GraphQL optimizes for UI flexibility. MCP optimizes for agent simplicity.

## Consequences

### Positive

- Agents get type-safe, discoverable, auditable access to all data.
- Schema evolution is centralized. Change Pydantic model, MCP schema updates automatically.
- Future agents (ChatGPT, Gemini, custom agents) can integrate without custom code.
- Security posture improves. Agents call functions, not arbitrary SQL.

### Negative

- MCP is new (launched late 2024). Ecosystem is early. Limited community resources.
- Adds abstraction layer. Direct SQL is simpler for ad-hoc queries.
- MCP servers require hosting and monitoring (3 servers vs. 1 database connection).

### Mitigation Strategies

**Fallback to SQL for Ad-Hoc Analysis**
- Data analysts retain direct SQL access via pgAdmin or dbeaver.
- MCP servers are for agents, not human analysts.

**Operational Monitoring**
- Deploy MCP servers with health checks, Prometheus metrics, and alerting.
- SLA: 99.9% uptime, p99 latency under 500ms.

**Vendor Risk Mitigation**
- MCP is open protocol. If Anthropic abandons it, we control the server implementations.
- Worst case: convert MCP servers to REST endpoints (tool definitions map cleanly to OpenAPI).

**Community Engagement**
- Contribute this implementation as reference architecture to MCP ecosystem.
- Evangelize MCP for data platforms at conferences and blog posts.

## Open Questions

**How do we handle bulk data export?**
- MCP supports pagination via continuation tokens.
- For true bulk export (millions of rows), provide separate batch export mechanism (S3 signed URLs).

**Can multiple agents share MCP server state?**
- No. MCP servers are stateless. State belongs in database.
- For collaborative workflows, use database as shared memory.

## References

- [Model Context Protocol Specification](https://spec.modelcontextprotocol.io/)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [Anthropic MCP Announcement](https://www.anthropic.com/news/model-context-protocol)
