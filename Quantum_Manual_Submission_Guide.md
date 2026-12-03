# Quantum Manual Submission Guide (SAT-ATTACK-006)

## Platform Status

| Platform | Status | Token Required | Manual URL |
|----------|--------|----------------|------------|
| Quafu | LIVE | Yes | https://quafu.baqis.ac.cn/ |
| qBraid | LIVE | Yes | https://qbraid.com/ |
| Tianyan | LIVE | Yes | https://qc.zdxlz.com/ |
| IBM Quantum | BLOCKED | Yes | https://quantum-computing.ibm.com/ |
| BlueQubit | NO-GO | Yes | N/A |
| OpenQuantum | NO-GO | No | N/A |

## QASM Files Ready for Submission

1. `bell.qasm` — 2-qubit Bell state (baseline)
2. `ghz_5.qasm` — 5-qubit GHZ state
3. `ghz_15.qasm` — 15-qubit GHZ state
4. `random_8_d5.qasm` — 8-qubit random circuit, depth 5
5. `random_20_d10.qasm` — 20-qubit random circuit, depth 10

## Submission Steps

### Quafu
1. Log in to https://quafu.baqis.ac.cn/
2. Upload QASM file via web interface
3. Select backend (Baihua 119q recommended)
4. Set shots = 1024
5. Submit and monitor queue

### qBraid
1. Log in to https://qbraid.com/
2. Use Lab environment or API
3. Upload QASM via `qbraid circuit upload`
4. Select device from 33 available backends
5. Submit job

### Tianyan
1. Access https://qc.zdxlz.com/
2. Upload QASM via web portal
3. Select P2000 or other free-running device
4. Submit

## Expected Results

Based on SIM-layer validation:
- Bell: Entanglement fidelity ~0.95+ on NISQ devices
- GHZ_15: Coherence-limited, expect ~0.3-0.5 fidelity
- Random_20: High entropy, benchmark for device noise

---
