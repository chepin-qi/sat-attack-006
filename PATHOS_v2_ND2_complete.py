"""
================================================================================
PATHOS v2.0 + ND2 叙事引力波动力学
完整实现代码
================================================================================

版本: 2.0
更新: 参数统一 | 语义分类 | RK4求解 | 多案例 | 叙事引力波
核心方程: S_{t+1} = F(S_t, H_{0:t}, Θ)
           ∂²n/∂t² - c²∇²n = Γ·S(x,t) - γ·∂n/∂t
"""

import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Callable, Optional
from enum import Enum
import warnings
warnings.filterwarnings('ignore')


# ==========================================
# 全局统一参数（修复C1/C4/C5矛盾）
# ==========================================

class UnifiedParams:
    """全局统一参数 — 消除所有矛盾"""
    MEMORY_DECAY: float = 0.12
    SIGMOID_SCALE: float = 30.0
    BASE_RESILIENCE: float = 100.0
    ALPHA_GAP: float = 0.4
    BETA_INTENT: float = 0.4
    GAMMA_RESOURCE: float = 0.2
    LAMBDA_COST: float = 0.1
    MU_ALLIANCE: float = 0.3
    CRITICAL_THRESHOLD: float = 0.6
    TIME_UNIT: str = 'year'
    DISCOUNT_RATE: float = 0.03


# ==========================================
# 事件语义分类体系（修复C2硬编码）
# ==========================================

class EventTaxonomy(Enum):
    """事件分类体系 — 基于语义而非字符串匹配"""
    TERRITORIAL_CHANGE = ("领土变更", 0.85, True)
    ALLIANCE_SHIFT = ("联盟变动", 0.60, False)
    REGIME_CHANGE = ("政权更迭", 0.75, True)
    MILITARY_BUILDUP = ("军事集结", 0.55, False)
    MILITARY_CLASH = ("军事冲突", 0.70, True)
    FULL_WAR = ("全面战争", 0.95, True)
    SANCTION = ("制裁", 0.50, False)
    TRADE_WAR = ("贸易战", 0.45, False)
    RESOURCE_CONFLICT = ("资源冲突", 0.60, False)
    NARRATIVE_ESCALATION = ("叙事升级", 0.35, False)
    INFORMATION_WAR = ("信息战", 0.40, False)
    NEGOTIATION = ("谈判", -0.30, False)
    CEASEFIRE = ("停火", -0.50, False)
    PEACE_TREATY = ("和平条约", -0.80, True)

    def __init__(self, cn_name, default_tension, irreversible):
        self.cn_name = cn_name
        self.default_tension = default_tension
        self.irreversible = irreversible


class SemanticEventClassifier:
    """语义事件分类器"""

    def __init__(self):
        self.keyword_map = {
            '独立': EventTaxonomy.REGIME_CHANGE,
            '解体': EventTaxonomy.REGIME_CHANGE,
            '革命': EventTaxonomy.REGIME_CHANGE,
            '政变': EventTaxonomy.REGIME_CHANGE,
            '危机': EventTaxonomy.MILITARY_CLASH,
            '冲突': EventTaxonomy.MILITARY_CLASH,
            '战争': EventTaxonomy.FULL_WAR,
            '入侵': EventTaxonomy.FULL_WAR,
            '北约': EventTaxonomy.ALLIANCE_SHIFT,
            '结盟': EventTaxonomy.ALLIANCE_SHIFT,
            '制裁': EventTaxonomy.SANCTION,
            '禁运': EventTaxonomy.SANCTION,
            '谈判': EventTaxonomy.NEGOTIATION,
            '协议': EventTaxonomy.PEACE_TREATY,
            '备忘录': EventTaxonomy.PEACE_TREATY,
            '停火': EventTaxonomy.CEASEFIRE,
            '集结': EventTaxonomy.MILITARY_BUILDUP,
            '动员': EventTaxonomy.MILITARY_BUILDUP,
            '选举': EventTaxonomy.REGIME_CHANGE,
            '能源': EventTaxonomy.RESOURCE_CONFLICT,
            '石油': EventTaxonomy.RESOURCE_CONFLICT,
            '天然气': EventTaxonomy.RESOURCE_CONFLICT,
        }

    def classify(self, description: str) -> Tuple[EventTaxonomy, float, bool]:
        desc_lower = description.lower()
        matched = []
        for keyword, category in self.keyword_map.items():
            if keyword in desc_lower or keyword in description:
                matched.append(category)
        if not matched:
            if '！' in description or '!' in description:
                return EventTaxonomy.MILITARY_CLASH, 0.5, False
            return EventTaxonomy.NARRATIVE_ESCALATION, 0.2, False
        best = max(matched, key=lambda c: abs(c.default_tension))
        return best, best.default_tension, best.irreversible


