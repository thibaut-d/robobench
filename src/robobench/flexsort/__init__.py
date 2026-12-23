"""Mixed-load sorting pilot."""

from robobench.science.missions import Mission
from robobench.sorting import MISSION as ORIGINAL

VERSION = "v5.1-dev"
MISSION = Mission(
    ORIGINAL.prompt
    + " Certaines pièces longues reposent en biais entre le tapis et un autre objet. "
    "Vérifie leurs appuis et adapte l’inclinaison de la pince avant de les lever. "
    "Les calages mauves en mousse de polypropylène vont au bac PLAST. "
    "Pour ces emballages souples, arrête le tapis et utilise la régulation en newtons par doigt. "
    "Palpe à 1,25 N, mesure l’ouverture et adapte le maintien à la souplesse. "
    "À largeur initiale de 62 mm, une plus petite ouverture sous le même effort signale un calage plus souple. "
    "Ne dépasse pas 20 % de compression pendant la prise. La fermeture standard est réservée aux solides rigides.",
    "v51-flexsort",
    420,
    2400,
)
