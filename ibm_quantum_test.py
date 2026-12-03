from qiskit_ibm_runtime import QiskitRuntimeService
from qiskit import QuantumCircuit
import json

try:
    # Try public access (no token needed for some endpoints)
    service = QiskitRuntimeService(channel="ibm_quantum", token="")
    backends = service.backends(simulator=True, min_num_qubits=5)
    print(f"Backends: {[b.name for b in backends[:3]]}")
except Exception as e:
    print(f"IBM access requires token: {type(e).__name__}")

# Fallback: generate a circuit anyway for manual submission
qc = QuantumCircuit(2)
qc.h(0)
qc.cx(0, 1)
qc.measure_all()
print(f"Circuit ops: {qc.count_ops()}")