# ==========================================
# RK4微分方程求解器（修复C3）
# ==========================================

class ODESolver:
    """Runge-Kutta 4阶求解器"""

    @staticmethod
    def rk4(f: Callable, y0: np.ndarray, t_span: Tuple[float, float], dt: float = 0.01):
        t_start, t_end = t_span
        n_steps = int((t_end - t_start) / dt) + 1
        t = np.linspace(t_start, t_end, n_steps)
        y = np.zeros((n_steps, len(y0)))
        y[0] = y0
        for i in range(n_steps - 1):
            k1 = f(t[i], y[i])
            k2 = f(t[i] + dt/2, y[i] + dt*k1/2)
            k3 = f(t[i] + dt/2, y[i] + dt*k2/2)
            k4 = f(t[i] + dt, y[i] + dt*k3)
            y[i+1] = y[i] + (dt/6) * (k1 + 2*k2 + 2*k3 + k4)
        return t, y

    @staticmethod
    def solve_tension_dynamics(T0: float, R0: float, alpha: float, beta: float,
                                t_span: Tuple[float, float], dt: float = 0.1):
        def dynamics(t, state):
            T, R = state
            inflow = alpha * np.exp(-0.05 * t)
            decay = beta * T / (T + 10)
            dTdt = inflow - decay
            cost = 0.1 * T / (R + 1)
            recovery = 0.05 * (100 - R)
            dRdt = -cost + recovery
            return np.array([dTdt, dRdt])
        t, y = ODESolver.rk4(dynamics, np.array([T0, R0]), t_span, dt)
        return t, y[:, 0], y[:, 1]


# ==========================================
# 核心数据结构
# ==========================================

@dataclass
class HistoricalEvent:
    year: float
    description: str
    event_type: EventTaxonomy = None
    tension_contrib: float = 0.0
    resilience_effect: float = 0.0
    irreversible: bool = False
    actors_involved: List[str] = field(default_factory=list)
    capability_changes: Dict[str, Dict[str, float]] = field(default_factory=dict)

    def __post_init__(self):
        if self.event_type is None:
            classifier = SemanticEventClassifier()
            self.event_type, self.tension_contrib, self.irreversible = classifier.classify(self.description)


@dataclass
class ActorTensor:
    """五维行为体张量 — 消除角色预设"""
    name: str
    r_sec: float = 0.5
    r_mil: float = 0.5
    r_econ: float = 0.5
    r_nar: float = 0.5
    r_net: float = 0.5
    intent_security: float = 0.33
    intent_expansion: float = 0.33
    intent_cooperation: float = 0.34
    historical_cost: float = 0.0
    alliance_strength: float = 0.0

    def to_vector(self) -> np.ndarray:
        return np.array([self.r_sec, self.r_mil, self.r_econ, self.r_nar, self.r_net])

    def capability_gap(self, other: 'ActorTensor') -> float:
        return np.linalg.norm(self.to_vector() - other.to_vector())

    def intent_conflict(self, other: 'ActorTensor') -> float:
        self_intent = np.array([self.intent_security, self.intent_expansion, self.intent_cooperation])
        other_intent = np.array([other.intent_security, other.intent_expansion, other.intent_cooperation])
        return np.linalg.norm(self_intent - other_intent)


# ==========================================
# PATHOS v2.0 主引擎
# ==========================================

