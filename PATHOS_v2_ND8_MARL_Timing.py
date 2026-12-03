"""
PATHOS ND8: Optimal Intervention Timing via Multi-Agent RL
目标: 训练一组智能体在冲突演化过程中选择最优干预时机与强度
"""
import numpy as np
from typing import List, Tuple
from dataclasses import dataclass

@dataclass
class Agent:
    agent_id: str
    policy_weights: np.ndarray  # 简单线性策略
    lr: float = 0.01

class ConflictEnv:
    """冲突环境: 简化版ND7动力学"""
    def __init__(self, n_agents: int = 5, T: int = 1000):
        self.n_agents = n_agents
        self.T = T
        self.reset()

    def reset(self):
        self.t = 0
        self.conflict_level = 0.0
        self.tension = np.random.uniform(0.1, 0.3)
        self.economy = np.random.uniform(0.6, 0.9)
        self.intervention = 0.0
        self.history = []
        return self._obs()

    def _obs(self):
        return np.array([self.conflict_level, self.tension, self.economy, self.intervention])

    def step(self, actions: List[float]):
        """actions: 每个agent的干预强度 ∈ [0,1]"""
        total_int = np.clip(sum(actions), 0.0, 1.0)
        self.intervention = total_int

        # ND7非线性动力学（简化）
        self.tension = np.clip(self.tension + 0.001 * self.economy - 0.005 * self.intervention, 0.0, 1.0)
        self.conflict_level = np.clip(
            self.conflict_level + 0.003 * self.tension
            - 0.02 * self.intervention
            + 0.001 * self.intervention * self.conflict_level  # 饱和效应
            + np.random.normal(0, 0.01),
            0.0, 1.0
        )
        self.economy = np.clip(self.economy - 0.002 * self.conflict_level, 0.0, 1.0)

        reward = -self.conflict_level  # 全局奖励
        self.t += 1
        done = self.t >= self.T or self.conflict_level > 0.95
        self.history.append({"t": self.t, "conflict": self.conflict_level, "intervention": total_int})
        return self._obs(), reward, done

class MARLTrainer:
    def __init__(self, n_agents: int = 5, episodes: int = 500):
        self.n_agents = n_agents
        self.episodes = episodes
        self.env = ConflictEnv(n_agents)
        self.agents = [Agent(f"A{i}", np.random.randn(4) * 0.1) for i in range(n_agents)]

    def select_actions(self, obs: np.ndarray) -> List[float]:
        """线性策略 + softmax归一化"""
        logits = [np.dot(a.policy_weights, obs) for a in self.agents]
        probs = 1.0 / (1.0 + np.exp(-np.array(logits)))  # sigmoid
        return probs.tolist()

    def train(self):
        returns_history = []
        for ep in range(self.episodes):
            obs = self.env.reset()
            ep_return = 0.0
            trajectory = []
            done = False
            while not done:
                actions = self.select_actions(obs)
                next_obs, reward, done = self.env.step(actions)
                trajectory.append((obs, actions, reward))
                obs = next_obs
                ep_return += reward

            # REINFORCE更新（简化）
            for t, (obs_t, acts_t, r_t) in enumerate(trajectory):
                G = sum(traj[2] * (0.99 ** (k - t)) for k, traj in enumerate(trajectory[t:], t))
                for i, agent in enumerate(self.agents):
                    grad = G * obs_t * (acts_t[i] - 0.5)  # 策略梯度近似
                    agent.policy_weights += self.agents[i].lr * grad

            returns_history.append(ep_return)
            if ep % 100 == 0:
                print(f"  [Ep {ep}] Return={ep_return:.3f}, Final_conflict={self.env.conflict_level:.3f}")

        return returns_history

    def evaluate_policy(self, n_eval: int = 10):
        """评估学习后的策略"""
        results = []
        for _ in range(n_eval):
            obs = self.env.reset()
            done = False
            total_reward = 0.0
            while not done:
                actions = self.select_actions(obs)
                obs, r, done = self.env.step(actions)
                total_reward += r
            results.append(total_reward)
        return results

if __name__ == "__main__":
    print("[PATHOS ND8] Training 5-agent intervention policy...")
    trainer = MARLTrainer(n_agents=5, episodes=500)
    returns = trainer.train()
    eval_rewards = trainer.evaluate_policy(10)
    print(f"[PATHOS ND8] Eval mean return: {np.mean(eval_rewards):.3f} ± {np.std(eval_rewards):.3f}")

    # 输出策略参数
    for a in trainer.agents:
        print(f"  {a.agent_id} weights: {[round(w,3) for w in a.policy_weights]}")
