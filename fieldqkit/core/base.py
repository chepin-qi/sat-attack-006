"""Abstract base class for quantum backend adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from fieldqkit.core.types import QuantumCircuit, QuantumResult, BackendInfo, TaskStatus
from fieldqkit.core.config import ProviderConfig


class QuantumBackend(ABC):
    """Abstract base class for quantum hardware/cloud adapters.
    
    All platform-specific adapters must inherit from this class and implement
    the abstract methods to provide a unified interface.
    """

    PROVIDER_NAME: str = ""
    SUPPORTED_FORMATS: list[str] = ["openqasm", "qcis"]

    def __init__(self, config: ProviderConfig):
        self.config = config
        self._authenticated = False
        self._backends: list[BackendInfo] | None = None

    @abstractmethod
    def authenticate(self) -> bool:
        """Authenticate with the quantum cloud platform.
        
        Returns:
            True if authentication succeeded.
        
        Raises:
            AuthenticationError: If authentication fails.
        """
        pass

    @abstractmethod
    def list_backends(self, refresh: bool = False) -> list[BackendInfo]:
        """List available quantum backends.
        
        Args:
            refresh: Force refresh from cloud API.
        
        Returns:
            List of available backends.
        """
        pass

    @abstractmethod
    def submit_task(
        self,
        circuit: QuantumCircuit,
        backend: str | None = None,
        shots: int = 1024,
        **kwargs: Any,
    ) -> str:
        """Submit a quantum circuit for execution.
        
        Args:
            circuit: Quantum circuit to execute.
            backend: Target backend name. If None, use default.
            shots: Number of measurement shots.
            **kwargs: Additional platform-specific parameters.
        
        Returns:
            Task ID for tracking.
        """
        pass

    @abstractmethod
    def get_task_status(self, task_id: str) -> TaskStatus:
        """Get current status of a submitted task.
        
        Args:
            task_id: Task identifier.
        
        Returns:
            Current task status.
        """
        pass

    @abstractmethod
    def get_task_result(self, task_id: str) -> QuantumResult:
        """Retrieve full result of a completed task.
        
        Args:
            task_id: Task identifier.
        
        Returns:
            QuantumResult with counts, probabilities, and metadata.
        """
        pass

    @abstractmethod
    def cancel_task(self, task_id: str) -> bool:
        """Attempt to cancel a pending or running task.
        
        Args:
            task_id: Task identifier.
        
        Returns:
            True if cancellation was successful.
        """
        pass

    def get_backend_info(self, name: str) -> BackendInfo:
        """Get detailed information about a specific backend."""
        backends = self.list_backends()
        for b in backends:
            if b.name == name:
                return b
        raise BackendError(f"Backend '{name}' not found", platform=self.PROVIDER_NAME)

    def is_authenticated(self) -> bool:
        """Check if currently authenticated."""
        return self._authenticated

    def _ensure_auth(self) -> None:
        """Ensure authentication has been performed."""
        if not self._authenticated:
            self.authenticate()
