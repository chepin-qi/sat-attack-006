"""Local quantum simulator backend.

Provides a simulator backend that runs quantum circuits locally using
NumPy-based statevector simulation. No cloud credentials required.
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np

from fieldqkit.core.base import QuantumBackend
from fieldqkit.core.config import ProviderConfig
from fieldqkit.core.types import QuantumCircuit, QuantumResult, BackendInfo, TaskStatus
from fieldqkit.core.exceptions import BackendError, CircuitError

logger = logging.getLogger("fieldqkit.simulator")


class LocalSimulator(QuantumBackend):
    """Local statevector simulator backend.
    
    Supports up to ~20 qubits on a standard laptop (limited by memory).
    For larger simulations, install fieldqkit[sim] for PyTorch/MPS support.
    """

    PROVIDER_NAME = "simulator"
    SUPPORTED_FORMATS = ["openqasm", "native"]
    MAX_QUBITS = 20

    def __init__(self, config: ProviderConfig | None = None):
        super().__init__(config or ProviderConfig())
        self._authenticated = True  # No auth needed
        self._backends = [
            BackendInfo(
                name="local_statevector",
                provider=self.PROVIDER_NAME,
                n_qubits=self.MAX_QUBITS,
                simulator=True,
                online=True,
                basis_gates=["h", "x", "y", "z", "s", "t", "rx", "ry", "rz", "cx", "cz", "swap"],
                description="Local NumPy statevector simulator",
            )
        ]

    def authenticate(self) -> bool:
        """No authentication required for local simulator."""
        return True

    def list_backends(self, refresh: bool = False) -> list[BackendInfo]:
        """Return local simulator backend info."""
        return self._backends

    def submit_task(
        self,
        circuit: QuantumCircuit,
        backend: str | None = None,
        shots: int = 1024,
        **kwargs: Any,
    ) -> str:
        """Execute circuit locally and return synthetic task ID."""
        task_id = f"local_{circuit.name}_{id(circuit):x}"
        
        # Execute immediately
        result = self._execute(circuit, shots)
        self._results = {task_id: result}
        
        logger.info(f"Local simulation complete: {task_id}")
        return task_id

    def get_task_status(self, task_id: str) -> TaskStatus:
        """Local tasks complete immediately."""
        return TaskStatus.COMPLETED

    def get_task_result(self, task_id: str) -> QuantumResult:
        """Return cached result."""
        if hasattr(self, "_results") and task_id in self._results:
            return self._results[task_id]
        raise BackendError(f"Result for {task_id} not found", platform=self.PROVIDER_NAME)

    def cancel_task(self, task_id: str) -> bool:
        """Cannot cancel local tasks (instant execution)."""
        return False

    def _execute(self, circuit: QuantumCircuit, shots: int) -> QuantumResult:
        """Execute circuit using statevector simulation."""
        n = circuit.num_qubits
        if n > self.MAX_QUBITS:
            raise CircuitError(
                f"Local simulator supports up to {self.MAX_QUBITS} qubits, got {n}",
                platform=self.PROVIDER_NAME,
            )
        
        # Initialize |0...0> state
        state = np.zeros(2**n, dtype=complex)
        state[0] = 1.0
        
        # Apply gates
        if circuit.format == "native" and circuit.instructions:
            for inst in circuit.instructions:
                state = self._apply_instruction(state, inst, n)
        elif circuit.format == "openqasm" and isinstance(circuit.source, str):
            state = self._execute_openqasm(circuit.source, n)
        else:
            raise CircuitError(
                f"Unsupported format for simulation: {circuit.format}",
                platform=self.PROVIDER_NAME,
            )
        
        # Measure
        probs = np.abs(state)**2
        counts = self._sample(probs, shots, n)
        probabilities = {k: v / shots for k, v in counts.items()}
        
        return QuantumResult(
            task_id=f"local_{circuit.name}",
            backend="local_statevector",
            provider=self.PROVIDER_NAME,
            status=TaskStatus.COMPLETED,
            shots=shots,
            counts=counts,
            probabilities=probabilities,
            raw_data={"statevector": state.tolist()},
            execution_time_ms=0.0,
        )

    def _apply_instruction(self, state: np.ndarray, inst: dict, n: int) -> np.ndarray:
        """Apply a single quantum instruction to statevector."""
        gate = inst["gate"].lower()
        qubits = inst.get("qubits", [0])
        params = inst.get("params", [])
        
        if gate == "h":
            return self._apply_1q(state, qubits[0], n, self._H())
        elif gate == "x":
            return self._apply_1q(state, qubits[0], n, self._X())
        elif gate == "y":
            return self._apply_1q(state, qubits[0], n, self._Y())
        elif gate == "z":
            return self._apply_1q(state, qubits[0], n, self._Z())
        elif gate == "s":
            return self._apply_1q(state, qubits[0], n, self._S())
        elif gate == "t":
            return self._apply_1q(state, qubits[0], n, self._T())
        elif gate == "rx" and params:
            return self._apply_1q(state, qubits[0], n, self._RX(params[0]))
        elif gate == "ry" and params:
            return self._apply_1q(state, qubits[0], n, self._RY(params[0]))
        elif gate == "rz" and params:
            return self._apply_1q(state, qubits[0], n, self._RZ(params[0]))
        elif gate in ("cx", "cnot"):
            return self._apply_2q(state, qubits[0], qubits[1], n, self._CX())
        elif gate == "cz":
            return self._apply_2q(state, qubits[0], qubits[1], n, self._CZ())
        elif gate == "measure":
            # Measurement is handled by sampling after all gates are applied
            return state
        else:
            raise CircuitError(f"Unknown gate: {gate}", platform=self.PROVIDER_NAME)

    def _execute_openqasm(self, qasm: str, n: int) -> np.ndarray:
        """Simple OpenQASM interpreter."""
        import re
        state = np.zeros(2**n, dtype=complex)
        state[0] = 1.0
        
        for line in qasm.split("\n"):
            line = line.strip().rstrip(";").lower()
            if not line or line.startswith("//") or line.startswith("*"):
                continue
            if "qreg" in line or "creg" in line or "include" in line or "openqasm" in line:
                continue
            
            # Parse gate
            m = re.match(r'(\w+)\s+(.*)', line)
            if not m:
                continue
            
            gate_name = m.group(1)
            args = m.group(2)
            
            # Extract qubit indices
            qubits = [int(x) for x in re.findall(r'q\[(\d+)\]', args)]
            params = [float(x) for x in re.findall(r'[-+]?[\d.]+(?:[eE][-+]?\d+)?', args)]
            
            inst = {"gate": gate_name, "qubits": qubits, "params": params}
            state = self._apply_instruction(state, inst, n)
        
        return state

    def _sample(self, probs: np.ndarray, shots: int, n: int) -> dict[str, int]:
        """Sample bitstrings from probability distribution."""
        indices = np.random.choice(len(probs), size=shots, p=probs)
        counts = {}
        for idx in indices:
            bitstring = format(idx, f"0{n}b")
            counts[bitstring] = counts.get(bitstring, 0) + 1
        return counts

    # Gate matrices
    def _H(self) -> np.ndarray:
        return np.array([[1, 1], [1, -1]]) / np.sqrt(2)

    def _X(self) -> np.ndarray:
        return np.array([[0, 1], [1, 0]])

    def _Y(self) -> np.ndarray:
        return np.array([[0, -1j], [1j, 0]])

    def _Z(self) -> np.ndarray:
        return np.array([[1, 0], [0, -1]])

    def _S(self) -> np.ndarray:
        return np.array([[1, 0], [0, 1j]])

    def _T(self) -> np.ndarray:
        return np.array([[1, 0], [0, np.exp(1j * np.pi / 4)]])

    def _RX(self, theta: float) -> np.ndarray:
        c, s = np.cos(theta / 2), np.sin(theta / 2)
        return np.array([[c, -1j * s], [-1j * s, c]])

    def _RY(self, theta: float) -> np.ndarray:
        c, s = np.cos(theta / 2), np.sin(theta / 2)
        return np.array([[c, -s], [s, c]])

    def _RZ(self, theta: float) -> np.ndarray:
        return np.array([[np.exp(-1j * theta / 2), 0], [0, np.exp(1j * theta / 2)]])

    def _CX(self) -> np.ndarray:
        return np.array([
            [1, 0, 0, 0],
            [0, 1, 0, 0],
            [0, 0, 0, 1],
            [0, 0, 1, 0],
        ])

    def _CZ(self) -> np.ndarray:
        return np.array([
            [1, 0, 0, 0],
            [0, 1, 0, 0],
            [0, 0, 1, 0],
            [0, 0, 0, -1],
        ])

    def _apply_1q(self, state: np.ndarray, q: int, n: int, U: np.ndarray) -> np.ndarray:
        """Apply single-qubit gate to statevector."""
        state = state.reshape([2] * n)
        axes = list(range(n))
        axes[q] = -1
        axes[-1] = q
        state = np.moveaxis(state, q, -1)
        state = state @ U.T
        state = np.moveaxis(state, -1, q)
        return state.reshape(2**n)

    def _apply_2q(self, state: np.ndarray, c: int, t: int, n: int, U: np.ndarray) -> np.ndarray:
        """Apply two-qubit gate to statevector."""
        if c == t:
            raise CircuitError("Control and target qubits must be different", platform=self.PROVIDER_NAME)
        
        state = state.reshape([2] * n)
        
        # Build permutation: move c and t to the last two positions (c first, then t)
        axes = list(range(n))
        axes.remove(c)
        axes.remove(t)
        axes.extend([c, t])
        
        # Apply permutation
        state = np.transpose(state, axes)
        
        # Reshape to (..., 4) and apply U
        state = state.reshape(-1, 4)
        state = state @ U.T
        state = state.reshape([2] * n)
        
        # Compute inverse permutation to restore original axis order
        inverse = [0] * n
        for i, a in enumerate(axes):
            inverse[a] = i
        state = np.transpose(state, inverse)
        
        return state.reshape(2**n)
