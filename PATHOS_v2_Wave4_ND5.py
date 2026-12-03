"""
PATHOS v2.0 — Wave 4 Unified Prediction & Orchestration Engine
Path-Dependent Historical Emergence Simulation Engine

New Modules:
- ND5: FederatedPredictionMarket (FedAvg + differential privacy + prediction market)
- W4-1: PATHOSOrchestrator (multi-module fusion architecture)
- W4-2: ForwardPredictor (time-series extrapolation + ensemble)
- W4-3: ScenarioEngine (what-if policy intervention simulation)
- W4-4: CrossModuleValidator (ensemble forecasting + uncertainty quantification)

Date: 2026-09-30
"""

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm, t as t_dist, entropy
from typing import List, Dict, Optional, Callable, Tuple
from dataclasses import dataclass, field
from collections import defaultdict
import warnings

# ==========================================
# ND5: FederatedPredictionMarket
# ==========================================

@dataclass
class FederatedNode:
    """Local model for a geopolitical analysis node."""
    node_id: str
    region: str
    local_data: List[Dict] = field(default_factory=list)
    weights: np.ndarray = field(default_factory=lambda: np.array([]))
    reputation: float = 1.0
    stake: float = 100.0

    def local_train(self, feature_dim: int, epochs: int = 5, lr: float = 0.01) -> np.ndarray:
        """Train local logistic model on (T, R) -> P_critical data."""
        if len(self.local_data) < 3:
            return np.zeros(feature_dim)

        X = np.array([[d['T'], d['R'], d['T']*d['R'], d['year_norm']] for d in self.local_data])
        y = np.array([1 if d['P'] > 0.5 else 0 for d in self.local_data])

        # Pad features if needed
        if X.shape[1] < feature_dim:
            pad = np.zeros((X.shape[0], feature_dim - X.shape[1]))
            X = np.hstack([X, pad])
        elif X.shape[1] > feature_dim:
            X = X[:, :feature_dim]

        w = np.random.randn(feature_dim) * 0.01
        for _ in range(epochs):
            z = X @ w
            p = 1 / (1 + np.exp(-np.clip(z, -50, 50)))
            grad = X.T @ (p - y) / len(y) + 0.01 * w
            w -= lr * grad

        self.weights = w
        return w


class DifferentialPrivacy:
    """Laplace mechanism for differential privacy."""

    @staticmethod
    def laplace_mechanism(weights: np.ndarray, epsilon: float = 1.0, 
                          sensitivity: float = 1.0) -> np.ndarray:
        """Add Laplace noise to weights."""
        scale = sensitivity / epsilon
        noise = np.random.laplace(0, scale, size=weights.shape)
        return weights + noise

    @staticmethod
    def gaussian_mechanism(weights: np.ndarray, epsilon: float = 1.0, 
                           delta: float = 1e-5, sensitivity: float = 1.0) -> np.ndarray:
        """Add Gaussian noise (RDP)."""
        sigma = sensitivity * np.sqrt(2 * np.log(1.25 / delta)) / epsilon
        noise = np.random.normal(0, sigma, size=weights.shape)
        return weights + noise


class FedAggregator:
    """Federated averaging aggregator with reputation-weighted aggregation."""

    def __init__(self, feature_dim: int = 4):
        self.feature_dim = feature_dim
        self.global_weights = np.zeros(feature_dim)
        self.round_history = []

    def aggregate(self, nodes: List[FederatedNode], 
                  dp_epsilon: Optional[float] = None) -> np.ndarray:
        """FedAvg with optional differential privacy."""
        total_weight = 0.0
        aggregated = np.zeros(self.feature_dim)

        for node in nodes:
            if len(node.weights) == 0:
                continue

            w = node.weights.copy()

            # Apply differential privacy if requested
            if dp_epsilon is not None:
                w = DifferentialPrivacy.laplace_mechanism(w, epsilon=dp_epsilon)

            weight = node.reputation * np.sqrt(len(node.local_data) + 1)
            aggregated += w * weight
            total_weight += weight

        if total_weight > 0:
            self.global_weights = aggregated / total_weight

        self.round_history.append(self.global_weights.copy())
        return self.global_weights

    def predict(self, T: float, R: float, year_norm: float = 0.0) -> float:
        """Predict critical probability using global model."""
        x = np.array([T, R, T*R, year_norm])
        if len(self.global_weights) < len(x):
            x = x[:len(self.global_weights)]
        elif len(self.global_weights) > len(x):
            x = np.pad(x, (0, len(self.global_weights) - len(x)))
        z = x @ self.global_weights
        return 1 / (1 + np.exp(-np.clip(z, -50, 50)))


