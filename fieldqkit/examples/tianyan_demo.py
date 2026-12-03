"""
天衍量子云平台使用示例 (TianYan Quantum Cloud Demo)

本示例演示如何使用 fieldqkit 连接天衍量子计算云平台并运行量子电路。

认证方式：
  方式1 (推荐): 环境变量
      export TIANYAN_API_TOKEN="your-api-token"
  
  方式2: 配置文件 ~/.quantum_hw.yaml
      credentials:
        tianyan:
          api_token: "your-api-token"
          username: "your-username"      # 可选: 用户名密码登录
          password: "your-password"

  方式3: 代码中直接传入 (不推荐用于生产环境)
      from fieldqkit.core.config import Config, ProviderConfig
      config = Config()
      config.credentials["tianyan"] = ProviderConfig(api_token="your-token")
      client = QuantumHardwareClient(config)
"""

import os
from fieldqkit import QuantumHardwareClient, QuantumCircuit
from fieldqkit.core.config import Config, ProviderConfig


def demo_with_env_token():
    """使用环境变量中的 Token 连接天衍云."""
    # 确保已设置: export TIANYAN_API_TOKEN="your-token"
    client = QuantumHardwareClient()
    
    # 列出可用后端
    backends = client.list_backends(provider="tianyan")
    print("=== 天衍可用后端 ===")
    for be in backends:
        print(f"  {be.name}: {be.n_qubits} qubits, simulator={be.simulator}, online={be.online}")
    
    # 运行 Bell 态
    result = client.run_auto(
        circuit="bell",
        provider="tianyan",
        backend="tianyan_sw",  # 天衍云模拟器
        shots=1024,
    )
    
    print("\n=== Bell 态测量结果 ===")
    print(f"Counts: {result.counts}")
    print(f"Probabilities: {result.probabilities}")


def demo_with_config_file():
    """使用配置文件连接天衍云."""
    # 1. 生成配置文件模板
    from fieldqkit.core.config import init_config
    config_path = init_config("./.quantum_hw.yaml")
    print(f"配置文件模板已生成: {config_path}")
    print("请编辑该文件填入您的天衍 Token，然后重新运行")


def demo_with_explicit_credentials():
    """在代码中显式传入凭据 (仅用于测试)."""
    # 注意: 生产环境请勿硬编码敏感信息!
    config = Config()
    config.credentials["tianyan"] = ProviderConfig(
        api_token="+d4GWLWz76fd2/Cqwk4VTXzGf4g4O9ryNRDqHlX9Pa/yeB45ZVnko47PTTkAlwUXcJLrCg==",
        # 或使用用户名密码:
        # username="13902209204",
        # password="Aa.123456",
    )
    
    client = QuantumHardwareClient(config)
    
    # 提交自定义 OpenQASM 电路
    qasm = """
    OPENQASM 2.0;
    include "qelib1.inc";
    qreg q[2];
    creg c[2];
    h q[0];
    cx q[0], q[1];
    measure q[0] -> c[0];
    measure q[1] -> c[1];
    """
    circuit = QuantumCircuit.from_openqasm(qasm)
    
    task_id = client.submit_task(
        circuit=circuit,
        provider="tianyan",
        backend="tianyan_sw",
        shots=1024,
    )
    print(f"任务已提交: {task_id}")
    
    # 等待结果
    result = client.get_adapter("tianyan").wait_for_task(task_id)
    print(f"结果: {result.counts}")


def demo_custom_qcis_circuit():
    """使用 QCIS 格式提交电路到天衍云."""
    client = QuantumHardwareClient()
    
    # QCIS 格式: 每行 "GATE Qx [Qy]"
    qcis = """H Q0
    H Q1
    CZ Q0 Q1
    H Q1
    M Q0
    M Q1"""
    
    circuit = QuantumCircuit.from_qcis(qcis, num_qubits=2, name="qcis_demo")
    
    result = client.run_auto(
        circuit=circuit,
        provider="tianyan",
        backend="tianyan_sw",
        shots=1000,
    )
    print(f"QCIS 电路结果: {result.counts}")


def demo_batch_submission():
    """批量提交多个电路到天衍云."""
    client = QuantumHardwareClient()
    adapter = client.get_adapter("tianyan")
    
    circuits = ["ghz", "bell", "random"]
    task_ids = []
    
    for name in circuits:
        circuit = client._build_preset_circuit(name, 3 if name == "ghz" else 2)
        task_id = adapter.submit_task(
            circuit=circuit,
            backend="tianyan_sw",
            shots=100,
        )
        task_ids.append((name, task_id))
        print(f"已提交 {name}: {task_id}")
    
    # 等待所有任务完成
    for name, task_id in task_ids:
        result = adapter.wait_for_task(task_id, timeout=120)
        print(f"{name} 结果: {result.counts}")


if __name__ == "__main__":
    print("=" * 60)
    print("FieldQKit 天衍量子云平台使用示例")
    print("=" * 60)
    
    # 选择要运行的示例
    # demo_with_env_token()      # 需要设置环境变量
    # demo_with_config_file()    # 生成配置文件
    demo_with_explicit_credentials()  # 显式凭据 (仅测试)
    # demo_custom_qcis_circuit()  # QCIS 格式
    # demo_batch_submission()     # 批量提交
