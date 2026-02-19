"""Domain-specific exceptions."""


class DomainError(Exception):
    """Base exception for domain errors."""
    pass


class InvalidStateTransitionError(DomainError):
    """Raised when an invalid state transition is attempted."""
    pass


class MissingRequiredFieldError(DomainError):
    """Raised when a required field is missing for an operation."""
    pass


class InvalidOperationError(DomainError):
    """Raised when an operation is invalid in the current context."""
    pass


class AuthenticationError(DomainError):
    """Raised when authentication fails."""
    pass


class AuthorizationError(DomainError):
    """Raised when user lacks required permissions."""
    pass


class DuplicateUserError(DomainError):
    """Raised when attempting to create a user that already exists."""
    pass