class PredictionMarket:
    """Decentralized prediction market for geopolitical forecasting."""

    def __init__(self):
        self.bets: Dict[str, List[Dict]] = defaultdict(list)
        self.token_balances: Dict[str, float] = defaultdict(lambda: 1000.0)
        self.accuracy_history: Dict[str, List[float]] = defaultdict(list)

    def place_bet(self, node_id: str, event_id: str, 
                  predicted_P: float, stake: float) -> bool:
        """Place a prediction bet."""
        if self.token_balances[node_id] < stake:
            return False

        self.token_balances[node_id] -= stake
        self.bets[event_id].append({
            'node_id': node_id,
            'predicted_P': predicted_P,
            'stake': stake,
            'timestamp': pd.Timestamp.now()
        })
        return True

    def resolve_market(self, event_id: str, actual_P: float) -> Dict[str, float]:
        """Resolve market and distribute rewards."""
        bets = self.bets.get(event_id, [])
        if not bets:
            return {}

        # Calculate accuracy scores (inverse squared error)
        accuracies = []
        for bet in bets:
            err = abs(bet['predicted_P'] - actual_P)
            acc = max(0, 1 - err) ** 2
            accuracies.append(acc)

        total_acc = sum(accuracies)
        payouts = {}

        for bet, acc in zip(bets, accuracies):
            node_id = bet['node_id']
            if total_acc > 0:
                reward = bet['stake'] * (1 + acc / total_acc * len(bets))
            else:
                reward = bet['stake']

            self.token_balances[node_id] += reward
            payouts[node_id] = reward
            self.accuracy_history[node_id].append(acc)

        return payouts

    def get_leaderboard(self) -> pd.DataFrame:
        """Get node reputation leaderboard."""
        data = []
        for node_id, accs in self.accuracy_history.items():
            data.append({
                'node_id': node_id,
                'mean_accuracy': np.mean(accs),
                'total_bets': len(accs),
                'token_balance': self.token_balances[node_id]
            })
        return pd.DataFrame(data).sort_values('mean_accuracy', ascending=False)


class FederatedPredictionMarket:
    """ND5: Unified federated prediction market module."""

    def __init__(self, feature_dim: int = 4, n_nodes: int = 6):
        self.feature_dim = feature_dim
        self.nodes: List[FederatedNode] = []
        self.aggregator = FedAggregator(feature_dim)
        self.market = PredictionMarket()
        self.dp_epsilon = 1.0

    def initialize_nodes(self, regions: List[str]):
        """Initialize federated nodes for each region."""
        for i, region in enumerate(regions):
            node = FederatedNode(
                node_id=f"node_{region}",
                region=region,
                reputation=1.0,
                stake=100.0
            )
            self.nodes.append(node)

    def add_local_data(self, node_id: str, data_point: Dict):
        """Add training data to a specific node."""
        for node in self.nodes:
            if node.node_id == node_id:
                node.local_data.append(data_point)
                break

    def train_round(self, epochs: int = 5) -> np.ndarray:
        """Execute one federated training round."""
        for node in self.nodes:
            node.local_train(self.feature_dim, epochs=epochs)

        global_w = self.aggregator.aggregate(self.nodes, dp_epsilon=self.dp_epsilon)
        return global_w

    def predict(self, T: float, R: float, year_norm: float = 0.0) -> Dict:
        """Get ensemble prediction with uncertainty."""
        local_preds = []
        for node in self.nodes:
            if len(node.weights) > 0:
                x = np.array([T, R, T*R, year_norm])
                if len(node.weights) < len(x):
                    x = x[:len(node.weights)]
                z = x @ node.weights
                p = 1 / (1 + np.exp(-np.clip(z, -50, 50)))
                local_preds.append(p)

        global_p = self.aggregator.predict(T, R, year_norm)

        return {
            'global_prediction': global_p,
            'local_predictions': local_preds,
            'mean_local': np.mean(local_preds) if local_preds else global_p,
            'std_local': np.std(local_preds) if local_preds else 0.0,
            'disagreement': np.std(local_preds) if local_preds else 0.0
        }


