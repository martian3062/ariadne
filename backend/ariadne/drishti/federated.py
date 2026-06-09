"""
DRISHTI — Federated learning with Flower / flwr (Apache 2.0).

Train DRISHTI detectors across camera nodes WITHOUT centralising footage.
Each edge node trains locally on its own video stream, then sends only
weight updates to the aggregation server.

This directly reuses EVOLET federated-learning IP and pre-answers the
privacy question for the Flipkart panel: video never leaves the junction.

Architecture:
  FlowerServer (central) — FedAvg aggregation
  FlowerClient (each camera node) — local fine-tune of RF-DETR / YOLO
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

MODEL_CACHE = Path("E:/cache/models")


# ---------------------------------------------------------------------------
# Flower Client — runs on each camera node
# ---------------------------------------------------------------------------

def get_flower_client_class():
    """Returns the FlowerClient class; lazy import so Flower is optional."""
    try:
        import flwr as fl
        import torch
    except ImportError:
        return None

    class FlowerClient(fl.client.NumPyClient):
        """
        Each junction camera node instantiates one FlowerClient.
        Sends only gradient updates — raw frames stay on-device.
        """

        def __init__(
            self,
            model,                  # RF-DETR or YOLO model instance
            train_loader,           # local DataLoader
            val_loader,
            camera_id: str,
            local_epochs: int = 1,
        ):
            self.model = model
            self.train_loader = train_loader
            self.val_loader = val_loader
            self.camera_id = camera_id
            self.local_epochs = local_epochs
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            self.model.to(self.device)

        def get_parameters(self, config) -> List[np.ndarray]:
            return [p.cpu().numpy() for p in self.model.parameters()]

        def set_parameters(self, parameters: List[np.ndarray]) -> None:
            import torch
            for param, new_val in zip(self.model.parameters(), parameters):
                param.data = torch.tensor(new_val, dtype=param.dtype).to(self.device)

        def fit(
            self, parameters: List[np.ndarray], config: Dict
        ) -> Tuple[List[np.ndarray], int, Dict]:
            import torch
            self.set_parameters(parameters)
            self.model.train()
            optimizer = torch.optim.AdamW(self.model.parameters(), lr=1e-4)
            n_samples = 0
            for _ in range(self.local_epochs):
                for imgs, targets in self.train_loader:
                    imgs = [i.to(self.device) for i in imgs]
                    targets = [{k: v.to(self.device) for k, v in t.items()} for t in targets]
                    loss_dict = self.model(imgs, targets)
                    loss = sum(loss_dict.values())
                    optimizer.zero_grad()
                    loss.backward()
                    optimizer.step()
                    n_samples += len(imgs)
            return self.get_parameters({}), n_samples, {"camera_id": self.camera_id}

        def evaluate(
            self, parameters: List[np.ndarray], config: Dict
        ) -> Tuple[float, int, Dict]:
            self.set_parameters(parameters)
            self.model.eval()
            # Simplified: return dummy loss — replace with real eval in production
            return 0.0, len(self.val_loader.dataset), {"accuracy": 0.0}

    return FlowerClient


# ---------------------------------------------------------------------------
# Flower Server — central aggregation node
# ---------------------------------------------------------------------------

def start_server(
    num_rounds: int = 10,
    min_clients: int = 2,
    server_address: str = "0.0.0.0:8080",
) -> None:
    """Start a FedAvg aggregation server. Run this on the central VM."""
    try:
        import flwr as fl
    except ImportError:
        raise RuntimeError("Install flwr: pip install flwr")

    strategy = fl.server.strategy.FedAvg(
        fraction_fit=1.0,
        fraction_evaluate=0.5,
        min_fit_clients=min_clients,
        min_evaluate_clients=1,
        min_available_clients=min_clients,
    )
    fl.server.start_server(
        server_address=server_address,
        config=fl.server.ServerConfig(num_rounds=num_rounds),
        strategy=strategy,
    )


def start_client(
    model,
    train_loader,
    val_loader,
    camera_id: str,
    server_address: str = "127.0.0.1:8080",
) -> None:
    """Start a Flower client on an edge camera node."""
    try:
        import flwr as fl
    except ImportError:
        raise RuntimeError("Install flwr: pip install flwr")

    FlowerClient = get_flower_client_class()
    if FlowerClient is None:
        raise RuntimeError("Install flwr and torch")

    client = FlowerClient(model, train_loader, val_loader, camera_id)
    fl.client.start_numpy_client(server_address=server_address, client=client)
