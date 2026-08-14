# Contributing to Unified Data Cloud Playbook

Thank you for your interest in contributing to this project.

## Development Setup

See [docs/runbooks/local-setup.md](docs/runbooks/local-setup.md) for complete setup instructions.

## Code Quality Standards

### Python Style

- Use Python 3.12+ features
- Add type hints to all public functions
- Follow PEP 8 style guide (enforced by ruff)
- Maximum line length: 100 characters
- No wildcard imports

### Testing

- Write tests for all new functionality
- Maintain 90%+ test coverage
- Use pytest fixtures for common setup
- Name test files `test_*.py`
- Name test functions `test_*`

### Documentation

- Use active voice
- No em dashes (use periods, commas, or semicolons)
- Include docstrings for all public functions
- Update README.md for significant changes
- Add ADRs for architectural decisions

## Pull Request Process

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run quality checks:
   ```bash
   make lint
   make typecheck
   make test
   ```
5. Commit your changes (`git commit -m 'Add amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

### PR Requirements

- All CI checks must pass
- Test coverage must not decrease
- Code must be formatted with ruff
- Type checking must pass with mypy
- Include description of changes
- Link to related issues

## Commit Message Guidelines

Use conventional commits format:

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

**Types**:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `test`: Adding or updating tests
- `refactor`: Code refactoring
- `perf`: Performance improvements
- `chore`: Maintenance tasks

**Examples**:
```
feat(mcp-server): add pagination support to search_employees
fix(pipeline): handle null values in salary field
docs(adr): add decision record for data governance
test(validation): increase coverage for quality checks
```

## Code Review Process

All submissions require review. We use GitHub pull requests for this purpose.

Reviewers will check for:
- Code quality and style
- Test coverage
- Documentation completeness
- Breaking changes
- Security implications

## Questions?

Open an issue for:
- Bug reports
- Feature requests
- Documentation improvements
- General questions

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
