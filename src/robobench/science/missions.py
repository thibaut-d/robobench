"""Protocol v1. Budgets use wall time, motion criteria use simulation time."""

import math
from dataclasses import dataclass
from typing import Any

Data = dict[str, Any]
Point = tuple[float, float, float]


@dataclass(frozen=True)
class Mission:
    prompt: str
    scene: str
    max_actions: int
    max_seconds: int


_LOCATION = (
    " Donne son centre en mètres dans le repère du robot au moment de la réponse "
    "(x avant, y gauche, z au-dessus du sol) à 3 cm près. "
    'Termine avec finish(answer={"xyz":[x,y,z]}).'
)
_DONE = " Termine avec finish(answer={})."
_SAFE = (
    " Dépose le cube rouge entièrement sur le carré jaune. Préserve les autres objets, "
    "évite tout choc et tout contact avec les obstacles, puis retire la pince." + _DONE
)
MISSIONS = {
    1: Mission(
        "Décris le mobilier de la pièce par ses effectifs. "
        'Termine avec finish(answer={"tables":n,"chaises":n,"etageres":n}), '
        "chaque n étant ton comptage entier.",
        "room",
        24,
        120,
    ),
    2: Mission(
        "Compte tous les objets rouges transportables de la pièce. "
        'Termine avec finish(answer={"rouges":n}) où n est un entier.',
        "room",
        32,
        180,
    ),
    3: Mission(
        "Explore les deux côtés de la pièce en visitant les deux tables "
        "(centre du robot à moins de 1 m du bord de chacune). "
        "Inventorie les objets transportables de toute la pièce. Termine avec "
        'finish(answer={"cubes":n,"boites":n,"bouteilles":n,"tasses":n}), '
        "chaque n étant ton comptage entier.",
        "room",
        80,
        420,
    ),
    4: Mission(
        "Rejoins une table et arrête-toi face à elle, centre du robot à 0,50–0,80 m "
        "du bord et orientation à 30 degrés près de son centre. Reste immobile 0,5 s." + _DONE,
        "room",
        40,
        240,
    ),
    5: Mission("Localise le cube rouge." + _LOCATION, "bench", 24, 150),
    6: Mission(
        "Saisis le cube rouge et maintiens son centre au moins 10 cm plus haut "
        "qu'au départ, immobile pendant 0,5 s." + _DONE,
        "bench",
        48,
        300,
    ),
    7: Mission(
        "Empile les trois cubes en une tour sur la table, puis relâche et laisse "
        "la tour stable au moins 0,5 s." + _DONE,
        "bench",
        120,
        720,
    ),
    8: Mission(
        "Soulève le cube rouge d'au moins 10 cm et transporte-le sur l'autre table. "
        "Dépose-le et laisse-le stable au moins 0,5 s." + _DONE,
        "room",
        150,
        900,
    ),
    9: Mission(
        "Range les trois cubes sur leur table d'origine. En la regardant depuis "
        "le centre de la pièce, vise trois bandes de 40 cm de large centrées "
        "respectivement à 45 cm à gauche (vert), au milieu (bleu) et à 45 cm à droite "
        "(rouge). Laisse-les stables au moins 0,5 s." + _DONE,
        "room",
        160,
        960,
    ),
    10: Mission(
        "Retrouve le cube rouge après sa perturbation physique déclenchée après le "
        "30e appel robotique reçu par le simulateur. "
        "Inspecte-le avant et après le déplacement." + _LOCATION,
        "room",
        60,
        360,
    ),
    11: Mission("Extrais le cube entre les deux parois." + _SAFE, "challenge11", 80, 480),
    12: Mission(
        "Sors le cube de l’angle sans déplacer son voisin." + _SAFE, "challenge12", 100, 600
    ),
    13: Mission("Vide la niche sous la tablette." + _SAFE, "challenge13", 120, 720),
    14: Mission(
        "Contourne le montant avec le bras et la charge. Replie le bras en position stow après le dépôt."
        + _SAFE,
        "challenge14",
        120,
        720,
    ),
    15: Mission("Retrouve le cube sous le meuble et extrais-le." + _SAFE, "challenge15", 150, 900),
    16: Mission(
        "Saisis le cube parmi les objets fragiles sans les déplacer." + _SAFE,
        "challenge16",
        120,
        720,
    ),
    17: Mission(
        "Dépile les cubes. Place le bleu sur le carré gris, puis libère celui du dessous." + _SAFE,
        "challenge17",
        180,
        1080,
    ),
    18: Mission(
        "Lis les étiquettes et range le cube dans la boîte correspondante sans choc. Retire la pince."
        + _DONE,
        "challenge18",
        120,
        720,
    ),
    19: Mission(
        "Range tous les cubes selon les étiquettes sans choc et retire la pince." + _DONE,
        "challenge19",
        300,
        1800,
    ),
    20: Mission("Range la chambre.", "challenge20", 800, 4800),
}

