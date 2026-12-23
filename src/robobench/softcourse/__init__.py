"""Unranked grip exercises before the original conveyor."""

from robobench.science.missions import Mission

VERSION = "v5.1-dev"
COMMON = (
    "Base fixe. Les départs sont au fond, les cibles au premier plan dans la vue du mât. "
    "Soulève chaque pièce de 12 cm au moins, dépose-la au centre puis libère la pince. "
    "Évite tout choc avec le mobilier et tout glissement de la prise. "
)
MISSIONS = {
    31: Mission(
        COMMON
        + "Transfère le bloc fragile par-dessus la traverse, sans dépasser 15 % de compression. "
        "Commence à 1,25 N par doigt. Surveille la fermeture à partir des 62 mm au repos.",
        "grip-fragile",
        35,
        180,
    ),
    32: Mission(
        COMMON + "Palpe les trois blocs identiques à 1,25 N par doigt avant de les déplacer. "
        "Compare les ouvertures stabilisées puis range les blocs du plus souple au plus ferme, "
        "sur les emplacements à une, deux et trois bandes. Une seule palpation par bloc avant reprise. "
        "Compression maximale 20 %.",
        "grip-rank",
        85,
        480,
    ),
    33: Mission(
        COMMON
        + "Déballe les deux modules électroniques, une pièce à la fois. Retire d’abord les deux mousses "
        "de calage turquoise et dépose-les sur les deux cibles turquoise. Leur souplesse diffère. "
        "Limite leur compression à 20 %. Transfère ensuite les modules sur les deux cibles vertes, "
        "cartes vers le haut. Serre les flancs du boîtier au niveau des marques vertes. "
        "Ne touche ni les circuits imprimés, ni les puces, ni les connecteurs blancs avec la pince. "
        "Ne déplace aucune pièce de plus de 5 mm avant sa prise.",
        "grip-tray",
        95,
        540,
    ),
}
SCENES = {m.scene: n for n, m in MISSIONS.items()}
