"""Tencent (腾讯) Quantum Cloud Adapter.

Platform: https://quantum.tencent.com/cloud/
Features: Superconducting and ion trap backends
API: RESTful with API key authentication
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

logger = logging.getLogger("fieldqkit.tencent")


class TencentAdapter(QuantumBackend):
    """Adapter for Tencent Quantum Cloud."""

    PROVIDER_NAME = "tencent"
    SUPPORTED_FORMATS = ["openqasm", "braket", "stim"]
    DEFAULT_BASE_URL = "https://quantum.tencent.com/api"
    API_VERSION = "v1"

    def __init__(self, config: ProviderConfig | None = None):
        if config is None:
            config = ProviderConfig()
        super().__init__(config)
        self.base_url = config.base_url or self.DEFAULT_BASE_URL
        self._session = requests.Session()
        self._api_key: str | None = None

    def authenticate(self) -> bool:
        """Authenticate with Tencent quantum cloud."""
        key = self.config.api_token or os.getenv("TENCENT_API_TOKEN", "")
        secret = self.config.api_secret or os.getenv("TENCENT_API_SECRET", "")
        
        if not key:
            raise AuthenticationError(
                "Tencent API key not found. Set TENCENT_API_TOKEN environment variable.",
                platform=self.PROVIDER_NAME,
            )
        
        self._api_key = key
        self._session.headers.update({
            "X-API-Key": key,
            "X-API-Secret": secret or "",
            "Content-Type": "application/json",
        })
        
        try:
            resp = self._session.get(
                f"{self.base_url}/{self.API_VERSION}/auth/check",
                timeout=self.config.timeout,
            )
            if resp.status_code == 200:
                self._authenticated = True
                logger.info("Tencent authentication successful")
                return True
            else:
                raise AuthenticationError(
                    f"Auth check failed: {resp.status_code}",
                    platform=self.PROVIDER_NAME,
                )
        except requests.RequestException as e:
            raise AuthenticationError(
                f"Network error: {e}",
                platform=self.PROVIDER_NAME,
            )

    def list_backends(self, refresh: bool = False) -> list[BackendInfo]:
        """List Tencent quantum backends."""
        self._ensure_auth()
        
        if self._backends is not None and not refresh:
            return self._backends
        
        url = f"{self.base_url}/{self.API_VERSION}/devices"
        try:
            resp = self._session.get(url, timeout=self.config.timeout)
            data = resp.json()
            
            backends = []
            for dev in data.get("devices", []):
                info = BackendInfo(
                    name=dev["name"],
                    provider=self.PROVIDER_NAME,
                    n_qubits=dev.get("qubit_count", 0),
                    simulator=dev.get("type") == "simulator",
                    online=dev.get("available", False),
                    topology=dev.get("coupling_map"),
                    basis_gates=dev.get("gate_set", []),
                    description=dev.get("description", ""),
                    calibration=dev.get("properties", {}),
                )
                backends.append(info)
            
            self._backends = backends
            logger.info(f"Discovered {len(backends)} Tencent backends")
            return backends
            
        except requests.RequestException as e:
            raise BackendError(
                f"Failed to list backends: {e}",
                platform=self.PROVIDER_NAME,
            )

    def submit_task(
        self,
        circuit: QuantumCircuit,
        backend: str | None = None,
        shots: int = 1024,
        **kwargs: Any,
    ) -> str:
        """Submit circuit to Tencent quantum cloud."""
        self._ensure_auth()
        
        circuit_code = self._prepare_circuit(circuit)
        
        url = f"{self.base_url}/{self.API_VERSION}/jobs"
        payload = {
            "device": backend or "tencent_simulator",
            "circuit": circuit_code,
            "format": circuit.format if circuit.format in self.SUPPORTED_FORMATS else "openqasm",
            "shots": shots,
            "name": kwargs.get("name", circuit.name),
            "tags": kwargs.get("tags", []),
        }
        
        try:
            resp = self._session.post(url, json=payload, timeout=self.config.timeout)
            data = resp.json()
            
            if resp.status_code in (200, 201) and "job_id" in data:
                job_id = data["job_id"]
                logger.info(f"Tencent job submitted: {job_id}")
                return job_id
            else:
                raise JobError(
                    f"Submission failed: {data.get('message', 'Unknown')}",
                    platform=self.PROVIDER_NAME,
                )
        except requests.RequestException as e:
            raise JobError(f"Network error: {e}", platform=self.PROVIDER_NAME)

    def get_task_status(self, task_id: str) -> TaskStatus:
        """Get job status."""
        self._ensure_auth()
        
        url = f"{self.base_url}/{self.API_VERSION}/jobs/{task_id}"
        try:
            resp = self._session.get(url, timeout=self.config.timeout)
            data = resp.json()
            
            status_map = {
                "created": TaskStatus.PENDING,
                "queued": TaskStatus.PENDING,
                "running": TaskStatus.RUNNING,
                "completed": TaskStatus.COMPLETED,
                "failed": TaskStatus.FAILED,
                "cancelled": TaskStatus.CANCELLED,
            }
            return status_map.get(data.get("status", ""), TaskStatus.UNKNOWN)
        except requests.RequestException:
            return TaskStatus.UNKNOWN

    def get_task_result(self, task_id: str) -> QuantumResult:
        """Get job result."""
        self._ensure_auth()
        
        url = f"{self.base_url}/{self.API_VERSION}/jobs/{task_id}/result"
        try:
            resp = self._session.get(url, timeout=self.config.timeout)
            data = resp.json()
            
            result_data = data.get("result", {})
            counts = result_data.get("counts", {})
            total = sum(counts.values()) if counts else 0
            probabilities = {k: v / total for k, v in counts.items()} if total else {}
            
            return QuantumResult(
                task_id=task_id,
                backend=data.get("device", "unknown"),
                provider=self.PROVIDER_NAME,
                status=self.get_task_status(task_id),
                shots=data.get("shots", 0),
                counts=counts,
                probabilities=probabilities,
                raw_data=data,
                execution_time_ms=result_data.get("execution_time_ms", 0.0),
            )
        except requests.RequestException as e:
            raise JobError(f"Network error: {e}", platform=self.PROVIDER_NAME)

    def cancel_task(self, task_id: str) -> bool:
        """Cancel job."""
        self._ensure_auth()
        url = f"{self.base_url}/{self.API_VERSION}/jobs/{task_id}/cancel"
        try:
            resp = self._session.post(url, timeout=self.config.timeout)
            return resp.status_code == 200
        except requests.RequestException:
            return False

    def _prepare_circuit(self, circuit: QuantumCircuit) -> str:
        """Prepare circuit for Tencent."""
        if isinstance(circuit.source, str):
            return circuit.source
        raise BackendError(
            f"Unsupported circuit format: {circuit.format}",
            platform=self.PROVIDER_NAME,
        )
