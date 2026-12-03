
"""
Quantum Eraser QC — fieldqkit unified interface
降稠27电路集：9 φ-points × (nomark / X / Z) 
本地仿真验证层 + 多平台真机提交层
"""
import numpy as np
from fieldqkit import QuantumHardwareClient, QuantumCircuit
import json
from pathlib import Path

PHI_POINTS = np.linspace(0, 2*np.pi, 9, endpoint=False)
MODES = ["nomark", "X", "Z"]
SHOTS = 1024

def build_eraser_circuit(phi, mode, num_qubits=4):
    """
    量子擦除线路：
    q0,q1: Bell态制备 + 相位 imprint
    q2:    which-way 标记（模式控制）
    q3:   擦除/读出
    """
    qc = QuantumCircuit(num_qubits)
    # Bell pair
    qc.h(0)
    qc.cx(0, 1)
    # 相位
    qc.rz(phi, 1)
    # which-way marker entangle
    qc.cx(1, 2)
    # 擦除模式
    if mode == "X":
        qc.h(2)
    elif mode == "Z":
        pass  # 保持Z基
    elif mode == "nomark":
        # 不纠缠标记，纯干涉
        qc.cx(1, 2)  # 取消纠缠
        qc.h(2)
    # 干涉仪
    qc.h(1)
    # 测量映射到经典位 [0,1,2,3] -> [0,1,2,3]
    qc.measure(list(range(num_qubits)), list(range(num_qubits)))
    return qc

def local_verify(phi, mode, shots=1024):
    client = QuantumHardwareClient()
    qc = build_eraser_circuit(phi, mode)
    result = client.run_auto(
        circuit=qc,
        name=f"qe_phi{phi:.3f}_{mode}",
        num_qubits=4,
        provider="simulator",
        shots=shots,
        return_probabilities=True,
    )
    return result

def batch_local_verify():
    outcomes = {}
    for phi in PHI_POINTS:
        for mode in MODES:
            r = local_verify(phi, mode)
            # probabilities 格式: [[p0000, p0001, ...]] (little-endian or big-endian?)
            probs_arr = r.probabilities[0] if isinstance(r.probabilities, list) else r.probabilities
            n = len(probs_arr)
            nq = int(np.log2(n))
            # 边缘化 q1 (bit1): sum over all states where bit1=0 vs bit1=1
            # 假设 index 的 bit1 对应 q1
            p_q1_0 = sum(v for idx, v in enumerate(probs_arr) if ((idx >> 1) & 1) == 0)
            p_q1_1 = sum(v for idx, v in enumerate(probs_arr) if ((idx >> 1) & 1) == 1)
            contrast = abs(p_q1_0 - p_q1_1)
            outcomes[f"{phi:.4f}_{mode}"] = {
                "p_q1_0": float(p_q1_0), "p_q1_1": float(p_q1_1),
                "contrast": float(contrast),
                "probs": [float(v) for v in probs_arr]
            }
    return outcomes

if __name__ == "__main__":
    print("[SIM] Quantum Eraser 27-circuit local verification...")
    out = batch_local_verify()
    Path("qe_local_sim.json").write_text(json.dumps(out, indent=2))
    contrasts = [v["contrast"] for v in out.values()]
    print(f"Contrast mean={np.mean(contrasts):.4f}, min={np.min(contrasts):.4f}, max={np.max(contrasts):.4f}")
    nomark_c = [v["contrast"] for k,v in out.items() if "nomark" in k]
    mark_c = [v["contrast"] for k,v in out.items() if "nomark" not in k]
    print(f"nomark contrast={np.mean(nomark_c):.4f} >> mark contrast={np.mean(mark_c):.4f}")
