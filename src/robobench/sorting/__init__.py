"""Local v5 pilot for sorting dry packaging."""

from robobench.science.missions import Mission

VERSION = "v5-dev"
MISSION = Mission(
    "Trie le lot d’emballages. Privilégie la pureté des bacs. La base reste au poste. "
    "Bac bleu PET pour les bouteilles et flacons marqués PET ou 01 uniquement. "
    "Bac jaune PLAST pour les autres emballages plastiques identifiables, dont les pots PP et PS. "
    "Bac gris MÉTAL pour les emballages métalliques, canettes, capsules et couvercles. "
    "Bac brun FIBRE pour les papiers et cartons. Vérifie les codes au poignet. "
    "Les emballages peuvent être écrasés, couchés ou superposés. "
    "Vide les compartiments avant de soulever un contenant. "
    "Pour un objet large, cherche un col, un étranglement ou une cloison accessible. "
    "Dégage les objets du dessus avant de saisir ceux du dessous. "
    "Adapte l’orientation de la pince aux objets et inspecte la zone après chaque prise. "
    "Laisse les jouets, les pièces hors emballage, les composites et les objets douteux "
    "aller au contrôle en bout de tapis. Ne saisis pas les indésirables. "
    "Le tapis démarre arrêté. Règle sa vitesse entre 0 et 0,20 m/s. "
    "Il avance vers la droite de l’image du mât. Ralentis ou arrête-le pour saisir. "
    "Le temps simulé avance pendant les mouvements et l’attente explicite. "
    "Relance après chaque arrêt. Un intervalle vide ne signifie pas la fin du lot. "
    "Continue jusqu’à la fin automatique du cycle.",
    "v5-sorting",
    420,
    2400,
)
