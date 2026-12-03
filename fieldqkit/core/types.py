"""Type definitions for fieldqkit."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal
from enum import Enum
import numpy as np


class TaskStatus(str, Enum):
    """Quantum task execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    UNKNOWN = "unknown"


@dataclass
class BackendInfo:
    """Information about a quantum backend."""
    name: str
    provider: str
    n_qubits: int
    simulator: bool
    online: bool = True
    topology: list[tuple[int, int]] | None = None
    basis_gates: list[str] | None = None
    description: str = ""
    calibration: dict[str, Any] = field(default_factory=dict)

    def __repr__(self) -> str:
        return (
            f"BackendInfo({self.name}, provider={self.provider}, "
            f"qubits={self.n_qubits}, simulator={self.simulator})"
        )


@dataclass
class QuantumCircuit:
    """Unified quantum circuit representation.
    
    Supports multiple input formats and automatic transpilation.
    """
    num_qubits: int
    format: Literal["openqasm", "qcis", "qrunes", "qiskit", "cirq", "native"]
    source: str | Any = ""
    instructions: list[dict[str, Any]] = field(default_factory=list)
    measurements: list[int] = field(default_factory=list)
    name: str = "circuit"
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_openqasm(cls, qasm_str: str, name: str = "circuit") -> QuantumCircuit:
        """Create circuit from OpenQASM 2.0 string."""
        return cls(
            num_qubits=_count_qasm_qubits(qasm_str),
            format="openqasm",
            source=qasm_str,
            name=name,
        )

    @classmethod
    def from_qcis(cls, qcis_str: str, num_qubits: int, name: str = "circuit") -> QuantumCircuit:
        """Create circuit from QCIS instruction string."""
        return cls(
            num_qubits=num_qubits,
            format="qcis",
            source=qcis_str,
            name=name,
        )

    def to_openqasm(self) -> str:
        """Convert circuit to OpenQASM 2.0 format."""
        if self.format == "openqasm" and isinstance(self.source, str):
            return self.source
        # TODO: implement general transpilation
        raise NotImplementedError(f"Conversion from {self.format} to OpenQASM not yet implemented")

    def to_qcis(self) -> str:
        """Convert circuit to QCIS format."""
        if self.format == "qcis" and isinstance(self.source, str):
            return self.source
        raise NotImplementedError(f"Conversion from {self.format} to QCIS not yet implemented")


@dataclass
class QuantumResult:
    """Unified quantum execution result.
    
    Contains counts, probabilities, expectation values, and raw platform data.
    """
    task_id: str
    backend: str
    provider: str
    status: TaskStatus
    shots: int
    counts: dict[str, int] = field(default_factory=dict)
    probabilities: dict[str, float] = field(default_factory=dict)
    observable_values: dict[str, float] = field(default_factory=dict)
    raw_data: dict[str, Any] = field(default_factory=dict, repr=False)
    execution_time_ms: float = 0.0
    transpile_info: dict[str, Any] = field(default_factory=dict)
    error_mitigation: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    def get_expectation(self, observable: str | None = None) -> float | dict[str, float]:
        """Get expectation value(s)."""
        if observable:
            return self.observable_values.get(observable, 0.0)
        return self.observable_values

    def plot_histogram(self, **kwargs: Any) -> Any:
        """Plot measurement histogram."""
        try:
            import matplotlib.pyplot as plt
            from fieldqkit.utils.visualize import plot_counts
            return plot_counts(self.counts, **kwargs)
        except ImportError:
            raise ImportError("matplotlib is required for plotting. Install with: pip install fieldqkit[sim]")


def _count_qasm_qubits(qasm: str) -> int:
    """Extract qubit count from OpenQASM string."""
    max_qubit = -1
    for line in qasm.split("\n"):
        line = line.strip()
        if line.startswith("qreg"):
            # qreg q[n];
            import re
            m = re.search(r"\[(\d+)\]", line)
            if m:
                return int(m.group(1))
        elif line.startswith("//") or not line:
            continue
        else:
            # Try to find qubit indices
            import re
            for m in re.finditer(r"q\[(\d+)\]", line):
                max_qubit = max(max_qubit, int(m.group(1)))
    return max_qubit + 1 if max_qubit >= 0 else 2
