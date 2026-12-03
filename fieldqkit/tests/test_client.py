"""Tests for QuantumHardwareClient."""

import pytest
from fieldqkit import QuantumHardwareClient, QuantumCircuit
from fieldqkit.core.types import TaskStatus


class TestQuantumHardwareClient:
    """Test suite for unified quantum hardware client."""

    def test_client_init(self):
        """Test client initialization."""
        client = QuantumHardwareClient()
        assert client is not None
        assert client.config is not None

    def test_list_providers(self):
        """Test provider listing."""
        client = QuantumHardwareClient()
        providers = client.list_providers()
        assert "simulator" in providers
        assert "tianyan" in providers
        assert "quafu" in providers
        assert "guodun" in providers
        assert "tencent" in providers
        assert "origin" in providers
        assert "fieldquantum" in providers
        assert "logicalqubit" in providers

    def test_simulator_backend(self):
        """Test local simulator backend."""
        client = QuantumHardwareClient()
        adapter = client.get_adapter("simulator")
        assert adapter.PROVIDER_NAME == "simulator"

    def test_ghz_circuit_simulation(self):
        """Test GHZ circuit on local simulator."""
        client = QuantumHardwareClient()
        result = client.run_auto(
            circuit="ghz",
            num_qubits=3,
            provider="simulator",
            shots=1000,
        )
        assert result.status == TaskStatus.COMPLETED
        assert result.shots == 1000
        assert len(result.counts) > 0
        # GHZ state should have 000 and 111 as dominant outcomes
        assert "000" in result.counts
        assert "111" in result.counts

    def test_bell_circuit_simulation(self):
        """Test Bell circuit on local simulator."""
        client = QuantumHardwareClient()
        result = client.run_auto(
            circuit="bell",
            provider="simulator",
            shots=1000,
        )
        assert result.status == TaskStatus.COMPLETED
        assert "00" in result.counts
        assert "11" in result.counts

    def test_preset_circuits(self):
        """Test all preset circuit types."""
        client = QuantumHardwareClient()
        for name in ["ghz", "bell"]:
            circuit = client._build_preset_circuit(name, 4 if name == "ghz" else 2)
            assert circuit.num_qubits > 0
            assert circuit.format == "openqasm"

    def test_observable_computation(self):
        """Test Pauli observable computation."""
        client = QuantumHardwareClient()
        counts = {"000": 500, "111": 500}
        observables = ["ZZZ", "ZZI"]
        result = client._compute_observables(counts, observables, 3)
        assert "ZZZ" in result
        assert "ZZI" in result

    def test_circuit_conversion(self):
        """Test circuit format conversion."""
        from fieldqkit.utils.circuit import circuit_to_qcis, circuit_to_openqasm
        
        qasm = """OPENQASM 2.0;
include "qelib1.inc";
qreg q[2];
h q[0];
cx q[0], q[1];
"""
        circuit = QuantumCircuit.from_openqasm(qasm)
        qcis = circuit_to_qcis(circuit)
        assert "H Q0" in qcis
        assert "CNOT Q0 Q1" in qcis


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
