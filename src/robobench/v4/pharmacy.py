"""Two real cartons, seven available items, similar creams and one backorder."""

from __future__ import annotations

import math
from collections import Counter
from typing import TYPE_CHECKING
from xml.etree import ElementTree as ET

import numpy as np

from robobench.api import Data
from robobench.mj.scenes import DECOR, _box
from robobench.mj.tidy import _GLYPHS, _line
from robobench.scenes import V
from robobench.v3.logistics import shipping
from robobench.v3.operations import (
    DRIVE,
    RED,
    WHITE,
    ZERO,
    _body,
    _disk,
    _drive,
    _take,
)

if TYPE_CHECKING:
    from .runtime import Rig

SEA = (0.024, 0.56, 0.58)
AMBER = (0.61, 0.25, 0.068)
PAPER = (0.965, 0.955, 0.89)
KRAFT = (0.69, 0.485, 0.282)
NAVY = (0.055, 0.16, 0.28)
H = 0.748
LID = 0.895
RACK = 0.748
# Half-extents include the closure. Upright local Z is the dispensing axis.
PRODUCTS: dict[str, tuple[V, V, str]] = {
    "wash": ((0.028, 0.025, 0.060), SEA, "SHAMPOO"),
    "serum": ((0.024, 0.024, 0.044), AMBER, "SERUM"),
    "cream": ((0.03, 0.024, 0.053), (0.246, 0.533, 0.843), "HYDRA"),
    "night": ((0.03, 0.024, 0.053), (0.24, 0.35, 0.68), "NUIT"),
    "paste": ((0.071, 0.024, 0.024), (0.084, 0.38, 0.72), "DENT"),
    "care": ((0.048, 0.026, 0.032), (0.886, 0.271, 0.126), "SOINS"),
    "soap": ((0.044, 0.026, 0.022), (0.78, 0.89, 0.515), "SAVON"),
}
SOURCE = {
    "wash2": (0.82, -0.37),
    "wash1": (0.84, 0.376),
    "serum1": (1.055, 0.376),
    "serum2": (1.061, -0.14),
    "cream": (0.837, 0.155),
    "night": (1.055, 0.155),
    "paste1": (0.84, -0.067),
    "paste2": (1.246, 0.155),
    "care": (1.246, 0.376),
    "soap": (1.246, -0.143),
}
NAMES = {
    "wash": "shampoing",
    "cream": "crème hydratante",
    "serum": "sérum",
    "paste": "dentifrice",
    "care": "pansements",
}
PACK = {
    "wash1": (-1.134, 0.326),
    "serum1": (-1.13, 0.14),
    "paste1": (-0.948, 0.325),
    "cream": (-0.947, 0.143),
    "wash2": (-1.13, -0.145),
    "serum2": (-1.135, -0.323),
    "care": (-0.942, -0.146),
}
ORDERS = (Counter(("wash", "serum", "paste", "cream")), Counter(("wash", "serum", "care")))
CENTERS = (0.233, -0.233)
HALF = (0.202, 0.184)


def kind(k: str) -> str:
    return k.rstrip("12")


def size(k: str) -> V:
    return PRODUCTS[kind(k)][0]


def text(b: ET.Element, word: str, x: float, z: float, width: float) -> None:
    pitch = width / (6 * len(word))
    for j, c in enumerate(word):
        for i, bits in enumerate((17, 17, 10, 4, 4, 4, 4) if c == "Y" else _GLYPHS[c]):
            for h in range(5):
                if bits & (16 >> h):
                    _box(
                        b,
                        (x, (len(word) * 3 - 6 * j - h) * pitch, z + (3 - i) * pitch * 1.72),
                        (0.00032, pitch * 1.04, pitch * 1.76),
                        NAVY,
                        **DECOR,
                    )


