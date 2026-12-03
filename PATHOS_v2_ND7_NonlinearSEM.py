
"""
PATHOS v2.0 ND7+ — Nonlinear Structural Equation Model Extension
在ND7线性SEM基础上加入交互项、阈值效应、非线性反馈
"""
import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Callable
import json

@dataclass
class NonlinearSEMConfig:
    interaction_terms: bool = True      # 交互项: tension × economy
    threshold_effects: bool = True       # 阈值效应: 冲突概率在T>R时突变
    feedback_loops: bool = True          # 反馈环: conflict -> economy
    saturation: bool = True              # 饱和效应: 干预边际递减
    noise_level: float = 0.05

class NonlinearCausalEngine:
    def __init__(self, cfg: NonlinearSEMConfig = None):
        self.cfg = cfg or NonlinearSEMConfig()
        self.state = {
            "economy": 0.5,
            "tension": 0.3,
            "escalation": 0.2,
            "intervention": 0.0,
            "deescalation": 0.0,
            "conflict": 0.0,
            "history": []
        }

    def _sigmoid(self, x, k=10, x0=0.5):
        return 1 / (1 + np.exp(-k * (x - x0)))

    def step(self, dt: float = 0.1):
        """非线性动力学一步演化"""
        s = self.state
        cfg = self.cfg

        # 经济基础方程（含反馈）
        econ_decay = -0.1 * s["economy"]
        conflict_impact = -0.3 * s["conflict"] if cfg.feedback_loops else 0
        econ_noise = np.random.normal(0, cfg.noise_level)
        s["economy"] = np.clip(s["economy"] + dt * (econ_decay + conflict_impact + econ_noise), 0, 1)

        # 张力方程（含交互项和阈值）
        tension_base = 1 - s["economy"]
        interaction = -0.2 * s["economy"] * s["tension"] if cfg.interaction_terms else 0
        threshold_boost = 0.3 * self._sigmoid(s["tension"] - s["deescalation"]) if cfg.threshold_effects else 0
        s["tension"] = np.clip(s["tension"] + dt * (tension_base + interaction + threshold_boost), 0, 1)

        # 升级方程
        s["escalation"] = np.clip(s["tension"] * 0.8 + np.random.normal(0, cfg.noise_level), 0, 1)

        # 干预方程（含饱和）
        if cfg.saturation:
            saturation_factor = max(0, 1 - s["intervention"])
            s["intervention"] = np.clip(s["intervention"] + dt * 0.1 * saturation_factor, 0, 1)

        # 降级方程
        s["deescalation"] = np.clip(
            s["intervention"] * 0.6 - s["escalation"] * 0.3 + np.random.normal(0, cfg.noise_level), 0, 1)

        # 冲突方程（最终输出）
        s["conflict"] = np.clip(s["escalation"] - s["deescalation"] + np.random.normal(0, cfg.noise_level), 0, 1)

        s["history"].append({k: float(v) for k, v in s.items() if k != "history"})

    def simulate(self, n_steps: int = 1000, intervention_schedule: List[float] = None):
        """完整仿真"""
        if intervention_schedule:
            for i in range(n_steps):
                if i < len(intervention_schedule):
                    self.state["intervention"] = intervention_schedule[i]
                self.step()
        else:
            for _ in range(n_steps):
                self.step()
        return self.state["history"]

    def policy_sweep(self, intervention_levels: List[float], n_steps: int = 500) -> Dict:
        """策略参数扫描"""
        results = {}
        for level in intervention_levels:
            self.state = {k: (0.5 if k == "economy" else 0.0) for k in self.state}
            self.state["history"] = []
            self.state["intervention"] = level
            hist = self.simulate(n_steps)
            final_conflict = hist[-1]["conflict"] if hist else 0
            avg_conflict = np.mean([h["conflict"] for h in hist]) if hist else 0
            results[level] = {
                "final_conflict": float(final_conflict),
                "avg_conflict": float(avg_conflict),
                "peak_conflict": float(max(h["conflict"] for h in hist)) if hist else 0,
            }
        return results

if __name__ == "__main__":
    engine = NonlinearCausalEngine()
    sweep = engine.policy_sweep([0.0, 0.2, 0.5, 0.8, 1.0], n_steps=1000)
    print(json.dumps(sweep, indent=2))
