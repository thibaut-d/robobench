# Tri sur convoyeur · objets rigides de la mission 34

Ce document décrit les 30 objets rigides du [lot mixte](tri-souple.md).
La référence actuelle inclut également les trois calages en mousse.

## Lot en vrac

Le lot actuel de 30 objets succède aux deux lots de 16 et 18 objets.
Chaque révision garde ses propres traces et son empreinte de scène. Les
positions et les orientations sont tirées autour de zones de dépôt
irrégulières avec la graine 42. Chaque angle varie dans un secteur de ±10°
autour d’une direction propre à l’objet. Cette disposition se répète
à chaque lancement. La commande de développement conserve une seule graine.

Le lot comporte 23 emballages à récupérer et 7 indésirables. Trois
bouteilles ou flacons, deux canettes et un pot sont couchés. Les marquages
des plastiques couchés figurent aussi sur la paroi. Un pot repose sur une
boîte, un couvercle sur un carton aplati et une canette sur un autre carton.
Les objets supérieurs sont décalés et reposent sur les inférieurs par contact.
Deux cibles difficiles sont une canette écrasée avec des bords saillants
et un étui de 145 × 71 × 16 mm. Ce dernier impose un bon alignement des
doigts pour saisir les deux grands côtés sans toucher les lames.

### Prises complexes

| Difficulté | Geste testé |
|---|---|
| Bidon de 107 × 95 mm | Viser le goulot décentré de 21 mm, le corps dépasse l’ouverture de 85 mm. |
| Carton à deux compartiments | Sortir une capsule métallique de 36 mm de diamètre et un pot PP en fermant les doigts parallèlement à la cloison. Changer d’orientation pour saisir la cloison de 32 mm et déposer le carton vide. |
| Étui sur deux pots | Retirer le dessus avant de saisir les pots dont les marquages sont cachés. L’étui tient par deux appuis physiques indépendants. |
| Flacon à épaules larges | Placer les doigts dans la partie de 45 mm de large, décalée de 9 mm, entre des extrémités de 90 et 94 mm. |
| Étui long près du bord | Aligner les doigts pour rester entre le déchet et le guide du tapis. |

La [référence](../src/robobench/sorting/reference.py) retire les objets
supérieurs en premier, mesure de nouveau les poses après le freinage et
oriente la pince d’après le grand axe de la cible. Une même pause peut
servir à plusieurs prises. La pince doit encore tenir la bonne cible entre
ses deux patins au sommet de chaque levée. L’évaluation se fait séparément
sur les destinations physiques finales.

## Poste et consigne

La [consigne commune](../src/robobench/sorting/__init__.py) spécifie
les destinations, la conduite du tapis et la priorité à la pureté.
Ces flux internes simplifient une [ligne française de tri des emballages](prochaines-etapes.md#contexte-français).
La couleur des bacs est propre à ce poste.

| Marquage du bac | Cibles du poste |
|---|---|
| PET, bleu | 5 bouteilles, bidons ou flacons marqués PET ou 01 |
| PLAST, jaune | 6 autres emballages plastiques identifiables, ici les pots PS ou PP |
| MÉTAL, gris | 5 emballages métalliques, dont une canette écrasée, un couvercle et une capsule |
| FIBRE, brun | 7 cartons et étuis, dont le porte-bouteilles |

Les indésirables vont en bout de ligne sans préhension. Les jouets, les pièces
métalliques, les composites et l’objet sans matière identifiable testent cette
abstention. L’ordre, les identifiants, les poses, les résultats du juge et la
référence restent réservés au développement.

Les [commandes du poste](tri-souple.md#capteurs-et-outils) incluent la
régulation de l’effort par doigt.

## Verdict et limites

Chaque objet est compté une seule fois par son centre de masse final.
Le juge attend une pince libre, la sortie de tout le lot, des destinations
inchangées et des vitesses sous 0,025 m/s et 0,6 rad/s pendant 0,6 s,
puis le freinage. Une chute au sol est une perte. Un lot bloqué ne valide
pas le cycle. La réussite stricte exige toutes les destinations correctes,
aucune prise bilatérale d’indésirable et aucun contact interdit.

La pureté divise les bonnes déposes d’un bac par son contenu final
(`null` pour un bac vide). La récupération divise les bonnes déposes
par les cibles présentées. Les pertes sont ventilées par destination.
Le débit utile rapporte les cibles correctement triées aux minutes simulées,
pauses de manipulation comprises. Le temps réel est consigné séparément.

Les formes restent des solides rigides. La canette est écrasée dès le départ.
L’étui reste rigide sous les doigts. La résistance au roulement des cylindres
couchés est modélisée sans étalonnage sur une vraie ligne. La déformation
en cours de prise et l’alimentation continue restent à étudier. Le barème global
et l’ouverture aux campagnes attendent la revue de la v5.
