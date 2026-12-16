"""Fit only simple strokes. Leave handwriting untouched on a poor fit."""
import numpy as np


def snap(points, cfg):
    if len(points) < 3:
        return
    p = np.asarray(points, dtype=float)
    delta = p[-1]-p[0]
    length = np.linalg.norm(delta)
    if length >= cfg['min_shape']:
        normal = np.array([-delta[1], delta[0]]) / length
        if np.max(np.abs((p-p[0]) @ normal)) <= cfg['line_error']*length:
            return [points[0], points[-1]]
    if len(points) < 10 or np.ptp(p, axis=0).min() < cfg['min_shape']:
        return
    # Least squares estimate of the centre from x²+y² = 2cx*x+2cy*y+k.
    matrix = np.column_stack((2*p, np.ones(len(p))))
    center = np.linalg.lstsq(matrix, (p*p).sum(axis=1), rcond=None)[0][:2]
    radii = np.linalg.norm(p-center, axis=1)
    radius = radii.mean()
    if length > radius*.65 or np.max(abs(radii-radius)) > cfg['circle_error']*radius:
        return
    angles = np.unwrap(np.arctan2(*(p-center).T[::-1]))
    if abs(angles[-1]-angles[0]) < 1.75*np.pi:
        return
    theta = np.linspace(0, 2*np.pi, 129)
    circle = center + radius*np.column_stack((np.cos(theta), np.sin(theta)))
    return [tuple(map(int, xy)) for xy in circle.round()]
