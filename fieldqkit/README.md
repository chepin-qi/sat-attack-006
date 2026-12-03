# FieldQKit - Unified Quantum Hardware Control Interface

**面向用户的量子硬件控制接口**：统一多平台访问 · 自动编译 · 误差缓解 · 变分算法 · 内置模拟器

A user-facing Python interface for controlling quantum hardware across multiple quantum-cloud platforms with one unified API.

---

## Features

| Feature | Description |
|---------|-------------|
| **统一硬件访问** | 单一 `QuantumHardwareClient` 对接多平台（夸父/天衍/国盾/腾讯/本源/量坤/逻辑比特） |
| **自动编译** | 逻辑电路 → 物理芯片的完整转译流程 |
| **本地模拟** | 内置 NumPy 状态矢量模拟器，无需 Token 即可开发调试 |
| **误差缓解** | Readout 校准 + 零噪声外推（ZNE） |
| **变分算法** | VQE、QAOA、Shadow Tomography 支持 |
| **安全凭证** | 环境变量 + 配置文件双重管理，Token 自动读取 |

## Supported Platforms

| 平台 | 英文名 | Provider ID | 架构 | 比特数 |
|------|--------|-------------|------|--------|
| 夸父 | Quafu | `quafu` | 超导 | 136/18/10 |
| 天衍 | TianYan | `tianyan` | 超导 | 176+ |
| 国盾 | GuoDun | `guodun` | 超导 | 176 (祖冲之号) |
| 腾讯 | Tencent | `tencent` | 超导/离子阱 | - |
| 本源 | OriginQ | `origin` | 超导 | 72 (悟空) |
| 量坤 | FieldQuantum | `fieldquantum` | 云模拟器 | 32 |
| 逻辑比特 | LogicalQubit | `logicalqubit` | 超导纠错 | 165 |

## Installation

```bash
pip install fieldqkit
```

Optional dependencies:
```bash
pip install "fieldqkit[sim]"       # PyTorch 本地模拟器
pip install "fieldqkit[origin]"    # 本源量子 QPanda3 SDK
pip install "fieldqkit[tianyan]"   # 天衍 cqlib 转换库
```

## Quick Start

### 1. Local Simulator (No Token Required)

```python
from fieldqkit import QuantumHardwareClient

client = QuantumHardwareClient()

# Run GHZ state on local simulator
result = client.run_auto(
    circuit="ghz",
    num_qubits=4,
    provider="simulator",
    shots=8192,
    observables=["ZZII", "IIZZ"],
)

print(result.observable_values)   # {'ZZII': ~1.0, 'IIZZ': ~1.0}
print(result.counts)              # {'0000': ~4096, '1111': ~4096}
```

### 2. Configure Credentials

**Option A: Environment Variables**
```bash
export TIANYAN_API_TOKEN="your-token-here"
export QUAFU_API_TOKEN="your-token-here"
```

**Option B: Config File**
```bash
fieldqkit-config-init   # Creates ~/.quantum_hw.yaml template
```

Edit `~/.quantum_hw.yaml`:
```yaml
credentials:
  tianyan:
    api_token: "your-token-here"
  quafu:
    api_token: "your-token-here"
```

### 3. Submit to Real Quantum Hardware

```python
from fieldqkit import QuantumHardwareClient

client = QuantumHardwareClient()

# Submit to TianYan cloud
result = client.run_auto(
    circuit="bell",
    num_qubits=2,
    provider="tianyan",
    backend="tianyan_sw",    # Simulator backend
    shots=1024,
)

# Or submit to Quafu real hardware
result = client.run_auto(
    circuit="ghz",
    num_qubits=4,
    provider="quafu",
    backend="scq-sanqiu-136",
    shots=1000,
)
```

### 4. Advanced: Direct API Usage

```python
from fieldqkit import QuantumHardwareClient, QuantumCircuit

client = QuantumHardwareClient()

# Build custom OpenQASM circuit
qasm = """
OPENQASM 2.0;
include "qelib1.inc";
qreg q[3];
creg c[3];
h q[0];
cx q[0], q[1];
cx q[1], q[2];
measure q[0] -> c[0];
measure q[1] -> c[1];
measure q[2] -> c[2];
"""
circuit = QuantumCircuit.from_openqasm(qasm)

# Submit without waiting
task_id = client.submit_task(
    circuit=circuit,
    provider="tianyan",
    shots=2048,
)
print(f"Task ID: {task_id}")

# Check status later
status = client.get_task_status(task_id, provider="tianyan")
print(f"Status: {status}")

# Retrieve result
result = client.get_task_result(task_id, provider="tianyan")
print(result.counts)
```

## API Reference

### `QuantumHardwareClient`

| Method | Description |
|--------|-------------|
| `run_auto()` | High-level one-shot execution |
| `submit_task()` | Submit circuit, return task ID |
| `get_task_status()` | Query task status |
| `get_task_result()` | Retrieve completed result |
| `cancel_task()` | Cancel pending task |
| `list_backends()` | List available backends |
| `list_providers()` | List supported platforms |

### `QuantumResult`

| Attribute | Type | Description |
|-----------|------|-------------|
| `task_id` | str | Unique task identifier |
| `backend` | str | Executed backend name |
| `status` | TaskStatus | Execution status |
| `shots` | int | Number of shots |
| `counts` | dict | Measurement histogram |
| `probabilities` | dict | Normalized probabilities |
| `observable_values` | dict | Pauli expectation values |
| `execution_time_ms` | float | Hardware execution time |
| `raw_data` | dict | Platform-specific raw response |

## Project Structure

```
fieldqkit/
├── core/               # Base classes, types, config, exceptions
│   ├── base.py         # QuantumBackend abstract class
│   ├── config.py       # Credential management
│   ├── types.py        # QuantumCircuit, QuantumResult, BackendInfo
│   └── exceptions.py   # Custom exceptions
├── adapters/           # Platform-specific implementations
│   ├── tianyan.py      # 天衍量子云
│   ├── quafu.py        # 夸父量子云
│   ├── guodun.py       # 国盾量子云
│   ├── tencent.py      # 腾讯量子云
│   ├── origin.py       # 本源量子云
│   ├── fieldquantum.py # 量坤云模拟器
│   └── logicalqubit.py # 逻辑比特量子云
├── client.py           # Unified QuantumHardwareClient
├── sim/                # Local simulators
│   └── local.py        # NumPy statevector simulator
├── utils/              # Utilities
│   ├── circuit.py      # Format conversion
│   └── transpile.py    # Circuit transpilation
└── tests/              # Test suite
```

## License

Apache License 2.0

## Links

- Documentation: https://fieldquantum.github.io/fieldqkit/
- GitHub: https://github.com/FieldQuantum/fieldqkit
- PyPI: https://pypi.org/project/fieldqkit/
