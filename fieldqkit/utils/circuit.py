"""Circuit conversion utilities for fieldqkit.

Provides conversion between different quantum circuit representations:
- OpenQASM 2.0
- QCIS (Quantum Circuit Instruction Set)
- QRunes (OriginQ)
- Native instruction lists
"""

from __future__ import annotations

import re
from typing import Any

from fieldqkit.core.types import QuantumCircuit
from fieldqkit.core.exceptions import CircuitError


def circuit_to_openqasm(circuit: QuantumCircuit) -> str:
    """Convert any supported circuit format to OpenQASM 2.0.
    
    Args:
        circuit: Input quantum circuit.
    
    Returns:
        OpenQASM 2.0 string.
    """
    if circuit.format == "openqasm" and isinstance(circuit.source, str):
        return circuit.source
    elif circuit.format == "qcis" and isinstance(circuit.source, str):
        return _qcis_to_qasm(circuit.source, circuit.num_qubits)
    elif circuit.format == "native":
        return _native_to_qasm(circuit.instructions, circuit.num_qubits)
    else:
        raise CircuitError(f"Cannot convert {circuit.format} to OpenQASM")


def circuit_to_qcis(circuit: QuantumCircuit) -> str:
    """Convert any supported circuit format to QCIS.
    
    Args:
        circuit: Input quantum circuit.
    
    Returns:
        QCIS instruction string.
    """
    if circuit.format == "qcis" and isinstance(circuit.source, str):
        return circuit.source
    elif circuit.format == "openqasm" and isinstance(circuit.source, str):
        return _qasm_to_qcis(circuit.source)
    else:
        raise CircuitError(f"Cannot convert {circuit.format} to QCIS")


def _qcis_to_qasm(qcis: str, n_qubits: int) -> str:
    """Convert QCIS to OpenQASM 2.0."""
    qasm_lines = [
        "OPENQASM 2.0;",
        'include "qelib1.inc";',
        f"qreg q[{n_qubits}];",
        f"creg c[{n_qubits}];",
    ]
    
    gate_map = {
        "H": "h",
        "X": "x",
        "Y": "y",
        "Z": "z",
        "S": "s",
        "S+": "sdg",
        "T": "t",
        "T+": "tdg",
        "RX": "rx",
        "RY": "ry",
        "RZ": "rz",
        "CNOT": "cx",
        "CZ": "cz",
        "M": "measure",
    }
    
    for line in qcis.strip().split("\n"):
        line = line.strip()
        if not line:
            continue
        
        parts = line.split()
        gate = parts[0]
        qasm_gate = gate_map.get(gate, gate.lower())
        
        qubits = []
        for p in parts[1:]:
            if p.startswith("Q"):
                qubits.append(int(p[1:]))
        
        if qasm_gate == "measure":
            for q in qubits:
                qasm_lines.append(f"measure q[{q}] -> c[{q}];")
        elif len(qubits) == 1:
            qasm_lines.append(f"{qasm_gate} q[{qubits[0]}];")
        elif len(qubits) == 2:
            qasm_lines.append(f"{qasm_gate} q[{qubits[0]}], q[{qubits[1]}];")
    
    return "\n".join(qasm_lines)


def _qasm_to_qcis(qasm: str) -> str:
    """Convert OpenQASM 2.0 to QCIS."""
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
        "rx": "RX",
        "ry": "RY",
        "rz": "RZ",
        "cx": "CNOT",
        "cnot": "CNOT",
        "cz": "CZ",
        "measure": "M",
    }
    
    for line in qasm.split("\n"):
        line = line.strip().rstrip(";").lower()
        if not line or line.startswith("//") or "qreg" in line or "creg" in line or "include" in line:
            continue
        
        parts = line.replace(",", " ").split()
        if not parts:
            continue
        
        gate = parts[0]
        qis_gate = gate_map.get(gate, gate.upper())
        
        qubits = []
        for p in parts[1:]:
            if "q[" in p:
                idx = p.replace("q[", "").replace("]", "").strip()
                qubits.append(f"Q{idx}")
        
        if qubits:
            qcis_lines.append(f"{qis_gate} {' '.join(qubits)}")
    
    return "\n".join(qcis_lines)


def _native_to_qasm(instructions: list[dict[str, Any]], n_qubits: int) -> str:
    """Convert native instruction list to OpenQASM."""
    qasm_lines = [
        "OPENQASM 2.0;",
        'include "qelib1.inc";',
        f"qreg q[{n_qubits}];",
        f"creg c[{n_qubits}];",
    ]
    
    for inst in instructions:
        gate = inst["gate"].lower()
        qubits = inst.get("qubits", [])
        params = inst.get("params", [])
        
        if gate == "measure":
            for q in qubits:
                qasm_lines.append(f"measure q[{q}] -> c[{q}];")
        elif len(qubits) == 1:
            if params:
                qasm_lines.append(f"{gate}({params[0]}) q[{qubits[0]}];")
            else:
                qasm_lines.append(f"{gate} q[{qubits[0]}];")
        elif len(qubits) == 2:
            qasm_lines.append(f"{gate} q[{qubits[0]}], q[{qubits[1]}];")
    
    return "\n".join(qasm_lines)
