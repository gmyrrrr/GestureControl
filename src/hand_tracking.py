"""Détecte les mains avec MediaPipe, mesure le pincement et identifie les doigts levés."""

import time
import urllib.request

import cv2
import numpy as np

EDGES = [
    (0, 1),
    (1, 2),
    (2, 3),
    (3, 4),
    (0, 5),
    (5, 6),
    (6, 7),
    (7, 8),
    (5, 9),
    (9, 10),
    (10, 11),
    (11, 12),
    (9, 13),
    (13, 14),
    (14, 15),
    (15, 16),
    (13, 17),
    (0, 17),
    (17, 18),
    (18, 19),
    (19, 20),
]
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"


def clamp(x, lo=0, hi=1):
    return max(lo, min(hi, x))


def finger_pose(p, threshold):
    out = []
    for a, b, c in [(5, 6, 8), (9, 10, 12), (13, 14, 16), (17, 18, 20)]:
        u, v = p[a] - p[b], p[c] - p[b]
        cosine = np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-9)
        out.append(
            "1"
            if cosine < threshold
            and np.linalg.norm(p[c] - p[0]) > np.linalg.norm(p[b] - p[0])
            else "0"
        )
    return "".join(out)


def pinch_ratio(p):
    return float(np.linalg.norm(p[4] - p[8]) / max(np.linalg.norm(p[0] - p[9]), 1e-6))


def matches(rule, pose, pinched, count):
    if count < 1 or ("hands" in rule and count != rule["hands"]):
        return False
    pattern = rule.get("pose", "****")
    return all(a == "*" or a == b for a, b in zip(pattern, pose)) and (
        "pinch" not in rule or rule["pinch"] == pinched
    )


class Tracker:
    def __init__(self, root, conf):
        import mediapipe as mp
        from mediapipe.tasks import python
        from mediapipe.tasks.python import vision

        self.mp = mp
        model = root / "hand_landmarker.task"
        if not model.exists():
            print("Downloading official hand model...", flush=True)
            tmp = model.with_suffix(".part")
            urllib.request.urlretrieve(MODEL_URL, tmp)
            tmp.replace(model)
        opts = vision.HandLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=str(model)),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=2,
            min_hand_detection_confidence=conf,
            min_hand_presence_confidence=conf,
            min_tracking_confidence=conf,
        )
        self.detector = vision.HandLandmarker.create_from_options(opts)
        self.ts = -1

    def detect(self, frame):
        h, w = frame.shape[:2]
        self.ts = max(self.ts + 1, int(time.monotonic() * 1000))
        image = self.mp.Image(
            image_format=self.mp.ImageFormat.SRGB,
            data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB),
        )
        result = self.detector.detect_for_video(image, self.ts)
        # L’image est déjà en miroir. On conserve les étiquettes de MediaPipe ici.
        pairs = sorted(
            zip(result.handedness, result.hand_landmarks),
            key=lambda pair: pair[0][0].score,
            reverse=True,
        )
        hands = {}
        for labels, landmarks in pairs:
            side = labels[0].category_name
            if side in hands:
                side = "Right" if side == "Left" else "Left"
            hands[side] = np.array([[q.x * w, q.y * h, q.z * w] for q in landmarks])
        return hands

    def close(self):
        self.detector.close()


def skeleton(frame, p):
    xy = p[:, :2].astype(int)
    for a, b in EDGES:
        cv2.line(frame, tuple(xy[a]), tuple(xy[b]), (90, 210, 155), 2, cv2.LINE_AA)
    for i, q in enumerate(xy):
        cv2.circle(
            frame,
            tuple(q),
            4,
            (60, 220, 255) if i in (4, 8, 12, 16, 20) else (245, 245, 245),
            -1,
            cv2.LINE_AA,
        )
