"""Exception classes for fieldqkit."""


class FieldQKitError(Exception):
    """Base exception for all fieldqkit errors."""

    def __init__(self, message: str, *, platform: str | None = None, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.platform = platform
        self.details = details or {}

    def __str__(self) -> str:
        parts = [self.message]
        if self.platform:
            parts.append(f"[platform={self.platform}]")
        if self.details:
            parts.append(f"details={self.details}")
        return " ".join(parts)


class AuthenticationError(FieldQKitError):
    """Raised when authentication with a quantum cloud platform fails."""
    pass


class BackendError(FieldQKitError):
    """Raised when a quantum backend is unavailable or returns an error."""
    pass


class CircuitError(FieldQKitError):
    """Raised when a quantum circuit is invalid or incompatible."""
    pass


class TranspileError(FieldQKitError):
    """Raised when circuit transpilation fails."""
    pass


class TimeoutError(FieldQKitError):
    """Raised when a quantum job exceeds its time limit."""
    pass


class JobError(FieldQKitError):
    """Raised when a quantum job fails during execution."""
    pass
