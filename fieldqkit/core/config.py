"""Configuration management for fieldqkit.

Credential lookup priority:
    1. $QUANTUM_HW_CONFIG environment variable (path to config file)
    2. ./.quantum_hw.yaml (current directory)
    3. ~/.quantum_hw.yaml (home directory)
    4. Environment variables per provider
    5. Explicitly passed credentials
"""

from __future__ import annotations

import os
import yaml
from pathlib import Path
from typing import Any
from dataclasses import dataclass, field, asdict


DEFAULT_CONFIG_PATHS = [
    ".quantum_hw.yaml",
    os.path.expanduser("~/.quantum_hw.yaml"),
]

ENV_VAR_MAP = {
    "quafu": "QUAFU_API_TOKEN",
    "tianyan": "TIANYAN_API_TOKEN",
    "guodun": "GUODUN_API_TOKEN",
    "tencent": "TENCENT_API_TOKEN",
    "origin": "ORIGIN_API_TOKEN",
    "fieldquantum": "FIELDQUANTUM_API_TOKEN",
    "logicalqubit": "LOGICALQUBIT_API_TOKEN",
}

PROVIDER_ALIASES = {
    "quafu": ["quafu", "夸父"],
    "tianyan": ["tianyan", "天衍"],
    "guodun": ["guodun", "国盾"],
    "tencent": ["tencent", "腾讯"],
    "origin": ["origin", "本源"],
    "fieldquantum": ["fieldquantum", "量坤", "fieldq"],
    "logicalqubit": ["logicalqubit", "逻辑比特"],
}


@dataclass
class ProviderConfig:
    """Configuration for a single quantum cloud provider."""
    api_token: str = ""
    api_key: str = ""
    api_secret: str = ""
    username: str = ""
    password: str = ""
    base_url: str = ""
    timeout: int = 60
    extra: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ProviderConfig:
        """Create from dictionary."""
        extra = {k: v for k, v in data.items() if k not in cls.__dataclass_fields__}
        known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        return cls(**known, extra=extra)


@dataclass
class Config:
    """Global fieldqkit configuration."""
    credentials: dict[str, ProviderConfig] = field(default_factory=dict)
    default_provider: str = "simulator"
    transpile_options: dict[str, Any] = field(default_factory=lambda: {
        "optimization_level": 1,
        "basis_gates": None,
        "initial_layout": None,
    })
    error_mitigation: dict[str, Any] = field(default_factory=lambda: {
        "readout_calibration": False,
        "zne": False,
        "zne_noise_factors": [1, 3, 5],
    })
    logging: dict[str, Any] = field(default_factory=lambda: {
        "level": "INFO",
        "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    })

    @classmethod
    def load(cls, path: str | Path | None = None) -> Config:
        """Load configuration from file or environment.
        
        Args:
            path: Explicit path to config file. If None, searches default locations.
        
        Returns:
            Config object with loaded credentials.
        """
        config_path = _resolve_config_path(path)
        
        if config_path and Path(config_path).exists():
            with open(config_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
            return cls._from_yaml(data)
        
        # Fallback to environment variables
        return cls._from_env()

    @classmethod
    def _from_yaml(cls, data: dict[str, Any]) -> Config:
        """Parse configuration from YAML dict."""
        creds_data = data.get("credentials", {})
        credentials = {
            name: ProviderConfig.from_dict(cfg) if isinstance(cfg, dict) else ProviderConfig()
            for name, cfg in creds_data.items()
        }
        return cls(
            credentials=credentials,
            default_provider=data.get("default_provider", "simulator"),
            transpile_options=data.get("transpile_options", cls().transpile_options),
            error_mitigation=data.get("error_mitigation", cls().error_mitigation),
            logging=data.get("logging", cls().logging),
        )

    @classmethod
    def _from_env(cls) -> Config:
        """Build configuration from environment variables."""
        credentials = {}
        for provider, env_var in ENV_VAR_MAP.items():
            token = os.getenv(env_var)
            if token:
                credentials[provider] = ProviderConfig(api_token=token)
        return cls(credentials=credentials)

    def get_provider_config(self, provider: str) -> ProviderConfig:
        """Get configuration for a specific provider.
        
        Args:
            provider: Provider name or alias.
        
        Returns:
            ProviderConfig for the provider.
        
        Raises:
            KeyError: If provider is not configured.
        """
        normalized = _normalize_provider_name(provider)
        if normalized in self.credentials:
            return self.credentials[normalized]
        raise KeyError(
            f"No credentials found for provider '{provider}'. "
            f"Set {ENV_VAR_MAP.get(normalized, 'API_TOKEN')} environment variable "
            f"or add to config file."
        )

    def save(self, path: str | Path) -> None:
        """Save configuration to YAML file."""
        data = {
            "credentials": {
                name: asdict(cfg) for name, cfg in self.credentials.items()
            },
            "default_provider": self.default_provider,
            "transpile_options": self.transpile_options,
            "error_mitigation": self.error_mitigation,
            "logging": self.logging,
        }
        # Remove empty extra dicts
        for cfg in data["credentials"].values():
            if not cfg.get("extra"):
                cfg.pop("extra", None)
        
        with open(path, "w", encoding="utf-8") as f:
            yaml.dump(data, f, default_flow_style=False, allow_unicode=True)


def _resolve_config_path(explicit: str | Path | None = None) -> Path | None:
    """Resolve configuration file path."""
    if explicit:
        return Path(explicit)
    
    env_path = os.getenv("QUANTUM_HW_CONFIG")
    if env_path:
        return Path(env_path)
    
    for p in DEFAULT_CONFIG_PATHS:
        path = Path(p)
        if path.exists():
            return path
    
    return None


def _normalize_provider_name(name: str) -> str:
    """Normalize provider name to internal key."""
    lower = name.lower().strip()
    for key, aliases in PROVIDER_ALIASES.items():
        if lower in [a.lower() for a in aliases]:
            return key
    return lower


def init_config(path: str | Path | None = None) -> Path:
    """Initialize a new configuration file template.
    
    Args:
        path: Path for new config file. Defaults to ~/.quantum_hw.yaml.
    
    Returns:
        Path to created config file.
    """
    target = Path(path) if path else Path(DEFAULT_CONFIG_PATHS[1])
    target.parent.mkdir(parents=True, exist_ok=True)
    
    template = """# FieldQKit Configuration
# Secure your credentials - never commit this file to version control!
# .quantum_hw.yaml is already in .gitignore

credentials:
  quafu:
    api_token: ""
    # base_url: "https://quafu-sqc.baqis.ac.cn/"
  
  tianyan:
    api_token: ""
    username: ""
    password: ""
    # base_url: "https://qc.zdxlz.com/"
  
  guodun:
    api_token: ""
    # base_url: "https://quantumctek-cloud.com/"
  
  tencent:
    api_token: ""
    # base_url: "https://quantum.tencent.com/cloud/"
  
  origin:
    api_token: ""
    # base_url: "https://qcloud.originqc.com.cn/"
  
  fieldquantum:
    api_token: ""
    # base_url: "https://fieldquantum.tech/"
  
  logicalqubit:
    api_token: ""
    # base_url: "https://cloud.logicalqubit.com/"

default_provider: "simulator"

transpile_options:
  optimization_level: 1
  basis_gates: null
  initial_layout: null

error_mitigation:
  readout_calibration: false
  zne: false
  zne_noise_factors: [1, 3, 5]

logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
"""
    
    with open(target, "w", encoding="utf-8") as f:
        f.write(template)
    
    return target