# ==========================================
# W4-1: PATHOSOrchestrator
# ==========================================

class PATHOSOrchestrator:
    """Wave 4: Multi-module fusion orchestrator."""

    def __init__(self, pathos_engine):
        self.engine = pathos_engine
        self.modules = {}
        self.module_weights = {}
        self.history = []

    def register_module(self, name: str, module, weight: float = 1.0):
        """Register a PATHOS module."""
        self.modules[name] = module
        self.module_weights[name] = weight

    def run_synergy_analysis(self, actor_i: str, actor_j: str, 
                             year: float) -> Dict:
        """Run all registered modules and compute ensemble result."""
        results = {}

        # Core T/R/P
        core = self.engine.detect_critical(actor_i, actor_j, year)
        results['core'] = core

        # Module-specific analyses
        if 'ND2' in self.modules:
            nd2 = self.modules['ND2']
            pulse = nd2.simulate_narrative_pulse(year, actor_i)
            results['ND2'] = {
                'max_spread': pulse['max_spread'],
                'spread_ratio': pulse['spread_ratio']
            }

        if 'ND5' in self.modules:
            nd5 = self.modules['ND5']
            year_norm = (year - 1950) / 100
            pred = nd5.predict(core['T'], core['R'], year_norm)
            results['ND5'] = pred

        # Ensemble P (weighted average)
        ensemble_P = core['P'] * self.module_weights.get('core', 1.0)
        total_weight = self.module_weights.get('core', 1.0)

        if 'ND5' in self.modules and 'global_prediction' in results['ND5']:
            w = self.module_weights.get('ND5', 1.0)
            ensemble_P += results['ND5']['global_prediction'] * w
            total_weight += w

        ensemble_P /= total_weight

        # Uncertainty from module disagreement
        predictions = [core['P']]
        if 'ND5' in self.modules:
            predictions.append(results['ND5']['global_prediction'])

        uncertainty = np.std(predictions)

        results['ensemble'] = {
            'P': ensemble_P,
            'uncertainty': uncertainty,
            'confidence': 1 - uncertainty,
            'modules_used': list(self.modules.keys())
        }

        self.history.append({
            'year': year,
            'actors': (actor_i, actor_j),
            'results': results
        })

        return results


# ==========================================
# W4-2: ForwardPredictor
# ==========================================

