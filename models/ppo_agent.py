#!/usr/bin/env python3
"""
PPO Agent — Proximal Policy Optimization for grid stability control.

Architecture: shared-trunk Actor-Critic
  Input  : normalised observation vector (N_OBS,)
  Trunk  : 2-layer MLP with LayerNorm + ReLU
  Actor  : linear head → categorical distribution over N_ACTIONS
  Critic : linear head → scalar value estimate

Why this architecture:
  - LayerNorm handles the wide input scale variation (demand ~55k vs EV ~30)
  - Shared trunk lets value and policy share grid-state representations
  - Entropy bonus keeps the policy exploratory early in training
"""

import os
import pickle
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.distributions import Categorical
from typing import List, Tuple, Dict

try:
    from .rl_environment import ACTION_NAMES, N_ACTIONS, N_OBS
except ImportError:
    from rl_environment import ACTION_NAMES, N_ACTIONS, N_OBS


# ── Network ───────────────────────────────────────────────────────────────────

class ActorCritic(nn.Module):
    def __init__(self, n_obs: int, n_actions: int, hidden: int = 128):
        super().__init__()
        self.trunk = nn.Sequential(
            nn.Linear(n_obs, hidden),
            nn.LayerNorm(hidden),
            nn.ReLU(),
            nn.Linear(hidden, hidden),
            nn.LayerNorm(hidden),
            nn.ReLU(),
        )
        self.actor  = nn.Linear(hidden, n_actions)
        self.critic = nn.Linear(hidden, 1)

        # Orthogonal init — standard for PPO
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.orthogonal_(m.weight, gain=np.sqrt(2))
                nn.init.zeros_(m.bias)
        nn.init.orthogonal_(self.actor.weight, gain=0.01)

    def forward(self, x: torch.Tensor):
        h      = self.trunk(x)
        logits = self.actor(h)
        value  = self.critic(h).squeeze(-1)
        return logits, value

    def act(self, obs: np.ndarray) -> Tuple[int, float, float]:
        """Sample action, return (action_idx, log_prob, value)."""
        x      = torch.FloatTensor(obs).unsqueeze(0)
        logits, value = self(x)
        dist   = Categorical(logits=logits)
        action = dist.sample()
        return action.item(), dist.log_prob(action).item(), value.item()

    def evaluate(self, obs: torch.Tensor, actions: torch.Tensor):
        """Return log_probs, values, entropy for a batch."""
        logits, values = self(obs)
        dist      = Categorical(logits=logits)
        log_probs = dist.log_prob(actions)
        entropy   = dist.entropy()
        return log_probs, values, entropy


# ── Rollout buffer ────────────────────────────────────────────────────────────

class RolloutBuffer:
    def __init__(self):
        self.obs:       List[np.ndarray] = []
        self.actions:   List[int]        = []
        self.log_probs: List[float]      = []
        self.rewards:   List[float]      = []
        self.values:    List[float]      = []
        self.dones:     List[bool]       = []

    def add(self, obs, action, log_prob, reward, value, done):
        self.obs.append(obs)
        self.actions.append(action)
        self.log_probs.append(log_prob)
        self.rewards.append(reward)
        self.values.append(value)
        self.dones.append(done)

    def clear(self):
        self.__init__()

    def compute_returns(self, last_value: float, gamma: float = 0.99,
                        lam: float = 0.95) -> Tuple[np.ndarray, np.ndarray]:
        """GAE-Lambda advantage estimation."""
        n         = len(self.rewards)
        advantages = np.zeros(n, dtype=np.float32)
        returns    = np.zeros(n, dtype=np.float32)
        gae        = 0.0

        for t in reversed(range(n)):
            next_val  = last_value if t == n - 1 else self.values[t + 1]
            next_done = self.dones[t]
            delta     = self.rewards[t] + gamma * next_val * (1 - next_done) - self.values[t]
            gae       = delta + gamma * lam * (1 - next_done) * gae
            advantages[t] = gae
            returns[t]    = gae + self.values[t]

        return advantages, returns


# ── PPO Agent ─────────────────────────────────────────────────────────────────

