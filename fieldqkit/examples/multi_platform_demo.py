"""
多平台量子计算演示 (Multi-Platform Quantum Computing Demo)

展示如何使用统一的 QuantumHardwareClient API 在多个量子云平台之间切换，
只需更改 provider 参数即可提交到不同的量子硬件。
"""

from fieldqkit import QuantumHardwareClient, QuantumCircuit


def run_on_all_platforms():
    """在所有已配置平台上运行相同的 Bell 态电路."""
    
    # 定义统一的 OpenQASM 电路
    bell_qasm = """
    OPENQASM 2.0;
    include "qelib1.inc";
    qreg q[2];
    creg c[2];
    h q[0];
    cx q[0], q[1];
    measure q[0] -> c[0];
    measure q[1] -> c[1];
    """
    
    circuit = QuantumCircuit.from_openqasm(bell_qasm, name="bell_state")
    
    # 要测试的平台列表
    platforms = [
        ("simulator", "local_statevector"),  # 本地模拟器 (无需 Token)
        # 以下平台需要配置对应的 API Token:
        # ("tianyan", "tianyan_sw"),
        # ("quafu", "scq-sanqiu-136"),
        # ("guodun", "zuchongzhi-176"),
        # ("tencent", "tencent_simulator"),
        # ("origin", "origin_simulator"),
        # ("fieldquantum", "fieldq_sim"),
        # ("logicalqubit", "agate-165"),
    ]
    
    client = QuantumHardwareClient()
    
    print("=" * 70)
    print("多平台 Bell 态实验")
    print("=" * 70)
    
    for provider, backend in platforms:
        print(f"\n--- 平台: {provider} | 后端: {backend} ---")
        
        try:
            result = client.run_auto(
                circuit=circuit,
                provider=provider,
                backend=backend,
                shots=1024,
            )
            
            print(f"  状态: {result.status.value}")
            print(f"  任务ID: {result.task_id}")
            print(f"  测量次数: {result.shots}")
            print(f"  结果统计: {result.counts}")
            print(f"  概率分布: {result.probabilities}")
            print(f"  执行时间: {result.execution_time_ms:.2f} ms")
            
        except Exception as e:
            print(f"  错误: {e}")
            print(f"  (提示: 请确认已配置 {provider.upper()}_API_TOKEN)")


def compare_platform_backends():
    """比较不同平台的可用后端信息."""
    client = QuantumHardwareClient()
    
    print("\n" + "=" * 70)
    print("各平台后端信息对比")
    print("=" * 70)
    
    for provider in client.list_providers():
        try:
            adapter = client.get_adapter(provider)
            backends = adapter.list_backends()
            
            print(f"\n[{provider}]")
            for be in backends:
                chip_type = "模拟器" if be.simulator else "真机"
                status = "在线" if be.online else "离线"
                print(f"  - {be.name}: {be.n_qubits}比特 | {chip_type} | {status}")
                if be.basis_gates:
                    print(f"    原生门: {', '.join(be.basis_gates[:5])}...")
                    
        except Exception as e:
            print(f"\n[{provider}]")
            print(f"  无法获取后端信息: {e}")


def cross_platform_ghz_experiment():
    """在不同平台上运行 GHZ 态并比较保真度."""
    client = QuantumHardwareClient()
    
    print("\n" + "=" * 70)
    print("跨平台 GHZ 态保真度对比")
    print("=" * 70)
    
    results = {}
    
    for provider in ["simulator"]:  # 扩展到更多平台需要配置 Token
        try:
            result = client.run_auto(
                circuit="ghz",
                num_qubits=4,
                provider=provider,
                shots=8192,
            )
            
            counts = result.counts
            total = sum(counts.values())
            
            # GHZ 态的理论结果应为 0000 和 1111
            ideal_counts = counts.get("0000", 0) + counts.get("1111", 0)
            fidelity = ideal_counts / total if total > 0 else 0
            
            results[provider] = {
                "fidelity": fidelity,
                "counts": counts,
            }
            
            print(f"\n{provider}:")
            print(f"  保真度: {fidelity:.4f}")
            print(f"  前5结果: {dict(list(counts.items())[:5])}")
            
        except Exception as e:
            print(f"\n{provider}: 错误 - {e}")
    
    # 输出对比表
    print("\n" + "-" * 40)
    print("对比总结:")
    for provider, data in results.items():
        print(f"  {provider:15s}: 保真度 = {data['fidelity']:.4f}")


if __name__ == "__main__":
    # 运行示例 (根据已配置的平台选择)
    run_on_all_platforms()
    # compare_platform_backends()
    # cross_platform_ghz_experiment()
