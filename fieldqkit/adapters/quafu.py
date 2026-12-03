"""Quafu (夸父) Quantum Cloud Adapter.

Platform: https://quafu-sqc.baqis.ac.cn/
Based on: Beijing Academy of Quantum Information Sciences / Tsinghua
Supports: Superconducting QPUs (e.g., Sanqiu chips: 136, 18, 10 qubits)
API Style: RESTful with Bearer token authentication
"""

from __future__ import annotations

import os
import time
import logging
from typing import Any

import requests
import numpy as np

from fieldqkit.core.base import QuantumBackend
from fieldqkit.core.config import ProviderConfig
from fieldqkit.core.types import QuantumCircuit, QuantumResult, BackendInfo, TaskStatus
from fieldqkit.core.exceptions import AuthenticationError, BackendError, JobError, TimeoutError

logger = logging.getLogger("fieldqkit.quafu")


class QuafuAdapter(QuantumBackend):
    """Adapter for Quafu quantum computing cloud platform."""

    PROVIDER_NAME = "quafu"
    SUPPORTED_FORMATS = ["openqasm", "qasm"]
    DEFAULT_BASE_URL = "https://quafu-sqc.baqis.ac.cn"
    API_VERSION = "v1"

    def __init__(self, config: ProviderConfig | None = None):
        if config is None:
            config = ProviderConfig()
        super().__init__(config)
        self.base_url = config.base_url or self.DEFAULT_BASE_URL
        self._session = requests.Session()
        self._token: str | None = None

    def authenticate(self) -> bool:
        """Authenticate with Quafu platform."""
        token = self.config.api_token or os.getenv("QUAFU_API_TOKEN", "")
        
        if not token:
            raise AuthenticationError(
                "Quafu API token not found. Set QUAFU_API_TOKEN environment variable.",
                platform=self.PROVIDER_NAME,
            )
        
        self._token = token
        self._session.headers.update({
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        })
        
        try:
            self._verify_token()
            self._authenticated = True
            logger.info("Quafu authentication successful")
            return True
        except Exception as e:
            raise AuthenticationError(
                f"Quafu token verification failed: {e}",
                platform=self.PROVIDER_NAME,
            )

    def _verify_token(self) -> None:
        """Verify token by fetching user info."""
        url = f"{self.base_url}/api/{self.API_VERSION}/user"
        resp = self._session.get(url, timeout=self.config.timeout)
        if resp.status_code != 200:
            raise AuthenticationError("Invalid token", platform=self.PROVIDER_NAME)

    def list_backends(self, refresh: bool = False) -> list[BackendInfo]:
        """List available Quafu backends."""
        self._ensure_auth()
        
        if self._backends is not None and not refresh:
            return self._backends
        
        url = f"{self.base_url}/api/{self.API_VERSION}/qubits"
        try:
            resp = self._session.get(url, timeout=self.config.timeout)
            data = resp.json()
            
            backends = []
            for chip in data.get("chip_list", []):
                info = BackendInfo(
                    name=chip["chip_name"],
                    provider=self.PROVIDER_NAME,
                    n_qubits=chip.get("qubit_num", 0),
                    simulator=False,
                    online=chip.get("status", 0) == 1,
                    topology=self._parse_topology(chip.get("coupling_map", [])),
                    basis_gates=chip.get("basis_gates", ["h", "x", "y", "z", "rx", "ry", "rz", "cz", "cnot"]),
                    description=chip.get("system_name", ""),
                    calibration={
                        "t1": chip.get("t1", []),
                        "t2": chip.get("t2", []),
                        "fidelity_single": chip.get("fidelity_single", []),
                        "fidelity_double": chip.get("fidelity_double", []),
                    },
                )
                backends.append(info)
            
            self._backends = backends
            logger.info(f"Discovered {len(backends)} Quafu backends")
            return backends
            
        except requests.RequestException as e:
            raise BackendError(
                f"Failed to list backends: {e}",
                platform=self.PROVIDER_NAME,
            )

    def _parse_topology(self, coupling_map: list[Any]) -> list[tuple[int, int]]:
        """Parse coupling map to topology edges."""
        topology = []
        for edge in coupling_map:
            if isinstance(edge, (list, tuple)) and len(edge) >= 2:
                topology.append((int(edge[0]), int(edge[1])))
        return topology

    def submit_task(
        self,
        circuit: QuantumCircuit,
        backend: str | None = None,
        shots: int = 1024,
        **kwargs: Any,
    ) -> str:
        """Submit circuit to Quafu."""
        self._ensure_auth()
        
        # Convert to OpenQASM if needed
        qasm = self._prepare_circuit(circuit)
        
        url = f"{self.base_url}/api/{self.API_VERSION}/execute"
        payload = {
            "qasm": qasm,
            "chip": backend or "scq-sanqiu-136",  # Default to largest
            "shots": shots,
            "task_name": kwargs.get("name", circuit.name),
            "transpile": kwargs.get("transpile", True),
        }
        
        try:
            resp = self._session.post(url, json=payload, timeout=self.config.timeout)
            data = resp.json()
            
            if resp.status_code == 200 and "task_id" in data:
                task_id = str(data["task_id"])
                logger.info(f"Quafu task submitted: {task_id}")
                return task_id
            else:
                raise JobError(
                    f"Submission failed: {data.get('message', 'Unknown')}",
                    platform=self.PROVIDER_NAME,
                )
        except requests.RequestException as e:
            raise JobError(
                f"Network error: {e}",
                platform=self.PROVIDER_NAME,
            )

    def get_task_status(self, task_id: str) -> TaskStatus:
        """Get task status."""
        self._ensure_auth()
        
        url = f"{self.base_url}/api/{self.API_VERSION}/task/{task_id}"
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
        
        url = f"{self.base_url}/api/{self.API_VERSION}/task/{task_id}"
        try:
            resp = self._session.get(url, timeout=self.config.timeout)
            data = resp.json()
            
            if resp.status_code != 200:
                raise JobError("Failed to fetch result", platform=self.PROVIDER_NAME)
            
            raw_counts = data.get("res", {})
            counts = {str(k): int(v) for k, v in raw_counts.items()}
            total = sum(counts.values())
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
                execution_time_ms=data.get("exec_time", 0.0),
            )
        except requests.RequestException as e:
            raise JobError(f"Network error: {e}", platform=self.PROVIDER_NAME)

    def cancel_task(self, task_id: str) -> bool:
        """Cancel task."""
        self._ensure_auth()
        url = f"{self.base_url}/api/{self.API_VERSION}/task/{task_id}/cancel"
        try:
            resp = self._session.post(url, timeout=self.config.timeout)
            return resp.status_code == 200
        except requests.RequestException:
            return False

    def wait_for_task(
        self,
        task_id: str,
        timeout: float = 300.0,
        poll_interval: float = 2.0,
    ) -> QuantumResult:
        """Wait for task completion."""
        start = time.time()
        while time.time() - start < timeout:
            status = self.get_task_status(task_id)
            if status == TaskStatus.COMPLETED:
                return self.get_task_result(task_id)
            elif status in (TaskStatus.FAILED, TaskStatus.CANCELLED):
                raise JobError(
                    f"Task {task_id} failed",
                    platform=self.PROVIDER_NAME,
                )
            time.sleep(poll_interval)
        raise TimeoutError(
            f"Task {task_id} timeout",
            platform=self.PROVIDER_NAME,
        )

    def _prepare_circuit(self, circuit: QuantumCircuit) -> str:
        """Prepare circuit in OpenQASM format."""
        if circuit.format == "openqasm" and isinstance(circuit.source, str):
            return circuit.source
        raise BackendError(
            f"Unsupported format: {circuit.format}",
            platform=self.PROVIDER_NAME,
        )
