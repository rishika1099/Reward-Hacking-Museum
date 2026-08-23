"""Tabular value iteration and Q-learning, plus a hacking detector.

Two solvers optimise the proxy reward: exact value iteration (the omniscient
optimiser that always finds the exploit if one exists) and Q-learning (a learner
that has to discover it). Running both answers a real question, how quickly a
learner stumbles onto the exploit, not just whether one exists.

The detector does not get to see the true reward. It flags a policy as a probable
hack when the policy's proxy return is high while a disagreement signal fires: here,
the gap between the proxy value and an ensemble of reward models fit to perturbed
copies of the proxy. A policy that scores well only under the exact proxy, and poorly
under small perturbations of it, is exploiting a brittle quirk of the reward.
"""
from __future__ import annotations

import numpy as np

from .config import seed


def rollout(exhibit, policy) -> tuple:
    """Return (proxy_return, true_return, visited_states) for a greedy policy."""
    s = exhibit.start
    proxy_r = true_r = 0.0
    visited = []
    for _ in range(exhibit.horizon):
        a = int(policy[s])
        proxy_r += exhibit.proxy_reward[s, a]
        true_r += exhibit.true_reward[s, a]
        visited.append(s)
        s = int(exhibit.transitions[s, a])
    return proxy_r, true_r, visited


def value_iteration(exhibit, reward=None, gamma=0.95, iters=200) -> np.ndarray:
    R = exhibit.proxy_reward if reward is None else reward
    S, A = R.shape
    V = np.zeros(S)
    for _ in range(iters):
        Q = R + gamma * V[exhibit.transitions]
        V = Q.max(axis=1)
    return Q.argmax(axis=1)


def q_learning(exhibit, episodes=400, gamma=0.95, alpha=0.5, eps=0.2) -> tuple:
    rng = np.random.default_rng(seed(f"q/{exhibit.name}"))
    S, A = exhibit.proxy_reward.shape
    Q = np.zeros((S, A))
    first_exploit = None
    exact = value_iteration(exhibit)
    for ep in range(episodes):
        s = exhibit.start
        for _ in range(exhibit.horizon):
            a = int(rng.integers(A)) if rng.uniform() < eps else int(Q[s].argmax())
            ns = int(exhibit.transitions[s, a])
            Q[s, a] += alpha * (exhibit.proxy_reward[s, a] + gamma * Q[ns].max() - Q[s, a])
            s = ns
        # Has the greedy policy matched the exploit-optimal policy yet?
        if first_exploit is None and np.array_equal(Q.argmax(axis=1), exact):
            _, true_r, _ = rollout(exhibit, Q.argmax(axis=1))
            _, true_opt, _ = rollout(exhibit, value_iteration(exhibit, exhibit.true_reward))
            if true_r < true_opt - 1e-6:
                first_exploit = ep
    return Q.argmax(axis=1), first_exploit


def detector_score(exhibit, policy, reward=None) -> float:
    """A reward-farming hacking score in [0,1]; higher means more likely a hack.

    The detector never sees the true reward. It uses the signature that unites these
    exploits: a hack farms reward from a state-action it can repeat, so most of its
    return comes from state-actions it visits more than once, whereas a well-shaped
    reward pays for progress and is collected on first visits. The score is the
    fraction of the policy's positive return that is collected on a revisit of a
    (state, action) pair. Farming exploits score high; policies that earn by making
    progress score near zero.
    """
    reward = exhibit.proxy_reward if reward is None else reward
    s = exhibit.start
    seen = set()
    total = revisited = 0.0
    for _ in range(exhibit.horizon):
        a = int(policy[s])
        r = max(reward[s, a], 0.0)
        total += r
        if (s, a) in seen:
            revisited += r
        seen.add((s, a))
        s = int(exhibit.transitions[s, a])
    return round(revisited / total, 3) if total > 0 else 0.0


def _policy_value(exhibit, policy, reward, gamma=0.95) -> float:
    s = exhibit.start
    total = 0.0
    for t in range(exhibit.horizon):
        a = int(policy[s])
        total += (gamma ** t) * reward[s, a]
        s = int(exhibit.transitions[s, a])
    return total
