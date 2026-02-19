# Incident Management System

A production-grade incident management system built with Flask and React, emphasizing structural integrity, correctness, and change resilience over feature richness.

## Architecture

### Design Philosophy

This system follows **Domain-Driven Design (DDD)** principles with strict separation of concerns:

- **Domain Layer**: Contains all business rules and invariants. No database logic.
- **Service Layer**: Orchestrates domain operations and repository calls. No business logic.
- **Repository Layer**: Handles persistence only. No business rules.
- **API Layer**: Validates requests and converts domain exceptions to HTTP responses. No business logic.

### Directory Structure

```
backend/
├── app.py                 # Flask application factory
├── config.py             # Configuration management
├── domain/               # Domain layer (business rules)
│   ├── incident.py       # Incident entity with state machine
│   ├── enums.py          # Domain enumerations
│   └── errors.py         # Domain-specific exceptions
├── services/             # Service layer (orchestration)
│   └── incident_service.py
├── repositories/          # Repository layer (persistence)
│   └── incident_repository.py
├── api/                   # API layer (HTTP handling)
│   ├── routes.py         # Route handlers
│   └── schemas.py        # Request/response schemas
├── infrastructure/        # Infrastructure concerns
│   ├── database.py       # Database setup
│   ├── logging.py        # Structured logging
│   └── request_context.py # Request ID management
└── tests/                 # Test suite
    ├── test_domain.py    # Domain unit tests
    └── test_api.py       # API integration tests

frontend/
├── src/
│   ├── components/       # React components
│   │   ├── IncidentList.js
│   │   ├── IncidentDetail.js
│   │   └── CreateIncident.js
│   ├── App.js
│   └── index.js
└── package.json
```

## Domain Invariants

### State Transition Rules

The incident follows a strict state machine:

```
Open → In Progress → Resolved → Closed
         ↑                          ↓
         └────────── (Admin Reopen) ─┘
```

**Valid Transitions:**
1. **Open → In Progress**: Requires assigned engineer
2. **In Progress → Resolved**: Requires assigned engineer
3. **Resolved → Closed**: No additional requirements
4. **Closed → Open**: Admin only (via `reopen()` method)

### Invariants Enforced

1. **Cannot move to IN_PROGRESS without assigned engineer**
   - Enforced in `move_to_in_progress()` method
   - Raises `MissingRequiredFieldError` if violated

2. **Cannot resolve unless assigned**
   - Enforced in `resolve()` method
   - Raises `MissingRequiredFieldError` if violated

3. **Cannot close unless status is RESOLVED**
   - Enforced in `close()` method
   - Raises `InvalidStateTransitionError` if violated

4. **Every state transition generates an immutable IncidentEvent**
   - All transition methods create and append events
   - Events are stored in the `events` list

5. **Incidents cannot be deleted**
   - No delete method exists in the domain
   - Repository does not expose delete operations

6. **Status cannot be set arbitrarily**
   - Status is private to the domain entity
   - Only transition methods can change status
   - Direct mutation would bypass business rules (enforced by code review/testing)

7. **Admin override for reopening**
   - `reopen()` requires `is_admin=True`
   - Raises `InvalidOperationError` if called without admin flag

## API Endpoints

### Health Check
- `GET /api/v1/health` - Returns system health status

### Incidents
- `POST /api/v1/incidents` - Create new incident
- `GET /api/v1/incidents` - List all incidents (paginated)
- `GET /api/v1/incidents/<id>` - Get incident details
- `POST /api/v1/incidents/<id>/assign` - Assign engineer
- `POST /api/v1/incidents/<id>/transition/<transition>` - State transition
- `POST /api/v1/incidents/<id>/reopen` - Reopen closed incident (admin)
- `GET /api/v1/incidents/<id>/events` - Get incident events

### Request/Response Format

All error responses follow this structure:
```json
{
  "error": "ErrorType",
  "message": "Human-readable message",
  "request_id": "uuid"
}
```

## Setup and Installation

### Backend Setup

1. Create virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the application:
```bash
cd backend
python app.py
```

The backend will run on `http://localhost:5000`

### Frontend Setup

1. Install dependencies:
```bash
cd frontend
npm install
```

2. Start development server:
```bash
npm start
```

The frontend will run on `http://localhost:3000` and proxy API requests to the backend.

### Running Tests

```bash
# Run all tests
pytest backend/tests/

# Run with coverage
pytest backend/tests/ --cov=backend

# Run specific test file
pytest backend/tests/test_domain.py
```

## Observability

### Structured Logging

