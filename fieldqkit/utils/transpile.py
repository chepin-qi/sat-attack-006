"""Circuit transpilation utilities for fieldqkit.

Handles conversion from logical circuits to physical device constraints:
- Basis gate translation
- Qubit mapping and routing
- Optimization passes
"""

from __future__ import annotations

from typing import Any
import logging

from fieldqkit.core.types import QuantumCircuit, BackendInfo
from fieldqkit.core.exceptions import TranspileError

logger = logging.getLogger("fieldqkit.transpile")


class Transpiler:
    """Circuit transpiler for mapping logical circuits to physical devices."""

    def __init__(self, backend_info: BackendInfo | None = None):
        self.backend = backend_info

    def transpile(
        self,
        circuit: QuantumCircuit,
        backend_info: BackendInfo | None = None,
        optimization_level: int = 1,
        initial_layout: dict[int, int] | None = None,
    ) -> QuantumCircuit:
        """Transpile circuit to target backend constraints.
        
        Args:
            circuit: Input quantum circuit.
            backend_info: Target backend information.
            optimization_level: 0=no optimization, 1=light, 2=medium, 3=heavy.
            initial_layout: Optional mapping of logical to physical qubits.
        
        Returns:
            Transpiled QuantumCircuit.
        """
        target = backend_info or self.backend
        if target is None:
            logger.warning("No backend specified, returning circuit unchanged")
            return circuit
        
        # Validate qubit count
        if circuit.num_qubits > target.n_qubits:
            raise TranspileError(
                f"Circuit has {circuit.num_qubits} qubits but backend "
                f"{target.name} only supports {target.n_qubits}",
                platform=target.provider,
            )
        
        # Convert to OpenQASM as intermediate representation
        qasm = circuit.to_openqasm() if hasattr(circuit, "to_openqasm") else str(circuit.source)
        
        # Apply basis gate translation
        if target.basis_gates:
            qasm = self._translate_basis_gates(qasm, target.basis_gates)
        
        # Apply initial layout if provided
        if initial_layout:
            qasm = self._apply_layout(qasm, initial_layout)
        
        # Build new circuit
        from fieldqkit.core.types import QuantumCircuit
        result = QuantumCircuit.from_openqasm(qasm, name=f"{circuit.name}_transpiled")
        result.transpile_info = {
            "backend": target.name,
            "optimization_level": optimization_level,
            "initial_layout": initial_layout,
        }
        return result

    def _translate_basis_gates(self, qasm: str, basis_gates: list[str]) -> str:
        """Translate non-basis gates to basis gate decompositions."""
        # Simple decompositions for common gates
        lines = qasm.split("\n")
        new_lines = []
        
        decompositions = {
            "swap": self._decompose_swap,
            "ccx": self._decompose_ccx,
            "ch": self._decompose_ch,
        }
        
        for line in lines:
            stripped = line.strip().lower()
            
            # Check if line contains a non-basis gate
            for gate, decomposer in decompositions.items():
                if gate in stripped and gate not in [g.lower() for g in basis_gates]:
                    # Extract qubits and replace with decomposition
                    import re
                    qubits = [int(x) for x in re.findall(r'q\[(\d+)\]', line)]
                    if len(qubits) >= 2:
                        new_lines.extend(decomposer(qubits))
                        break
            else:
                new_lines.append(line)
        
        return "\n".join(new_lines)

    def _apply_layout(self, qasm: str, layout: dict[int, int]) -> str:
        """Apply qubit initial layout mapping."""
        result = qasm
        for logical, physical in layout.items():
            result = result.replace(f"q[{logical}]", f"q_mapped[{physical}]")
        # Rename back to standard q[]
        result = result.replace("q_mapped[", "q[")
        return result

    def _decompose_swap(self, qubits: list[int]) -> list[str]:
        """Decompose SWAP into CNOTs."""
        a, b = qubits[0], qubits[1]
        return [
            f"cx q[{a}], q[{b}];",
            f"cx q[{b}], q[{a}];",
            f"cx q[{a}], q[{b}];",
        ]

    def _decompose_ccx(self, qubits: list[int]) -> list[str]:
        """Decompose CCX (Toffoli) into basis gates.
        
        Uses standard decomposition: ~6 CNOTs + single qubit gates.
        """
        c1, c2, t = qubits[0], qubits[1], qubits[2]
        return [
            f"h q[{t}];",
            f"cx q[{c2}], q[{t}];",
            f"tdg q[{t}];",
            f"cx q[{c1}], q[{t}];",
            f"t q[{t}];",
            f"cx q[{c2}], q[{t}];",
            f"tdg q[{t}];",
            f"cx q[{c1}], q[{t}];",
            f"t q[{c2}];",
            f"t q[{t}];",
            f"cx q[{c1}], q[{c2}];",
            f"h q[{t}];",
            f"t q[{c1}];",
            f"tdg q[{c2}];",
            f"cx q[{c1}], q[{c2}];",
        ]

    def _decompose_ch(self, qubits: list[int]) -> list[str]:
        """Decompose controlled-H into basis gates."""
        c, t = qubits[0], qubits[1]
        return [
            f"sdg q[{t}];",
            f"h q[{t}];",
            f"t q[{t}];",
            f"cx q[{c}], q[{t}];",
            f"tdg q[{t}];",
            f"h q[{t}];",
            f"s q[{t}];",
        ]


def transpile_circuit(
    circuit: QuantumCircuit,
    backend_info: BackendInfo,
    optimization_level: int = 1,
    **kwargs: Any,
) -> QuantumCircuit:
    """Convenience function to transpile a circuit.
    
    Args:
        circuit: Input quantum circuit.
        backend_info: Target backend information.
        optimization_level: Optimization level (0-3).
        **kwargs: Additional transpiler options.
    
    Returns:
        Transpiled QuantumCircuit.
    """
    transpiler = Transpiler(backend_info)
    return transpiler.transpile(
        circuit,
        optimization_level=optimization_level,
        **kwargs,
    )
