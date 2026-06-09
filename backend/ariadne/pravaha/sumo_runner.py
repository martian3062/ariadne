"""
PRAVAHA — SUMO traci interface for live signal deployment.

Connects to a running SUMO instance (or starts one) and applies
RL-derived phase decisions in real-time via TraCI.

Also reads HBEFA emission data per simulation step for live CO₂ tracking.
"""
from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# SUMO_HOME must be set — SUMO is an external tool, not a pip package
_SUMO_HOME = os.getenv("SUMO_HOME", "C:/Program Files (x86)/Eclipse/Sumo")


def _ensure_sumo_home() -> None:
    if not Path(_SUMO_HOME).exists():
        raise EnvironmentError(
            f"SUMO not found at {_SUMO_HOME}. "
            "Set SUMO_HOME env var or install SUMO from sumo.dlr.de"
        )


class SumoController:
    """
    Live SUMO control via TraCI.
    Starts SUMO as a subprocess, then controls it step-by-step.
    """

    def __init__(
        self,
        net_file: str,
        route_file: str,
        port: int = 8813,
        use_gui: bool = False,
        emission_output: Optional[str] = None,
    ):
        self.net_file = net_file
        self.route_file = route_file
        self.port = port
        self.use_gui = use_gui
        self.emission_output = emission_output or str(
            Path("E:/cache/sumo/emissions/live.xml")
        )
        self._traci = None
        self._proc = None

    def start(self) -> None:
        _ensure_sumo_home()
        import sys
        sys.path.append(str(Path(_SUMO_HOME) / "tools"))
        import traci

        sumo_bin = "sumo-gui" if self.use_gui else "sumo"
        cmd = [
            str(Path(_SUMO_HOME) / "bin" / sumo_bin),
            "-n", self.net_file,
            "-r", self.route_file,
            "--emission-output", self.emission_output,
            "--device.emissions.probability", "1.0",
            "--remote-port", str(self.port),
            "--no-warnings",
        ]
        self._proc = subprocess.Popen(cmd)
        time.sleep(2.0)  # wait for SUMO to open the port
        traci.init(self.port)
        self._traci = traci

    def get_state(self) -> Dict[str, Dict]:
        """Per-intersection: queue lengths, waiting time, current phase."""
        state = {}
        for tl_id in self._traci.trafficlight.getIDList():
            lanes = self._traci.trafficlight.getControlledLanes(tl_id)
            state[tl_id] = {
                "phase": self._traci.trafficlight.getPhase(tl_id),
                "queue": {l: self._traci.lane.getLastStepHaltingNumber(l) for l in lanes},
                "waiting_s": {l: self._traci.lane.getWaitingTime(l) for l in lanes},
            }
        return state

    def set_phases(self, actions: Dict[str, int]) -> None:
        """Apply RL-derived phase decisions to all intersections."""
        for tl_id, phase in actions.items():
            self._traci.trafficlight.setPhase(tl_id, phase)

    def step(self) -> None:
        self._traci.simulationStep()

    def live_co2_mg_s(self) -> float:
        """Sum CO₂ emission (mg/s) across all vehicles in current step."""
        total = 0.0
        for veh_id in self._traci.vehicle.getIDList():
            total += self._traci.vehicle.getCO2Emission(veh_id)
        return total

    def stop(self) -> None:
        if self._traci:
            self._traci.close()
        if self._proc:
            self._proc.terminate()
