"""Convertit la position des deux mains en translation, rotation et zoom de la forme 3D."""

import math

import cv2
import numpy as np

from .base import Intent

CUBE = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
EDGES = [
    (i, j)
    for i in range(8)
    for j in range(i + 1, 8)
    if np.count_nonzero(CUBE[i] != CUBE[j]) == 1
]


PYRAMID = np.array([[-1, 1, -1], [1, 1, -1], [1, 1, 1], [-1, 1, 1], [0, -1.4, 0]])
OCTAHEDRON = np.vstack((np.eye(3), -np.eye(3))) * 1.4
SHAPES = [
    ("Cube", CUBE, EDGES),
    (
        "Pyramide",
        PYRAMID,
        [(i, (i + 1) % 4) for i in range(4)] + [(i, 4) for i in range(4)],
    ),
    (
        "Octaèdre",
        OCTAHEDRON,
        [(i, j) for i in range(6) for j in range(i + 1, 6) if j - i != 3],
    ),
]


def project(frame, shape, center, scale, yaw, pitch, roll):
    _, vertices, edges = SHAPES[shape]
    c, s = math.cos(yaw), math.sin(yaw)
    ry = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    c, s = math.cos(pitch), math.sin(pitch)
    rx = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    c, s = math.cos(roll), math.sin(roll)
    rz = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    v = vertices @ (rz @ rx @ ry).T
    xy = (v[:, :2] * (scale / (4 - v[:, 2]))[:, None] + center).astype(int)
    for i, j in edges:
        cv2.line(frame, tuple(xy[i]), tuple(xy[j]), (60, 240, 255), 2, cv2.LINE_AA)
    for p in xy:
        cv2.circle(frame, tuple(p), 4, (255, 255, 255), -1)


class Cube(Intent):
    state = None
    index = 0
    zoom = 1.0

    def reset(self):
        super().reset()
        self.first = None
        self.closed = False

    @property
    def detail(self):
        return (
            f"{SHAPES[self.index][0]} · ×{self.zoom:.2f}"
            if self.zoom != 1
            else SHAPES[self.index][0]
        )

    def advance(self):
        self.index = (self.index + 1) % len(SHAPES)
        self.first = None
        return self.detail

    def key(self, key, armed, root, shape):
        keys = self.cfg["keys"]
        if key in keys["increase"] + keys["decrease"]:
            factor = self.cfg["cube"]["zoom_factor"]
            self.zoom *= factor if key in keys["increase"] else 1 / factor
            return self.detail
        if key == self.cfg["keys"]["shape"]:
            return self.advance()

    def update(self, f):
        message = None
        closed = "shape" in f.active
        if closed and not self.closed:
            cfg = self.cfg["cube"]
            if (
                self.first is not None
                and cfg["min_seconds"] <= f.now - self.first <= cfg["double_seconds"]
            ):
                message = self.advance()
            else:
                self.first = f.now
        self.closed = closed
        if "cube" in f.active:
            a, b = sorted(f.hands, key=lambda p: p[0, 0])
            center = (a[8, :2] + b[8, :2]) / 2
            d = b[8, :2] - a[8, :2]
            c = self.cfg["cube"]
            size = max(np.linalg.norm(d) * c["scale"], c["minimum"])
            self.state = (
                center,
                size,
                (center[0] / f.width - 0.5) * c["yaw"],
                (center[1] / f.height - 0.5) * c["pitch"],
                math.atan2(d[1], d[0]),
            )

        return message

    def render(self, image):
        h, w = image.shape[:2]
        center, scale, *angles = self.state or ((w / 2, h / 2), 200.0, 0.5, 0.4, 0.0)
        project(image, self.index, center, scale * self.zoom, *angles)
        return image