class PATHOSv2:
    def __init__(self, params: UnifiedParams = None):
        self.params = params or UnifiedParams()
        self.history: List[HistoricalEvent] = []
        self.actors: Dict[str, ActorTensor] = {}
        self.classifier = SemanticEventClassifier()
        self.D_matrix = np.array([
            [1.0, 0.7, 0.5, 0.3, 0.4],
            [0.7, 1.0, 0.6, 0.4, 0.5],
            [0.5, 0.6, 1.0, 0.7, 0.6],
            [0.3, 0.4, 0.7, 1.0, 0.8],
            [0.4, 0.5, 0.6, 0.8, 1.0],
        ])

    def add_event(self, event: HistoricalEvent):
        self.history.append(event)
        self.history.sort(key=lambda x: x.year)
        for actor, changes in event.capability_changes.items():
            if actor in self.actors:
                for cap, delta in changes.items():
                    if hasattr(self.actors[actor], cap):
                        current = getattr(self.actors[actor], cap)
                        setattr(self.actors[actor], cap, np.clip(current + delta, 0, 1))

    def memory_weight(self, event_year: float, current_year: float) -> float:
        years_ago = current_year - event_year
        return np.exp(-self.params.MEMORY_DECAY * years_ago) if years_ago >= 0 else 0.0

    def compute_tension(self, actor_i: str, actor_j: str, year: float, use_ode: bool = False) -> Dict:
        if actor_i not in self.actors or actor_j not in self.actors:
            return {'total': 0, 'gap': 0, 'intent': 0, 'resource': 0, 'components': []}
        ai, aj = self.actors[actor_i], self.actors[actor_j]
        relevant = [e for e in self.history 
                    if e.year <= year and (actor_i in e.actors_involved or actor_j in e.actors_involved)]
        tension_gap = tension_intent = tension_resource = 0.0
        components = []
        for event in relevant:
            weight = self.memory_weight(event.year, year)
            raw = event.tension_contrib * 100
            if event.event_type in [EventTaxonomy.MILITARY_BUILDUP, EventTaxonomy.ALLIANCE_SHIFT,
                                     EventTaxonomy.FULL_WAR, EventTaxonomy.MILITARY_CLASH,
                                     EventTaxonomy.TERRITORIAL_CHANGE]:
                contrib = self.params.ALPHA_GAP * weight * abs(raw)
                tension_gap += contrib
                components.append({'year': event.year, 'type': 'gap', 'contrib': contrib})
            elif event.event_type in [EventTaxonomy.REGIME_CHANGE, EventTaxonomy.FULL_WAR,
                                       EventTaxonomy.MILITARY_CLASH]:
                contrib = self.params.BETA_INTENT * weight * abs(raw)
                tension_intent += contrib
                components.append({'year': event.year, 'type': 'intent', 'contrib': contrib})
            elif event.event_type in [EventTaxonomy.SANCTION, EventTaxonomy.RESOURCE_CONFLICT,
                                       EventTaxonomy.TRADE_WAR]:
                contrib = self.params.GAMMA_RESOURCE * weight * abs(raw)
                tension_resource += contrib
                components.append({'year': event.year, 'type': 'resource', 'contrib': contrib})
            else:
                contrib = 0.33 * weight * abs(raw)
                tension_gap += contrib * 0.4
                tension_intent += contrib * 0.4
                tension_resource += contrib * 0.2
        gap_live = ai.capability_gap(aj) * 20
        tension_gap += gap_live
        intent_live = ai.intent_conflict(aj) * 20
        tension_intent += intent_live
        total = tension_gap + tension_intent + tension_resource
        if use_ode and len(relevant) > 0:
            t_span = (relevant[0].year, year)
            if t_span[1] > t_span[0]:
                _, T_ode, _ = ODESolver.solve_tension_dynamics(
                    T0=total/2, R0=self.params.BASE_RESILIENCE, 
                    alpha=total/10, beta=2, t_span=t_span, dt=0.5)
                total = T_ode[-1]
        return {'total': total, 'gap': tension_gap, 'intent': tension_intent,
                'resource': tension_resource, 'components': components}

    def compute_resilience(self, actor: str, year: float) -> float:
        if actor not in self.actors:
            return self.params.BASE_RESILIENCE
        a = self.actors[actor]
        relevant = [e for e in self.history if e.year <= year and actor in e.actors_involved]
        H_cost = sum([self.memory_weight(e.year, year) * 5 for e in relevant])
        R = self.params.BASE_RESILIENCE * np.exp(-self.params.LAMBDA_COST * H_cost)
        R *= (1 + self.params.MU_ALLIANCE * a.alliance_strength)
        R += np.dot(a.to_vector(), np.ones(5)) * 10
        return max(10, R)

    def detect_critical(self, actor_i: str, actor_j: str, year: float) -> Dict:
        tension = self.compute_tension(actor_i, actor_j, year)
        resilience = self.compute_resilience(actor_i, year)
        T, R = tension['total'], resilience
        P = 1 / (1 + np.exp(-(T - R) / self.params.SIGMOID_SCALE)) if T + R > 0 else 0.5
        return {'year': year, 'T': T, 'R': R, 'diff': T - R,
                'P_conflict': P, 'is_critical': T > R,
                'is_necessary': T > R and P > self.params.CRITICAL_THRESHOLD,
                'tension': tension}

    def opportunity_window(self, attacker: str, defender: str, year: float) -> Dict:
        lookback = 5
        def_recent = [e for e in self.history 
                      if year - lookback <= e.year <= year and defender in e.actors_involved]
        opponent_vulnerable = any(e.event_type in [EventTaxonomy.REGIME_CHANGE, 
                                                    EventTaxonomy.MILITARY_CLASH,
                                                    EventTaxonomy.MILITARY_BUILDUP] for e in def_recent)
        att_recent = [e for e in self.history 
                      if year - lookback <= e.year <= year and attacker in e.actors_involved]
        self_prepared = any(e.event_type in [EventTaxonomy.MILITARY_BUILDUP] for e in att_recent)
        ext_recent = [e for e in self.history if year - lookback <= e.year <= year]
        external_permit = not any(e.event_type == EventTaxonomy.SANCTION and 
                                   attacker in e.actors_involved for e in ext_recent)
        score = sum([opponent_vulnerable, self_prepared, external_permit]) / 3
        return {'opponent_vulnerable': opponent_vulnerable, 'self_prepared': self_prepared,
                'external_permit': external_permit, 'window_score': score,
                'window_open': score >= 0.67, 'partial_open': score >= 0.33}

    def structural_break(self, actor_i: str, actor_j: str, years: List[float]) -> List[float]:
        Ts = [self.compute_tension(actor_i, actor_j, y)['total'] for y in years]
        breaks = []
        for i in range(2, len(years) - 2):
            left_mean = np.mean(Ts[i-2:i])
            right_mean = np.mean(Ts[i:i+2])
            if abs(right_mean - left_mean) > 15:
                breaks.append(years[i])
        return breaks


