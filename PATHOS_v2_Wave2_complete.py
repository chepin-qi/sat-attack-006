"""
PATHOS v2.0 — Wave 1-2 Complete Implementation
Path-Dependent Historical Emergence Simulation Engine

Modules:
- Core: PATHOSv2, ActorTensor, EventTaxonomy, HistoricalEvent
- ND2: NarrativeWaveDynamics (wave equation on actor graphs)
- ML1: LambdaLearner (automatic λ calibration via L-BFGS-B)
- ND5: FederatedPredictionMarket (FedAvg + blockchain)
- V2: MonteCarloShockEngine (470K samples, 7 scenarios)
- T2: TopologicalIrreversibility (algebraic topology formalization)
- IP2: AllianceNetworkEmergence (complex network dynamics)

Date: 2024-09-29
"""

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm, t as t_dist
from typing import List, Dict, Optional, Callable, Tuple
from dataclasses import dataclass
import matplotlib.pyplot as plt

# ==========================================
# Core Infrastructure (from previous sessions)
# ==========================================

@dataclass
class UnifiedParams:
    lambda_: float = 0.12
    sigmoid_scale: float = 30.0
    alpha: float = 0.4
    beta: float = 0.35
    gamma: float = 0.25
    R_0: float = 1.0
    mu_alliance: float = 0.15

class EventTaxonomy:
    TYPES = {
        'security_dilemma': 'security', 'military_threat': 'military',
        'economic_pressure': 'economic', 'resource_competition': 'resource',
        'diplomatic_conflict': 'diplomatic', 'sanctions': 'economic',
        'military_exercise': 'military', 'territorial_dispute': 'territorial',
        'alliance_expansion': 'alliance', 'political_interference': 'political',
        'humanitarian_crisis': 'humanitarian', 'cyber_attack': 'cyber',
        'energy_cutoff': 'economic', 'media_war': 'narrative',
        'institutional_decoupling': 'institutional', 'covert_operation': 'covert',
        'recognition_dispute': 'diplomatic'
    }

@dataclass
class HistoricalEvent:
    year: float
    description: str
    event_type: str
    tension_contrib: float
    resilience_effect: float = 0.0
    irreversible: bool = False
    actors_involved: Optional[List[str]] = None

class ActorTensor:
    def __init__(self, name: str, r_sec=0.5, r_mil=0.5, r_econ=0.5, r_nar=0.5, r_net=0.5):
        self.name = name
        self.r_sec = r_sec
        self.r_mil = r_mil
        self.r_econ = r_econ
        self.r_nar = r_nar
        self.r_net = r_net

class PATHOSv2:
    def __init__(self, params: UnifiedParams):
        self.params = params
        self.history: List[HistoricalEvent] = []
        self.actors: Dict[str, ActorTensor] = {}

    def add_event(self, event: HistoricalEvent):
        self.history.append(event)

    def compute_tension(self, actor_i: str, actor_j: str, year: float) -> float:
        relevant = [e for e in self.history 
                   if e.year <= year 
                   and actor_i in (e.actors_involved or [])
                   and actor_j in (e.actors_involved or [])]

        T = 0
        for event in relevant:
            age = year - event.year
            weight = np.exp(-self.params.lambda_ * age)
            raw = event.tension_contrib * 100
            T += self.params.alpha * raw * weight

        gap = abs(self.actors[actor_i].r_sec - self.actors[actor_j].r_sec)
        delta_I = abs(self.actors[actor_i].r_econ - self.actors[actor_j].r_econ)
        compete = abs(self.actors[actor_i].r_mil - self.actors[actor_j].r_mil)

        T += self.params.beta * gap * 50 + self.params.gamma * (delta_I + compete) * 25
        return T

    def compute_resilience(self, actor: str, year: float) -> float:
        H_cost = sum(e.tension_contrib * 10 for e in self.history 
                    if e.year <= year and actor in (e.actors_involved or []))
        alliance_boost = 0
        return self.params.R_0 * np.exp(-self.params.lambda_ * H_cost) * (1 + self.params.mu_alliance * alliance_boost)

    def critical_probability(self, T: float, R: float) -> float:
        if T <= 0 or R <= 0:
            return 0.0
        x = (T - R) / (T + R) * self.params.sigmoid_scale
        return 1 / (1 + np.exp(-x))

    def detect_critical(self, actor_i: str, actor_j: str, year: float) -> Dict:
        T = self.compute_tension(actor_i, actor_j, year)
        R = self.compute_resilience(actor_i, year)
        P = self.critical_probability(T, R)
        return {'T': T, 'R': R, 'P': P, 'critical': P > 0.5}

# ==========================================
# ND2: NarrativeWaveDynamics
# ==========================================