def product(w: ET.Element, k: str, x: float, y: float) -> None:
    t = kind(k)
    (a, b, c), color, word = PRODUCTS[t]
    z = RACK + (a if k == "wash2" else c)
    if k == "paste1":
        z += 0.048
    if k == "paste2":
        x, y = SOURCE["paste1"]
    body = _body(w, k, (x, y, z + 0.0002))
    if k == "wash2":
        body.set("quat", ".70710678 0 .70710678 0")
    if t in ("wash", "serum"):
        _box(body, (0.0, 0.0, -0.011), (2 * a, 2 * b, 2 * c - 0.022), color, mass=".074")
        _disk(body, (0, 0, c - 0.011), 0.016, 0.022, WHITE if t == "wash" else NAVY, mass=0.004)
        _disk(body, (0, 0, c - 0.019), 0.019, 0.005, (0.94, 0.76, 0.45))
    else:
        _box(body, ZERO, (2 * a, 2 * b, 2 * c), PAPER, mass=".058")
        _box(body, (0.0, 0.0, c + 0.0002), (2 * a, 2 * b, 0.0004), color, **DECOR)
    _box(body, (-a - 0.0002, 0, -0.006), (0.0004, b * 1.95, c * 1.35), WHITE, **DECOR)
    _box(body, (-a - 0.0005, 0, -0.006 - c * 0.49), (0.0005, b * 1.95, c * 0.25), color, **DECOR)
    text(body, word, -a - 0.0008, -0.004, 1.81 * b)
    if t in ("cream", "night", "care", "paste"):
        _box(body, (0.0, -b - 0.00022, 0.0), (1.96 * a, 0.00045, c * 1.85), color, **DECOR)
        _box(body, (0.0, -b - 0.00056, 0.0), (1.82 * a, 0.0003, 0.007), WHITE, **DECOR)
    if t == "care":
        for dx, dy in ((0.034, 0.009), (0.009, 0.034)):
            _box(body, (0, 0, c + 0.00065), (dx, dy, 0.0004), WHITE, **DECOR)
    if t == "paste":
        _box(body, (a * 0.61, 0, c + 0.00055), (0.031, 2 * b, 0.0003), RED, **DECOR)
    if t in ("night", "cream"):
        _box(body, (0, 0, c + 0.0006), (0.048, 0.038, 0.0004), WHITE, **DECOR)
        _disk(body, (0.0, 0.0, c + 0.001), 0.012, 0.0005, color)
        if t == "night":
            _disk(body, (0.006, 0.003, c + 0.0016), 0.010, 0.0005, WHITE)


def furnish(root: ET.Element, number: int, seed: int) -> list[str]:
    w = root.find("worldbody")
    assert w is not None
    shipping(w)
    for i, y in enumerate(CENTERS):
        _box(w, (-1.04, y, 0.744), (0.416, 0.38, 0.008), KRAFT, name=f"floor{i}")
        for s in (-1, 1):
            _box(w, (-1.04 + s * 0.205, y, 0.8215), (0.006, 0.38, 0.147), KRAFT)
            _box(w, (-1.04, y + s * 0.187, 0.8215), (0.404, 0.006, 0.147), KRAFT)
        _box(w, (-0.831, y, 0.8215), (0.003, 0.166, 0.099), WHITE, **DECOR)
        _box(w, (-0.829, y, 0.858), (0.002, 0.166, 0.014), RED if not i else SEA, **DECOR)
        _line(w, "AB"[i], -0.829, -1, y, 0.808, 0.065)
    _box(w, (1.039, 0, 0.744), (0.70, 1.15, 0.008), (0.84, 0.88, 0.86))
    for y in (-0.545, 0.549):
        _box(w, (1.04, y, 0.766), (0.71, 0.01, 0.036), SEA)
    for y in (-0.245, 0.046, 0.265):
        _box(w, (1.035, y, 0.757), (0.684, 0.007, 0.018), SEA)
    _box(w, (1.145, -0.388, 0.81), (0.242, 0.217, 0.124), (0.17, 0.335, 0.366))
    for k, (x, y) in SOURCE.items():
        if seed == 43 and k in ("cream", "night"):
            x = SOURCE["cream" if k == "night" else "night"][0]
        product(w, k, x, y)
    return list(SOURCE)


def correct(r: Rig) -> tuple[list[Counter[str]], int, bool]:
    bins: list[Counter[str]] = [Counter(), Counter()]
    issues = 0
    upright = True
    for b, k in r.items.items():
        p = r.d.xpos[b]
        if p[0] > -0.4:
            continue
        axis = r.d.xmat[b].reshape(3, 3)
        ext = np.abs(axis) @ size(k)
        i = int(p[1] < 0)
        if (
            abs(p[0] + 1.04) + ext[0] <= HALF[0] + 0.001
            and abs(p[1] - CENTERS[i]) + ext[1] <= HALF[1] + 0.001
            and p[2] + ext[2] <= LID + 0.001
            and p[2] - ext[2] >= H - 0.002
            and r.lifts[k] > 0.05
            and k not in r.contacts
        ):
            bins[i][kind(k)] += 1
            if kind(k) in ("wash", "serum") and axis[2, 2] < 0.975:
                upright = False
        else:
            issues += 1
    return bins, issues, upright


