# Mission 34 · Tri avec emballages souples

Le parcours local `v5.1-dev` reprend [la ligne de tri](tri.md) et les
[exercices de préhension](parcours-souple.md). La version `v5-dev`
conserve le convoyeur rigide en position 31 avec son empreinte et ses
commandes historiques. Les deux parcours restent hors classement.

## Poste et mission

Les 30 objets d’origine, les quatre bacs et le contrôle en bout de tapis
restent en place. Trois calages mauves en mousse de polypropylène s’y
ajoutent. Le prompt du poste annonce leur matière, leur destination PLAST
et le seuil de compression. Les modules de Young et les positions sont
privés. L’ordre ne suit pas la rigidité. Le robot doit freiner le tapis,
palper les mousses et régler le serrage pendant le transfert.

| Flux | Nombre attendu |
|---|---:|
| PET | 5 |
| PLAST, dont trois calages | 9 |
| MÉTAL | 5 |
| FIBRE | 7 |
| Contrôle en bout de tapis, sans saisie | 7 |

## Emballages en biais

La révision avec appuis obliques garde les 33 objets et les quatre flux.
Elle a sa propre empreinte de scène. La première vidéo à trois mousses,
avec un étui à plat en travers de deux pots, appartient à la révision
précédente. Garder les deux captures séparées.

| Emballage | Appui haut | Inclinaison initiale après stabilisation |
|---|---|---:|
| Étui étroit de 151 mm | Toit d’une voiture miniature | 24,9° |
| Étui plat de 145 mm | Bord d’un pot PP | 31,9° |
| Étui plat de 145 mm | Rebord d’une canette écrasée | 13,7° |

L’extrémité basse repose directement sur une ou deux lames du tapis.
La scène initialise les six solides libres avant compilation. La pesanteur,
le frottement et les collisions déterminent ensuite la pose. Le juge de
qualification mesure les charges normales aux deux extrémités, au-delà
de 40 mm de part et d’autre du centre. Le champ privé `bearings` de
`34.json` donne les angles et les efforts après stabilisation puis juste
avant le serrage. Il faut plus de 1 mN par appui pour confirmer le double
contact. Cette preuve décrit le scénario et ne modifie pas la note de tri.

Après freinage, le contrôleur relit l’orientation, incline le poignet
pour saisir les flancs, lève l’étui puis le remet à plat avant de le
transporter. Il retire le dernier étui avant la canette qui le soutient.
La petite voiture est un refus et part au contrôle sans saisie. Pour le pot
voisin du raccord métallique, les doigts se ferment en travers du tapis.

La [référence](../src/robobench/flexsort/reference.py) connaît la nature et
la pose des emballages. Elle recalcule l’orientation du grand axe de chaque
mousse à partir des deux faces après freinage. Seule l’ouverture mesurée
après palpation à 1,25 N par doigt détermine la consigne de transport avec
la [courbe du banc](prehension.md). Le contrôle en boucle fermée utilise
les forces normales de contact des patins. Pour les 23 emballages rigides,
la référence garde la fermeture en position du premier pilote.

## Qualification sans modèle

Avec les assets MuJoCo, OpenGL et FFmpeg incluant FFprobe, utiliser un
nouveau dossier par essai et garder les enregistrements sous `reports/`.

```powershell
uv sync --locked
uv run --locked robobench assets
uv run --locked robobench reference --version v5.1-dev --mission 34 --seed 42 --images --out reports/tri-mixte
uv run --locked python -m robobench.flexsort.film reports/tri-mixte/34
uv run --locked pytest tests/test_flexsort.py tests/test_sorting.py -rs
```

Le manifeste `index.json` donne la correspondance avec le parcours. Le
sous-dossier `34/` contient le verdict `34.json`, les commandes, les images,
les positions et les mesures dans `34.npz` à 100 Hz, ainsi que les états
privés à 10 Hz. Dans le tableau `measurements`, les colonnes donnent la
consigne en N, la moyenne filtrée des deux patins en N, l’ouverture en mm
et les trois compressions relatives dans l’ordre des calages. L’image
de départ précède toute commande. Les vues extérieure, mât et poignet
utilisent la même pose. Le montage 720p à 25 images/s prélève une pose
sur douze et ajoute des pauses de lecture aux extrémités.

## Capteurs et outils

```powershell
uv run --locked robobench sim --scene v51-flexsort --seed 42 --headless --level C
# Depuis un autre terminal
uv run --locked robobench call --flexsort get_gripper_width
uv run --locked robobench call --flexsort set_belt_speed '{"speed":0.16}'
uv run --locked robobench call --flexsort wait_belt '{"seconds":0.8}'
uv run --locked robobench call --flexsort stop
uv run --locked robobench mcp --flexsort --level C
```

Le client Python `robobench.flexsort.tools.Robot` reçoit le transport
`robobench.ipc.Client()` et le niveau d’assistance. La même interface sert
à MCP. Les commandes du convoyeur et les limites A à C restent en vigueur.
`close_gripper()` commande une fermeture standard. Avec `force`, la consigne
est réglable de 0,2 à 5 N par doigt, y compris au cours d’une prise. Les
outils `get_gripper_force`, `get_gripper_width` et `get_wrist_force_torque`
exposent la mesure de la pince et les efforts à la bride. Le serveur
garde les compressions, l’inventaire et les destinations hors des réponses.
Le poste limite la session à 420 actions et 2 400 s réelles.

## Verdict et limites

Chaque calage de 55 g utilise une grille de 5 × 4 × 3 sommets à interpolation
trilinéaire. Le volume au repos mesure 80 × 60 × 50 mm avec 1 mm de rayon
de contact. Les modules de 6, 2,8 et 13 kPa introduisent des réponses
différentes à effort égal. Le pas est de 2 ms avec l’intégrateur MuJoCo
`discrete`. Les coefficients sont expérimentaux. La mousse reprend sa forme
et le modèle ne simule ni rupture ni déformation plastique permanente.

Le juge vérifie la destination des 33 centres, la fin de cycle, les contacts
interdits, les prises d’indésirables et les alertes du solveur. Pour chaque
calage il exige une prise bilatérale régulée et rejette la fermeture
standard. La compression est la réduction relative de la distance entre
les centres des faces latérales depuis le repos. Le plafond de 20 % porte
sur le maximum pendant le contact des patins, échantillonné à 100 Hz.
Le maximum sur le cycle entier, y compris les chocs dans le bac, est
conservé séparément. Ces seuils sont des critères de simulation à revoir
avant le gel du barème.