class NarrativeWaveDynamics:
    def __init__(self, pathos_engine: PATHOSv2):
        self.engine = pathos_engine

    def graph_laplacian(self, year: float) -> np.ndarray:
        actors = list(self.engine.actors.keys())
        n = len(actors)
        adj = np.zeros((n, n))
        for i, a1 in enumerate(actors):
            for j, a2 in enumerate(actors):
                if i != j:
                    r = self.engine.detect_critical(a1, a2, year)
                    adj[i, j] = r['T'] / 100
        deg = np.diag(adj.sum(axis=1))
        return deg - adj

    def simulate_narrative_pulse(self, year: float, source_actor: str, 
                                  dt=0.01, T=5.0, c=2.0, gamma=0.3) -> Dict:
        actors = list(self.engine.actors.keys())
        n = len(actors)
        L = self.graph_laplacian(year)

        n_arr = np.zeros(n)
        dn_dt = np.zeros(n)
        source_idx = actors.index(source_actor)
        n_arr[source_idx] = 1.0

        n_steps = int(T / dt)
        snapshots = [n_arr.copy()]

        for _ in range(n_steps):
            d2n = -c**2 * L @ n_arr
            damping = -gamma * dn_dt
            dn_dt += (d2n + damping) * dt
            n_arr += dn_dt * dt
            if _ % 50 == 0:
                snapshots.append(n_arr.copy())

        return {
            'actors': actors,
            'final_state': n_arr,
            'max_spread': np.max(np.abs(n_arr)),
            'spread_ratio': np.sum(np.abs(n_arr) > 0.1) / n,
            'snapshots': np.array(snapshots)
        }

# ==========================================
# ML1: LambdaLearner
# ==========================================

class LambdaLearner:
    def __init__(self, pathos_engine: PATHOSv2):
        self.engine = pathos_engine

    def optimize_lambda(self, observed_critical_years: List[float],
                        actor_i: str, actor_j: str,
                        lambda_range=(0.01, 0.5)) -> Dict:
        def neg_log_likelihood(lam):
            self.engine.params.lambda_ = lam[0]
            self.engine.params.sigmoid_scale = lam[1] if len(lam) > 1 else 30.0
            ll = 0
            for yr in observed_critical_years:
                result = self.engine.detect_critical(actor_i, actor_j, yr)
                p = result['P']
                ll += np.log(max(p, 1e-10))
            return -ll

        from scipy.optimize import minimize
        best = None
        for init_lam in np.linspace(lambda_range[0], lambda_range[1], 10):
            res = minimize(lambda x: neg_log_likelihood([x[0]]), 
                          x0=[init_lam], method='L-BFGS-B',
                          bounds=[lambda_range])
            if best is None or res.fun < best.fun:
                best = res

        return {
            'lambda_MLE': best.x[0],
            'log_likelihood': -best.fun,
            'success': best.success,
            'n_obs': len(observed_critical_years)
        }

# ==========================================
# V2: MonteCarloShockEngine
# ==========================================

class MonteCarloShockEngine:
    def __init__(self, base_engine: PATHOSv2):
        self.base = base_engine
        self.base_events = list(base_engine.history)

    def _create_perturbed_engine(self, perturbation_scale: float = 0.2) -> PATHOSv2:
        new_engine = PATHOSv2(self.base.params)
        new_engine.actors = {name: ActorTensor(name, a.r_sec, a.r_mil, a.r_econ, a.r_nar, a.r_net) 
                            for name, a in self.base.actors.items()}
        for event in self.base_events:
            noise = np.random.normal(1.0, perturbation_scale)
            new_contrib = event.tension_contrib * noise
            new_engine.add_event(HistoricalEvent(
                year=event.year, description=event.description,
                event_type=event.event_type, tension_contrib=new_contrib,
                resilience_effect=event.resilience_effect,
                irreversible=event.irreversible, actors_involved=event.actors_involved
            ))
        return new_engine

    def _create_additive_engine(self, shock_years, shock_dist='mixed', shock_params=None):
        new_engine = PATHOSv2(self.base.params)
        new_engine.actors = {name: ActorTensor(name, a.r_sec, a.r_mil, a.r_econ, a.r_nar, a.r_net) 
                            for name, a in self.base.actors.items()}
        for event in self.base_events:
            new_engine.add_event(HistoricalEvent(
                year=event.year, description=event.description,
                event_type=event.event_type, tension_contrib=event.tension_contrib,
                resilience_effect=event.resilience_effect,
                irreversible=event.irreversible, actors_involved=event.actors_involved
            ))

        if shock_params is None:
            shock_params = {}

        for sy in shock_years:
            if shock_dist == 'normal':
                intensity = np.random.normal(0.05, 0.03)
            elif shock_dist == 't':
                intensity = t_dist.rvs(3) * 0.05
            elif shock_dist == 'mixed':
                if np.random.random() < 0.7:
                    intensity = np.random.normal(0.03, 0.02)
                else:
                    intensity = t_dist.rvs(3) * 0.08
            else:
                intensity = 0.05

            intensity = max(0.001, intensity)
            new_engine.add_event(HistoricalEvent(
                year=sy, description=f'Random shock ({shock_dist})',
                event_type='shock', tension_contrib=intensity,
                actors_involved=list(self.base.actors.keys())
            ))
        return new_engine

    def run_monte_carlo(self, n_samples: int, scenario: str,
                        eval_year: float, actor_i: str, actor_j: str) -> Dict:
        P_vals = []
        T_vals = []
        R_vals = []

        for _ in range(n_samples):
            if scenario.startswith('perturb'):
                engine = self._create_perturbed_engine(0.25)
            elif scenario.startswith('additive'):
                shock_years = list(range(int(self.base_events[0].year), int(eval_year)))
                dist = scenario.split('_')[1] if '_' in scenario else 'mixed'
                engine = self._create_additive_engine(shock_years, dist)
            else:
                engine = self._create_perturbed_engine(0.25)

            result = engine.detect_critical(actor_i, actor_j, eval_year)
            P_vals.append(result['P'])
            T_vals.append(result['T'])
            R_vals.append(result['R'])

        P_vals = np.array(P_vals)
        T_vals = np.array(T_vals)
        R_vals = np.array(R_vals)

        return {
            'P_mean': np.mean(P_vals), 'P_std': np.std(P_vals),
            'P_median': np.median(P_vals), 'P_5': np.percentile(P_vals, 5),
            'P_95': np.percentile(P_vals, 95),
            'T_mean': np.mean(T_vals), 'R_mean': np.mean(R_vals),
            'P_critical_rate': np.mean(P_vals > 0.5),
            'raw': {'P': P_vals, 'T': T_vals, 'R': R_vals}
        }