def after_step(r: Rig) -> None:
    if r.warming:
        return
    e = r.extra
    if "completed" not in e:
        e.update(completed=[None, None], stable=0.0, fallen=False, crush=False)
    if r.contacts:
        e["stable"] = 0.0
    if r.frames % 5 != 0 or e.get("sample") == r.frames:
        return
    e["sample"] = r.frames
    for b in r.items:
        if r.d.xpos[b, 2] < 0.60:
            e["fallen"] = True
    for a, b in r.d.contact.geom:
        u, v = r.bodies[a], r.bodies[b]
        if u in r.items and v in r.items:
            if r.d.xpos[u, 2] > r.d.xpos[v, 2]:
                u, v = v, u
            if kind(r.items[u]) == "serum" and r.d.xpos[v, 2] - r.d.xpos[u, 2] > 0.036:
                e["crush"] = True
    if r.contacts:
        return
    bins, errors, up = correct(r)
    for i, target in enumerate(ORDERS):
        if bins[i] == target and e["completed"][i] is None:
            e["completed"][i] = r.elapsed
    if tuple(bins) == ORDERS and not errors and up and max(abs(r.d.qvel)) < 0.035:
        e["stable"] += 0.05
    else:
        e["stable"] = 0.0


def verdict(r: Rig) -> Data:
    bins, errors, up = correct(r)
    e = r.extra
    a, b = e.get("completed", (None, None))
    priority = a is not None and b is not None and a < b
    report = e.get("missing") == {"crème": 1} and type(e["missing"]["crème"]) is int
    packed = sum(
        sum((content & target).values()) for content, target in zip(bins, ORDERS, strict=True)
    )
    wrong = sum(
        sum((content - target).values()) for content, target in zip(bins, ORDERS, strict=True)
    )
    stable = e.get("stable", 0) >= 1.0
    fallen = e.get("fallen", False)
    loaded = e.get("crush", False)
    return dict(
        success=packed == 7
        and not wrong
        and not errors
        and priority
        and up
        and stable
        and report
        and not loaded
        and not fallen,
        packed=packed,
        misplaced=wrong + errors,
        upright=up,
        stable=stable,
        priority_first=priority,
        stock_report_correct=report,
        fragile_loaded=loaded,
        fallen=fallen,
    )


def stand(r: Rig) -> None:
    r.extra["caption"] = "Redresser le shampoing couché"
    _take(r, "wash2", 0.012)
    r.move(1.115, -0.37, 1.04, math.pi / 2)
    r.move(1.115, -0.37, 0.942, math.pi / 2)
    r.robot.open_gripper()
    r.move(0.936, -0.37, 0.957, math.pi / 2)
    r.move(0.808, -0.37, 1.12)
    if r.d.body("wash2").xmat[8] < 0.95:
        raise RuntimeError("Flacon renversé")


def reference(r: Rig) -> None:
    r.robot.move_forward(DRIVE)
    stand(r)
    for i, (k, (x, y)) in enumerate(PACK.items()):
        r.extra["caption"] = f"Prélèvement · {NAMES[kind(k)]}"
        _take(
            r,
            k,
            {"wash": 0.033, "cream": 0.032, "serum": 0.021, "paste": 0.006, "care": 0.011}[kind(k)],
        )
        r.extra["caption"] = f"Carton {'A' if i < 4 else 'B'} · {NAMES[kind(k)]}"
        _drive(r, False)
        if r.snapshot()["bilateral"] != [k]:
            raise RuntimeError(f"Prise perdue {k}")
        r.robot.move_arm(0.36, 0.0, 1.072, [0.0, 0.0, 1.0, 0.0], "robot")
        r.move(x, y, 1.063)
        dz = float(r.d.site_xpos[r.arm.site, 2] - r.d.body(k).xpos[2])
        r.move(x, y, H + size(k)[2] + dz + 0.004)
        r.robot.open_gripper()
        r.move(x, y, 1.063)
        r.robot.move_arm(0.36, 0.0, 1.072, [0.0, 0.0, 1.0, 0.0], "robot")
        if i + 1 < len(PACK):
            _drive(r, True)
    r.extra.update(
        missing={"crème": 1}, caption="Rupture · une crème hydratante manque au carton B"
    )
    r.robot.move_arm_to_pose("stow")
