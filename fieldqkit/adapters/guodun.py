"""GuoDun (国盾) Quantum Cloud Adapter.

Platform: https://quantumctek-cloud.com/
Supports: Zuchongzhi series superconducting QPUs (176 qubits)
Features: QCIS/QASM dual support, pulse-level control, graphical lab
API: RESTful with token auth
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

logger = logging.getLogger("fieldqkit.guodun")


class GuoDunAdapter(QuantumBackend):
    """Adapter for 国盾量子计算云平台 (QuantumCTek)."""

    PROVIDER_NAME = "guodun"
    SUPPORTED_FORMATS = ["openqasm", "qcis", "isq-core", "qingguo"]
    DEFAULT_BASE_URL = "https://quantumctek-cloud.com"
    API_VERSION = "v2"

    def __init__(self, config: ProviderConfig | None = None):
        if config is None:
            config = ProviderConfig()
        super().__init__(config)
        self.base_url = config.base_url or self.DEFAULT_BASE_URL
        self._session = requests.Session()
        self._token: str | None = None

    def authenticate(self) -> bool:
        """Authenticate with GuoDun cloud."""
        token = self.config.api_token or os.getenv("GUODUN_API_TOKEN", "")
        
        if not token:
            raise AuthenticationError(
                "GuoDun API token not found. Set GUODUN_API_TOKEN environment variable.",
                platform=self.PROVIDER_NAME,
            )
        
        self._token = token
        self._session.headers.update({
            "Authorization": f"Token {token}",
            "Content-Type": "application/json",
        })
        
        try:
            resp = self._session.get(
                f"{self.base_url}/api/{self.API_VERSION}/auth/verify",
                timeout=self.config.timeout,
            )
            if resp.status_code == 200:
                self._authenticated = True
                logger.info("GuoDun authentication successful")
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
        """List available GuoDun backends."""
        self._ensure_auth()
        
        if self._backends is not None and not refresh:
            return self._backends
        
        url = f"{self.base_url}/api/{self.API_VERSION}/devices/list"
        try:
            resp = self._session.get(url, timeout=self.config.timeout)
            data = resp.json()
            
            backends = []
            for dev in data.get("devices", []):
                info = BackendInfo(
                    name=dev["device_name"],
                    provider=self.PROVIDER_NAME,
                    n_qubits=dev.get("qubit_count", 176),
                    simulator=dev.get("is_simulator", False),
                    online=dev.get("status") == "online",
                    topology=dev.get("coupling_map"),
                    basis_gates=dev.get("basis_gates", ["h", "x", "y", "z", "rx", "ry", "rz", "cz", "cnot", "swap"]),
                    description=dev.get("description", "国盾量子计算机"),
                    calibration=dev.get("calibration_data", {}),
                )
                backends.append(info)
            
            self._backends = backends
            logger.info(f"Discovered {len(backends)} GuoDun backends")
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
        """Submit circuit to GuoDun cloud."""
        self._ensure_auth()
        
        circuit_code = self._prepare_circuit(circuit)
        
        url = f"{self.base_url}/api/{self.API_VERSION}/tasks/create"
        payload = {
            "device": backend or "zuchongzhi-176",
            "code": circuit_code,
            "language": self._map_format(circuit.format),
            "shots": shots,
            "name": kwargs.get("name", circuit.name),
            "enable_pulse": kwargs.get("enable_pulse", False),
            "optimization_level": kwargs.get("optimization_level", 1),
        }
        
        try:
            resp = self._session.post(url, json=payload, timeout=self.config.timeout)
            data = resp.json()
            
            if resp.status_code == 201 and "task_id" in data:
                task_id = data["task_id"]
                logger.info(f"GuoDun task submitted: {task_id}")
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
        
        url = f"{self.base_url}/api/{self.API_VERSION}/tasks/{task_id}/status"
        try:
            resp = self._session.get(url, timeout=self.config.timeout)
            data = resp.json()
            
            status_map = {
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
        """Get task result."""
        self._ensure_auth()
        
        url = f"{self.base_url}/api/{self.API_VERSION}/tasks/{task_id}"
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
                execution_time_ms=result_data.get("execution_time", 0.0) * 1000,
                transpile_info=data.get("transpile", {}),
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
        """Prepare circuit for GuoDun."""
        if isinstance(circuit.source, str):
            return circuit.source
        raise BackendError(
            f"Unsupported circuit format: {circuit.format}",
            platform=self.PROVIDER_NAME,
        )

    def _map_format(self, fmt: str) -> str:
        """Map internal format to GuoDun language code."""
        mapping = {
            "openqasm": "qasm",
            "qcis": "qcis",
            "isq-core": "isq",
            "qingguo": "qingguo",
        }
        return mapping.get(fmt, fmt)
