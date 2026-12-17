"""Convertit la position des deux mains en translation, rotation et zoom du cube."""

import math

import cv2
import numpy as np

from ..hand_tracking import clamp
from .base import Intent

CUBE = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
EDGES = [
    (i, j)
    for i in range(8)
    for j in range(i + 1, 8)
    if np.count_nonzero(CUBE[i] != CUBE[j]) == 1
]


def cube(frame, center, scale, yaw, pitch, roll):
    c, s = math.cos(yaw), math.sin(yaw)
    ry = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    c, s = math.cos(pitch), math.sin(pitch)
    rx = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    c, s = math.cos(roll), math.sin(roll)
    rz = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    v = CUBE @ (rz @ rx @ ry).T
    xy = (v[:, :2] * (scale / (4 - v[:, 2]))[:, None] + center).astype(int)
    for i, j in EDGES:
        cv2.line(frame, tuple(xy[i]), tuple(xy[j]), (60, 240, 255), 2, cv2.LINE_AA)
    for p in xy:
        cv2.circle(frame, tuple(p), 4, (255, 255, 255), -1)


class Cube(Intent):
    state = None

    def update(self, f):
        if "cube" in f.active:
            a, b = sorted(f.hands, key=lambda p: p[0, 0])
            center = (a[8, :2] + b[8, :2]) / 2
            d = b[8, :2] - a[8, :2]
            c = self.cfg["cube"]
            size = clamp(np.linalg.norm(d) * c["scale"], c["minimum"], c["maximum"])
            self.state = (
                center,
                size,
                (center[0] / f.width - 0.5) * c["yaw"],
                (center[1] / f.height - 0.5) * c["pitch"],
                math.atan2(d[1], d[0]),
            )

    def render(self, image):
        h, w = image.shape[:2]
        cube(image, *(self.state or ((w / 2, h / 2), 200.0, 0.5, 0.4, 0.0)))
        return image
