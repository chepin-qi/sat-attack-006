"""TianYan (天衍) Quantum Cloud Adapter.

Platform: https://qc.zdxlz.com/
Supported formats: QCIS, OpenQASM 2.0 (via cqlib conversion)
Documentation: https://tensorcircuit-ng.readthedocs.io/zh-cn/latest/tutorials/tianyan_cloud_cn.html

Credentials:
    Environment variable: TIANYAN_API_TOKEN
    Or Config field: api_token
"""

from __future__ import annotations

import os
import time
import json
import base64
import logging
from typing import Any

import requests
import numpy as np

from fieldqkit.core.base import QuantumBackend
from fieldqkit.core.config import ProviderConfig
from fieldqkit.core.types import QuantumCircuit, QuantumResult, BackendInfo, TaskStatus
from fieldqkit.core.exceptions import AuthenticationError, BackendError, JobError, TimeoutError

logger = logging.getLogger("fieldqkit.tianyan")


class TianYanAdapter(QuantumBackend):
    """Adapter for 中电信天衍量子计算云平台."""

    PROVIDER_NAME = "tianyan"
    SUPPORTED_FORMATS = ["qcis", "openqasm"]
    
    DEFAULT_BASE_URL = "https://qc.zdxlz.com"
    API_VERSION = "v1"

    def __init__(self, config: ProviderConfig | None = None):
        if config is None:
            config = ProviderConfig()
        super().__init__(config)
        self.base_url = config.base_url or self.DEFAULT_BASE_URL
        self._session = requests.Session()
        self._token: str | None = None
        self._user_id: str | None = None

    def authenticate(self) -> bool:
        """Authenticate with TianYan cloud platform.
        
        Uses api_token if available, otherwise falls back to username/password.
        """
        token = self.config.api_token or os.getenv("TIANYAN_API_TOKEN", "")
        
        if token:
            # Token-based authentication
            self._token = token
            self._session.headers.update({"Authorization": f"Bearer {token}"})
            try:
                self._verify_token()
                self._authenticated = True
                logger.info("TianYan authentication successful (token)")
                return True
            except Exception as e:
                logger.warning(f"Token auth failed: {e}, trying credentials...")
        
        # Try username/password authentication
        username = self.config.username or os.getenv("TIANYAN_USERNAME", "")
        password = self.config.password or os.getenv("TIANYAN_PASSWORD", "")
        
        if username and password:
            return self._auth_password(username, password)
        
        raise AuthenticationError(
            "TianYan authentication failed: no valid token or credentials. "
            "Set TIANYAN_API_TOKEN or configure username/password.",
            platform=self.PROVIDER_NAME,
        )

    def _auth_password(self, username: str, password: str) -> bool:
        """Authenticate using username and password."""
        url = f"{self.base_url}/api/{self.API_VERSION}/auth/login"
        payload = {
            "username": username,
            "password": base64.b64encode(password.encode()).decode(),
            "grant_type": "password",
        }
        
        try:
            resp = self._session.post(url, json=payload, timeout=self.config.timeout)
            data = resp.json()
            
            if resp.status_code == 200 and data.get("access_token"):
                self._token = data["access_token"]
                self._user_id = data.get("user_id", "")
                self._session.headers.update({"Authorization": f"Bearer {self._token}"})
                self._authenticated = True
                logger.info(f"TianYan authentication successful for user {username}")
                return True
            else:
                raise AuthenticationError(
                    f"Login failed: {data.get('message', 'Unknown error')}",
                    platform=self.PROVIDER_NAME,
                    details={"status": resp.status_code},
                )
        except requests.RequestException as e:
            raise AuthenticationError(
                f"Network error during authentication: {e}",
                platform=self.PROVIDER_NAME,
            )

    def _verify_token(self) -> None:
        """Verify token validity by querying user info."""
        url = f"{self.base_url}/api/{self.API_VERSION}/user/info"
        resp = self._session.get(url, timeout=self.config.timeout)
        if resp.status_code != 200:
            raise AuthenticationError(
                f"Token verification failed: {resp.status_code}",
                platform=self.PROVIDER_NAME,
            )

    def list_backends(self, refresh: bool = False) -> list[BackendInfo]:
        """List available TianYan backends."""
        self._ensure_auth()
        
        if self._backends is not None and not refresh:
            return self._backends
        
        url = f"{self.base_url}/api/{self.API_VERSION}/devices"
        try:
            resp = self._session.get(url, timeout=self.config.timeout)
            data = resp.json()
            
            if resp.status_code != 200:
                raise BackendError(
                    f"Failed to list backends: {data.get('message', 'Unknown')}",
                    platform=self.PROVIDER_NAME,
                )
            
            backends = []
            for dev in data.get("devices", []):
                info = BackendInfo(
                    name=dev["name"],
                    provider=self.PROVIDER_NAME,
                    n_qubits=dev.get("qubits", 0),
                    simulator=dev.get("type", "").lower() == "simulator",
                    online=dev.get("status", "").lower() == "online",
                    topology=[
                        tuple(edge) for edge in dev.get("topology", [])
                    ] if dev.get("topology") else None,
                    basis_gates=dev.get("basis_gates", []),
                    description=dev.get("description", ""),
                    calibration=dev.get("calibration", {}),
                )
                backends.append(info)
            
            self._backends = backends
            logger.info(f"Discovered {len(backends)} TianYan backends")
            return backends
            
        except requests.RequestException as e:
            raise BackendError(
                f"Network error listing backends: {e}",
                platform=self.PROVIDER_NAME,
            )

    def submit_task(
        self,
        circuit: QuantumCircuit,
        backend: str | None = None,
        shots: int = 1024,
        **kwargs: Any,
    ) -> str:
        """Submit quantum circuit to TianYan cloud."""
        self._ensure_auth()
        
        if backend is None:
            backend = "tianyan_sw"  # Default simulator
        
        # Convert circuit to QCIS format
        circuit_source = self._prepare_circuit(circuit)
        
        url = f"{self.base_url}/api/{self.API_VERSION}/tasks"
        payload = {
            "device": backend,
            "source": circuit_source,
            "source_type": "QCIS",
            "shots": shots,
            "name": kwargs.get("name", circuit.name),
            "description": kwargs.get("description", ""),
        }
        
        try:
            resp = self._session.post(url, json=payload, timeout=self.config.timeout)
            data = resp.json()
            
            if resp.status_code == 200 and "task_id" in data:
                task_id = data["task_id"]
                logger.info(f"TianYan task submitted: {task_id} on {backend}")
                return task_id
            else:
                raise JobError(
                    f"Task submission failed: {data.get('message', 'Unknown')}",
                    platform=self.PROVIDER_NAME,
                    details={"status": resp.status_code, "response": data},
                )
        except requests.RequestException as e:
            raise JobError(
                f"Network error submitting task: {e}",
                platform=self.PROVIDER_NAME,
            )

    def get_task_status(self, task_id: str) -> TaskStatus:
        """Get task execution status."""
        self._ensure_auth()
        
        url = f"{self.base_url}/api/{self.API_VERSION}/tasks/{task_id}/status"
        try:
            resp = self._session.get(url, timeout=self.config.timeout)
            data = resp.json()
            
            if resp.status_code != 200:
                return TaskStatus.UNKNOWN
            
            status_map = {
                "pending": TaskStatus.PENDING,
                "queued": TaskStatus.PENDING,
                "running": TaskStatus.RUNNING,
                "completed": TaskStatus.COMPLETED,
                "success": TaskStatus.COMPLETED,
                "failed": TaskStatus.FAILED,
                "error": TaskStatus.FAILED,
                "cancelled": TaskStatus.CANCELLED,
                "canceled": TaskStatus.CANCELLED,
            }
            
            raw_status = data.get("status", "").lower()
            return status_map.get(raw_status, TaskStatus.UNKNOWN)
            
        except requests.RequestException:
            return TaskStatus.UNKNOWN

    def get_task_result(self, task_id: str) -> QuantumResult:
        """Retrieve task result."""
        self._ensure_auth()
        
        url = f"{self.base_url}/api/{self.API_VERSION}/tasks/{task_id}"
        try:
            resp = self._session.get(url, timeout=self.config.timeout)
            data = resp.json()
            
            if resp.status_code != 200:
                raise JobError(
                    f"Failed to get result: {data.get('message', 'Unknown')}",
                    platform=self.PROVIDER_NAME,
                )
            
            result_data = data.get("result", {})
            counts = result_data.get("counts", {})
            
            # Calculate probabilities
            total = sum(counts.values()) if counts else 0
            probabilities = {
                k: v / total for k, v in counts.items()
            } if total > 0 else {}
            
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
                transpile_info=data.get("transpile_info", {}),
            )
            
        except requests.RequestException as e:
            raise JobError(
                f"Network error getting result: {e}",
                platform=self.PROVIDER_NAME,
            )

    def cancel_task(self, task_id: str) -> bool:
        """Cancel a pending task."""
        self._ensure_auth()
        
        url = f"{self.base_url}/api/{self.API_VERSION}/tasks/{task_id}/cancel"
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
        """Poll task until completion or timeout.
        
        Args:
            task_id: Task to wait for.
            timeout: Maximum wait time in seconds.
            poll_interval: Seconds between status checks.
        
        Returns:
            QuantumResult when task completes.
        
        Raises:
            TimeoutError: If task doesn't complete within timeout.
        """
        start = time.time()
        while time.time() - start < timeout:
            status = self.get_task_status(task_id)
            if status == TaskStatus.COMPLETED:
                return self.get_task_result(task_id)
            elif status in (TaskStatus.FAILED, TaskStatus.CANCELLED):
                result = self.get_task_result(task_id)
                raise JobError(
                    f"Task {task_id} ended with status {status.value}",
                    platform=self.PROVIDER_NAME,
                    details={"result": result.raw_data},
                )
            time.sleep(poll_interval)
        
        raise TimeoutError(
            f"Task {task_id} did not complete within {timeout}s",
            platform=self.PROVIDER_NAME,
        )

    def _prepare_circuit(self, circuit: QuantumCircuit) -> str:
        """Convert circuit to QCIS format for TianYan."""
        if circuit.format == "qcis" and isinstance(circuit.source, str):
            return circuit.source
        elif circuit.format == "openqasm" and isinstance(circuit.source, str):
            # Convert OpenQASM to QCIS via cqlib if available
            try:
                import cqlib
                return cqlib.qasm_to_qcis(circuit.source)
            except ImportError:
                logger.warning("cqlib not installed, attempting basic conversion")
                return self._basic_qasm_to_qcis(circuit.source)
        else:
            raise BackendError(
                f"Unsupported circuit format: {circuit.format}",
                platform=self.PROVIDER_NAME,
            )

    def _basic_qasm_to_qcis(self, qasm: str) -> str:
        """Basic OpenQASM to QCIS conversion without cqlib."""
        # QCIS format: each line is "GATE Qx [Qy]"
        qcis_lines = []
        
        gate_map = {
            "h": "H",
            "x": "X",
            "y": "Y",
            "z": "Z",
            "s": "S",
            "sdg": "S+",
            "t": "T",
            "tdg": "T+",
            "cx": "CNOT",
            "cz": "CZ",
            "rx": "RX",
            "ry": "RY",
            "rz": "RZ",
            "measure": "M",
        }
        
        for line in qasm.split("\n"):
            line = line.strip().rstrip(";").lower()
            if not line or line.startswith("//") or line.startswith("*"):
                continue
            if "qreg" in line or "creg" in line or "include" in line or "gate" in line:
                continue
            
            # Parse gate application
            parts = line.replace(",", " ").split()
            if not parts:
                continue
            
            gate_name = parts[0]
            qis_gate = gate_map.get(gate_name, gate_name.upper())
            
            qubits = []
            for p in parts[1:]:
                if "q[" in p:
                    idx = p.replace("q[", "").replace("]", "").strip()
                    qubits.append(f"Q{idx}")
            
            if qubits:
                qcis_lines.append(f"{qis_gate} {' '.join(qubits)}")
        
        return "\n".join(qcis_lines)
