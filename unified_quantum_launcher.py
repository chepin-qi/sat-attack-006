#!/usr/bin/env python3
"""
Unified Quantum Launch Script (SAT-ATTACK-005)
FieldQkit-based multi-platform launcher with adapter registry.

Platforms (from resource registry):
- qBraid: 33 devices, Free 100 CPUh (token required)
- Quafu: Baihua 119q online, Sim10 simulator (token required)
- Tianyan: P2000 free-running (token required)
- OpenQuantum: spark=0, full=0 (NO-GO)
- BlueQubit: gmail LIVE, quantum $0.72 (budget gate FAIL)
- IBM: IAM blocked (BXNIM0434E)

Usage: Set env vars QBRAID_API_KEY / QUAFU_API_TOKEN / TIANYAN_API_TOKEN
"""
import os
import sys
import json
import time
from pathlib import Path

# Try to import fieldqkit; fallback to pure-python circuits
fieldqkit_available = False
try:
    sys.path.insert(0, str(Path(__file__).parent / "fieldqkit"))
    from fieldqkit.core.types import QuantumCircuit
    from fieldqkit.core.config import ProviderConfig
    fieldqkit_available = True
except ImportError:
    print("[WARN] fieldqkit not available, using pure-python fallback")

class PureQuantumCircuit:
    def __init__(self, n_qubits: int, name: str = "circuit"):
        self.n = n_qubits
        self.name = name
        self.ops = []
    def h(self, q: int): self.ops.append(("h", [q]))
    def cx(self, c: int, t: int): self.ops.append(("cx", [c, t]))
    def rx(self, q: int, theta: float): self.ops.append(("rx", [q, theta]))
    def measure_all(self):
        for q in range(self.n): self.ops.append(("measure", [q]))
    def to_qasm2(self) -> str:
        lines = ['OPENQASM 2.0;', 'include "qelib1.inc";', f'qreg q[{self.n}];', f'creg c[{self.n}];']
        for op, args in self.ops:
            if op == "h": lines.append(f'h q[{args[0]}];')
            elif op == "cx": lines.append(f'cx q[{args[0]}],q[{args[1]}];')
            elif op == "rx": lines.append(f'rx({args[1]}) q[{args[0]}];')
            elif op == "measure": lines.append(f'measure q[{args[0]}] -> c[{args[0]}];')
        return "\n".join(lines)

def ghz_circuit(n: int) -> PureQuantumCircuit:
    qc = PureQuantumCircuit(n, f"GHZ_{n}")
    qc.h(0)
    for i in range(n - 1): qc.cx(i, i + 1)
    qc.measure_all()
    return qc

def bell_circuit() -> PureQuantumCircuit:
    qc = PureQuantumCircuit(2, "Bell")
    qc.h(0); qc.cx(0, 1); qc.measure_all()
    return qc

