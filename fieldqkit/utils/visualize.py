"""Visualization utilities for quantum results."""

from __future__ import annotations

from typing import Any

import numpy as np


def plot_counts(counts: dict[str, int], **kwargs: Any) -> Any:
    """Plot histogram of measurement counts.
    
    Args:
        counts: Measurement histogram {bitstring: count}.
        **kwargs: Additional matplotlib arguments.
    
    Returns:
        Matplotlib figure.
    """
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        raise ImportError("matplotlib is required for visualization")
    
    fig, ax = plt.subplots(figsize=kwargs.get("figsize", (10, 6)))
    
    labels = list(counts.keys())
    values = list(counts.values())
    
    colors = kwargs.get("color", "#1f77b4")
    ax.bar(labels, values, color=colors, edgecolor="black", linewidth=0.5)
    ax.set_xlabel("Measurement Outcome", fontsize=12)
    ax.set_ylabel("Counts", fontsize=12)
    ax.set_title(kwargs.get("title", "Quantum Measurement Histogram"), fontsize=14)
    ax.tick_params(axis="x", rotation=45)
    
    # Only show top N labels if too many
    max_labels = kwargs.get("max_labels", 32)
    if len(labels) > max_labels:
        step = len(labels) // max_labels + 1
        ax.set_xticks(ax.get_xticks()[::step])
    
    plt.tight_layout()
    return fig
