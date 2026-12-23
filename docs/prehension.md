# Banc de préhension à effort régulé

Ce banc MuJoCo autonome prépare les exercices de manipulation d’objets
souples. Il reste hors classement, sans numéro. La scène de tri et les
campagnes archivées conservent leurs outils et empreintes.

## Reproduire sur le PC

Depuis la racine, avec Python, UV, OpenGL et FFmpeg incluant FFprobe, choisir
un dossier de sortie neuf. Aucune clé de fournisseur n’est nécessaire.

```powershell
uv sync --locked
uv run --locked robobench assets
uv run --locked pytest tests/test_softbench.py -rs
uv run --locked python -m robobench.softbench.record reports/mon-banc
uv run --locked python -m robobench.softbench.film reports/mon-banc
```

Le parcours physique produit `bench.json`, les vues de contrôle, les
positions `bench.npz` et les mesures `trace.jsonl` à 100 Hz. L’option
`--no-images` épargne les captures de contrôle. Le film vérifie les
empreintes, rend les trois caméras à partir des mêmes poses, puis contrôle
la durée et le nombre d’images. Le MP4 H.264 720p à 25 i/s utilise un pas
de 12 échantillons, avec la dernière pose et deux pauses de lecture
de 1,2 s et 4 s. Le reçu est `film.json`. Garder ces fichiers locaux.

## Protocole physique

Les cinq blocs de 55 g ont le même maillage de 80 × 60 × 50 mm, avec
un rayon de contact de 1 mm. Chaque bloc libre utilise un volume élastique
MuJoCo `flexcomp` de 5 × 4 × 3 sommets en interpolation trilinéaire, avec
l’intégrateur `discrete` au pas de 2 ms. La couleur signale le logement
de dépose. Le module de Young prend cinq valeurs, de 2,8 à 60 kPa.
La physique simplifie la déformation locale et la restitution de forme.
Les paramètres sont expérimentaux, sans étalonnage sur un matériau réel.
Le banc ne modélise ni déchirure ni dommage permanent.

La [référence](../src/robobench/softbench/reference.py) connaît les positions
du banc. Elle demande d’abord 1,25 N par doigt. Plus la pince se ferme à
cette consigne, plus l’échantillon est souple. La courbe de réglage choisit
ensuite une consigne de transport entre 1,5 et 4,4 N à partir de la seule
ouverture mesurée. Elle est spécifique à ce format de bloc. Son objectif est
un transfert stable avec compression limitée. Elle ne recherche pas la force
minimale possible.

Le [régulateur](../src/robobench/softbench/runtime.py) additionne les
forces normales de contact de chaque patin via `mj_contactForce`, puis
filtre la moyenne des deux patins. Après contact, la demande interne varie
au plus de 4 N/s. À chaque sous-pas, le régulateur ajuste la commande de
l’actionneur de la pince. Il attend au moins 240 ms dans une bande de ±7 %
avec un effort sur les deux doigts. Un serrage qui ne se stabilise pas en
6,5 s simulées échoue. La borne de consigne ne garantit pas une borne
instantanée des pics. Aucun objet ne reçoit de pose ni de liaison de prise.

## Capteurs et commandes

```powershell
uv run --locked robobench sim --scene soft-grip --headless --level C
```

Depuis un second terminal, utiliser par exemple
`uv run --locked robobench call --softbench get_gripper_width`.
Pour un client MCP, lancer `uv run --locked robobench mcp --softbench --level C`.
En Python, utiliser `ForceRobot(Client(), "C")` depuis
`robobench.softbench.tools` et `robobench.ipc`. La base reste au poste.
L’horloge avance pendant les commandes. Fermer avec Ctrl+C ou créer
`end` dans le dossier annoncé. Le serveur local est limité à 250 commandes
ou 1 200 s réelles.

| Outil | Mesure ou action |
|---|---|
| `close_gripper(force)` | Consigne de 0,2 à 5 N par doigt. Répéter pour modifier le serrage pendant la prise. La commande Python sans argument utilise 1 N. |
| `get_gripper_force()` | Consigne, forces normales gauche et droite, moyenne brute et filtrée, en N. |
| `get_gripper_width()` | Écartement intérieur entre les patins, en mm. |
| `get_wrist_force_torque()` | Trois forces en N et trois couples en N·m dans le repère du capteur virtuel de bride. Mesures brutes incluant le poids de la pince et l’inertie. |
| `open_gripper()` | Désactive le réglage de force et ouvre la pince. |

Les valeurs de module, sommets, compression et coordonnées des blocs sont
réservées au juge et au montage. Les clients disposent des capteurs et des
mouvements autorisés à leur niveau. La vidéo annotée est réservée à la revue.

## Critères expérimentaux

Le juge mesure la compression du bloc par la diminution de la distance
entre les centres des deux faces latérales, rapportée à la distance au repos
après stabilisation sous gravité. Cette mesure diffère de la fermeture des
doigts. Le bilan compare la moyenne brute par doigt pendant le transfert
horizontal à la consigne. Les jauges affichent la mesure filtrée.

- Contact bilatéral sur la seule cible pendant la levée, le transfert et la descente à 100 Hz.
- Levée supérieure à 120 mm durant le transfert. Écart de force moyenne inférieur à 10 %.
- Compression maximale de 20 % et écart résiduel inférieur à 2 % au repos.
- Centre à moins de 10 mm de la cible, hauteur à moins de 3 mm de l’attendu et variation inférieure à 1 mm sur chaque axe sur les 50 derniers échantillons.
- Aucune collision interdite, pince libérée et aucun avertissement du solveur.

Ces seuils servent à la qualification du banc et restent à revoir avant
tout gel de barème.

## Progression proposée avant le convoyeur

1. **Transférer un objet fragile isolé.** Fournir la limite de compression et une consigne de départ. Mesurer la tenue, les glissements et la dépose.
2. **Comparer des pièces de même apparence.** Faire explorer la relation entre ouverture et effort, puis classer les pièces par souplesse. Supprimer l’indice de couleur du banc et compter les palpations.
3. **Vider une barquette mixte à l’arrêt.** Séparer emballages rigides et souples avec prises décentrées et masquages. Mesurer les prises doubles et les mouvements des voisins.
4. **Trier sur convoyeur.** Introduire le freinage, les superpositions et les refus. Qualifier les contacts des volumes souples avec les lames avant d’ouvrir cette version aux modèles.

Les trois exercices sont disponibles dans le [parcours v5.1-dev](parcours-souple.md).
Le [convoyeur en position 34](tri-souple.md) reprend les solides du pilote
31 en v5-dev et ajoute trois mousses et le contrôle de l’effort.
