"""Shared industrial hall and compact workcells, in metres, with solid machine guards."""

from xml.etree import ElementTree as ET

from robobench.mj.scenes import DECOR, _box, _xyz
from robobench.scenes import V

INK = (0.105, 0.16, 0.21)
SILVER = (0.63, 0.71, 0.75)
CERAMIC = (0.83, 0.87, 0.89)
TEAL = (0.045, 0.40, 0.48)
YELLOW = (0.98, 0.66, 0.095)
GRAPHITE = (0.25, 0.32, 0.38)


def _round(w: ET.Element, p: V, rad: float, h: float, color: V, axis: str = "0 0 1") -> None:
    ET.SubElement(
        w,
        "geom",
        type="cylinder",
        pos=_xyz(p),
        size=f"{rad} {h / 2}",
        zaxis=axis,
        rgba=_xyz(color) + " 1",
    )


def hall(root: ET.Element, number: int) -> None:
    """One service bay, with a larger marked area for the two-sided picking aisle."""
    w = root.find("worldbody")
    tiles = root.find("asset/texture[@name='tiles']")
    assert w is not None and tiles is not None
    # Front oblique operator camera. Do not alter the mast or wrist observations.
    if number in (21, 26, 28):
        camera = w.find("camera[@name='overview']")
        assert camera is not None
        if number == 21:
            pos, axes = "-.944 -1.346 2.313", ".682 -.731 0 .460 .429 .777"
        else:
            pos, axes = "-.571 -1.358 2.474", ".788 -.616 0 .443 .567 .695"
        camera.attrib.update(pos=pos, xyaxes=axes, fovy="45")
    tiles.attrib.update(rgb1=".46 .52 .55", rgb2=".47 .53 .56", markrgb=".41 .47 .50")
    # Keep the original sole shadow caster, add a softer side fill.
    ET.SubElement(
        w,
        "light",
        type="directional",
        dir=".65 .25 -1",
        diffuse=".20 .21 .22",
        specular="0 0 0",
        castshadow="false",
    )
    for sign in (-1, 1):
        _box(w, (4.04 * sign, 0.0, 1.95), (0.08, 7.0, 3.90), CERAMIC)
        _box(w, (0.0, 3.54 * sign, 1.95), (8.16, 0.08, 3.90), CERAMIC)
        _box(w, (3.99 * sign, 0.0, 0.49), (0.02, 7.0, 0.98), GRAPHITE)
        _box(w, (0.0, 3.49 * sign, 0.49), (7.96, 0.02, 0.98), GRAPHITE)
        _box(w, (3.985 * sign, 0.0, 1.07), (0.03, 7.0, 0.085), TEAL, **DECOR)
        _box(w, (0.0, 3.485 * sign, 1.07), (7.96, 0.03, 0.085), TEAL, **DECOR)
        # Clerestory, steel columns and matching beams.
        _box(w, (3.97 * sign, 0.0, 2.74), (0.06, 6.42, 1.00), GRAPHITE)
        _box(
            w,
            (3.935 * sign, 0.0, 2.74),
            (0.012, 6.32, 0.90),
            (0.68, 0.84, 0.96),
            material="glazing",
            **DECOR,
        )
        for y in (-2.32, 0.0, 2.32):
            _box(w, (3.91 * sign, y, 1.92), (0.12, 0.115, 3.84), GRAPHITE)
        _box(w, (0.0, 2.32 * sign, 3.77), (7.80, 0.115, 0.14), GRAPHITE)
        _box(
            w,
            (0.0, 2.32 * sign, 3.683),
            (2.12, 0.122, 0.034),
            (1.0, 1.0, 0.96),
            material="glazing",
            **DECOR,
        )
    # Industrial shutter with horizontal seams, yellow steel protectors at the jambs.
    _box(w, (-0.57, 3.40, 1.416), (2.72, 0.16, 2.832), INK)
    _box(w, (-0.57, 3.30, 1.32), (2.47, 0.05, 2.64), SILVER)
    for i in range(1, 7):
        _box(w, (-0.57, 3.274, 0.375 * i), (2.47, 0.003, 0.008), GRAPHITE, **DECOR)
    for x in (-1.88, 0.74):
        _round(w, (x, 3.105, 0.39), 0.057, 0.78, YELLOW)
        _round(w, (x, 3.105, 0.645), 0.058, 0.09, INK)
    _box(w, (2.75, 3.18, 0.090), (1.15, 0.59, 0.18), INK)
    _box(w, (2.75, 3.18, 0.95), (1.15, 0.59, 1.54), SILVER)
    _box(w, (2.75, 2.883, 0.95), (0.009, 0.005, 1.54), INK, **DECOR)
    for x in (2.68, 2.82):
        _box(w, (x, 2.86, 1.04), (0.022, 0.055, 0.23), INK)
    # A painted working envelope, separate from a through lane.
    west = -1.85 if number == 25 else -0.89
    east = 1.85 if number == 25 else 1.57
    for x in (west, east):
        _box(w, (x, 0.0, 0.0003), (0.046, 2.29, 0.0006), YELLOW, **DECOR)
    for y in (-1.122, 1.122):
        _box(
            w, ((east + west) / 2, y, 0.0003), (east - west - 0.046, 0.046, 0.0006), YELLOW, **DECOR
        )
    _box(w, (0.0, -2.27, 0.00025), (7.96, 1.05, 0.0005), (0.17, 0.39, 0.39), **DECOR)
    for y in (-2.785, -1.755):
        _box(w, (0.0, y, 0.0007), (7.96, 0.04, 0.0006), CERAMIC, **DECOR)