class QuantumLauncher:
    def __init__(self):
        self.results = {}
        self.status = {}

    def check_env(self) -> dict:
        """Check which platform tokens are available."""
        return {
            "qbraid": bool(os.getenv("QBRAID_API_KEY")),
            "quafu": bool(os.getenv("QUAFU_API_TOKEN")),
            "tianyan": bool(os.getenv("TIANYAN_API_TOKEN")),
            "bluequbit": bool(os.getenv("BLUEQUBIT_API_KEY")),
            "ibm": bool(os.getenv("IBM_TOKEN")),
            "openquantum": bool(os.getenv("OPENQUANTUM_API_KEY")),
        }

    def launch_qbraid(self, circuit: PureQuantumCircuit, shots: int = 1024):
        """Launch on qBraid (Free tier: 100 CPUh)."""
        token = os.getenv("QBRAID_API_KEY", "")
        if not token:
            return {"status": "NO_TOKEN", "platform": "qbraid"}
        try:
            import requests
            # qBraid API endpoint
            headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
            # Health check
            r = requests.get("https://api.qbraid.com/api/identity", headers=headers, timeout=10)
            if r.status_code != 200:
                return {"status": "AUTH_FAIL", "platform": "qbraid", "code": r.status_code}
            return {"status": "AUTH_OK", "platform": "qbraid", "ready": True}
        except Exception as e:
            return {"status": "ERROR", "platform": "qbraid", "error": str(e)}

    def launch_quafu(self, circuit: PureQuantumCircuit, backend: str = "Baihua", shots: int = 1024):
        """Launch on Quafu (Baihua 119q or Sim10 simulator)."""
        token = os.getenv("QUAFU_API_TOKEN", "")
        if not token:
            return {"status": "NO_TOKEN", "platform": "quafu"}
        try:
            import requests
            headers = {"api_token": token}
            # List backends
            r = requests.post("https://quafu.baqis.ac.cn/qbackend/get_backends/", headers=headers, timeout=15)
            if r.status_code != 200:
                return {"status": "AUTH_FAIL", "platform": "quafu", "code": r.status_code}
            data = r.json()
            online = [b for b in data if b.get("status") == "Online"]
            return {"status": "AUTH_OK", "platform": "quafu", "backends": len(online), "ready": True}
        except Exception as e:
            return {"status": "ERROR", "platform": "quafu", "error": str(e)}

    def launch_tianyan(self, circuit: PureQuantumCircuit, shots: int = 1000):
        """Launch on Tianyan (P2000 free-running)."""
        token = os.getenv("TIANYAN_API_TOKEN", "")
        if not token:
            return {"status": "NO_TOKEN", "platform": "tianyan"}
        try:
            import requests
            headers = {"Authorization": f"Bearer {token}"}
            r = requests.get("https://qc.zdxlz.com/api/v1/devices", headers=headers, timeout=10)
            if r.status_code != 200:
                return {"status": "AUTH_FAIL", "platform": "tianyan", "code": r.status_code}
            return {"status": "AUTH_OK", "platform": "tianyan", "ready": True}
        except Exception as e:
            return {"status": "ERROR", "platform": "tianyan", "error": str(e)}

    def run_all_checks(self):
        """Run connectivity checks on all platforms."""
        env = self.check_env()
        print("=" * 60)
        print("Quantum Platform Resource Registry — Live Check")
        print("=" * 60)
        for platform, available in env.items():
            status = "TOKEN_PRESENT" if available else "NO_TOKEN"
            print(f"  {platform:20s}: {status}")

        print("\n" + "-" * 60)
        print("Platform Probes:")
        print("-" * 60)

        bell = bell_circuit()
        for platform in ["qbraid", "quafu", "tianyan"]:
            if env.get(platform):
                if platform == "qbraid":
                    res = self.launch_qbraid(bell)
                elif platform == "quafu":
                    res = self.launch_quafu(bell)
                elif platform == "tianyan":
                    res = self.launch_tianyan(bell)
                print(f"  {platform:20s}: {res['status']}")
            else:
                print(f"  {platform:20s}: SKIP (no token)")

        # NO-GO platforms
        print(f"\n  {'OpenQuantum':20s}: NO-GO (spark=0, full=0)")
        print(f"  {'BlueQubit':20s}: NO-GO (budget gate FAIL, $0.72 unverified)")
        print(f"  {'IBM Quantum':20s}: BLOCKED (BXNIM0434E)")
        print("=" * 60)

if __name__ == "__main__":
    launcher = QuantumLauncher()
    launcher.run_all_checks()

    # Generate QASM payloads for manual submission
    print("\n[QASM Payloads Generated]")
    for name, gen in [("bell", bell_circuit), ("ghz_15", lambda: ghz_circuit(15))]:
        qc = gen()
        path = f"{qc.name}.qasm"
        with open(path, "w") as f:
            f.write(qc.to_qasm2())
        print(f"  {path}: {qc.n} qubits, {len(qc.ops)} ops")
