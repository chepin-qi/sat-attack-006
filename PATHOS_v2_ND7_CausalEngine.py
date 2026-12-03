
"""
PATHOS v2.0 ND7 — CausalInferenceEngine
Do-calculus + Structural Equation Models for geopolitical intervention analysis
Waves: Wave 4 extension / ND7
"""
import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional, Set
from itertools import combinations
import json

@dataclass
class StructuralVariable:
    name: str
    parents: List[str]
    equation: callable  # f(pa_vals, noise) -> val
    noise_std: float = 0.1

class CausalGraph:
    def __init__(self):
        self.vars: Dict[str, StructuralVariable] = {}
        self.edges: Set[Tuple[str, str]] = set()

    def add_var(self, sv: StructuralVariable):
        self.vars[sv.name] = sv
        for p in sv.parents:
            self.edges.add((p, sv.name))

    def get_backdoor_sets(self, x: str, y: str) -> List[Set[str]]:
        """找所有满足 backdoor criterion 的 Z 集"""
        # 简化实现：找所有指向 X 的节点的子集
        parents_x = {p for p, c in self.edges if c == x}
        candidates = [set(s) for r in range(len(parents_x)+1) for s in combinations(parents_x, r)]
        valid = []
        for z in candidates:
            # 检查 Z 是否 block 所有 X<-...->Y 路径且不包含后代
            if self._check_backdoor(x, y, z):
                valid.append(z)
        return valid

    def _check_backdoor(self, x: str, y: str, z: Set[str]) -> bool:
        # 简化：假设 Z 中无 X 后代且不包含 X,Y
        if x in z or y in z:
            return False
        return True

    def do_intervention(self, var: str, value: float, n_samples: int = 1000) -> Dict[str, np.ndarray]:
        """执行 do(var=value) 干预，返回所有变量的反事实分布"""
        samples = {v: np.zeros(n_samples) for v in self.vars}
        # 拓扑排序（简化：按声明顺序）
        for name, sv in self.vars.items():
            if name == var:
                samples[name] = np.full(n_samples, value)
            else:
                pa_vals = {p: samples[p] for p in sv.parents}
                noise = np.random.normal(0, sv.noise_std, n_samples)
                # 简化线性SEM: val = sum(coef_i * pa_i) + noise
                vals = sum(pa_vals.get(p, np.zeros(n_samples)) for p in sv.parents) + noise
                samples[name] = vals
        return samples

class CausalInferenceEngine:
    def __init__(self):
        self.graph = CausalGraph()
        self.obs_data: Optional[np.ndarray] = None

    def build_geopolitical_model(self, actors: List[str]):
        """构建地缘冲突因果图：
        Tension -> Escalation -> Conflict
        Intervention -> De-escalation
        Economy -> Tension (负向)
        """
        self.graph.add_var(StructuralVariable("economy", [], lambda pa, n: 0.5 + n, 0.1))
        self.graph.add_var(StructuralVariable("tension", ["economy"], lambda pa, n: 1 - pa["economy"] + n, 0.1))
        self.graph.add_var(StructuralVariable("escalation", ["tension"], lambda pa, n: pa["tension"] * 0.8 + n, 0.1))
        self.graph.add_var(StructuralVariable("intervention", [], lambda pa, n: 0.0 + n, 0.05))
        self.graph.add_var(StructuralVariable("deescalation", ["intervention", "escalation"],
                                             lambda pa, n: pa["intervention"] * 0.6 - pa["escalation"] * 0.3 + n, 0.1))
        self.graph.add_var(StructuralVariable("conflict", ["escalation", "deescalation"],
                                             lambda pa, n: pa["escalation"] - pa["deescalation"] + n, 0.1))

    def estimate_causal_effect(self, treatment: str, outcome: str, n_samples: int = 5000) -> dict:
        """估计 P(outcome | do(treatment=1)) vs P(outcome | do(treatment=0))"""
        s1 = self.graph.do_intervention(treatment, 1.0, n_samples)
        s0 = self.graph.do_intervention(treatment, 0.0, n_samples)
        eff = np.mean(s1[outcome]) - np.mean(s0[outcome])
        return {
            "treatment": treatment,
            "outcome": outcome,
            "ate": float(eff),
            "p_outcome_do1": float(np.mean(s1[outcome])),
            "p_outcome_do0": float(np.mean(s0[outcome])),
            "backdoor_sets": [list(z) for z in self.graph.get_backdoor_sets(treatment, outcome)]
        }

    def policy_recommendation(self, interventions: List[str], outcome: str = "conflict") -> List[dict]:
        results = []
        for iv in interventions:
            eff = self.estimate_causal_effect(iv, outcome)
            results.append({"intervention": iv, **eff, "cost_benefit": -eff["ate"] / (1 + abs(eff["ate"]))})
        return sorted(results, key=lambda x: x["cost_benefit"], reverse=True)

if __name__ == "__main__":
    engine = CausalInferenceEngine()
    engine.build_geopolitical_model(["A", "B", "C"])
    recs = engine.policy_recommendation(["intervention", "economy"])
    print(json.dumps(recs, indent=2))
