CODING STANDARDS

General:
Use type hints everywhere.
Use explicit return types.
No implicit state mutation.
Small functions preferred.
No magic numbers.
No hidden side effects.

Domain:
Raise domain-specific exceptions.
Do not import Flask.
Do not import SQLAlchemy.

Services:
Coordinate domain and repositories.
No HTTP concerns.
Repositories:
Pure persistence logic.
No business decisions.

API:
Validate input with schemas.
Map domain errors to HTTP responses.
No business rules.

Tests:
Test behavior, not implementation.
Every invariant must have a test.

Logging:
Structured format.
Include request_id.
Log state transitions.