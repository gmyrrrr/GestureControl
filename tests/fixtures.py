"""Construit des mains simulées avec les mêmes points de repère que MediaPipe."""

import numpy as np


def hand(pose, x=100, pinch=False):
    p = np.zeros((21, 3))
    p[0] = x, 160, 0
    for bit, j in zip(pose, [5, 9, 13, 17]):
        p[j] = x, 120, 0
        p[j + 1] = x, 90, 0
        p[j + 3] = x, 50 if bit == "1" else 110, 0
    p[4] = p[8] + (0 if pinch else 40, 0, 0)
    return p
