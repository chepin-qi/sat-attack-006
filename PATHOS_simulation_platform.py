"""
================================================================================
PATHOS: 路径依赖历史涌现仿真平台
完整实现代码 v1.0
================================================================================

作者: AI Assistant
日期: 2024
功能: 不依赖马尔可夫假设、涌现历史必然性、解释"为何冲突/为何此时"

核心方程: S_{{t+1}} = F(S_t, H_{{0:t}}, Θ)
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional
from collections import defaultdict
import warnings
warnings.filterwarnings('ignore')

# ==========================================
# 核心数据结构
# ==========================================

@dataclass
class HistoricalEvent:
    """历史事件"""
    year: float  # 时间（可小数表示年内）
    event_type: str  # 事件类型
    description: str  # 事件描述
    tension_contrib: float = 0.0  # 对结构性张力的贡献
    resilience_effect: float = 0.0  # 对韧性的影响
    irreversible: bool = False  # 是否不可逆
    actors_involved: List[str] = field(default_factory=list)  # 涉及的行为体
    capability_changes: Dict[str, Dict[str, float]] = field(default_factory=dict)

@dataclass  
class ActorState:
    """行为体状态"""
    name: str
    military: float = 50.0  # 军事能力 m
    economic: float = 50.0  # 经济能力 e
    narrative: float = 0.5  # 叙事影响力 n
    network: float = 0.5  # 网络连通性 c
    geography: float = 0.5  # 地理约束 g
    intent_security: float = 0.33
    intent_expansion: float = 0.33
    intent_cooperation: float = 0.34
    historical_cost: float = 0.0
    alliance_strength: float = 0.0


# ==========================================
# PATHOS核心仿真引擎
# ==========================================

class PATHOSEngine:
    """PATHOS仿真引擎 - 路径依赖历史涌现"""

    def __init__(self, memory_decay: float = 0.12, base_resilience: float = 100.0):
        """
        初始化PATHOS引擎

        Args:
            memory_decay: 记忆衰减系数 λ (默认0.12，半衰期约6年)
            base_resilience: 基础韧性阈值
        """
        self.history: List[HistoricalEvent] = []
        self.actors: Dict[str, ActorState] = {}
        self.current_year: float = 1991.0
        self.memory_decay = memory_decay
        self.base_resilience = base_resilience

        # 仿真参数
        self.params = {
            'alpha_gap': 0.4,  # 能力差距权重
            'beta_intent': 0.4,  # 意图冲突权重
            'gamma_resource': 0.2,  # 资源竞争权重
            'lambda_cost': 0.1,  # 成本衰减系数
            'mu_alliance': 0.3,  # 盟友增益系数
            'critical_threshold': 0.6,  # 历史必然性阈值
        }

        self.trajectory: List[Dict] = []

    def add_event(self, event: HistoricalEvent):
        """添加历史事件到路径"""
        self.history.append(event)
        self.history.sort(key=lambda x: x.year)

        # 更新行为体能力
        for actor, changes in event.capability_changes.items():
            if actor in self.actors:
                for cap, delta in changes.items():
                    current = getattr(self.actors[actor], cap, 50.0)
                    setattr(self.actors[actor], cap, max(0, current + delta))

    def compute_memory_weight(self, event_year: float, current_year: float) -> float:
        """
        计算历史事件的记忆权重（指数衰减）

        Memory_Weight(τ, t) = exp(-λ · (t - τ))
        """
        years_ago = current_year - event_year
        if years_ago < 0:
            return 0.0
        return np.exp(-self.memory_decay * years_ago)

    def compute_tension(self, actor_i: str, actor_j: str, year: float) -> Dict:
        """
        计算结构性张力 T(t)

        T(t) = ∫_0^t [α·Gap + β·|ΔI| + γ·Compete] ds
        """
        if actor_i not in self.actors or actor_j not in self.actors:
            return {'total': 0, 'gap': 0, 'intent': 0, 'resource': 0, 'contributions': []}

        relevant_events = [
            e for e in self.history 
            if e.year <= year and (actor_i in e.actors_involved or actor_j in e.actors_involved)
        ]

        tension_gap = 0.0
        tension_intent = 0.0
        tension_resource = 0.0
        detailed_contributions = []

        for event in relevant_events:
            weight = self.compute_memory_weight(event.year, year)

            # 能力差距贡献
            if 'NATO' in event.description or 'military' in event.event_type:
                contrib = self.params['alpha_gap'] * weight * abs(event.tension_contrib)
                tension_gap += contrib
                if event.tension_contrib != 0:
                    detailed_contributions.append({
                        'year': event.year, 'desc': event.description,
                        'type': 'gap', 'raw': event.tension_contrib,
                        'weight': weight, 'contrib': contrib
                    })

            # 意图冲突贡献
            if 'crisis' in event.event_type or 'conflict' in event.event_type:
                contrib = self.params['beta_intent'] * weight * abs(event.tension_contrib)
                tension_intent += contrib
                if event.tension_contrib != 0:
                    detailed_contributions.append({
                        'year': event.year, 'desc': event.description,
                        'type': 'intent', 'raw': event.tension_contrib,
                        'weight': weight, 'contrib': contrib
                    })

            # 资源竞争贡献
            if 'gas' in event.description or 'economic' in event.event_type:
                contrib = self.params['gamma_resource'] * weight * abs(event.tension_contrib)
                tension_resource += contrib

        total_tension = tension_gap + tension_intent + tension_resource

        return {
            'total': total_tension, 'gap': tension_gap,
            'intent': tension_intent, 'resource': tension_resource,
            'contributions': detailed_contributions
        }

    def compute_resilience(self, actor: str, year: float) -> float:
        """
        计算系统韧性阈值 R(t)

        R(t) = R_0 · exp(-λ·H_cost) · (1 + μ·Alliance)
        """
        if actor not in self.actors:
            return self.base_resilience

        a = self.actors[actor]

        # 历史累积成本
        relevant_events = [e for e in self.history if e.year <= year and actor in e.actors_involved]
        H_cost = sum([self.compute_memory_weight(e.year, year) * 5 for e in relevant_events])

        # 基础韧性
        R = self.base_resilience * np.exp(-self.params['lambda_cost'] * H_cost)

        # 盟友增益
        R *= (1 + self.params['mu_alliance'] * a.alliance_strength)

        return max(10, R)

    def detect_critical_point(self, actor_i: str, actor_j: str, year: float) -> Dict:
        """
        检测临界点 - 历史必然性涌现

        当 T(t) > R(t) 时，冲突成为历史必然
        P(冲突|H_{{0:t}}) = σ((T - R) / (T + R))
        """
        tension = self.compute_tension(actor_i, actor_j, year)
        resilience = self.compute_resilience(actor_i, year)

        T, R = tension['total'], resilience

        # 冲突概率（sigmoid）
        if T + R > 0:
            P_conflict = 1 / (1 + np.exp(-(T - R) / 30))
        else:
            P_conflict = 0.5

        return {
            'year': year, 'T': T, 'R': R, 'diff': T - R,
            'P_conflict': P_conflict,
            'is_critical': T > R,
            'is_historically_necessary': T > R and P_conflict > self.params['critical_threshold'],
            'tension_components': tension
        }

    def check_opportunity_window(self, attacker: str, defender: str, year: float, 
                                  lookback: int = 5) -> Dict:
        """
        检测机会窗口 - "为何此时"

        Window(t) = Vulnerable(对手) ∧ Ready(自身) ∧ Permit(外部)
        """
        # 对手脆弱期
        recent_events = [
            e for e in self.history 
            if year - lookback <= e.year <= year and defender in e.actors_involved
        ]
        opponent_vulnerable = any(
            'crisis' in e.event_type or 'weak' in e.description.lower() 
            for e in recent_events
        )

        # 自身准备完成期
        self_events = [
            e for e in self.history 
            if year - lookback <= e.year <= year and attacker in e.actors_involved
        ]
        self_prepared = any(
            'buildup' in e.event_type or 'mobilize' in e.event_type
            for e in self_events
        )

        # 外部许可期
        external_events = [e for e in self.history if year - lookback <= e.year <= year]
        external_permit = not any(
            'sanction' in e.event_type and attacker in e.actors_involved
            for e in external_events
        )

        return {
            'opponent_vulnerable': opponent_vulnerable,
            'self_prepared': self_prepared,
            'external_permit': external_permit,
            'window_open': opponent_vulnerable and self_prepared and external_permit,
            'partial_open': (opponent_vulnerable or self_prepared) and external_permit,
            'recent_events': recent_events
        }

    def simulate_trajectory(self, start_year: float, end_year: float, step: float = 0.5) -> pd.DataFrame:
        """仿真演化轨迹"""
        trajectory = []

        for year in np.arange(start_year, end_year + step, step):
            actor_pairs = []
            for ai in self.actors:
                for aj in self.actors:
                    if ai != aj:
                        critical = self.detect_critical_point(ai, aj, year)
                        actor_pairs.append({
                            'year': year, 'pair': f"{ai}-{aj}", **critical
                        })

            if actor_pairs:
                max_pair = max(actor_pairs, key=lambda x: x['T'])
                trajectory.append(max_pair)

        self.trajectory = trajectory
        return pd.DataFrame(trajectory)


# ==========================================
# 使用示例：俄乌冲突仿真
# ==========================================

def run_russia_ukraine_simulation():
    """运行俄乌冲突仿真"""

    # 创建引擎
    pathos = PATHOSEngine(memory_decay=0.12, base_resilience=100.0)

    # 初始化行为体
    pathos.actors = {
        'Russia': ActorState(name='Russia', military=80, economic=70, 
                            narrative=0.6, network=0.5, intent_expansion=0.6),
        'Ukraine': ActorState(name='Ukraine', military=30, economic=40,
                             narrative=0.45, network=0.35, intent_security=0.7),
        'USA': ActorState(name='USA', military=100, economic=100,
                         narrative=0.8, network=0.7, alliance_strength=0.8),
        'EU': ActorState(name='EU', military=50, economic=90,
                        narrative=0.7, network=0.6, alliance_strength=0.7),
        'China': ActorState(name='China', military=60, economic=85,
                           narrative=0.5, network=0.55, alliance_strength=0.4),
    }

    # 加载历史事件（简化版）
    events = [
        HistoricalEvent(1991, 'independence', '苏联解体，乌克兰独立', 5, 0, True, ['Russia', 'Ukraine']),
        HistoricalEvent(1994.5, 'agreement', '布达佩斯备忘录', 10, 5, True, ['Russia', 'Ukraine', 'USA']),
        HistoricalEvent(2004, 'crisis', '橙色革命', 15, -3, True, ['Russia', 'Ukraine']),
        HistoricalEvent(2008.5, 'NATO', '北约峰会承诺入约', 20, -5, True, ['Russia', 'Ukraine', 'USA']),
        HistoricalEvent(2014, 'crisis', '克里米亚危机', 25, -10, True, ['Russia', 'Ukraine']),
        HistoricalEvent(2014.5, 'conflict', '乌东冲突爆发', 20, -8, True, ['Russia', 'Ukraine']),
        HistoricalEvent(2015, 'agreement', '明斯克协议', -15, 5, False, ['Russia', 'Ukraine', 'EU']),
        HistoricalEvent(2019.5, 'election', '泽连斯基当选', 15, -3, False, ['Ukraine']),
        HistoricalEvent(2021.5, 'mobilize', '俄边境集结', 20, -5, False, ['Russia', 'Ukraine']),
        HistoricalEvent(2022, 'conflict', '全面战争爆发', 30, -15, True, ['Russia', 'Ukraine']),
        HistoricalEvent(2022.5, 'sanction', '西方制裁', 5, -10, False, ['Russia', 'USA', 'EU']),
        HistoricalEvent(2024, 'current', '冲突持续', 5, -3, False, ['Russia', 'Ukraine', 'EU']),
    ]

    for e in events:
        pathos.add_event(e)

    # 分析关键年份
    print("="*80)
    print("PATHOS仿真结果：俄乌冲突")
    print("="*80)

    for year in [2008, 2014, 2022, 2024]:
        result = pathos.detect_critical_point('Russia', 'Ukraine', year)
        print(f"\n{year}年: T={result['T']:.1f}, R={result['R']:.1f}, "
              f"P={result['P_conflict']:.1%}, 临界={'✓' if result['is_critical'] else '✗'}")

    return pathos


if __name__ == "__main__":
    pathos = run_russia_ukraine_simulation()
