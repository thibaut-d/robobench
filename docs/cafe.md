# Café pour deux · mission 22

Le parcours standard utilise la scène MuJoCo `v3-22-cafe`. Les graines 42 et
43 changent la disposition des tasses et des cuillères sur le buffet. La photo
cible reste la même.

> Prépare la table pour le café de deux personnes, comme sur cette photo.

![Objectif du service pour deux convives](../src/robobench/cafe/reference.png)

L'image est une vue de la table après un service physique réussi. Elle est
conservée dans le projet pour fournir exactement la même référence à chaque
agent. Il n'y a pas de panneau dans la pièce.

## Reproduire la démonstration

Préparer les [assets MuJoCo](mujoco.md). Choisir un nouveau répertoire de
sortie pour chaque essai. Les commandes suivantes ne sollicitent aucun modèle.

```powershell
uv sync --locked
uv run --locked robobench reference --version v4.3 --mission 22 --seed 42 --images
uv run --locked robobench reference --version v4.3 --mission 22 --seed 43 --images
uv run --locked pytest -q tests/test_cafe.py
```

Pour enregistrer une trajectoire et monter un film, utiliser le même contrôleur
via le module dédié.

```powershell
uv run --locked python -m robobench.cafe --out reports/cafe-essai-01
uv run --locked python -m robobench.cafe.film reports/cafe-essai-01 --video reports/cafe-essai-01/service.mp4
```

Le premier module enregistre les appels, les poses à 100 Hz, les étapes et
les mesures du juge. Le second nécessite OpenGL, FFmpeg avec libx264,
FFprobe et Segoe UI ou DejaVu Sans. Sans `--video`, il produit seulement les
aperçus. Les trois vues utilisent la même pose à chaque image, à 25 images/s,
avec un pas de 12 échantillons, soit ×3. Les quatre premières secondes et les
cinq dernières sont des arrêts sur image. Le montage conserve la trajectoire
complète. Les légendes décrivent les étapes du contrôleur.

## Tâche et validation

Deux convives se font face. Chaque place reçoit une assiette oblongue, un
croissant sur l'assiette, une sous-tasse, une tasse sur la sous-tasse et une
cuillère. L'anse et le manche pointent à droite du convive. La cafetière et
le sucrier vont au centre. Un mug et un pot doivent rester sur le buffet.
Les sets et les serviettes sont déjà sur la table.

La pince de 85 mm peut saisir les assiettes par leur largeur de 71 mm et
les sous-tasses de 74 mm. Les cuillères ont un manche épaissi. La cafetière
est levée avant de franchir le bord du plateau. Les 14 objets mobiles sont
des corps libres, avec des volumes de collision simplifiés. Le croissant est
rigide. Le café est figuré en surface. Aucun liquide n'est versé ni simulé.

Le [contrôleur de référence](../src/robobench/cafe/runtime.py) connaît les
poses et utilise les commandes normales du robot. La pince transporte les objets
par contact, bras replié pendant les trajets. Le [juge](../src/robobench/cafe/judge.py)
relit les poses sur une instance séparée. Il accepte les permutations entre
pièces de même type et exige notamment

- une prise bilatérale, une levée de plus de 8 cm et un transport sur plus de
  30 cm par la base pour chaque pièce,
- un écart horizontal maximal de 18 mm, une erreur verticale maximale de 3 mm,
  le bon support en contact et une dérive inférieure à 3 mm sur les deux dernières secondes,
- une orientation à moins de 18° pour les anses et les manches, à moins de 15°
  pour l'axe des assiettes et des croissants,
- une pince libre, le bras replié, aucun contact interdit et les deux objets
  supplémentaires déplacés de 4 mm au plus.

## Essais du 20 décembre 2026

Sur Windows, MuJoCo 4.2.0, graine 42, UR10e et Robotiq 2F-85, le contrôleur a
placé 12 objets sur 12 en 191 commandes et 549,38 s simulées. Aucun contact
interdit. Écart horizontal maximal de 1,35 mm et dérive maximale de 0,0097 mm
sur les deux dernières secondes. Cette qualification valide la faisabilité
de cette configuration. Elle ne mesure aucune performance d'IA.

La graine 43 donne également 12 placements sur 12, sans contact interdit.
L'écart horizontal maximal est de 1,36 mm, la dérive maximale de 0,013 mm.

## Utilisation et notation

La mission 22 utilise le [parcours standard](v43.md) dans les deux modes
d’agent. La photo cible est transmise au démarrage.