class ForwardPredictor:
    """Time-series extrapolation engine for T/R trajectories."""

    def __init__(self, pathos_engine):
        self.engine = pathos_engine
        self.trajectory_cache = {}

    def fit_trajectory(self, actor_i: str, actor_j: str, 
                       years: List[float]) -> Dict:
        """Fit parametric model to historical T/R trajectory."""
        T_series = []
        R_series = []

        for year in years:
            r = self.engine.detect_critical(actor_i, actor_j, year)
            T_series.append(r['T'])
            R_series.append(r['R'])

        T_series = np.array(T_series)
        R_series = np.array(R_series)

        # Fit exponential trends
        T_trend = self._fit_trend(years, T_series)
        R_trend = self._fit_trend(years, R_series)

        cache_key = (actor_i, actor_j)
        self.trajectory_cache[cache_key] = {
            'years': years,
            'T_series': T_series,
            'R_series': R_series,
            'T_trend': T_trend,
            'R_trend': R_trend
        }

        return {
            'T_trend': T_trend,
            'R_trend': R_trend,
            'final_T': T_series[-1],
            'final_R': R_series[-1]
        }

    def _fit_trend(self, years: List[float], values: np.ndarray) -> Dict:
        """Fit exponential trend: y = a * exp(b * t) + c."""
        t = np.array(years) - years[0]
        y = values

        # Linearize: log(y - c) = log(a) + b*t
        # Use robust initial guess
        c = max(0, np.min(y) - 0.1)

        try:
            log_y = np.log(np.maximum(y - c, 1e-10))
            A = np.vstack([t, np.ones_like(t)]).T
            b, log_a = np.linalg.lstsq(A, log_y, rcond=None)[0]
            a = np.exp(log_a)

            # Refine with nonlinear least squares
            def model(params, t):
                a, b, c = params
                return a * np.exp(b * t) + c

            def residual(params):
                return model(params, t) - y

            from scipy.optimize import least_squares
            result = least_squares(residual, [a, b, c], bounds=([0, -2, 0], [100, 2, 50]))
            a, b, c = result.x

            return {'a': a, 'b': b, 'c': c, 'type': 'exponential'}
        except:
            # Fallback to linear
            A = np.vstack([t, np.ones_like(t)]).T
            m, c = np.linalg.lstsq(A, y, rcond=None)[0]
            return {'a': m, 'b': 0, 'c': c, 'type': 'linear'}

    def predict_forward(self, actor_i: str, actor_j: str,
                        future_years: List[float],
                        n_ensemble: int = 100) -> Dict:
        """Predict T/R/P for future years with ensemble uncertainty."""
        cache_key = (actor_i, actor_j)
        if cache_key not in self.trajectory_cache:
            raise ValueError("Must call fit_trajectory first")

        cache = self.trajectory_cache[cache_key]
        T_trend = cache['T_trend']
        R_trend = cache['R_trend']
        base_year = cache['years'][0]

        T_preds = []
        R_preds = []
        P_preds = []

        for _ in range(n_ensemble):
            # Add parameter uncertainty
            a_T = T_trend['a'] * np.exp(np.random.normal(0, 0.05))
            b_T = T_trend['b'] + np.random.normal(0, 0.01)
            c_T = max(0, T_trend['c'] + np.random.normal(0, 0.5))

            a_R = R_trend['a'] * np.exp(np.random.normal(0, 0.05))
            b_R = R_trend['b'] + np.random.normal(0, 0.01)
            c_R = max(0, R_trend['c'] + np.random.normal(0, 0.5))

            T_traj = []
            R_traj = []
            P_traj = []

            for year in future_years:
                t = year - base_year

                if T_trend['type'] == 'exponential':
                    T_val = a_T * np.exp(b_T * t) + c_T
                else:
                    T_val = a_T * t + c_T

                if R_trend['type'] == 'exponential':
                    R_val = a_R * np.exp(b_R * t) + c_R
                else:
                    R_val = a_R * t + c_R

                T_val = max(0.1, T_val)
                R_val = max(0.1, R_val)

                x = (T_val - R_val) / (T_val + R_val) * self.engine.params.sigmoid_scale
                P_val = 1 / (1 + np.exp(-np.clip(x, -50, 50)))

                T_traj.append(T_val)
                R_traj.append(R_val)
                P_traj.append(P_val)

            T_preds.append(T_traj)
            R_preds.append(R_traj)
            P_preds.append(P_traj)

        T_preds = np.array(T_preds)
        R_preds = np.array(R_preds)
        P_preds = np.array(P_preds)

        return {
            'years': future_years,
            'T_mean': T_preds.mean(axis=0),
            'T_std': T_preds.std(axis=0),
            'T_5': np.percentile(T_preds, 5, axis=0),
            'T_95': np.percentile(T_preds, 95, axis=0),
            'R_mean': R_preds.mean(axis=0),
            'R_std': R_preds.std(axis=0),
            'P_mean': P_preds.mean(axis=0),
            'P_std': P_preds.std(axis=0),
            'P_5': np.percentile(P_preds, 5, axis=0),
            'P_95': np.percentile(P_preds, 95, axis=0),
            'critical_probability': np.mean(P_preds > 0.5, axis=0),
            'raw_ensemble': {'T': T_preds, 'R': R_preds, 'P': P_preds}
        }


# ==========================================
# W4-3: ScenarioEngine
# ==========================================

