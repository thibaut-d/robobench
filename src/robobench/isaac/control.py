"""Controller math shared by CPU tests and the PhysX backend."""

from math import cos, sin

import numpy as np

JOINTS = [
    "shoulder_pan_joint",
    "shoulder_lift_joint",
    "elbow_joint",
    "wrist_1_joint",
    "wrist_2_joint",
    "wrist_3_joint",
]
POSES = {
    "home": np.array([0.0, -1.57, 1.57, -1.57, -1.57, 0.0]),
    "stow": np.array([0.0, -2.25, 2.50, -1.82, -1.57, 0.0]),
}
TCP = np.array([0.0, 0.0, 0.185])


def rotation(quat: list[float]) -> np.ndarray:
    w, x, y, z = np.asarray(quat, dtype=float) / np.linalg.norm(quat)
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    )


def rotation_error(goal: np.ndarray, actual: np.ndarray) -> np.ndarray:
    """World axis-angle residual. Eigenspace fallback for half turns."""
    d = goal @ actual.T
    skew = np.array([d[2, 1] - d[1, 2], d[0, 2] - d[2, 0], d[1, 0] - d[0, 1]])
    angle = np.arccos(np.clip((np.trace(d) - 1) / 2, -1.0, 1.0))
    if angle < 1e-6:
        return skew / 2
    if np.linalg.norm(skew) < 1e-6:
        return np.linalg.eigh(d + d.T)[1][:, -1] * angle
    return skew * (angle / np.linalg.norm(skew))


def ik_step(jac: np.ndarray, error: np.ndarray, dt: float) -> np.ndarray:
    """Damped least squares, bounded to 0.8 rad/s even near singularities."""
    dq = jac.T @ np.linalg.solve(jac @ jac.T + 0.0025 * np.eye(6), error)
    speed = max(float(np.max(np.abs(dq))) * 3.0, 0.8)
    return dq * (3.0 * dt * 0.8 / speed)


def integrate(pose: np.ndarray, left: float, right: float, track: float) -> np.ndarray:
    """Integrate left/right wheel travel over a short arc."""
    turn = (right - left) / track
    theta = pose[2] + turn / 2
    s = (left + right) * 0.5 * np.sinc(turn / (2 * np.pi))
    return pose + np.array([s * cos(theta), s * sin(theta), turn])


def check_mass(masses: np.ndarray, inertias: np.ndarray, centers: np.ndarray) -> np.ndarray:
    if (
        not all(np.isfinite(v).all() for v in (masses, inertias, centers))
        or np.min(masses) <= 0
        or np.min(np.linalg.eigvalsh(inertias.reshape(-1, 3, 3))) <= 0
    ):
        raise RuntimeError("Masses, inerties ou centres de masse invalides")
    return np.average(centers, weights=masses, axis=0)