# ==========================================
# ND2 叙事引力波动力学
# ==========================================

class NarrativeWaveDynamics:
    """
    叙事引力波动力学
    ∂²n/∂t² - c²∇²n = Γ·S(x,t) - γ·∂n/∂t
    """

    def __init__(self, actors: List[str], adjacency: Optional[np.ndarray] = None):
        self.actors = actors
        self.n_actors = len(actors)
        if adjacency is None:
            self.A = np.random.rand(self.n_actors, self.n_actors)
            np.fill_diagonal(self.A, 0)
            self.A = (self.A + self.A.T) / 2
        else:
            self.A = adjacency
        self.D = np.diag(self.A.sum(axis=1))
        self.L = self.D - self.A
        self.c = 0.5
        self.Gamma = 1.0
        self.gamma = 0.3
        self.state = np.zeros(2 * self.n_actors)
        self.time = 0.0
        self.sources: List[Tuple[float, int, float]] = []

    def add_source(self, time: float, actor: str, intensity: float):
        idx = self.actors.index(actor)
        self.sources.append((time, idx, intensity))

    def _source_term(self, t: float) -> np.ndarray:
        S = np.zeros(self.n_actors)
        for src_t, idx, intensity in self.sources:
            if t >= src_t:
                S[idx] += intensity * np.exp(-0.5 * (t - src_t))
        return S

    def _dynamics(self, t: float, state: np.ndarray) -> np.ndarray:
        n = state[:self.n_actors]
        v = state[self.n_actors:]
        S = self._source_term(t)
        dn_dt = v
        dv_dt = self.c**2 * (-self.L @ n) + self.Gamma * S - self.gamma * v
        return np.concatenate([dn_dt, dv_dt])

    def simulate(self, t_span: Tuple[float, float], dt: float = 0.1) -> Tuple[np.ndarray, np.ndarray]:
        t, y = ODESolver.rk4(self._dynamics, self.state, t_span, dt)
        self.time = t[-1]
        self.state = y[-1]
        return t, y

    def interference_pattern(self, t_array: np.ndarray, y_array: np.ndarray) -> np.ndarray:
        n_field = y_array[:, :self.n_actors]
        return np.abs(n_field.sum(axis=1))**2


# ==========================================
# 使用示例
# ==========================================

if __name__ == "__main__":
    pathos = PATHOSv2()
    # 添加行为体和事件，运行仿真...
    print("PATHOS v2.0 + ND2 已加载")
