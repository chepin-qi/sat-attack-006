"""Unified Quantum Hardware Client.

Main entry point for fieldqkit - provides a single interface to interact
with all supported quantum cloud platforms.
"""

from __future__ import annotations

import logging
from typing import Any

from fieldqkit.core.base import QuantumBackend
from fieldqkit.core.config import Config, ProviderConfig
from fieldqkit.core.types import QuantumCircuit, QuantumResult, BackendInfo, TaskStatus
from fieldqkit.core.exceptions import FieldQKitError, BackendError
from fieldqkit.adapters import ADAPTER_REGISTRY

logger = logging.getLogger("fieldqkit.client")


class QuantumHardwareClient:
    """Unified client for quantum hardware access across multiple platforms.
    
    This is the main user-facing API. It handles authentication, backend discovery,
    circuit submission, and result retrieval transparently across all providers.
    
    Example:
        >>> client = QuantumHardwareClient()
        >>> # Run on simulator (no token needed)
        >>> result = client.run_auto(
        ...     circuit="ghz",
        ...     num_qubits=4,
        ...     provider="simulator",
        ...     shots=8192,
        ... )
        >>> # Run on real quantum hardware
        >>> result = client.run_auto(
        ...     circuit="bell",
        ...     num_qubits=2,
        ...     provider="tianyan",
        ...     shots=1024,
        ... )
    """

    def __init__(self, config: Config | None = None):
        """Initialize client.
        
        Args:
            config: Configuration object. If None, loads from default locations.
        """
        self.config = config or Config.load()
        self._adapters: dict[str, QuantumBackend] = {}
        self._default_provider = self.config.default_provider

    def get_adapter(self, provider: str | None = None) -> QuantumBackend:
        """Get or create adapter for specified provider.
        
        Args:
            provider: Provider name. If None, uses default_provider.
        
        Returns:
            Configured and authenticated QuantumBackend instance.
        """
        name = (provider or self._default_provider).lower()
        
        if name not in self._adapters:
            if name == "simulator":
                from fieldqkit.sim.local import LocalSimulator
                self._adapters[name] = LocalSimulator()
            elif name not in ADAPTER_REGISTRY:
                raise BackendError(
                    f"Unknown provider: '{name}'. "
                    f"Supported: {', '.join(self.list_providers())}"
                )
            else:
                provider_config = self.config.get_provider_config(name)
                adapter_class = ADAPTER_REGISTRY[name]
                adapter = adapter_class(provider_config)
                adapter.authenticate()
                self._adapters[name] = adapter
        
        return self._adapters[name]

    def list_providers(self) -> list[str]:
        """List all supported provider names."""
        return sorted(list(ADAPTER_REGISTRY.keys()) + ["simulator"])

    def list_backends(self, provider: str | None = None) -> list[BackendInfo]:
        """List available backends.
        
        Args:
            provider: If specified, only list backends for this provider.
                     If None, list backends for all configured providers.
        
        Returns:
            List of BackendInfo objects.
        """
        if provider:
            adapter = self.get_adapter(provider)
            return adapter.list_backends()
        
        all_backends = []
        for name in self.list_providers():
            try:
                adapter = self.get_adapter(name)
                backends = adapter.list_backends()
                all_backends.extend(backends)
            except Exception as e:
                logger.warning(f"Could not list backends for {name}: {e}")
        
        return all_backends

    def submit_task(
        self,
        circuit: QuantumCircuit,
        provider: str | None = None,
        backend: str | None = None,
        shots: int = 1024,
        **kwargs: Any,
    ) -> str:
        """Submit a quantum circuit for execution.
        
        Args:
            circuit: Quantum circuit to execute.
            provider: Target quantum cloud provider.
            backend: Specific backend name. If None, provider chooses default.
            shots: Number of measurement shots.
            **kwargs: Additional platform-specific parameters.
        
        Returns:
            Task ID for tracking.
        """
        adapter = self.get_adapter(provider)
        return adapter.submit_task(circuit, backend=backend, shots=shots, **kwargs)

    def get_task_status(self, task_id: str, provider: str | None = None) -> TaskStatus:
        """Get status of a submitted task."""
        adapter = self.get_adapter(provider)
        return adapter.get_task_status(task_id)

    def get_task_result(self, task_id: str, provider: str | None = None) -> QuantumResult:
        """Retrieve full result of a completed task."""
        adapter = self.get_adapter(provider)
        return adapter.get_task_result(task_id)

    def cancel_task(self, task_id: str, provider: str | None = None) -> bool:
        """Cancel a pending or running task."""
        adapter = self.get_adapter(provider)
        return adapter.cancel_task(task_id)

    def run_auto(
        self,
        circuit: str | QuantumCircuit,
        num_qubits: int = 2,
        provider: str | None = None,
        backend: str | None = None,
        shots: int = 1024,
        observables: list[str] | None = None,
        return_probabilities: bool = False,
        wait: bool = True,
        timeout: float = 300.0,
        **kwargs: Any,
    ) -> QuantumResult:
        """High-level API: submit circuit and optionally wait for result.
        
        This is the simplest way to run a quantum circuit. It handles
        circuit creation, submission, and result retrieval in one call.
        
        Args:
            circuit: Circuit identifier ("ghz", "bell", "random") or QuantumCircuit.
            num_qubits: Number of qubits for named circuits.
            provider: Quantum cloud provider. "simulator" for local execution.
            backend: Specific backend name.
            shots: Number of measurement shots.
            observables: Pauli observables to measure expectations.
            return_probabilities: Include probability distribution in result.
            wait: If True, block until task completes.
            timeout: Maximum wait time in seconds.
            **kwargs: Additional parameters.
        
        Returns:
            QuantumResult with counts, probabilities, and metadata.
        """
        # Build circuit if string identifier given
        if isinstance(circuit, str):
            circuit = self._build_preset_circuit(circuit, num_qubits)
        
        # Submit task
        task_id = self.submit_task(
            circuit=circuit,
            provider=provider,
            backend=backend,
            shots=shots,
            **kwargs,
        )
        
        if not wait:
            # Return early with task ID only
            return QuantumResult(
                task_id=task_id,
                backend=backend or "auto",
                provider=provider or self._default_provider,
                status=TaskStatus.PENDING,
                shots=shots,
            )
        
        # Wait for completion
        adapter = self.get_adapter(provider)
        if hasattr(adapter, "wait_for_task"):
            result = adapter.wait_for_task(task_id, timeout=timeout)
        else:
            import time
            start = time.time()
            while time.time() - start < timeout:
                status = adapter.get_task_status(task_id)
                if status == TaskStatus.COMPLETED:
                    result = adapter.get_task_result(task_id)
                    break
                elif status in (TaskStatus.FAILED, TaskStatus.CANCELLED):
                    raise FieldQKitError(
                        f"Task {task_id} failed with status {status.value}",
                        platform=provider,
                    )
                time.sleep(2.0)
            else:
                raise FieldQKitError(
                    f"Task {task_id} timed out after {timeout}s",
                    platform=provider,
                )
        
        # Compute observable expectations if requested
        if observables and result.counts:
            result.observable_values = self._compute_observables(
                result.counts, observables, num_qubits
            )
        
        return result

    def _build_preset_circuit(self, name: str, n: int) -> QuantumCircuit:
        """Build a preset circuit by name."""
        name = name.lower()
        
        if name == "ghz":
            # GHZ state: |0...0> + |1...1>
            qasm = f"""OPENQASM 2.0;
include "qelib1.inc";
qreg q[{n}];
creg c[{n}];
h q[0];
"""
            for i in range(n - 1):
                qasm += f"cx q[{i}], q[{i+1}];\n"
            for i in range(n):
                qasm += f"measure q[{i}] -> c[{i}];\n"
            return QuantumCircuit.from_openqasm(qasm, name="ghz")
        
        elif name == "bell":
            qasm = """OPENQASM 2.0;
include "qelib1.inc";
qreg q[2];
creg c[2];
h q[0];
cx q[0], q[1];
measure q[0] -> c[0];
measure q[1] -> c[1];
"""
            return QuantumCircuit.from_openqasm(qasm, name="bell")
        
        elif name == "random":
            import random
            qasm = f"""OPENQASM 2.0;
include "qelib1.inc";
qreg q[{n}];
creg c[{n}];
"""
            for i in range(n):
                qasm += f"h q[{i}];\n"
            for _ in range(n * 2):
                a, b = random.sample(range(n), 2)
                qasm += f"cz q[{a}], q[{b}];\n"
            for i in range(n):
                qasm += f"measure q[{i}] -> c[{i}];\n"
            return QuantumCircuit.from_openqasm(qasm, name="random")
        
        else:
            raise FieldQKitError(f"Unknown preset circuit: {name}")

    def _compute_observables(
        self,
        counts: dict[str, int],
        observables: list[str],
        n_qubits: int,
    ) -> dict[str, float]:
        """Compute Pauli observable expectation values from counts."""
        results = {}
        total = sum(counts.values())
        
        for obs in observables:
            exp_val = 0.0
            for bitstring, count in counts.items():
                bitstring = bitstring.zfill(n_qubits)
                sign = 1.0
                for i, pauli in enumerate(obs):
                    if pauli == "I":
                        continue
                    bit = int(bitstring[-(i+1)])  # LSB first
                    if pauli == "Z":
                        sign *= 1 if bit == 0 else -1
                    elif pauli in ("X", "Y"):
                        # Cannot compute X/Y from Z-basis measurements
                        sign = 0.0
                        break
                exp_val += sign * count / total
            results[obs] = exp_val
        
        return results
