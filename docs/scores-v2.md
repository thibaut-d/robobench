# Archives et score des vingt missions

Le format `robobench-v2` regroupe les missions 1 à 20, avec la chambre en dernier. Les fiches historiques [v1](scores.md) conservent leurs dix missions, leur empreinte et leurs huit axes. La commande `archive` garde v1 par défaut. Sélectionner explicitement v2 pour inclure les nouvelles scènes. Un score v2 décrit une configuration complète, avec un modèle, un agent, un moteur, un niveau d’assistance et un effort de raisonnement demandé.

## Vérification logicielle sans modèle

Depuis la racine du dépôt, ces tests relisent les fiches historiques et utilisent des données synthétiques temporaires pour contrôler les calculs v2. Ils ne lancent ni benchmark IA ni simulation. Ils vérifient notamment le refus des mélanges, le traitement des mesures inconnues, le recalcul d’une archive et la production du radar.

```sh
uv run --locked pytest -q tests/test_archive.py tests/test_archive_v2.py
```

Le contrôle de fiche permet de retrouver les résultats calculés à partir des verdicts. Seules les traces privées permettent de vérifier le déroulement physique et de rejouer le juge. Les données des tests synthétiques et des parcours de qualification restent hors du [registre des modèles](../experiments/).

## Plan et calcul

Fixer le plan avant toute campagne autorisée. La v2 utilise MuJoCo, avec la graine 42, la graine 43 ou les deux. Les missions 11 à 17 ont une géométrie fixe. Pour les missions 18 à 20, la variante 43 permute les étiquettes et les destinations attendues, à mobilier et objets identiques. Les missions 1 à 10 gardent leurs propres règles de placement par graine. Les répétitions des mêmes dispositions mesurent la variabilité des décisions et des contacts.

- Chaque configuration attend exactement `20 × nombre de graines × répétitions par graine` verdicts. Un plan à deux graines et deux répétitions demande donc 80 essais par configuration.
- Chaque mission compte pour cinq points. Multiplier la proportion de réussites de chaque mission par cinq, puis additionner les vingt contributions. Cette moyenne donne le score global sur 100. Le nombre d’actions, le temps et la part d’objets rangés ne donnent aucun bonus.
- Une case absente ou un verdict inconnu empêche le calcul du score global et des axes. Le tableau conserve les taux des missions entièrement évaluées. Un échec jugé reste dans le dénominateur. Les mêmes règles de traçabilité et de répétition qu’en [v1](scores.md) s’appliquent.

## Les douze axes

Chaque axe va de 0 à 100. Les huit premiers sont des moyennes des taux de réussite par mission. Les groupes contiennent des nombres de missions différents. Pour calculer le score global, utiliser les vingt taux de mission directement.

| Axe | Mesure |
|---|---|
| Perception | Missions 1 et 2, mobilier et comptage |
| Navigation | Missions 3 et 4, inventaire et approche |
| Localisation | Missions 5 et 10, avant et après perturbation |
| Manipulation | Missions 6 et 7, saisie et empilage |
| Rangement et transport | Missions 8 et 9, changement de table et tri |
| Accès contraint | Missions 11 à 15, passage, angle, niche, montant et meuble |
| Prises délicates | Missions 16 et 17, voisins fragiles et dépilement |
| Tri par étiquette | Missions 18 à 20, du choix d’une boîte à la chambre |
| Sans dommage | Pourcentage des essais 11 à 20 avec zéro objet endommagé selon le simulateur, échecs compris |
| Sans collision | Pourcentage de tous les essais 1 à 20 à la fois réussis et sans collision enregistrée |
| Marge en actions | Moyenne des pourcentages du budget d’actions restant par essai, avec zéro en cas d’échec |
| Marge en temps | Même formule pour les secondes réelles de mission |

Une série peut présenter peu de dommages si l’agent abandonne sans manipuler. Lire cet axe avec le score et les verdicts. Le compteur de dommages porte sur les objets affectés dans les scènes 11 à 20. Le compteur de collisions porte sur des contacts surveillés du robot. Une mesure absente laisse son axe inconnu et retire le graphique, sans remplacer la valeur manquante par zéro. Une réussite déclarée sur une mission 11 à 20 exige un compteur de dommages renseigné et nul.

Les mesures du juge disponibles par essai incluent `damaged` (objets endommagés), `drops` (objets tombés), `forbidden_contacts` (contacts interdits), `peak_impulse_ns` (impulsion maximale en N·s), `protected_shift_m` (déplacement maximal d’un voisin protégé) et `misplaced` (objets restants). Le nombre de dépôts corrects se lit dans `sorted_cubes` pour les missions 11 à 19 et dans `sorted_objects` pour la chambre (0 à 8). Les distances sont en mètres. Le [juge](../src/robobench/science/challenges.py) spécifie les contraintes physiques exactes. Le dommage simulé reste un indicateur dépendant des seuils choisis. Conserver la même empreinte de scène pour chaque couple mission et graine entre modèles. L’ancienne chambre à cubes et la chambre à objets sont deux épreuves différentes.

## Archivage hors ligne

Les commandes suivantes traitent uniquement des dossiers déjà constitués. Adapter les noms et la date, puis ajouter `--revision` avec le hash Git du code réellement exécuté si celui-ci est connu. L’exemple décrit une répétition de chacune des deux graines. Utiliser un dossier neuf pour la sortie.

```sh
uv run --locked robobench archive --version robobench-v2 --date 2026-12-19 --runs runs/serie-v2 --seeds 42 43 --repeat 1 --out reports/serie-v2
uv run --locked robobench scores --input reports/serie-v2/trials.json --out reports/serie-v2 --check
```

Pour comparer deux séries complètes compatibles, fournir plusieurs archives à la même commande. Garder la même liste de graines, les mêmes budgets, capteurs, outils et conditions d’orchestration. Vérifier également les versions des clients, le matériel et la révision du dépôt.

```sh
uv run --locked robobench scores --input reports/serie-v2/trials.json reports/autre-serie-v2/trials.json --out reports/comparaison-v2
```

L’extraction vérifie les champs `scene_sha256` de la configuration et du résultat des nouvelles missions. L’empreinte publique `protocol_sha256` couvre les vingt définitions de mission, les groupes de compétences, la liste des axes et les empreintes des dix scènes supplémentaires pour les deux variantes. Une modification des fichiers entrant dans ces empreintes, même purement typographique, peut invalider la lecture sous la nouvelle révision. Conserver la révision d’origine pour vérifier les fiches publiées et attribuer une nouvelle version au protocole lors d’un changement des règles. Un comparatif refuse les empreintes différentes et le mélange des versions v1 et v2.
