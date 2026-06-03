"""
PRAVAHA — Adaptive traffic signal control via MARL.

Primary: LibSignal (CTDE framework, QMIX / MAPPO) — multi-simulator.
Fallback: SUMO-RL (MIT, Gymnasium + PettingZoo compatible).
Fast training env: CityFlow (Apache 2.0, 10× faster than SUMO).

Strategy:
  1. Train policy on CityFlow (fast iterations, large network)
  2. Validate/fine-tune on SUMO twin (accurate physics + HBEFA emissions)
  3. Deploy via sumo_runner.py traci interface to live junctions

State: queue lengths, waiting times, phase, time-since-last-switch per approach
Reward: negative total waiting time + CO₂ penalty (HBEFA output)
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional

# Emission cache for SUMO runs
EMISSION_OUTPUT = Path("E:/cache/sumo/emissions")


class AdaptiveSignalAgent:
    """
    Wraps SUMO-RL's SumoEnvironment (Gymnasium) or LibSignal environment.
    Auto-selects backend based on installed packages.
    """

    def __init__(
        self,
        net_file: str,
        route_file: str,
        num_seconds: int = 3600,
        use_gui: bool = False,
        co2_penalty_weight: float = 0.1,
    ):
        self.net_file = net_file
        self.route_file = route_file
        self.num_seconds = num_seconds
        self.use_gui = use_gui
        self.co2_weight = co2_penalty_weight
        self._env = None
        self._backend = self._detect_backend()

    def _detect_backend(self) -> str:
        try:
            import sumo_rl  # noqa: F401
            return "sumo_rl"
        except ImportError:
            pass
        try:
            import libsignal  # noqa: F401
            return "libsignal"
        except ImportError:
            pass
        return "none"

    def make_env(self):
        """Create and return the RL training environment."""
        if self._backend == "sumo_rl":
            return self._make_sumo_rl_env()
        raise RuntimeError(
            "No RL backend found. Install sumo-rl: pip install sumo-rl"
        )

    def _make_sumo_rl_env(self):
        import sumo_rl
        EMISSION_OUTPUT.mkdir(parents=True, exist_ok=True)
        emission_path = str(EMISSION_OUTPUT / "current_run.xml")

        env = sumo_rl.SumoEnvironment(
            net_file=self.net_file,
            route_file=self.route_file,
            num_seconds=self.num_seconds,
            use_gui=self.use_gui,
            sumo_seed="random",
            additional_sumo_cmd=[
                "--emission-output", emission_path,
                "--device.emissions.probability", "1.0",
            ],
        )
        return env, emission_path

    def train_ppo(
        self, total_timesteps: int = 100_000, save_path: Optional[str] = None
    ) -> Any:
        """Train a PPO agent using stable-baselines3 on sumo-rl environment."""
        try:
            from stable_baselines3 import PPO
            from stable_baselines3.common.env_util import make_vec_env
        except ImportError:
            raise RuntimeError("pip install stable-baselines3")

        env, emission_path = self.make_env()
        model = PPO("MlpPolicy", env, verbose=1, tensorboard_log="E:/cache/sumo/tb/")
        model.learn(total_timesteps=total_timesteps)

        if save_path:
            model.save(save_path)
        env.close()
        return model, emission_path


class CityFlowTrainer:
    """
    Fast policy training on CityFlow (Apache 2.0).
    CityFlow is 10× faster than SUMO for large networks.
    Train here, then validate on SUMO twin.
    """

    def __init__(self, config_path: str):
        self.config_path = config_path
        self._engine = None

    def _init(self) -> None:
        try:
            import cityflow
            self._engine = cityflow.Engine(self.config_path, thread_num=4)
        except ImportError:
            raise RuntimeError("Install CityFlow: pip install cityflow")

    def step(self, actions: Dict[str, int]) -> Dict[str, float]:
        """One simulation step. actions: {intersection_id: phase_index}."""
        if self._engine is None:
            self._init()
        for iid, phase in actions.items():
            self._engine.set_tl_phase(iid, phase)
        self._engine.next_step()
        return self._engine.get_lane_waiting_vehicle_count()

    def reset(self) -> None:
        if self._engine is None:
            self._init()
        self._engine.reset()
