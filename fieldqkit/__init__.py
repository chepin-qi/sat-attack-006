"""
FieldQKit - Unified Quantum Hardware Control Interface

A user-facing Python interface for controlling quantum hardware across
multiple quantum-cloud platforms with one unified API.

Supported platforms:
    - Quafu (夸父)
    - TianYan (天衍)
    - GuoDun (国盾)
    - Tencent (腾讯)
    - Origin (本源)
    - FieldQuantum (量坤)
    - LogicalQubit (逻辑比特)

Example:
    >>> from fieldqkit import QuantumHardwareClient
    >>> client = QuantumHardwareClient()
    >>> result = client.run_auto(
    ...     circuit="ghz",
    ...     num_qubits=4,
    ...     provider="tianyan",
    ...     shots=1024
    ... )
"""

__version__ = "2.0.0"
__author__ = "FieldQuantum"
__all__ = [
    "QuantumHardwareClient",
    "QuantumResult",
    "QuantumBackend",
    "QuantumCircuit",
    "Config",
    "FieldQKitError",
    "AuthenticationError",
    "BackendError",
    "CircuitError",
    "TranspileError",
]

from fieldqkit.core.exceptions import (
    FieldQKitError,
    AuthenticationError,
    BackendError,
    CircuitError,
    TranspileError,
)
from fieldqkit.core.config import Config
from fieldqkit.core.base import QuantumBackend
from fieldqkit.core.types import QuantumResult, QuantumCircuit
from fieldqkit.client import QuantumHardwareClient
