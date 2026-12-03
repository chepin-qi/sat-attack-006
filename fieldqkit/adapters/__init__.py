"""Platform adapters for fieldqkit.

Each module implements the QuantumBackend interface for a specific
quantum cloud platform.
"""

from fieldqkit.adapters.tianyan import TianYanAdapter
from fieldqkit.adapters.quafu import QuafuAdapter
from fieldqkit.adapters.guodun import GuoDunAdapter
from fieldqkit.adapters.tencent import TencentAdapter
from fieldqkit.adapters.origin import OriginAdapter
from fieldqkit.adapters.fieldquantum import FieldQuantumAdapter
from fieldqkit.adapters.logicalqubit import LogicalQubitAdapter

ADAPTER_REGISTRY = {
    "tianyan": TianYanAdapter,
    "quafu": QuafuAdapter,
    "guodun": GuoDunAdapter,
    "tencent": TencentAdapter,
    "origin": OriginAdapter,
    "fieldquantum": FieldQuantumAdapter,
    "logicalqubit": LogicalQubitAdapter,
}

__all__ = [
    "TianYanAdapter",
    "QuafuAdapter", 
    "GuoDunAdapter",
    "TencentAdapter",
    "OriginAdapter",
    "FieldQuantumAdapter",
    "LogicalQubitAdapter",
    "ADAPTER_REGISTRY",
]
