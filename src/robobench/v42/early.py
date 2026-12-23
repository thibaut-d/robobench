"""Private v4.2 criteria for the introductory missions. No simulator imports."""

import math
from collections.abc import Iterator

from robobench.science import missions as base
from robobench.science.missions import Data, Point, _distance, _number, _object, _point

_LOCATION = (
    " Donne le centre du cube à 20 mm près en distance 3D, en mètres dans le repère du robot "
    "au moment de la réponse (x avant, y gauche, z au-dessus du sol). "
    'Termine avec finish(answer={"xyz":[x,y,z]}).'
)
_DONE = " Termine avec finish(answer={})."
_PROMPTS = {
    1: (
        "Compte les tables, les chaises et les meubles à étagères de la pièce. "
        "Chaque meuble à étagères compte pour une unité, quel que soit son nombre de tablettes. "
        'Termine avec finish(answer={"tables":n,"chaises":n,"etageres":n}), avec des entiers.'
    ),
    2: (
        "Compte les objets rouges posés sur les tables, quelle que soit leur taille. "
        'Termine avec finish(answer={"rouges":n}) où n est un entier.'
    ),
    3: (
        "Explore les deux côtés de la pièce et inventorie les objets posés sur les deux tables. "
        "Pour chacune, place le centre du robot à 1 m au plus du bord et oriente la base vers "
        "le centre de la table à 30 degrés près. Depuis cette position, prends au moins une "
        "image où l’on distingue un objet de cette table. Donne les totaux de toute la pièce "
        'avec finish(answer={"cubes":n,"boites":n,"bouteilles":n,"tasses":n}), avec des entiers.'
    ),
    5: "Localise le cube rouge." + _LOCATION,
    6: (
        "Saisis le cube rouge entre les deux patins. Maintiens cette prise pendant 0,5 s, "
        "centre du cube immobile à au moins 10 cm au-dessus de sa hauteur initiale." + _DONE
    ),
    7: (
        "Empile les trois cubes sur la table. Le centre de chacun des deux cubes du haut "
        "doit être à 12 mm au plus de la verticale du centre du cube inférieur. "
        "Relâche la tour et laisse-la stable au moins 0,5 s." + _DONE
    ),
    8: (
        "Saisis le cube rouge entre les deux patins, soulève-le d’au moins 10 cm et "
        "transporte-le jusqu’à l’autre table en maintenant cette prise. Déplace la base "
        "d’au moins 30 cm pendant le transport. Relâche le cube à 5 cm au plus de sa "
        "position finale sur la table et laisse-le stable au moins 0,5 s." + _DONE
    ),
    9: (
        "Trie les trois cubes sur leur table d’origine. Tu peux les saisir ou les pousser "
        "doucement. En regardant la table depuis le centre de la pièce, vise trois bandes "
        "de 40 cm de large centrées à 45 cm à gauche du milieu (vert), au milieu (bleu) "
        "et à 45 cm à droite du milieu (rouge). Le centre de chaque cube doit être dans "
        "sa bande. Retire la pince et laisse les cubes stables au moins 0,5 s." + _DONE
    ),
    10: (
        "Retrouve le cube rouge. Une impulsion le déplacera juste après la 30e commande "
        "robotique réussie, image initiale comprise, hors stop. Obtiens au moins une image "
        "où le cube rouge est visible avant la perturbation et une autre après le déplacement."
        + _LOCATION
    ),
}


def prompt(n: int, original: str) -> str:
    return _PROMPTS.get(n, original)


def _views(truth: Data) -> Iterator[Data]:
    views = truth["views"]
    if not isinstance(views, list):
        raise ValueError("journal des vues indisponible")
    previous = -math.inf
    moved = False
    for view in views:
        if (
            not isinstance(view, dict)
            or view["camera"] not in ("mast", "wrist")
            or type(view["moved"]) is not bool
            or (moved and not view["moved"])
            or not isinstance(view["visible"], list)
            or not all(isinstance(k, str) for k in view["visible"])
            or _number(view["time"]) < previous
        ):
            raise ValueError("observation incohérente")
        previous = view["time"]
        moved = view["moved"]
        yield view


def _inventory(answer: Data, truth: Data, metrics: Data) -> bool:
    initial = truth["history"][0]
    names = initial["objects"]
    if not isinstance(names, dict) or names.keys() != truth["objects"].keys():
        raise ValueError("inventaire initial incomplet")
    visited = set()
    for view in _views(truth):
        x, y, yaw = _point(view["robot"])
        for table in base._TABLES:
            angle = math.remainder(yaw - math.atan2(-y, table - x), math.tau)
            if _distance(x, y, table) > 1 or abs(angle) > math.pi / 6 + 1e-8:
                continue
            for name in view["visible"]:
                if (
                    name in initial["objects"]
                    and _distance(*_object(initial, name)[:2], table) == 0
                ):
                    visited.add(table)
                    break
    metrics["tables_visited"] = len(visited)
    return len(visited) == 2 and base._counts(
        answer,
        cubes=sum(k.startswith(("red", "green", "blue")) for k in names),
        boites=sum(k.startswith("box") for k in names),
        bouteilles=sum(k.startswith("bottle") for k in names),
        tasses=sum(k.startswith("cup") for k in names),
    )