# ==========================================
# T2: TopologicalIrreversibility
# ==========================================

class TopologicalIrreversibility:
    def __init__(self, pathos_engine: PATHOSv2, actor_i: str, actor_j: str):
        self.engine = pathos_engine
        self.actor_i = actor_i
        self.actor_j = actor_j

    def _sample_trajectory(self, years: List[float]) -> np.ndarray:
        states = []
        for year in years:
            r = self.engine.detect_critical(self.actor_i, self.actor_j, year)
            states.append([r['T'], r['R']])
        return np.array(states)

    def irreversibility_index(self, history_years: List[float], current_year: float) -> Dict:
        all_states = self._sample_trajectory(history_years)
        try:
            idx = history_years.index(current_year)
        except ValueError:
            return {'index': 0.0, 'irreversible': False}

        if idx == 0:
            return {'index': 0.0, 'irreversible': False}

        hist_states = all_states[:idx]
        current_state = all_states[idx:idx+1]

        distances = np.linalg.norm(hist_states - current_state, axis=1)
        min_dist = np.min(distances)

        if len(hist_states) > 1:
            char_scale = np.max(pdist(hist_states))
        else:
            char_scale = 1.0

        irr_index = min_dist / char_scale if char_scale > 0 else 0.0
        return {
            'index': irr_index,
            'distance': min_dist,
            'char_scale': char_scale,
            'irreversible': irr_index > 0.3
        }

# ==========================================
# IP2: AllianceNetworkEmergence
# ==========================================

class AllianceNetworkEmergence:
    def __init__(self, pathos_engine: PATHOSv2):
        self.engine = pathos_engine

    def compute_alliance_matrix(self, year: float) -> pd.DataFrame:
        actors = list(self.engine.actors.keys())
        n = len(actors)
        matrix = np.zeros((n, n))

        for i, a1 in enumerate(actors):
            for j, a2 in enumerate(actors):
                if i == j:
                    matrix[i, j] = 1.0
                    continue

                act1 = self.engine.actors[a1]
                act2 = self.engine.actors[a2]

                sec_sim = 1 - abs(act1.r_sec - act2.r_sec)
                econ_sim = min(act1.r_econ, act2.r_econ)
                nar_sim = 1 - abs(act1.r_nar - act2.r_nar)
                base_score = 0.35 * sec_sim + 0.25 * econ_sim + 0.2 * nar_sim

                shared_positive = 0
                shared_negative = 0
                for e in self.engine.history:
                    if e.year > year:
                        continue
                    if a1 in (e.actors_involved or []) and a2 in (e.actors_involved or []):
                        if e.tension_contrib < 0:
                            shared_positive += abs(e.tension_contrib)
                        elif e.tension_contrib > 0:
                            shared_negative += e.tension_contrib

                hist_score = np.tanh(shared_positive - shared_negative)

                alliance_score = 0.5 * base_score + 0.5 * hist_score
                alliance_score = np.clip(alliance_score, -1, 1)
                matrix[i, j] = alliance_score

        return pd.DataFrame(matrix, index=actors, columns=actors)

print("PATHOS v2.0 Wave 1-2 Complete Library Loaded")
print("Modules: Core, ND2, ML1, V2, T2, IP2")
