"""Standard Federated Averaging (FedAvg) — pure aggregation logic.

Implements the baseline full-participation aggregation:

    omega_global = sum_{i=1}^{n} w_i * omega_i,   w_i = n_i / N

This module is framework-agnostic (works with plain dicts of tensors) and does
not depend on any GlobalModel instance, database, or service layer.
"""

from typing import Any, Dict, List, Tuple

import torch


def fedavg_aggregate(
    client_state_dict_list: List[Tuple[Dict[str, torch.Tensor], int]],
) -> Dict[str, torch.Tensor]:
    """Aggregates client state dicts using weighted averaging by num_sample.

    Args:
        client_state_dict_list: List of (state_dict, num_sample) tuples where
            state_dict maps parameter name to torch.Tensor and num_sample is the
            number of local training samples for that client.

    Returns:
        Averaged global state_dict. Returns empty dict if input is empty or
        total samples is zero.
    """
    if not client_state_dict_list:
        return {}

    total_sample = sum(num_sample for _, num_sample in client_state_dict_list)
    if total_sample == 0:
        return {}

    # Initialize with the first client's state dict (clone to avoid mutation)
    averaged_state_dict = {
        k: v.clone() for k, v in client_state_dict_list[0][0].items()
    }

    for key in averaged_state_dict.keys():
        weight_sum = None
        for client_dict, num_sample in client_state_dict_list:
            param = client_dict[key].to("cpu")
            weight_param = param * num_sample
            if weight_sum is None:
                weight_sum = weight_param
            else:
                weight_sum += weight_param

        averaged_param = weight_sum / total_sample
        averaged_state_dict[key] = averaged_param

    return averaged_state_dict