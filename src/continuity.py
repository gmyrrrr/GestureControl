"""Use recent palm positions to stabilize hand labels without guessing missing positions."""

from itertools import permutations

import numpy as np


class HandHistory:
    def __init__(self):
        self.recent = {}

    def assign(self, detected, now, cfg):
        self.recent = {
            side: observation
            for side, observation in self.recent.items()
            if now - observation[0] <= cfg["grace"]
        }
        if not detected:
            return {}
        centers = {}
        for label, p in detected.items():
            centers[label] = (
                p[[0, 5, 9, 13, 17], :2].mean(axis=0),
                max(1, np.linalg.norm(p[0] - p[9])),
            )

        def cost(label, side):
            center, size = centers[label]
            if side in self.recent:
                _, prev, scale = self.recent[side]
                distance = min(2.0, np.linalg.norm(center - prev) / max(scale, size))
            else:
                distance = 1.6
            return distance + (0 if label == side else cfg["side_bias"])

        choices = permutations(("Left", "Right"), len(detected))
        best = min(
            choices,
            key=lambda pair: sum(
                cost(label, side) for label, side in zip(detected, pair)
            ),
        )
        result = {}
        for label, side in zip(detected, best):
            self.recent[side] = (now, *centers[label])
            result[side] = detected[label]
        return result
