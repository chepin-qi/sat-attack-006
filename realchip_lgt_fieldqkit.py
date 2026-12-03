
"""
realchip_lgt_01 — LGT线路族真机发射轨
9路单次批量×1024 shots, depth≤5, fieldqkit统一接口
"""
import numpy as np
from fieldqkit import QuantumHardwareClient, QuantumCircuit
import json

def lgt_family_circuit(idx, n=5):
    """9路LGT族线路，深度≤5"""
    qc = QuantumCircuit(n)
    if idx == 0:   # GHZ-like
        qc.h(0); qc.cx(0,1); qc.cx(1,2); qc.cx(2,3); qc.cx(3,4)
    elif idx == 1: # W-state prep (simplified)
        qc.h(0); qc.cx(0,1); qc.x(2); qc.cx(2,3); qc.cx(3,4)
    elif idx == 2: # Bell-ring
        qc.h(0); qc.cx(0,1); qc.h(2); qc.cx(2,3); qc.cx(3,4)
    elif idx == 3: # Phase ladder
        for i in range(n): qc.h(i)
        for i in range(n-1): qc.cz(i, i+1)
    elif idx == 4: # XY-chain
        qc.h(0)
        for i in range(n-1): qc.cx(i, i+1)
    elif idx == 5: # Cluster
        for i in range(n): qc.h(i)
        for i in range(0,n-1,2): qc.cz(i, i+1)
    elif idx == 6: # Graph state ring
        for i in range(n): qc.h(i)
        for i in range(n): qc.cz(i, (i+1)%n)
    elif idx == 7: # QFT-like (truncated, cp replaced with cz+h)
        qc.h(0); qc.cz(0,1); qc.h(1)
    elif idx == 8: # Entanglement swapping
        qc.h(0); qc.cx(0,1); qc.h(2); qc.cx(2,3); qc.cx(1,2)
    qc.measure(list(range(n)), list(range(n)))
    return qc

def sim_batch_lgt():
    client = QuantumHardwareClient()
    results = {}
    for idx in range(9):
        qc = lgt_family_circuit(idx)
        r = client.run_auto(
            circuit=qc, name=f"lgt_{idx}",
            num_qubits=5,
            provider="simulator", shots=1024,
            return_probabilities=True,
        )
        probs_arr = r.probabilities[0] if isinstance(r.probabilities, list) else r.probabilities
        top3 = sorted(enumerate(probs_arr), key=lambda x: -x[1])[:3]
        results[idx] = {
            "probs": [float(v) for v in probs_arr],
            "top3": [(int(i), float(v)) for i,v in top3]
        }
    return results

if __name__ == "__main__":
    out = sim_batch_lgt()
    with open("lgt_sim_results.json", "w") as f:
        json.dump(out, f, indent=2)
    print("LGT 9-way batch SIM complete.")