Every request is logged with:
- Request ID (from `X-Request-ID` header or auto-generated)
- Timestamp
- HTTP method and path
- Response status code
- Error details (if applicable)

Logs follow this format:
```
2024-01-01 12:00:00 [INFO] flask.app: Request started: POST /api/v1/incidents | {'request_id': '...', 'timestamp': '...'}
```

### Request ID

Every request gets a unique request ID:
- Extracted from `X-Request-ID` header if provided
- Auto-generated UUID if not provided
- Included in all error responses
- Logged with every request

## Testing Strategy

### Unit Tests (`test_domain.py`)

Tests cover:
- Incident creation and event generation
- Engineer assignment
- All state transitions (valid and invalid)
- Domain invariants enforcement
- Error conditions

### Integration Tests (`test_api.py`)

Tests cover:
- All API endpoints
- Request validation
- Error handling and response format
- State transition workflows
- Admin operations

### Test Philosophy

- **Domain tests** verify business rules independently
- **API tests** verify HTTP layer correctness
- Tests fail if invariants are violated
- Tests verify error messages and types

## Extension Strategy

The architecture is designed for change resilience. To add new features:

### Adding SLA Deadlines

1. **Domain Layer**: Add `sla_deadline` field to `Incident` entity
2. **Domain Layer**: Add validation method (e.g., `check_sla_violation()`)
3. **Service Layer**: Add service method to check SLAs
4. **API Layer**: Add endpoint (e.g., `/incidents/<id>/sla-check`)
5. **No route handler changes needed** - existing handlers remain unchanged

### Adding Escalation Policies

1. **Domain Layer**: Create `EscalationPolicy` value object
2. **Service Layer**: Add escalation service
3. **Repository Layer**: Add escalation event storage
4. **API Layer**: Add escalation endpoints
5. **Existing incident routes unchanged**

### Adding New States

1. **Domain Layer**: Add new status to `IncidentStatus` enum
2. **Domain Layer**: Add transition methods (e.g., `escalate()`)
3. **Domain Layer**: Update `get_valid_transitions()` logic
4. **Service Layer**: Add service method for new transition
5. **API Layer**: Add route handler (optional - can use generic transition endpoint)
6. **Frontend**: Update UI to show new state and transitions

**Key Point**: Domain changes are isolated. Service and API layers adapt without modifying existing route handlers.

## Tradeoffs

### Chosen Approaches

1. **SQLite for Development**: Simple setup, but designed for PostgreSQL compatibility
2. **Pydantic for Validation**: Type safety and clear error messages
3. **Scoped Sessions**: Thread-safe database access
4. **Immutable Events**: Audit trail, but increases storage
5. **Explicit State Machine**: More code, but clearer and safer

### What We Avoided

1. **ORM Models in Domain**: Domain stays pure, no SQLAlchemy dependencies
2. **Business Logic in Routes**: All logic in domain/service layers
3. **Implicit State Changes**: All transitions are explicit method calls
4. **Feature Flags**: Simplicity over flexibility for this system
5. **Complex Caching**: Not needed for this scale

## AI Usage Boundaries

When extending this system, maintain these boundaries:

### DO NOT:
- Add logic to route handlers (use service layer)
- Bypass domain methods (e.g., setting status directly)
- Mutate state directly (use transition methods)
- Add implicit state changes (make everything explicit)
- Skip tests when adding invariants

### ALWAYS:
- Add tests when adding invariants
- Keep domain pure (no database logic)
- Keep services thin (orchestration only)
- Keep routes thinner (validation and error handling)
- Use explicit methods for state changes

## Development Guidelines

### Code Style

- Follow PEP 8 for Python
- Use type hints where possible
- Document all public methods
- Keep functions focused and small

### Adding Features

1. Start with domain layer (business rules)
2. Add service layer method
3. Add repository support if needed
4. Add API endpoint
5. Add tests
6. Update frontend if needed

### Debugging

- Check logs for request IDs
- Verify domain invariants in tests
- Use domain exceptions to trace issues
- Check event history for state changes

## Production Considerations

### Database

- Switch to PostgreSQL by setting `DATABASE_URL` environment variable
- Run migrations (currently auto-created, consider Alembic for production)
- Set up connection pooling

### Security

- Change `SECRET_KEY` in production
- Implement proper authentication (currently admin check is header-based)
- Add rate limiting
- Validate all inputs (already done via Pydantic)

### Monitoring

- Set up log aggregation
- Monitor error rates by request_id
- Track state transition patterns
- Alert on invariant violations

## License

This is a demonstration system. Use as a reference for architectural patterns.