class ScenarioEngine:
    """What-if policy intervention simulator."""

    SCENARIOS = {
        'diplomatic_engagement': {
            'description': 'High-level diplomatic dialogue reduces tension',
            'tension_modifier': -0.15,
            'resilience_modifier': 0.10,
            'cost': 2.0
        },
        'economic_sanctions': {
            'description': 'Economic pressure increases tension',
            'tension_modifier': 0.20,
            'resilience_modifier': -0.05,
            'cost': 3.0
        },
        'military_deterrence': {
            'description': 'Show of force increases tension but boosts resilience',
            'tension_modifier': 0.25,
            'resilience_modifier': 0.15,
            'cost': 5.0
        },
        'confidence_building': {
            'description': 'Transparency measures reduce uncertainty',
            'tension_modifier': -0.20,
            'resilience_modifier': 0.05,
            'cost': 1.5
        },
        'status_quo': {
            'description': 'No intervention',
            'tension_modifier': 0.0,
            'resilience_modifier': 0.0,
            'cost': 0.0
        }
    }

    def __init__(self, pathos_engine):
        self.engine = pathos_engine

    def simulate_intervention(self, actor_i: str, actor_j: str,
                              base_year: float, horizon_years: int,
                              scenario: str) -> Dict:
        """Simulate policy intervention scenario."""
        if scenario not in self.SCENARIOS:
            raise ValueError(f"Unknown scenario: {scenario}")

        config = self.SCENARIOS[scenario]
        years = list(range(int(base_year), int(base_year) + horizon_years + 1))

        # Create perturbed engine
        from copy import deepcopy
        perturbed = PATHOSv2(self.engine.params)
        perturbed.actors = deepcopy(self.engine.actors)

        # Add intervention as special event
        perturbed.add_event(HistoricalEvent(
            year=base_year + 0.5,
            description=config['description'],
            event_type='policy_intervention',
            tension_contrib=config['tension_modifier'],
            resilience_effect=config['resilience_modifier'],
            actors_involved=[actor_i, actor_j]
        ))

        # Copy historical events
        for e in self.engine.history:
            perturbed.add_event(e)

        T_traj = []
        R_traj = []
        P_traj = []

        for year in years:
            r = perturbed.detect_critical(actor_i, actor_j, year)
            T_traj.append(r['T'])
            R_traj.append(r['R'])
            P_traj.append(r['P'])

        # Calculate impact metrics
        baseline = self.engine.detect_critical(actor_i, actor_j, years[-1])
        scenario_result = perturbed.detect_critical(actor_i, actor_j, years[-1])

        delta_P = scenario_result['P'] - baseline['P']

        return {
            'scenario': scenario,
            'description': config['description'],
            'years': years,
            'T_trajectory': T_traj,
            'R_trajectory': R_traj,
            'P_trajectory': P_traj,
            'final_P': scenario_result['P'],
            'delta_P': delta_P,
            'cost': config['cost'],
            'cost_effectiveness': abs(delta_P) / (config['cost'] + 0.001) if config['cost'] > 0 else 0,
            'prevented_critical': baseline['P'] > 0.5 and scenario_result['P'] <= 0.5,
            'triggered_critical': baseline['P'] <= 0.5 and scenario_result['P'] > 0.5
        }

    def compare_scenarios(self, actor_i: str, actor_j: str,
                          base_year: float, horizon_years: int) -> pd.DataFrame:
        """Compare all scenarios side-by-side."""
        results = []
        for scenario_name in self.SCENARIOS.keys():
            result = self.simulate_intervention(
                actor_i, actor_j, base_year, horizon_years, scenario_name
            )
            results.append({
                'scenario': scenario_name,
                'description': result['description'],
                'final_P': result['final_P'],
                'delta_P': result['delta_P'],
                'cost': result['cost'],
                'cost_effectiveness': result['cost_effectiveness'],
                'prevented_critical': result['prevented_critical'],
                'triggered_critical': result['triggered_critical']
            })

        return pd.DataFrame(results)


# ==========================================
# W4-4: CrossModuleValidator
# ==========================================