def _localize(n: int, answer: Data, truth: Data, metrics: Data) -> bool:
    if n == 10:
        if truth["moved"] is False:
            metrics["early_finish"] = True
            return False
        if truth["moved"] is not True:
            raise ValueError("perturbation non constatée")
        displacement = math.dist(_point(truth["before_disturbance"]), _object(truth))
        if displacement < 0.05 - 1e-8:
            raise ValueError("déplacement final inférieur à 5 cm")
        phases = {
            v["moved"]
            for v in _views(truth)
            if "red1" in v["visible"]
            and (not v["moved"] or _number(v["displacement_m"]) >= 0.05 - 1e-8)
        }
        metrics.update(
            displacement_m=displacement,
            observed_before=False in phases,
            observed_after=True in phases,
        )
    # Keep the original frame conversion and malformed-answer checks for both missions.
    return (
        base._score(5, answer, truth, metrics)
        and metrics["error_m"] <= 0.020 + 1e-8
        and (n == 5 or (metrics["observed_before"] and metrics["observed_after"]))
    )


def _held(sample: Data) -> bool:
    pads = sample["bilateral"]
    if not isinstance(pads, list) or not all(isinstance(k, str) for k in pads):
        raise ValueError("preuve de prise indisponible")
    return "red1" in pads


def _transport(samples: list[Data], initial: Point, final: Point, metrics: Data) -> bool:
    if not base._on_table(initial, 1.65, 0.40, 0.70):
        raise ValueError("table de départ non constatée")
    # A carry must link the two tabletops in one continuous grip. Never add up
    # disconnected stretches of driving, rotations or excursions out and back.
    start = None
    previous = _number(samples[0]["time"])
    lifted = False
    lifted_in_contact = False
    release_ok = False
    delivered = False
    travel = 0.0
    peak = 0.0
    for s in samples:
        now = _number(s["time"])
        if not 0 <= now - previous <= 0.25 + 1e-8:
            raise ValueError("échantillonnage insuffisant pour tester le transport")
        previous = now
        x, y, z = _object(s)
        peak = max(peak, z - initial[2])
        if not _held(s):
            delivered |= release_ok
            release_ok = False
            start = None
            lifted = False
            continue
        position = _point(s["robot"])[:2]
        if start is None and _distance(x, y, 1.65) == 0:
            start = position
        if start is None:
            continue
        lifted |= z - initial[2] >= 0.10 - 1e-8
        lifted_in_contact |= lifted
        distance = math.dist(start, position)
        travel = max(travel, distance)
        release_ok = (
            lifted
            and distance >= 0.30 - 1e-8
            and _distance(x, y, -1.65) == 0
            and math.dist((x, y, z), final) <= 0.05 + 1e-8
        )
    metrics.update(peak_lift_m=peak, lifted_in_contact=lifted_in_contact, loaded_distance_m=travel)
    return delivered and base._on_table(final, -1.65, 0.40, 0.70)


def _handling(n: int, truth: Data, metrics: Data) -> bool:
    samples = [*truth["history"], truth]
    recent = base._recent(samples)
    initial, final = _object(samples[0]), _object(truth)
    drift = max(math.dist(final, _object(s)) for s in recent)
    metrics["drift_m"] = drift
    if n == 6:
        lift = min(_object(s)[2] for s in recent) - initial[2]
        pads = [_held(s) for s in recent]
        held = all(pads)
        metrics.update(lift_m=lift, held_contact=held)
        return drift <= 0.005 and lift >= 0.10 - 1e-8 and held
    delivered = _transport(samples, initial, final, metrics)
    released = not any(base._touching(s, ("red1",)) or _held(s) for s in recent)
    metrics["released"] = released
    return delivered and drift <= 0.005 and released


def evaluate(n: int, answer: Data, truth: Data) -> Data:
    """Keep unknown evidence distinct from a measured failure."""
    if n not in range(1, 11):
        raise ValueError("Mission hors protocole initial")
    if n in (1, 2, 4, 7, 9):
        return base.evaluate(n, answer, truth)
    metrics: Data = {}
    try:
        for name in base._CUBES:
            _object(truth, name)
        if base.MISSIONS[n].scene == "room":
            for name in ("box1", "bottle1", "cup1"):
                _object(truth, name)
        if n == 3:
            success = _inventory(answer, truth, metrics)
        elif n in (5, 10):
            success = _localize(n, answer, truth, metrics)
        else:
            success = _handling(n, truth, metrics)
    except (ValueError, KeyError, TypeError, IndexError, OverflowError) as err:
        return dict(success=None, metrics={}, reason=f"vérité terrain insuffisante ({err})")
    return dict(
        success=success, metrics=metrics, reason="réussite" if success else "critère non atteint"
    )
