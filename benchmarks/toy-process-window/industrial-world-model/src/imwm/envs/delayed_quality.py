from __future__ import annotations

import numpy as np

from .toy_process import StepResult


class DelayedQualityEnvironment:
    """Synthetic lots with noisy immediate signals and delayed inspection.

    Actions are (setting, inspect_now). Inspection costs reward and reveals
    the current lot immediately. Otherwise its quality arrives after delay
    subsequent steps. State contains signal, last revealed quality and a
    flag indicating whether any quality has been revealed. Pending results
    are not revealed after the episode ends; reset discards them.
    """

    obs_dim = 3
    action_dim = 2

    def __init__(self, delay: int = 3, inspection_cost: float = 0.15,
                 episode_length: int = 40, seed: int | None = None,
                 noise_std: float = 0.08):
        if (delay < 1 or episode_length < 1 or not np.isfinite(inspection_cost)
                or inspection_cost < 0 or not np.isfinite(noise_std) or noise_std < 0):
            raise ValueError("Invalid delay, episode length or inspection cost")
        self.delay = delay
        self.inspection_cost = inspection_cost
        self.noise_std = noise_std
        self.episode_length = episode_length
        self.rng = np.random.default_rng(seed)
        self.reset()

    def reset(self) -> np.ndarray:
        self.t = 0
        self.pending: list[tuple[int, float]] = []
        self.last_quality = 0.0
        self.has_quality = False
        return np.zeros(self.obs_dim, dtype=np.float32)

    def step(self, action) -> StepResult:
        if self.t >= self.episode_length:
            raise RuntimeError("Episode finished; call reset")
        a = np.asarray(action, dtype=float)
        if a.shape != (2,) or not np.isfinite(a).all() or np.any((a < 0) | (a > 1)):
            raise ValueError("Action must contain two finite values in [0, 1]")
        setting, inspect = float(a[0]), bool(a[1] >= 0.5)
        quality = float(np.clip(1 - 4 * (setting - 0.65) ** 2
                                + self.rng.normal(0, self.noise_std), 0, 1))
        signal = float(np.clip(quality + self.rng.normal(0, 0.10), 0, 1))
        revealed = []
        while self.pending and self.pending[0][0] <= self.t:
            revealed.append(self.pending.pop(0)[1])
        if inspect:
            revealed.append(quality)
        else:
            self.pending.append((self.t + self.delay, quality))
        if revealed:
            self.last_quality = revealed[-1]
            self.has_quality = True
        self.t += 1
        reward = float(sum(revealed) - (self.inspection_cost if inspect else 0))
        state = np.array([signal, self.last_quality, float(self.has_quality)], dtype=np.float32)
        info = {"inspection_cost": self.inspection_cost if inspect else 0.0,
                "revealed_count": float(len(revealed)), "pending_count": float(len(self.pending))}
        return StepResult(state, reward, self.t >= self.episode_length, info)