class PPOAgent:
    """
    PPO agent for discrete grid control.

    Hyperparameters chosen for this problem:
      lr=3e-4       — standard Adam LR for PPO
      clip=0.2      — standard PPO clip range
      entropy=0.01  — small bonus keeps exploration alive
      epochs=4      — multiple passes over each rollout
      batch=64      — mini-batch size
      gamma=0.99    — discount (episodes are short, so high gamma is fine)
      lam=0.95      — GAE lambda
    """

    def __init__(self, n_obs: int = N_OBS, n_actions: int = N_ACTIONS,
                 hidden: int = 128, lr: float = 3e-4,
                 clip: float = 0.2, entropy_coef: float = 0.01,
                 value_coef: float = 0.5, epochs: int = 4,
                 batch_size: int = 64, gamma: float = 0.99,
                 lam: float = 0.95):

        self.network     = ActorCritic(n_obs, n_actions, hidden)
        self.optimizer   = optim.Adam(self.network.parameters(), lr=lr, eps=1e-5)
        self.buffer      = RolloutBuffer()

        self.clip        = clip
        self.ent_coef    = entropy_coef
        self.val_coef    = value_coef
        self.epochs      = epochs
        self.batch_size  = batch_size
        self.gamma       = gamma
        self.lam         = lam

        self.action_names = ACTION_NAMES
        self.train_step   = 0

    # ── Interaction ───────────────────────────────────────────────────────────

    def select_action(self, obs: np.ndarray) -> Tuple[int, float, float]:
        """Sample action from current policy (used during rollout collection)."""
        with torch.no_grad():
            return self.network.act(obs)

    def select_action_greedy(self, obs: np.ndarray) -> int:
        """Greedy action (used at inference time — no exploration)."""
        x = torch.FloatTensor(obs).unsqueeze(0)
        with torch.no_grad():
            logits, _ = self.network(x)
        return int(torch.argmax(logits, dim=-1).item())

    def select_action_name(self, obs: np.ndarray) -> str:
        """Return action name for the greedy action (used by autonomous_agent)."""
        return self.action_names[self.select_action_greedy(obs)]

    # ── Training ──────────────────────────────────────────────────────────────

    def update(self, last_value: float = 0.0) -> Dict[str, float]:
        """Run PPO update on the current rollout buffer."""
        advantages, returns = self.buffer.compute_returns(last_value, self.gamma, self.lam)

        # Normalise advantages
        advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)

        obs_t     = torch.FloatTensor(np.array(self.buffer.obs))
        actions_t = torch.LongTensor(self.buffer.actions)
        old_lp_t  = torch.FloatTensor(self.buffer.log_probs)
        adv_t     = torch.FloatTensor(advantages)
        ret_t     = torch.FloatTensor(returns)

        n = len(self.buffer.obs)
        metrics = {'policy_loss': 0, 'value_loss': 0, 'entropy': 0}

        for _ in range(self.epochs):
            # Mini-batch shuffle
            indices = np.random.permutation(n)
            for start in range(0, n, self.batch_size):
                idx = indices[start:start + self.batch_size]

                log_probs, values, entropy = self.network.evaluate(
                    obs_t[idx], actions_t[idx]
                )

                ratio       = torch.exp(log_probs - old_lp_t[idx])
                surr1       = ratio * adv_t[idx]
                surr2       = torch.clamp(ratio, 1 - self.clip, 1 + self.clip) * adv_t[idx]
                policy_loss = -torch.min(surr1, surr2).mean()
                value_loss  = nn.functional.mse_loss(values, ret_t[idx])
                ent_loss    = -entropy.mean()

                loss = policy_loss + self.val_coef * value_loss + self.ent_coef * ent_loss

                self.optimizer.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(self.network.parameters(), 0.5)
                self.optimizer.step()

                metrics['policy_loss'] += policy_loss.item()
                metrics['value_loss']  += value_loss.item()
                metrics['entropy']     += (-ent_loss.item())

        self.buffer.clear()
        self.train_step += 1
        return metrics

    # ── Persistence ───────────────────────────────────────────────────────────

    def save(self, path: str = 'models/saved/ppo_policy.pt'):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        torch.save({
            'network_state': self.network.state_dict(),
            'optimizer_state': self.optimizer.state_dict(),
            'train_step': self.train_step,
            'action_names': self.action_names,
        }, path)
        print(f"✅ PPO policy saved → {path}")

    def load(self, path: str = 'models/saved/ppo_policy.pt'):
        ckpt = torch.load(path, map_location='cpu')
        self.network.load_state_dict(ckpt['network_state'])
        self.optimizer.load_state_dict(ckpt['optimizer_state'])
        self.train_step  = ckpt.get('train_step', 0)
        self.action_names = ckpt.get('action_names', ACTION_NAMES)
        self.network.eval()
        print(f"✅ PPO policy loaded ← {path}  (step {self.train_step})")
