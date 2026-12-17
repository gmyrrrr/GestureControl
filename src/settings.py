"""Load and validate gestures, modes and thresholds from config/gestures.json."""

import json

from .intents import INTENTS
from .paths import CONFIG


def load(path=CONFIG):
    cfg = json.loads(path.read_text())
    t, d, m, v, n = (
        cfg[k] for k in ("tracking", "drawing", "mouse", "volume", "navigation")
    )
    if not (
        0 < t["pinch_on"] < t["pinch_off"]
        and 0 < t["smoothing"] <= 1
        and v["min_ratio"] < v["max_ratio"]
        and 0 <= m["thumb_release"] < m["thumb_click"]
        and m["speed"] > 0
        and m["axis_ratio"] >= 1
        and 0 < m["scroll_deadzone"] < 0.5
        and m["gain"] > 0
        and m["radius"] > 0
        and m["jitter_px"] > 0
        and m["boost_range"] > 0
        and 0 <= m["palm_weight"] <= 1
        and 0 < m["scroll_interval"] <= m["scroll_slow"]
        and 0 < cfg["cube"]["min_seconds"] < cfg["cube"]["double_seconds"]
        and 0 < t["grace"] < n["select_hold"]
        and 0 <= t["side_bias"] < 1
        and 0 <= n["thumb_margin"] < n["thumb_spread"]
        and d["depth_limit"] > 0
        and d["occlusion_seconds"] > 0
        and 0 < d["eraser_min"] <= d["eraser_max"]
        and 0 <= d["eraser_span"][0] < d["eraser_span"][1]
        and 0 < d["circle_turns"] <= 1
        and d["circle_gap"] > 0
        and cfg["cube"]["zoom_factor"] > 1
        and 200 <= cfg["window"]["preview_width"] <= 640
        and d["bridge_ratio"] > 0
        and type(d["confirm_frames"]) is int
        and d["confirm_frames"] >= 1
        and m["scroll_delay"] >= 0
        and 0 < d["pinch_on"] < d["pinch_off"]
    ):
        raise ValueError("Invalid tracking, mouse or volume thresholds")
    clap = cfg["clap"]
    if not (
        0 < cfg["pause"]["hold"]
        and 0
        < cfg["pause"]["release"]
        <= cfg["pause"]["max_frame_gap"]
        < cfg["pause"]["hold"]
        and len(cfg["pause"]["pose"]) == 4
        and set(cfg["pause"]["pose"]) <= {"0", "1"}
        and -1 < m["scroll_cosine"] < 0
        and m["scroll_pixels"] >= 1
        and m["scroll_steps"] > 0
        and clap["repeat_window"] > 0
        and 0 < clap["occlusion"] < clap["approach"]
        and clap["touch"] < clap["near"] < clap["apart"]
        and 0 < clap["touch"] < clap["reopen"] < clap["apart"]
        and min(clap[k] for k in ("approach", "release", "vertical", "travel")) > 0
        and 0 < m["double_fist_min"] < m["double_fist_seconds"]
        and m["left_click_hold"] > 0
        and d["edit_deadzone"] >= 0
        and d["edit_min_radius"] > 0
    ):
        raise ValueError("Invalid clap, fist or shape editing settings")
    if any(
        len(color) != 3
        or any(type(ch) is not int or not 0 <= ch <= 255 for ch in color)
        for color in d["colors_bgr"]
    ):
        raise ValueError("Invalid BGR color")
    if any(type(d[k]) is not int for k in ("width", "max_width", "eraser_width")):
        raise ValueError("Widths must be integers")
    if (
        not d["colors_bgr"]
        or not 1 <= d["width"] <= d["max_width"]
        or d["eraser_width"] < 1
    ):
        raise ValueError("Invalid palette or width")
    modes = cfg["modes"]
    if (
        len(modes) != len(INTENTS)
        or {r["intent"] for r in modes.values()} != INTENTS.keys()
        or cfg["start"] not in modes
    ):
        raise ValueError("Invalid modes")
    for rule in [*cfg["bindings"].values(), *cfg["modes"].values()]:
        pose = rule.get("pose", "****")
        if (
            len(pose) != 4
            or set(pose) - set("01*")
            or rule.get("mode", cfg["start"]) not in modes
            or rule.get("hold", 1) <= 0
        ):
            raise ValueError(f"Invalid gesture {rule}")
    if any(
        type(cfg["shazam"][k]) is not int or cfg["shazam"][k] < 1
        for k in ("sample_seconds", "retry_seconds")
    ):
        raise ValueError("Invalid Shazam timing settings")
    if n["select_hold"] <= 0:
        raise ValueError("Invalid duration")
    return cfg
