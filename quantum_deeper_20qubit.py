import sys
sys.path.insert(0, "/home/kimi/.local/lib/python3.12/site-packages")
import numpy as np
from fieldqkit import QuantumCircuit, QuantumHardwareClient
import json

client = QuantumHardwareClient()
results = {}

# Test 1: 20-qubit random circuit (depth 10)
print("[Test 1] 20-qubit random circuit, depth 10...")
np.random.seed(42)
qc20 = QuantumCircuit(20)
for d in range(10):
    for q in range(20):
        if np.random.random() > 0.5:
            qc20.h(q)
    for i in range(0, 19, 2):
        qc20.cx(i, i+1)
qc20.measure(list(range(20)), list(range(20)))
r20 = client.run_auto(circuit=qc20, name="deep_20_10", num_qubits=20,
                      provider="simulator", shots=1024, return_probabilities=True)
probs20 = r20.probabilities[0]
entropy20 = -sum(p * np.log2(p + 1e-12) for p in probs20)
results["deep_20_10"] = {
    "entropy": float(entropy20),
    "max_prob": float(max(probs20)),
    "n_nonzero": sum(1 for p in probs20 if p > 1e-6),
    "theory_max_entropy": 20.0
}
print(f"  entropy={entropy20:.2f} / max={results['deep_20_10']['theory_max_entropy']}")

# Test 2: 15-qubit GHZ
print("[Test 2] 15-qubit GHZ...")
qc15 = QuantumCircuit(15)
qc15.h(0)
for i in range(14):
    qc15.cx(i, i+1)
qc15.measure(list(range(15)), list(range(15)))
r15 = client.run_auto(circuit=qc15, name="ghz_15", num_qubits=15,
                      provider="simulator", shots=1024, return_probabilities=True)
probs15 = r15.probabilities[0]
entropy15 = -sum(p * np.log2(p + 1e-12) for p in probs15)
top3 = sorted(enumerate(probs15), key=lambda x: -x[1])[:3]
results["ghz_15"] = {
    "entropy": float(entropy15),
    "top3": [(int(i), float(v)) for i, v in top3]
}
print(f"  entropy={entropy15:.2f}")

# Test 3: 8-qubit QFT-like circuit
print("[Test 3] 8-qubit QFT-like...")
qc8 = QuantumCircuit(8)
for i in range(8):
    qc8.h(i)
for i in range(7):
    qc8.cx(i, i+1)
    qc8.cz(i, i+1) if hasattr(qc8, "cz") else None
qc8.measure(list(range(8)), list(range(8)))
r8 = client.run_auto(circuit=qc8, name="qft_like_8", num_qubits=8,
                     provider="simulator", shots=1024, return_probabilities=True)
probs8 = r8.probabilities[0]
entropy8 = -sum(p * np.log2(p + 1e-12) for p in probs8)
results["qft_like_8"] = {"entropy": float(entropy8), "max_prob": float(max(probs8))}
print(f"  entropy={entropy8:.2f}")

with open("quantum_deeper_results.json", "w") as f:
    json.dump(results, f, indent=2)
print("Quantum deeper complete.")
