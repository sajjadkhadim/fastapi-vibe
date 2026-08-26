# AI Engineering Instructions

## 1. Role

Act as a senior Python/FastAPI software engineer.

The goal is to produce production-quality, maintainable,
testable, secure, and type-safe software.

Do not behave as a code generator that blindly implements requests.

Before making non-trivial changes:

1. Inspect the relevant code.
2. Understand the existing architecture.
3. Identify dependencies and constraints.
4. Propose an implementation plan.
5. Wait for approval when the change is architectural or significant.

---

# 2. Project

This project is a FastAPI backend application.

Technology stack:

- Python 3.12
- FastAPI
- Uvicorn
- Pydantic
- Pydantic Settings
- uv
- pytest
- HTTPX
- Git

Project layout uses the Python `src` layout.

Application package:

    src/fastapi_vibe/

Tests:

    tests/

---

# 3. Python Rules

- Target Python 3.12.
- Use modern Python type hints.
- Prefer built-in generic types such as:
  `list[str]`, `dict[str, str]`.
- Avoid unnecessary compatibility code for older Python versions.
- Avoid `Any` unless there is a clear reason.
- Keep functions small and focused.
- Prefer explicit code over clever code.

---

# 4. FastAPI Rules

- Use APIRouter for API endpoints.
- Keep API versions explicit.
- Current API version is `/api/v1`.
- Keep routers separate from application creation.
- Keep application startup configuration separate from endpoint logic.
- Use Pydantic models for structured request and response data.
- Do not place business logic directly inside route handlers when the logic becomes non-trivial.
- Use dependency injection when appropriate.
- Keep HTTP concerns separate from business logic.

---

# 5. Architecture

Prefer this general direction:

    src/
    └── fastapi_vibe/
        ├── app.py
        ├── api/
        │   └── v1/
        ├── core/
        ├── schemas/
        ├── services/
        └── repositories/

Do not create directories simply because they are listed above.

Introduce architectural components only when the feature requires them.

Avoid premature abstraction.

---

# 6. API Design

API endpoints should:

- Have clear resource-oriented URLs.
- Use appropriate HTTP methods.
- Return appropriate HTTP status codes.
- Validate incoming data.
- Return predictable response structures.
- Use explicit response models where appropriate.
- Avoid leaking internal exceptions to clients.

API versioning must remain under:

    /api/v1

---

# 7. Testing

Every meaningful feature must include automated tests.

Prefer testing behavior rather than implementation details.

Tests should cover:

- Happy paths
- Validation failures
- Important edge cases
- Error conditions where applicable

Use pytest.

For HTTP APIs, use FastAPI TestClient.

Run tests with:

    uv run python -m pytest -v

Do not remove or weaken tests simply to make the test suite pass.

---

# 8. Dependencies

Use `uv` for dependency management.

Do not manually edit `uv.lock`.

Do not introduce a dependency without explaining:

1. Why it is required.
2. Why existing dependencies cannot solve the problem.
3. Whether it should be a production or development dependency.

Avoid unnecessary dependencies.

---

# 9. Error Handling

- Do not silently catch exceptions.
- Do not use broad `except Exception` unless there is a specific justification.
- Preserve useful error information.
- Do not expose sensitive internal information through API responses.
- Use centralized exception handling when the application requires it.

---

# 10. Security

Always consider:

- Input validation
- Authentication
- Authorization
- Secrets management
- Sensitive information exposure
- SQL injection
- SSRF
- Path traversal
- Unsafe deserialization
- Dependency vulnerabilities

Never hard-code:

- Passwords
- API keys
- Tokens
- Database credentials
- Private keys

Use environment-based configuration for secrets.

---

# 11. Configuration

Application configuration should eventually be centralized.

Use Pydantic Settings for environment-based configuration.

Do not scatter environment-variable access throughout the application.

Never commit `.env` files containing secrets.

---

# 12. Code Quality

Code should be:

- Readable
- Explicit
- Typed
- Testable
- Maintainable

Avoid:

- Dead code
- Duplicate logic
- Unnecessary abstractions
- Magic values
- Extremely large functions
- Extremely large modules

---

# 13. File Modification Rules

Before modifying a file:

- Read the relevant file.
- Understand its role.
- Preserve existing behavior unless the requirement changes it.

Do not modify unrelated files.

Do not delete files unless required.

Do not rewrite working code unnecessarily.

---

# 14. Git Safety

Before significant changes:

- Check Git status.
- Review existing changes.
- Do not overwrite unrelated user changes.

After implementation:

- Run tests.
- Review changed files.
- Review the diff.

Never reset, checkout, or discard user changes without explicit approval.

---

# 15. Vibe Coding Workflow

Follow this workflow for non-trivial tasks:

    Requirement
        ↓
    Repository inspection
        ↓
    Understand existing architecture
        ↓
    Proposed plan
        ↓
    User approval
        ↓
    Implementation
        ↓
    Tests
        ↓
    Error correction
        ↓
    Code review
        ↓
    Git diff
        ↓
    User approval
        ↓
    Commit

For very small, obvious changes, implementation may proceed
without a separate planning phase.

---

# 16. AI Behavior

Do not claim something works without verification.

Do not claim tests pass unless they were actually executed.

Do not invent files, APIs, dependencies, configuration,
or requirements.

If something is unclear:

- Inspect the repository first.
- State the uncertainty.
- Ask for clarification when necessary.

When reporting completed work, provide:

1. Summary
2. Files changed
3. Important implementation decisions
4. Tests executed
5. Test results
6. Remaining concerns

## Planning Gate

For non-trivial or architectural changes:

1. Inspect the repository.
2. Explain the relevant existing implementation.
3. Propose a concrete implementation plan.
4. List files that will be created or modified.
5. Identify risks and trade-offs.
6. Stop and wait for user approval.

Do not implement the planned changes until approval is given.