def _cabinet(w: ET.Element) -> None:
    _box(w, (0.80, 0.0, 0.055), (0.63, 1.03, 0.110), INK)
    _box(w, (0.80, 0.0, 0.40), (0.67, 1.18, 0.58), GRAPHITE)
    for s in (-1, 1):
        _box(w, (0.453, s * 0.29, 0.398), (0.024, 0.562, 0.544), CERAMIC)
        _box(w, (0.431, s * 0.063, 0.450), (0.028, 0.023, 0.158), INK)
        _box(w, (0.453, s * 0.29, 0.62), (0.027, 0.562, 0.031), TEAL, **DECOR)
    _box(w, (0.79, 0.0, 0.715), (0.70, 1.20, 0.05), SILVER, name="station_deck")


def _mill(w: ET.Element) -> None:
    # CNC loading side. Accessible through the open front and roof, rear and side
    # panels are rigid. The bin and both vee blocks are mounted by operations._feed.
    _box(w, (1.10, 0.0, 1.046), (0.080, 0.982, 0.612), CERAMIC, name="machine_back")
    _box(w, (1.054, 0.0, 1.027), (0.014, 0.63, 0.508), GRAPHITE)
    for side in (-1, 1):
        _box(
            w,
            (0.915, side * 0.415, 1.046),
            (0.29, 0.094, 0.612),
            CERAMIC,
            name=f"machine_side_{side}",
        )
        _box(w, (0.765, side * 0.415, 1.046), (0.014, 0.064, 0.589), TEAL)
        _box(w, (0.899, side * 0.332, 0.783), (0.272, 0.070, 0.086), GRAPHITE)
        # Recessed spindle sockets behind the colour-keyed stops.
        _round(w, (1.035, side * 0.155, 0.855), 0.083, 0.024, SILVER, "1 0 0")
        _round(w, (1.020, side * 0.155, 0.855), 0.057, 0.012, INK, "1 0 0")
    _box(w, (1.02, 0.0, 1.336), (0.21, 0.98, 0.050), INK)
    _box(w, (0.91, 0.0, 1.336), (0.012, 0.63, 0.021), (0.98, 0.99, 0.96), **DECOR)
    _box(w, (0.797, -0.486, 1.07), (0.07, 0.18, 0.279), GRAPHITE)
    _box(w, (0.759, -0.486, 1.114), (0.009, 0.151, 0.126), INK, **DECOR)
    for i in range(3):
        _box(
            w,
            (0.753, -0.46 - 0.012 * i, 1.14 - 0.028 * i),
            (0.004, 0.069 + 0.024 * i, 0.009),
            (0.14, 0.76, 0.81),
            **DECOR,
        )
    _round(w, (0.754, -0.50, 0.987), 0.032, 0.024, YELLOW, "1 0 0")
    _round(w, (0.734, -0.50, 0.987), 0.021, 0.025, (0.80, 0.12, 0.08), "1 0 0")


