"""AOCS (Approximate Optimal Client Sampling) — pure mathematical core.

Implements Algorithm 2 (iterative probability calibration) and Algorithm 3
(unbiased FedAvg aggregation) from Chen, Horváth, & Richtárik (TMLR 2022).

This module is framework-agnostic and does not depend on any database,
service layer, or GlobalModel instance.
"""

import random
from typing import Any, Dict, List, Optional, Tuple

import torch


def compute_client_weights(num_samples: List[int]) -> List[float]:
    """Computes client weights w_i = n_i / sum(n_j) with sum(w_i) = 1.

    Falls back to uniform weights if total samples is zero.
    """
    n = len(num_samples)
    if n == 0:
        return []
    total = sum(max(0, s) for s in num_samples)
    if total <= 0:
        return [1.0 / n for _ in range(n)]
    return [max(0, s) / total for s in num_samples]


def compute_aocs_probabilities(
    weighted_norms: List[float],
    expected_batch_size: int,
    j_max: int = 4,
) -> Tuple[List[float], float, List[dict]]:
    """Algorithm 2: Approximate Optimal Client Sampling (iterative calibration).

    Args:
        weighted_norms: List u_i^k = w_i * ||U_i^k||_2 for each client i.
        expected_batch_size: Target expected number of selected clients m.
        j_max: Maximum calibration iterations (default 4).

    Returns:
        (probabilities, u_total, calibration_history)
    """
    n = len(weighted_norms)
    if n == 0:
        return [], 0.0, []

    m = max(1, int(expected_batch_size))
    sanitized_norms = [max(0.0, float(u)) for u in weighted_norms]
    u_total = float(sum(sanitized_norms))

    # Edge case: m >= n -> full participation (all p_i = 1)
    if m >= n:
        return [1.0] * n, u_total, []

    # Edge case: all norms zero -> fallback uniform sampling m / n
    if u_total <= 0.0:
        uniform_p = min(m / n, 1.0)
        return [uniform_p] * n, 0.0, []

    # Step: p_i^k = min{ m * u_i^k / u^k, 1 }
    probs = [min((m * u_i) / u_total, 1.0) for u_i in sanitized_norms]
    calibration_history: List[dict] = []

    # Iterative probability recalibration
    for iteration in range(1, j_max + 1):
        I_k = sum(1 for p in probs if p < 1.0)
        P_k = sum(p for p in probs if p < 1.0)

        if I_k == 0 or P_k <= 0.0:
            break

        C_k = (m - n + I_k) / P_k
        calibration_history.append(
            {
                "iteration": iteration,
                "I_k": I_k,
                "P_k": float(P_k),
                "C_k": float(C_k),
            }
        )

        # Early stop if C^k <= 1
        if C_k <= 1.0:
            break

        # Recalibrate p_i^k = min{ C^k * p_i^k, 1 } for p_i^k < 1
        probs = [
            min(C_k * p, 1.0) if p < 1.0 else 1.0 for p in probs
        ]

    return probs, u_total, calibration_history


def sample_clients_with_draws(
    probabilities: List[float],
    seed: Optional[int] = None,
) -> tuple[List[bool], List[float]]:
    """Independent Bernoulli sampling returning both selections and random draws r in [0, 1).

    For p >= 1.0, draw is recorded as 0.0 (always < p -> selected).
    For p <= 0.0, draw is recorded as 1.0 (always >= p -> not selected).
    For 0 < p < 1, draw is rng.random() and client is selected iff draw < p.
    """
    rng = random.Random(seed) if seed is not None else random
    selected: List[bool] = []
    draws: List[float] = []
    for p in probabilities:
        if p >= 1.0:
            draws.append(0.0)
            selected.append(True)
        elif p <= 0.0:
            draws.append(1.0)
            selected.append(False)
        else:
            r = rng.random()
            draws.append(r)
            selected.append(r < p)
    return selected, draws


def sample_clients(
    probabilities: List[float],
    seed: Optional[int] = None,
) -> List[bool]:
    """Independent Bernoulli sampling: client i selected with prob p_i^k.

    Args:
        probabilities: List of sampling probabilities p_i^k in [0, 1].
        seed: Optional random seed for reproducibility.

    Returns:
        List of booleans indicating whether each client is selected.
    """
    selected, _ = sample_clients_with_draws(probabilities=probabilities, seed=seed)
    return selected


def compute_aocs_fedavg_state_dict(
    global_state_dict: Dict[str, torch.Tensor],
    client_updates: List[dict],
    eta_g: float = 1.0,
) -> Dict[str, torch.Tensor]:
    """Algorithm 3: FedAvg with Optimal Client Sampling (unbiased aggregation).

    For each selected client i in S^k:
        Delta_y_i^k = x^k - y_{i,R}^k
        Delta_x^k   = sum_{i in S^k} (w_i / p_i^k) * Delta_y_i^k
        x^{k+1}     = x^k - eta_g * Delta_x^k

    Args:
        global_state_dict: Current global model state dict (x^k).
        client_updates: List of dicts with keys:
            "state_dict": client's local state dict (y_{i,R}^k),
            "client_weight": w_i (float),
            "sampling_prob": p_i^k (float).
        eta_g: Global learning rate (default 1.0).

    Returns:
        New global state dict (x^{k+1}). Returns a copy of global_state_dict
        if client_updates is empty (no selected clients).
    """
    new_global_state_dict = {k: v.clone() for k, v in global_state_dict.items()}
    if not client_updates:
        return new_global_state_dict

    target_keys = list(client_updates[0]["state_dict"].keys())
    for key in target_keys:
        x_k = new_global_state_dict[key].to("cpu", dtype=torch.float32)
        delta_x_k = torch.zeros_like(x_k)

        for entry in client_updates:
            w_i = float(entry["client_weight"])
            p_i = float(entry["sampling_prob"])
            if p_i <= 0.0:
                continue
            y_i = entry["state_dict"][key].to("cpu", dtype=torch.float32)
            delta_y_i = x_k - y_i
            delta_x_k += (w_i / p_i) * delta_y_i

        new_global_state_dict[key] = x_k - float(eta_g) * delta_x_k

    return new_global_state_dict