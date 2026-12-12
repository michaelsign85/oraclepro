"""Directional labels and inference for the Automatic Gold model."""

import numpy as np


SELL, NEUTRAL, BUY = range(3)


def gold_labels(bid, spread_points, *, point, contract_size, slippage_points, commission_per_lot):
    """Label the next close against both executable sides of the current close."""
    if not (spread_points > 0).any() or point <= 0 or contract_size <= 0:
        raise ValueError("Gold labels require a broker point, contract size and historical spread")
    # Missing spreads have no reliable cost. Exclude those examples in the trainer.
    ask = bid + spread_points * point
    cost = 2 * slippage_points * point + commission_per_lot / contract_size
    labels = np.full(len(bid), NEUTRAL, dtype=np.int32)
    labels[1:] = np.where(bid[1:] - ask[:-1] > cost, BUY,
                          np.where(bid[:-1] - ask[1:] > cost, SELL, NEUTRAL))
    return labels


def direction_score(output):
    """Convert legacy binary and gold three-class outputs to the fusion score."""
    output = np.asarray(output)
    if output.shape == (1,):
        probability = float(output[0])
    elif output.shape == (3,):
        sell, neutral, buy = map(float, output)
        probability = 0.5 if neutral >= max(sell, buy) else 0.5 + (buy - sell) / 2
    else:
        raise ValueError(f"Unexpected direction model output {output.shape}")
    return probability, abs(probability - 0.5) * 2
