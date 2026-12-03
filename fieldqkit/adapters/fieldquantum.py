"""FieldQuantum (量坤) Cloud Simulator Adapter.

Platform: https://fieldquantum.tech/
Features: OpenQASM 2.0 direct submission, Quafu-style Bearer token
API: Single endpoint, minimal setup
"""

from __future__ import annotations

import os
import time
import logging
from typing import Any

import requests

from fieldqkit.core.base import QuantumBackend
from fieldqkit.core.config import ProviderConfig
from fieldqkit.core.types import QuantumCircuit, QuantumResult, BackendInfo, TaskStatus
from fieldqkit.core.exceptions import AuthenticationError, BackendError, JobError, TimeoutError

logger = logging.getLogger("fieldqkit.fieldquantum")


class FieldQuantumAdapter(QuantumBackend):
    """Adapter for FieldQuantum cloud simulator."""

    PROVIDER_NAME = "fieldquantum"
    SUPPORTED_FORMATS = ["openqasm"]
    DEFAULT_BASE_URL = "https://fieldquantum.tech"
    API_VERSION = "v1"

    def __init__(self, config: ProviderConfig | None = None):
        if config is None:
            config = ProviderConfig()
        super().__init__(config)
        self.base_url = config.base_url or self.DEFAULT_BASE_URL
        self._session = requests.Session()
        self._token: str | None = None

    def authenticate(self) -> bool:
        """Authenticate with FieldQuantum."""
        token = self.config.api_token or os.getenv("FIELDQUANTUM_API_TOKEN", "")
        
        if not token:
            # FieldQuantum may allow limited access without token
            logger.info("No token configured, attempting anonymous access")
            self._authenticated = True
            return True
        
        self._token = token
        self._session.headers.update({
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        })
        
        try:
            resp = self._session.get(
                f"{self.base_url}/api/{self.API_VERSION}/auth/verify",
                timeout=self.config.timeout,
            )
            if resp.status_code == 200:
                self._authenticated = True
                logger.info("FieldQuantum authentication successful")
                return True
            else:
                raise AuthenticationError(
                    f"Token verification failed: {resp.status_code}",
                    platform=self.PROVIDER_NAME,
                )
        except requests.RequestException as e:
            raise AuthenticationError(
                f"Network error: {e}",
                platform=self.PROVIDER_NAME,
            )

    def list_backends(self, refresh: bool = False) -> list[BackendInfo]:
        """List FieldQuantum backends."""
        self._ensure_auth()
        
        if self._backends is not None and not refresh:
            return self._backends
        
        url = f"{self.base_url}/api/{self.API_VERSION}/backends"
        try:
            resp = self._session.get(url, timeout=self.config.timeout)
            data = resp.json()
            
            backends = []
            for be in data.get("backends", []):
                info = BackendInfo(
                    name=be["name"],
                    provider=self.PROVIDER_NAME,
                    n_qubits=be.get("n_qubits", 16),
                    simulator=True,
                    online=True,
                    basis_gates=be.get("basis_gates", ["h", "x", "y", "z", "s", "t", "rx", "ry", "rz", "cz", "cnot"]),
                    description=be.get("description", "FieldQuantum cloud simulator"),
                )
                backends.append(info)
            
            if not backends:
                # Default backend if API doesn't return list
                backends.append(BackendInfo(
                    name="fieldq_sim",
                    provider=self.PROVIDER_NAME,
                    n_qubits=32,
                    simulator=True,
                    online=True,
                    description="FieldQuantum default simulator",
                ))
            
            self._backends = backends
            logger.info(f"Discovered {len(backends)} FieldQuantum backends")
            return backends
            
        except requests.RequestException:
            # Return default on network error
            return [BackendInfo(
                name="fieldq_sim",
                provider=self.PROVIDER_NAME,
                n_qubits=32,
                simulator=True,
                online=True,
            )]

    def submit_task(
        self,
        circuit: QuantumCircuit,
        backend: str | None = None,
        shots: int = 1024,
        **kwargs: Any,
    ) -> str:
        """Submit circuit to FieldQuantum."""
        self._ensure_auth()
        
        qasm = self._prepare_circuit(circuit)
        
        url = f"{self.base_url}/api/{self.API_VERSION}/run"
        payload = {
            "qasm": qasm,
            "backend": backend or "fieldq_sim",
            "shots": shots,
            "name": kwargs.get("name", circuit.name),
        }
        
        try:
            resp = self._session.post(url, json=payload, timeout=self.config.timeout)
            data = resp.json()
            
            if resp.status_code == 200 and "task_id" in data:
                task_id = data["task_id"]
                logger.info(f"FieldQuantum task submitted: {task_id}")
                return task_id
            else:
                raise JobError(
                    f"Submission failed: {data.get('error', 'Unknown')}",
                    platform=self.PROVIDER_NAME,
                )
        except requests.RequestException as e:
            raise JobError(f"Network error: {e}", platform=self.PROVIDER_NAME)

    def get_task_status(self, task_id: str) -> TaskStatus:
        """Get task status."""
        self._ensure_auth()
        
        url = f"{self.base_url}/api/{self.API_VERSION}/tasks/{task_id}"
        try:
            resp = self._session.get(url, timeout=self.config.timeout)
            data = resp.json()
            
            status_map = {
                "pending": TaskStatus.PENDING,
                "running": TaskStatus.RUNNING,
                "done": TaskStatus.COMPLETED,
                "error": TaskStatus.FAILED,
            }
            return status_map.get(data.get("status", ""), TaskStatus.UNKNOWN)
        except requests.RequestException:
            return TaskStatus.UNKNOWN

    def get_task_result(self, task_id: str) -> QuantumResult:
        """Get task result."""
        self._ensure_auth()
        
        url = f"{self.base_url}/api/{self.API_VERSION}/tasks/{task_id}/result"
        try:
            resp = self._session.get(url, timeout=self.config.timeout)
            data = resp.json()
            
            counts = data.get("counts", {})
            total = sum(counts.values()) if counts else 0
            probabilities = {k: v / total for k, v in counts.items()} if total else {}
            
            return QuantumResult(
                task_id=task_id,
                backend=data.get("backend", "unknown"),
                provider=self.PROVIDER_NAME,
                status=TaskStatus.COMPLETED,
                shots=data.get("shots", 0),
                counts=counts,
                probabilities=probabilities,
                raw_data=data,
                execution_time_ms=data.get("execution_time_ms", 0.0),
            )
        except requests.RequestException as e:
            raise JobError(f"Network error: {e}", platform=self.PROVIDER_NAME)

    def cancel_task(self, task_id: str) -> bool:
        """Cancel task."""
        self._ensure_auth()
        url = f"{self.base_url}/api/{self.API_VERSION}/tasks/{task_id}/cancel"
        try:
            resp = self._session.post(url, timeout=self.config.timeout)
            return resp.status_code == 200
        except requests.RequestException:
            return False

    def _prepare_circuit(self, circuit: QuantumCircuit) -> str:
        """Prepare OpenQASM circuit."""
        if circuit.format == "openqasm" and isinstance(circuit.source, str):
            return circuit.source
        raise BackendError(
            f"FieldQuantum requires OpenQASM format, got: {circuit.format}",
            platform=self.PROVIDER_NAME,
        )
