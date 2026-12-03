import sys
sys.path.insert(0, "/home/kimi/.local/lib/python3.12/site-packages")
import numpy as np
from fieldqkit import QuantumHardwareClient, QuantumCircuit
import json

def entanglement_test(n_qubits: int):
    qc = QuantumCircuit(n_qubits)
    qc.h(0)
    for i in range(n_qubits - 1):
        qc.cx(i, i + 1)
    qc.measure(list(range(n_qubits)), list(range(n_qubits)))
    return qc

def run_bluequbit_suite():
    client = QuantumHardwareClient()
    results = {}

    print("[Test 1] 10-qubit GHZ state...")
    qc1 = entanglement_test(10)
    r1 = client.run_auto(circuit=qc1, name="bq_ghz_10", num_qubits=10,
                         provider="simulator", shots=1024, return_probabilities=True)
    probs1 = r1.probabilities[0]
    top2 = sorted(enumerate(probs1), key=lambda x: -x[1])[:2]
    results["ghz_10"] = {"top2": [(int(i), float(v)) for i, v in top2],
                         "entropy": float(-sum(p*np.log2(p+1e-12) for p in probs1))}

    print("[Test 2] 5-qubit depth-20 circuit...")
    np.random.seed(42)
    qc2 = QuantumCircuit(5)
    for d in range(20):
        for q in range(5):
            if np.random.random() > 0.5:
                qc2.h(q)
        for i in range(0, 4, 2):
            qc2.cx(i, i+1)
    qc2.measure(list(range(5)), list(range(5)))
    r2 = client.run_auto(circuit=qc2, name="bq_deep_5_20", num_qubits=5,
                         provider="simulator", shots=1024, return_probabilities=True)
    probs2 = r2.probabilities[0]
    results["deep_5_20"] = {
        "max_prob": float(max(probs2)),
        "entropy": float(-sum(p*np.log2(p+1e-12) for p in probs2)),
        "n_nonzero": sum(1 for p in probs2 if p > 1e-6)
    }

    print("[Test 3] 2-qubit Bell state...")
    qc3 = QuantumCircuit(2)
    qc3.h(0)
    qc3.cx(0, 1)
    qc3.measure([0, 1], [0, 1])
    r3 = client.run_auto(circuit=qc3, name="bq_bell", num_qubits=2,
                         provider="simulator", shots=4096, return_probabilities=True)
    probs3 = r3.probabilities[0]
    results["bell"] = {"probs": [float(v) for v in probs3]}

    return results

if __name__ == "__main__":
    out = run_bluequbit_suite()
    with open("bluequbit_sim_results.json", "w") as f:
        json.dump(out, f, indent=2)
    print("BlueQubit suite complete.")