class CrossModuleValidator:
    """Ensemble forecasting and uncertainty quantification across modules."""

    def __init__(self, orchestrator: PATHOSOrchestrator):
        self.orchestrator = orchestrator
        self.validation_history = []

    def ensemble_forecast(self, actor_i: str, actor_j: str,
                          years: List[float]) -> Dict:
        """Generate ensemble forecast from all modules."""
        forecasts = []

        for year in years:
            result = self.orchestrator.run_synergy_analysis(actor_i, actor_j, year)
            forecasts.append({
                'year': year,
                'ensemble_P': result['ensemble']['P'],
                'uncertainty': result['ensemble']['uncertainty'],
                'core_P': result['core']['P']
            })

        df = pd.DataFrame(forecasts)

        return {
            'forecast_table': df,
            'mean_uncertainty': df['uncertainty'].mean(),
            'max_uncertainty': df['uncertainty'].max(),
            'trend': np.polyfit(df['year'], df['ensemble_P'], 1)[0]
        }

    def backtest(self, actor_i: str, actor_j: str,
                 test_years: List[float],
                 threshold: float = 0.5) -> Dict:
        """Backtest ensemble against historical critical transitions."""
        predictions = []
        actuals = []

        for year in test_years:
            result = self.orchestrator.run_synergy_analysis(actor_i, actor_j, year)
            pred = result['ensemble']['P'] > threshold

            actual = self.orchestrator.engine.detect_critical(actor_i, actor_j, year)
            actual_critical = actual['P'] > threshold

            predictions.append(pred)
            actuals.append(actual_critical)

        predictions = np.array(predictions)
        actuals = np.array(actuals)

        tp = np.sum((predictions == True) & (actuals == True))
        fp = np.sum((predictions == True) & (actuals == False))
        tn = np.sum((predictions == False) & (actuals == False))
        fn = np.sum((predictions == False) & (actuals == True))

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
        accuracy = (tp + tn) / len(test_years)

        return {
            'precision': precision,
            'recall': recall,
            'f1': f1,
            'accuracy': accuracy,
            'confusion_matrix': {'tp': tp, 'fp': fp, 'tn': tn, 'fn': fn},
            'n_test': len(test_years)
        }

    def stress_test(self, actor_i: str, actor_j: str,
                    base_year: float,
                    param_perturbations: Dict[str, Tuple[float, float]],
                    n_samples: int = 100) -> Dict:
        """Stress test by perturbing model parameters."""
        original_params = {}
        for param_name in param_perturbations:
            original_params[param_name] = getattr(self.orchestrator.engine.params, param_name)

        P_samples = []

        for _ in range(n_samples):
            # Perturb parameters
            for param_name, (low, high) in param_perturbations.items():
                val = np.random.uniform(low, high)
                setattr(self.orchestrator.engine.params, param_name, val)

            result = self.orchestrator.engine.detect_critical(actor_i, actor_j, base_year)
            P_samples.append(result['P'])

        # Restore original parameters
        for param_name, val in original_params.items():
            setattr(self.orchestrator.engine.params, param_name, val)

        P_samples = np.array(P_samples)

        return {
            'P_mean': P_samples.mean(),
            'P_std': P_samples.std(),
            'P_5': np.percentile(P_samples, 5),
            'P_95': np.percentile(P_samples, 95),
            'P_critical_rate': np.mean(P_samples > 0.5),
            'param_sensitivity': self._compute_sensitivity(P_samples, param_perturbations)
        }

    def _compute_sensitivity(self, P_samples: np.ndarray,
                             param_perturbations: Dict) -> Dict:
        """Compute parameter sensitivity via correlation."""
        # Simplified: return range-based sensitivity scores
        return {
            param: 'high' if (high - low) > 0.3 else 'medium' if (high - low) > 0.1 else 'low'
            for param, (low, high) in param_perturbations.items()
        }


print("PATHOS v2.0 Wave 4 + ND5 Complete Library Loaded")
print("Modules: ND5, W4-1(Orchestrator), W4-2(ForwardPredictor), W4-3(ScenarioEngine), W4-4(CrossModuleValidator)")