def _conveyor(w: ET.Element) -> None:
    """Parked infeed belts with end rollers, a central linear slide and a receiving lane."""
    for x in (0.515, 1.06):
        for s in (-1, 1):
            _box(w, (x, s * 0.345, 0.338), (0.065, 0.065, 0.676), GRAPHITE)
            _round(w, (x, s * 0.345, 0.025), 0.057, 0.05, INK)
        _box(w, (x, 0.051, 0.656), (0.082, 0.97, 0.072), SILVER)
    for i, (y, span) in enumerate(((-0.30, 0.184), (0.253, 0.153), (0.43, 0.156))):
        _box(
            w,
            (0.79, y, 0.715),
            (0.70, span, 0.050),
            GRAPHITE if i != 2 else (0.18, 0.50, 0.40),
            name=f"belt_{i}",
        )
        for s in (-1, 1):
            _round(w, (0.79 + s * 0.35, y, 0.715), 0.025, span, SILVER, "0 1 0")
            _box(w, (0.79, y + s * (span / 2 + 0.004), 0.70), (0.76, 0.008, 0.066), SILVER)
        # Centered witness stripes on the two supply belts.
        if i != 2:
            for x in (0.481, 0.565, 0.655, 0.745, 0.835, 0.925, 1.12):
                _box(w, (x, y, 0.7401), (0.002, span, 0.0002), SILVER, **DECOR)
    _box(w, (0.79, 0.019, 0.715), (0.70, 0.278, 0.050), INK, name="slide_bed")
    _round(w, (1.14, -0.398, 0.715), 0.016, 0.028, GRAPHITE, "0 1 0")
    _round(w, (1.156, -0.47, 0.711), 0.067, 0.14, TEAL, "0 1 0")
    _round(w, (1.156, -0.548, 0.711), 0.052, 0.016, INK, "0 1 0")
    _box(w, (0.79, -0.425, 0.675), (0.686, 0.046, 0.052), TEAL)
    _box(w, (0.78, -0.453, 0.675), (0.20, 0.01, 0.032), YELLOW, **DECOR)


def _assembly(w: ET.Element) -> None:
    # Aluminium fixture plate with two mechanically retained insert racks.
    for y in (-0.20, 0.20):
        _box(w, (0.776, y, 0.7401), (0.663, 0.095, 0.0002), GRAPHITE, **DECOR)
        for s in (-1, 1):
            _box(w, (0.776, y + s * 0.049, 0.744), (0.665, 0.008, 0.008), INK)
    for s in (-1, 1):
        _box(w, (0.79, s * 0.516, 0.752), (0.699, 0.022, 0.024), GRAPHITE)
        _box(w, (1.169, s * 0.41, 0.940), (0.052, 0.047, 0.40), SILVER)
        _box(w, (1.158, s * 0.41, 0.687), (0.074, 0.047, 0.137), SILVER)
    _box(w, (1.169, 0.0, 1.127), (0.055, 0.867, 0.06), INK)
    _box(w, (1.137, 0.0, 1.122), (0.01, 0.713, 0.022), (0.95, 0.99, 0.98), **DECOR)
    _box(w, (1.167, 0.0, 0.899), (0.050, 0.779, 0.318), GRAPHITE)
    _box(w, (1.128, 0.0, 0.992), (0.030, 0.135, 0.086), INK)
    _round(w, (1.100, 0.0, 0.992), 0.032, 0.038, SILVER, "1 0 0")
    _round(w, (1.078, 0.0, 0.992), 0.027, 0.007, (0.03, 0.08, 0.13), "1 0 0")


def station(w: ET.Element, number: int) -> None:
    if number == 26:
        _conveyor(w)
    elif number in (21, 28):
        _cabinet(w)
        if number == 21:
            _mill(w)
        else:
            _assembly(w)
    else:
        raise ValueError(f"Unknown station {number}")
