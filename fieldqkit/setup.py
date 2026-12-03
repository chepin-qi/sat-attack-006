"""Setup script for fieldqkit (fallback if pyproject.toml not supported)."""

from setuptools import setup, find_packages

setup(
    name="fieldqkit",
    version="2.0.0",
    description="Unified Quantum Hardware Control Interface",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    author="FieldQuantum",
    author_email="dev@fieldquantum.tech",
    url="https://fieldquantum.github.io/fieldqkit/",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=[
        "numpy>=1.24.0",
        "scipy>=1.10.0",
        "requests>=2.31.0",
        "pyyaml>=6.0",
        "networkx>=3.0",
        "matplotlib>=3.7.0",
    ],
    extras_require={
        "sim": ["torch>=2.1.0"],
        "origin": ["pyqpanda3>=3.0"],
        "tianyan": ["cqlib>=1.3.10,<1.4"],
        "test": ["pytest>=7.0", "pytest-cov>=4.0"],
        "dev": [
            "torch>=2.1.0",
            "pyqpanda3>=3.0",
            "cqlib>=1.3.10,<1.4",
            "pytest>=7.0",
            "pytest-cov>=4.0",
            "black>=23.0",
            "mypy>=1.5",
        ],
    },
    entry_points={
        "console_scripts": [
            "fieldqkit-config-init=fieldqkit.core.config:init_config",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: Apache Software License",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Scientific/Engineering :: Physics",
    ],
)
