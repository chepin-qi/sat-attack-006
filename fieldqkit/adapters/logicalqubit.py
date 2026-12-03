"""LogicalQubit (逻辑比特) Quantum Cloud Adapter.

Platform: https://cloud.logicalqubit.com/
Features: Superconducting QPUs with error correction (surface code, repetition code)
Physical control: Custom pulse shapes with 1ns resolution
Calibration: Parallel single-gate fidelity 99.93%, two-gate 99.5%, readout 98.7%
API: RESTful with API key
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

logger = logging.getLogger("fieldqkit.logicalqubit")


class LogicalQubitAdapter(QuantumBackend):
    """Adapter for 逻辑比特科技量子云平台."""

    PROVIDER_NAME = "logicalqubit"
    SUPPORTED_FORMATS = ["openqasm", "qcis", "json"]
    DEFAULT_BASE_URL = "https://cloud.logicalqubit.com"
    API_VERSION = "v1"

    def __init__(self, config: ProviderConfig | None = None):
        if config is None:
            config = ProviderConfig()
        super().__init__(config)
        self.base_url = config.base_url or self.DEFAULT_BASE_URL
        self._session = requests.Session()
        self._api_key: str | None = None

    def authenticate(self) -> bool:
        """Authenticate with LogicalQubit cloud."""
        key = self.config.api_token or os.getenv("LOGICALQUBIT_API_TOKEN", "")
        
        if not key:
            raise AuthenticationError(
                "LogicalQubit API token not found. Set LOGICALQUBIT_API_TOKEN.",
                platform=self.PROVIDER_NAME,
            )
        
        self._api_key = key
        self._session.headers.update({
            "X-API-Key": key,
            "Content-Type": "application/json",
        })
        
        try:
            resp = self._session.get(
                f"{self.base_url}/api/{self.API_VERSION}/auth/verify",
                timeout=self.config.timeout,
            )
            if resp.status_code == 200:
                self._authenticated = True
                logger.info("LogicalQubit authentication successful")
                return True
            else:
                raise AuthenticationError(
                    f"Auth failed: {resp.status_code}",
                    platform=self.PROVIDER_NAME,
                )
        except requests.RequestException as e:
            raise AuthenticationError(
                f"Network error: {e}",
                platform=self.PROVIDER_NAME,
            )

    def list_backends(self, refresh: bool = False) -> list[BackendInfo]:
        """List LogicalQubit backends."""
        self._ensure_auth()
        
        if self._backends is not None and not refresh:
            return self._backends
        
        url = f"{self.base_url}/api/{self.API_VERSION}/devices"
        try:
            resp = self._session.get(url, timeout=self.config.timeout)
            data = resp.json()
            
            backends = []
            for dev in data.get("devices", []):
                info = BackendInfo(
                    name=dev["name"],
                    provider=self.PROVIDER_NAME,
                    n_qubits=dev.get("qubit_count", 165),
                    simulator=False,
                    online=dev.get("available", False),
                    topology=dev.get("coupling_graph"),
                    basis_gates=dev.get("native_gates", [
                        "h", "x", "y", "z", "rx", "ry", "rz", 
                        "cz", "cnot", "iswap", "swap"
                    ]),
                    description=dev.get("description", "LogicalQubit superconducting QPU"),
                    calibration={
                        "single_gate_fidelity": dev.get("single_gate_fidelity", 0.9993),
                        "two_gate_fidelity": dev.get("two_gate_fidelity", 0.995),
                        "readout_fidelity": dev.get("readout_fidelity", 0.987),
                        "t1_avg": dev.get("t1_avg_us", 0),
                        "t2_avg": dev.get("t2_avg_us", 0),
                    },
                )
                backends.append(info)
            
            self._backends = backends
            logger.info(f"Discovered {len(backends)} LogicalQubit backends")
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
        """Submit circuit to LogicalQubit."""
        self._ensure_auth()
        
        circuit_payload = self._prepare_circuit(circuit)
        
        url = f"{self.base_url}/api/{self.API_VERSION}/jobs"
        payload = {
            "device": backend or "agate-165",
            "circuit": circuit_payload,
            "format": circuit.format if circuit.format in self.SUPPORTED_FORMATS else "openqasm",
            "shots": shots,
            "name": kwargs.get("name", circuit.name),
            "pulse_control": kwargs.get("pulse_control", False),
            "error_mitigation": kwargs.get("error_mitigation", "none"),
        }
        
        try:
            resp = self._session.post(url, json=payload, timeout=self.config.timeout)
            data = resp.json()
            
            if resp.status_code in (200, 201) and "job_id" in data:
                job_id = data["job_id"]
                logger.info(f"LogicalQubit job submitted: {job_id}")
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
        
        url = f"{self.base_url}/api/{self.API_VERSION}/jobs/{task_id}"
        try:
            resp = self._session.get(url, timeout=self.config.timeout)
            data = resp.json()
            
            status_map = {
                "pending": TaskStatus.PENDING,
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
        
        url = f"{self.base_url}/api/{self.API_VERSION}/jobs/{task_id}/result"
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
                error_mitigation=data.get("error_mitigation", {}),
            )
        except requests.RequestException as e:
            raise JobError(f"Network error: {e}", platform=self.PROVIDER_NAME)

    def cancel_task(self, task_id: str) -> bool:
        """Cancel job."""
        self._ensure_auth()
        url = f"{self.base_url}/api/{self.API_VERSION}/jobs/{task_id}/cancel"
        try:
            resp = self._session.post(url, timeout=self.config.timeout)
            return resp.status_code == 200
        except requests.RequestException:
            return False

    def _prepare_circuit(self, circuit: QuantumCircuit) -> str | dict:
        """Prepare circuit for LogicalQubit."""
        if circuit.format == "json":
            if isinstance(circuit.source, dict):
                return circuit.source
            import json
            return json.loads(circuit.source) if isinstance(circuit.source, str) else {}
        elif isinstance(circuit.source, str):
            return circuit.source
        raise BackendError(
            f"Unsupported circuit format: {circuit.format}",
            platform=self.PROVIDER_NAME,
        )