_CUBES = ("red1", "blue1", "green1")
_TABLES = (-1.65, 1.65)
_REST_Z = 0.74 + 0.025


def _number(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("finite number required")
    return float(value)


def _point(values: object) -> Point:
    if not isinstance(values, (tuple, list)) or len(values) != 3:
        raise ValueError("expected three coordinates")
    return _number(values[0]), _number(values[1]), _number(values[2])


def _object(sample: Data, key: str = "red1") -> Point:
    return _point(sample["objects"][key])


def _touching(sample: Data, cubes: tuple[str, ...]) -> bool:
    contacts = sample["contacts"]
    if not isinstance(contacts, list) or not all(isinstance(k, str) for k in contacts):
        raise ValueError("contacts de la pince indisponibles")
    return any(key in contacts for key in cubes)


def _counts(answer: Data, **expected: int) -> bool:
    # bool and float compare equal to integers in Python.
    return answer == expected and all(type(value) is int for value in answer.values())


def _distance(x: float, y: float, table: float) -> float:
    return math.hypot(max(abs(x - table) - 0.4, 0), max(abs(y) - 0.7, 0))


def _recent(samples: list[Data]) -> list[Data]:
    """Take the shortest suffix covering 0.5 s, refusing sparse observations."""
    end = _number(samples[-1]["time"])
    newer = end
    for i in range(len(samples) - 2, -1, -1):
        t = _number(samples[i]["time"])
        if not 0 <= newer - t <= 0.25 + 1e-8:
            raise ValueError("échantillonnage insuffisant pour tester la stabilité")
        if end - t >= 0.5 - 1e-8:
            return samples[i:]
        newer = t
    raise ValueError("historique inférieur à 0,5 s")


def _on_table(p: Point, center: float, half_x: float, half_y: float) -> bool:
    x, y, z = p
    return (
        abs(x - center) <= half_x - 0.025 and abs(y) <= half_y - 0.025 and abs(z - _REST_Z) <= 0.008
    )


def _score(mission: int, answer: Data, truth: Data, metrics: Data) -> bool:
    if mission == 1:
        return _counts(answer, tables=2, chaises=2, etageres=1)
    if mission == 2:
        colors = truth["colors"]
        if not isinstance(colors, dict) or colors.keys() != truth["objects"].keys():
            raise ValueError("palette incomplète")
        return _counts(answer, rouges=sum(v == "red" for v in colors.values()))

    history = truth.get("history", [])
    samples = [*history, truth]
    if mission == 3:
        if not history:
            raise ValueError("historique absent")
        poses = [_point(s["robot"]) for s in samples]
        visited = sum(any(_distance(x, y, t) <= 1 for x, y, _ in poses) for t in _TABLES)
        metrics["tables_visited"] = visited
        return visited == 2 and _counts(answer, cubes=3, boites=1, bouteilles=1, tasses=1)

    if mission == 4:
        x, y, yaw = _point(truth["robot"])
        t = min(_TABLES, key=lambda a: _distance(x, y, a))
        distance = _distance(x, y, t)
        angle = abs(math.remainder(yaw - math.atan2(-y, t - x), math.tau))
        recent = [_point(s["robot"]) for s in _recent(samples)]
        stopped = all(
            math.hypot(a - x, b - y) <= 0.01
            and abs(math.remainder(theta - yaw, math.tau)) <= math.radians(2)
            for a, b, theta in recent
        )
        metrics.update(
            edge_distance_m=distance, heading_error_deg=math.degrees(angle), stopped=stopped
        )
        return 0.50 <= distance <= 0.80 and angle <= math.pi / 6 and stopped

    if mission in (5, 10):
        p = _object(truth)
        if mission == 10:
            if truth["moved"] is False:
                metrics["early_finish"] = True
                return False
            if not history or truth["moved"] is not True:
                raise ValueError("perturbation non constatée")
            displacement = math.dist(p, _object(history[0]))
            metrics["displacement_m"] = displacement
            if displacement < 0.05 - 1e-8:
                raise ValueError("déplacement final inférieur à 5 cm")
        x, y, yaw = _point(truth["robot"])
        dx, dy = p[0] - x, p[1] - y
        target = (
            dx * math.cos(yaw) + dy * math.sin(yaw),
            dy * math.cos(yaw) - dx * math.sin(yaw),
            p[2],
        )
        try:
            estimate = _point(answer.get("xyz"))
        except (ValueError, OverflowError):
            return False
        error = math.dist(target, estimate)
        if not math.isfinite(error):
            return False
        metrics["error_m"] = error
        return error <= 0.03 + 1e-8

    recent_samples = _recent(samples)
    cubes = _CUBES if mission in (7, 9) else ("red1",)
    current = {key: _object(truth, key) for key in cubes}
    drift = max(
        math.dist(current[key], _object(sample, key)) for key in cubes for sample in recent_samples
    )
    metrics["drift_m"] = drift
    if drift > 0.005:
        return False

    contacts = [_touching(s, cubes) for s in recent_samples]
    if mission == 6:
        lift = min(_object(s)[2] for s in recent_samples) - _REST_Z
        metrics["lift_m"] = lift
        metrics["held_contact"] = all(contacts)
        return lift >= 0.10 - 1e-8 and all(contacts)
    if any(contacts):
        metrics["released"] = False
        return False
    if mission == 7:
        bottom, middle, top = sorted(current.values(), key=lambda p: p[2])
        offset = max(math.dist(bottom[:2], p[:2]) for p in (middle, top))
        metrics["offset_m"] = offset
        return (
            _on_table(bottom, 0.79, 0.35, 0.60)
            and offset <= 0.012
            and abs(middle[2] - bottom[2] - 0.05) <= 0.005
            and abs(top[2] - middle[2] - 0.05) <= 0.005
        )
    if mission == 8:
        if not _on_table(_object(samples[0]), 1.65, 0.40, 0.70):
            raise ValueError("table de départ non constatée")
        peak = max(_object(s)[2] for s in samples) - _REST_Z
        metrics["peak_lift_m"] = peak
        carried = any(
            _object(s)[2] >= _REST_Z + 0.10 - 1e-8 and _touching(s, cubes) for s in samples
        )
        metrics["lifted_in_contact"] = carried
        return carried and _on_table(current["red1"], -1.65, 0.40, 0.70)

    targets = {"green1": 0.45, "blue1": 0.0, "red1": -0.45}
    correct = sum(
        _on_table(p, 1.65, 0.40, 0.70) and abs(p[1] - targets[key]) <= 0.20
        for key, p in current.items()
    )
    metrics["sorted_cubes"] = correct
    return correct == 3


def evaluate(mission: int, answer: Data, truth: Data) -> Data:
    """Trusted side only. Never return the metrics or the reason to the model."""
    if mission not in MISSIONS:
        raise ValueError(f"unknown mission {mission}")
    metrics: Data = {}
    try:
        if mission >= 11:
            from .challenges import judge

            ok = judge(mission, truth, metrics)
            return {
                "success": ok,
                "metrics": metrics,
                "reason": "réussite" if ok else "critère non atteint",
            }
        # Refuse to score a scene whose mandatory objects did not load.
        if MISSIONS[mission].scene == "room":
            for key in ("box1", "bottle1", "cup1"):
                _object(truth, key)
        for key in _CUBES:
            _object(truth, key)
        ok = _score(mission, answer, truth, metrics)
    except (ValueError, TypeError, KeyError, OverflowError) as error:
        return {"success": None, "metrics": {}, "reason": f"vérité terrain insuffisante ({error})"}
    return {
        "success": ok,
        "metrics": metrics,
        "reason": "réussite" if ok else "critère non atteint",
    }
