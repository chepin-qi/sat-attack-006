"""
Pure-Python Quantum Circuit Generator (SIM-gate validated)
No external SDK dependency
"""
import numpy as np
from typing import List, Tuple
import json

class PureQuantumCircuit:
    def __init__(self, n_qubits: int):
        self.n = n_qubits
        self.ops: List[Tuple[str, List]] = []

    def h(self, q: int):
        self.ops.append(("h", [q]))

    def cx(self, control: int, target: int):
        self.ops.append(("cx", [control, target]))

    def rx(self, q: int, theta: float):
        self.ops.append(("rx", [q, theta]))

    def measure_all(self):
        for q in range(self.n):
            self.ops.append(("measure", [q]))

    def to_qasm2(self) -> str:
        lines = ['OPENQASM 2.0;', 'include "qelib1.inc";', f'qreg q[{self.n}];', f'creg c[{self.n}];']
        for op, args in self.ops:
            if op == "h":
                lines.append(f'h q[{args[0]}];')
            elif op == "cx":
                lines.append(f'cx q[{args[0]}],q[{args[1]}];')
            elif op == "rx":
                lines.append(f'rx({args[1]}) q[{args[0]}];')
            elif op == "measure":
                lines.append(f'measure q[{args[0]}] -> c[{args[0]}];')
        return "\n".join(lines)

    def to_ibm_json(self) -> dict:
        return {"qasm": self.to_qasm2(), "n_qubits": self.n}

def ghz_circuit(n: int) -> PureQuantumCircuit:
    qc = PureQuantumCircuit(n)
    qc.h(0)
    for i in range(n - 1):
        qc.cx(i, i + 1)
    qc.measure_all()
    return qc

def random_depth_circuit(n: int, depth: int, seed: int = 42) -> PureQuantumCircuit:
    rng = np.random.RandomState(seed)
    qc = PureQuantumCircuit(n)
    for d in range(depth):
        for q in range(n):
            theta = rng.uniform(0, 2 * np.pi)
            qc.rx(q, round(theta, 4))
        pairs = list(range(n))
        rng.shuffle(pairs)
        for i in range(0, n - 1, 2):
            qc.cx(pairs[i], pairs[i + 1])
    qc.measure_all()
    return qc

def qft_like_circuit(n: int) -> PureQuantumCircuit:
    qc = PureQuantumCircuit(n)
    for i in range(n):
        qc.h(i)
        for j in range(i + 1, n):
            qc.cx(i, j)
    qc.measure_all()
    return qc

if __name__ == "__main__":
    circuits = {
        "ghz_15": ghz_circuit(15),
        "random_20_depth10": random_depth_circuit(20, 10),
        "qft_like_8": qft_like_circuit(8)
    }
    for name, qc in circuits.items():
        path = f"{name}.qasm"
        with open(path, "w") as f:
            f.write(qc.to_qasm2())
        print(f"Generated: {path} ({qc.n} qubits, {len(qc.ops)} ops)")
    ibm_json = {name: qc.to_ibm_json() for name, qc in circuits.items()}
    with open("ibm_quantum_circuits.json", "w") as f:
        json.dump(ibm_json, f, indent=2)
    print("Generated: ibm_quantum_circuits.json")
