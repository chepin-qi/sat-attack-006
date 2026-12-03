"""
Quantum Launch Package (SAT-ATTACK-006)
Complete multi-platform submission package
"""
import json
from pathlib import Path

def ghz_qasm(n: int) -> str:
    lines = ['OPENQASM 2.0;', 'include "qelib1.inc";', f'qreg q[{n}];', f'creg c[{n}];']
    lines.append('h q[0];')
    for i in range(n-1):
        lines.append(f'cx q[{i}],q[{i+1}];')
    for i in range(n):
        lines.append(f'measure q[{i}] -> c[{i}];')
    return '\n'.join(lines)

def bell_qasm() -> str:
    return ghz_qasm(2)

def random_qasm(n: int, depth: int, seed: int = 42) -> str:
    import random
    rng = random.Random(seed)
    lines = ['OPENQASM 2.0;', 'include "qelib1.inc";', f'qreg q[{n}];', f'creg c[{n}];']
    for d in range(depth):
        for q in range(n):
            theta = round(rng.uniform(0, 6.28318), 4)
            lines.append(f'rx({theta}) q[{q}];')
        pairs = list(range(n))
        rng.shuffle(pairs)
        for i in range(0, n-1, 2):
            lines.append(f'cx q[{pairs[i]}],q[{pairs[i+1]}];')
    for i in range(n):
        lines.append(f'measure q[{i}] -> c[{i}];')
    return '\n'.join(lines)

# Generate all payloads
payloads = {
    "bell": bell_qasm(),
    "ghz_5": ghz_qasm(5),
    "ghz_15": ghz_qasm(15),
    "random_8_d5": random_qasm(8, 5),
    "random_20_d10": random_qasm(20, 10),
}

for name, qasm in payloads.items():
    Path(f"{name}.qasm").write_text(qasm)
    print(f"Generated: {name}.qasm ({len(qasm)} chars)")

# IBM Quantum JSON
ibm_json = {
    "circuits": [
        {"name": "Bell", "qasm": bell_qasm(), "n_qubits": 2, "shots": 1024},
        {"name": "GHZ_5", "qasm": ghz_qasm(5), "n_qubits": 5, "shots": 1024},
        {"name": "GHZ_15", "qasm": ghz_qasm(15), "n_qubits": 15, "shots": 1024},
        {"name": "Random_8", "qasm": random_qasm(8, 5), "n_qubits": 8, "shots": 1024},
        {"name": "Random_20", "qasm": random_qasm(20, 10), "n_qubits": 20, "shots": 1024},
    ]
}
Path("quantum_launch_package.json").write_text(json.dumps(ibm_json, indent=2))
print("Generated: quantum_launch_package.json")
