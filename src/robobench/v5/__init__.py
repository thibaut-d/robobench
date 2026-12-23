"""Experimental tasks under qualification. Historical catalogs remain frozen."""

from robobench.science.missions import Mission

VERSION = "v5-dev"
WEEDING = Mission(
    "Désherbe les deux rangs de laitues à droite de l’allée jusqu’au bout de la planche. "
    "Les laitues forment des rosettes vertes. Les mauvaises herbes ont des feuilles étroites "
    "et une fleur jaune. Saisis la tige épaisse au-dessus des feuilles et tire vers le haut pour sortir "
    "la racine entière. Dépose-les dans le panier vert embarqué. Préserve les laitues, garde "
    "les roues dans l’allée et replie le bras avant de rouler. Termine avec finish(answer={}).",
    "v5-weeding",
    300,
    1800,
)
