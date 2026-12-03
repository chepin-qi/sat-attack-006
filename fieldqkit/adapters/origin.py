"""Origin (本源) Quantum Cloud Adapter.

Platform: https://qcloud.originqc.com.cn/
SDK: QPanda3 / pyqpanda3
Backends: Wuyuan (6 qubits), Wukong (72 qubits) superconducting
Native format: QRunes / OpenQASM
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

logger = logging.getLogger("fieldqkit.origin")


class OriginAdapter(QuantumBackend):
    """Adapter for 本源量子计算云平台 (OriginQ)."""

    PROVIDER_NAME = "origin"
    SUPPORTED_FORMATS = ["openqasm", "qrunes", "originq"]
    DEFAULT_BASE_URL = "https://qcloud.originqc.com.cn"
    API_VERSION = "v3"

    def __init__(self, config: ProviderConfig | None = None):
        if config is None:
            config = ProviderConfig()
        super().__init__(config)
        self.base_url = config.base_url or self.DEFAULT_BASE_URL
        self._session = requests.Session()
        self._token: str | None = None
        self._qpanda_available = False
        self._check_qpanda()

    def _check_qpanda(self) -> None:
        """Check if pyqpanda3 SDK is available for enhanced features."""
        try:
            import pyqpanda3
            self._qpanda_available = True
            logger.info("pyqpanda3 SDK detected")
        except ImportError:
            logger.info("pyqpanda3 not installed, using REST API only")

    def authenticate(self) -> bool:
        """Authenticate with OriginQ cloud."""
        token = self.config.api_token or os.getenv("ORIGIN_API_TOKEN", "")
        
        if not token:
            raise AuthenticationError(
                "Origin API token not found. Set ORIGIN_API_TOKEN environment variable.",
                platform=self.PROVIDER_NAME,
            )
        
        self._token = token
        self._session.headers.update({
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        })
        
        try:
            resp = self._session.get(
                f"{self.base_url}/api/{self.API_VERSION}/user/info",
                timeout=self.config.timeout,
            )
            if resp.status_code == 200:
                self._authenticated = True
                logger.info("Origin authentication successful")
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
        """List OriginQ backends."""
        self._ensure_auth()
        
        if self._backends is not None and not refresh:
            return self._backends
        
        url = f"{self.base_url}/api/{self.API_VERSION}/chips"
        try:
            resp = self._session.get(url, timeout=self.config.timeout)
            data = resp.json()
            
            backends = []
            for chip in data.get("chips", []):
                info = BackendInfo(
                    name=chip["chip_name"],
                    provider=self.PROVIDER_NAME,
                    n_qubits=chip.get("qubit_num", 0),
                    simulator=False,
                    online=chip.get("status", 0) == 1,
                    topology=chip.get("coupling_map"),
                    basis_gates=chip.get("basis_gates", ["h", "x", "y", "z", "rx", "ry", "rz", "cz", "cnot"]),
                    description=f"Origin {chip.get('chip_name', '')}",
                    calibration={
                        "t1": chip.get("t1_avg", 0),
                        "t2": chip.get("t2_avg", 0),
                        "fidelity": chip.get("gate_fidelity", 0),
                    },
                )
                backends.append(info)
            
            # Add virtual simulator
            backends.append(BackendInfo(
                name="origin_simulator",
                provider=self.PROVIDER_NAME,
                n_qubits=32,
                simulator=True,
                online=True,
                description="Origin Quantum Virtual Machine",
            ))
            
            self._backends = backends
            logger.info(f"Discovered {len(backends)} Origin backends")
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
        """Submit circuit to OriginQ."""
        self._ensure_auth()
        
        circuit_code = self._prepare_circuit(circuit)
        
        url = f"{self.base_url}/api/{self.API_VERSION}/tasks/submit"
        payload = {
            "chip": backend or "origin_simulator",
            "circuit": circuit_code,
            "type": self._map_format(circuit.format),
            "shots": shots,
            "task_name": kwargs.get("name", circuit.name),
            "auto_mapping": kwargs.get("auto_mapping", True),
        }
        
        try:
            resp = self._session.post(url, json=payload, timeout=self.config.timeout)
            data = resp.json()
            
            if resp.status_code == 200 and "task_id" in data:
                task_id = data["task_id"]
                logger.info(f"Origin task submitted: {task_id}")
                return task_id
            else:
                raise JobError(
                    f"Submission failed: {data.get('msg', 'Unknown')}",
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
                0: TaskStatus.PENDING,
                1: TaskStatus.RUNNING,
                2: TaskStatus.COMPLETED,
                3: TaskStatus.FAILED,
                4: TaskStatus.CANCELLED,
            }
            return status_map.get(data.get("status", -1), TaskStatus.UNKNOWN)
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
            counts = result_data.get("quanjus", {})  # Origin uses 'quanjus' for counts
            total = sum(counts.values()) if counts else 0
            probabilities = {k: v / total for k, v in counts.items()} if total else {}
            
            return QuantumResult(
                task_id=task_id,
                backend=data.get("chip", "unknown"),
                provider=self.PROVIDER_NAME,
                status=self.get_task_status(task_id),
                shots=data.get("shots", 0),
                counts=counts,
                probabilities=probabilities,
                raw_data=data,
                execution_time_ms=result_data.get("time", 0.0),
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
        """Prepare circuit for OriginQ."""
        if isinstance(circuit.source, str):
            return circuit.source
        raise BackendError(
            f"Unsupported circuit format: {circuit.format}",
            platform=self.PROVIDER_NAME,
        )

    def _map_format(self, fmt: str) -> str:
        """Map format to Origin type code."""
        mapping = {
            "openqasm": "qasm",
            "qrunes": "qrunes",
            "originq": "originir",
        }
        return mapping.get(fmt, fmt)
