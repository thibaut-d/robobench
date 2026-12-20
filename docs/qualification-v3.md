# Qualifier RoboBench v3

Ce guide est réservé à l’opérateur. Les scénarios sont exécutables sous MuJoCo 4.2.0 avec le bras UR10e, la pince 2F-85 et la base différentielle. Les [objectifs de conception](progression.md) expliquent le choix des tâches. Le tableau ci-dessous décrit la version effectivement implémentée. Les [essais des six scènes de plein champ et d’usine](../experiments/2026-12-19-champ-usine/) complètent la [qualification initiale](../experiments/2026-12-19-qualification-v3/). Les mesures de la première version restent associées à leurs anciennes empreintes.

## Exécuter sans modèle

L’[audit contradictoire](../experiments/2026-12-19-audit-v3/) détaille les erreurs reproduites,
les corrections de notation et les limites. Les empreintes de scènes changent avec le catalogue.
Pour qualifier la révision actuelle et contrôler les caméras, choisir de nouveaux
dossiers de sortie et exécuter les commandes successivement.

~~~sh
uv run --locked robobench reference --seed 42 --images --out reports/controle-42
uv run --locked robobench reference --seed 43 --images --out reports/controle-43
uv run --locked python -m robobench.v3.audit --logs reports/controle- --out reports/controle-vues
uv run --locked pytest -q -rs -k v3
~~~

La galerie privée `controle-vues/index.html` juxtapose les caméras au départ et avant la première fermeture.
Chaque approche utilise le contrôleur privilégié dans une instance neuve. Les missions 20 et 28
reçoivent les consignes dans le prompt. Les anciennes vues de lecture restent dans l’audit
historique. Le contrôle refuse une victoire au départ ou avant la prise.
Il vérifie les empreintes des parcours fournis, la chronologie, les budgets d’actions,
les signatures des outils au niveau A et l’absence de collisions interdites.
Les pauses entre commandes sont indiquées à part. La vérification des journaux ne prouve
pas qu’un agent saura choisir ces commandes à partir des seules images.

Depuis la racine du dépôt sous Python 3.12, préparer les dépendances et les assets comme dans le [guide MuJoCo](mujoco.md). Seule la préparation initiale demande des téléchargements.

~~~sh
uv sync --locked
uv run --locked robobench assets
uv run --locked robobench missions --version v3
uv run --locked robobench reference --seed 42 --images
uv run --locked robobench reference --mission 22 25 29 --seed 43
uv run --locked pytest -q -k v3
~~~

`reference` exécute par défaut 20, 21, 22, 24, 25, 26, 27, 28 et 29 dans des simulations neuves. Pour rejouer les contrôles historiques, utiliser `uv run --locked robobench qualify`. La commande de référence importe uniquement le simulateur, les contrôleurs et les juges. Elle ne lit aucun profil de fournisseur. Un échec de parcours entraîne un code de sortie non nul après les autres missions. Un verdict à lui seul ne suffit pas pour diagnostiquer une erreur de lancement. Consulter aussi le champ `error` et les journaux.

Le dossier indiqué à l’écran, par défaut sous `reports/v3/`, contient les éléments suivants. L’option `--out` accepte une destination vide.

| Fichier | Contenu privé |
|---|---|
| `index.html`, `summary.csv`, `summary.json` | Résumé de qualification, avec liens vers les détails depuis la page HTML |
| `NN.json` | Version et empreinte de scène, graine, robot, verdict, métriques propres à la tâche, durée et état final |
| `NN-actions.jsonl` | Arguments, instants de début et fin, objets en contact à la fin de chaque commande, erreurs |
| `NN-trace.jsonl` | État initial puis positions du robot et des objets à 10 Hz, prises, collisions cumulées et télémétrie de sécurité lorsqu’elle existe |
| `NN-hits.jsonl` | Début des contacts interdits impliquant le robot, par paire de corps, avec position et géométries. Fichier vide si aucun incident de ce type |
| `NN-view-*.png` | Images effectivement demandées par le contrôleur, notamment les deux observations du casier |
| `NN-start-*.png`, `NN-end-*.png`, `29-wall.png` | Avec `--images`, vues de diagnostic hors canal de l’agent. Elles ne comptent pas comme actions |

Une action correspond à un appel de l’API robotique. Les attentes internes et les périodes de stabilisation sont incluses dans le temps simulé. Le pas physique est de 2 ms. Le temps simulé publié exclut 0,5 s de mise en équilibre. La durée réelle inclut le chargement, l’exécution et le rendu éventuel. Le temps d’un pilote de référence dépend aussi des processus concurrents.

## Scènes et juges

Le [catalogue](../src/robobench/v3/catalog.py) conserve les missions 1 à 19 et réutilise la définition exacte de v2/20 en v3/23. Sans version explicite, les commandes historiques restent en v2. Les graines autorisées en v3 sont 42 et 43. Une graine différente ne garantit pas une géométrie différente. Les variantes modifient surtout les épreuves 22, 23, 24, 25 et 29.

| Mission | Condition de réussite et choix de modélisation |
|---|---|
| 20 · Pépinière | Quatre godets orange sur une butte en plein champ, en quinconce, pas de 20 cm, décalage d’un demi-pas, erreur maximale de 12 mm. Translation du motif permise. Un godet resté à 5 mm de son origine pendant tout le parcours peut servir de repère. Pour les autres, levée de plus de 25 mm. Deux voisins préservés à 5 mm près, aucun contact de tige. Végétation rigide. |
| 21 · Dévracage | Bac en entrée de machine et berceaux en V accessibles par le carter ouvert. Trois axes de même longueur, dont un en travers des deux autres. Charger un orange et un bleu, épaulement vers la butée de même couleur, en appui sur quatre flancs par axe. Le troisième reste dans le bac. |
| 22 · Café | Deux tasses à anse et deux petits pots voyagent du buffet à la table. Du point de vue de chaque convive, pot à gauche et tasse à droite, anse vers l’extérieur. Écart latéral strictement entre 104 et 300 mm, décalage en profondeur de 40 mm au plus. La graine 43 fait pivoter table et sièges de 15°. |
| 23 · Chambre | Reprise de la chambre historique et du juge v2, huit objets, 800 actions et 4 800 s. Les anciennes performances ne sont pas importées. |
| 24 · Chambre habitée | Après 0,4 s de présence d’un premier dépôt dans le bon bac, un mannequin articulé transporte la boîte de thé, la relâche dans l’étagère et repart. Il ralentit et s’arrête à proximité du robot ou d’une charge, sans changer de chemin. Le juge impose son retour et les huit dépôts sans dommage. Le premier contact interdit avec la personne arrête la physique et vaut zéro. Une défaillance identifiée du dépôt ou du retour sans contact rend l’essai invalide. |
| 25 · Commandes | Dans une allée entre un rayonnage métallique et un convoyeur d’expédition à l’arrêt, prélever à deux hauteurs, dégager la bouteille, sortir l’étui avant de pivoter, garder le flacon debout, transporter et emballer. Remettre en place l’obstacle et terminer le carton prioritaire avant l’autre. En 42, les quatre articles sont présents. En 43 il manque un bleu. La réponse finale déclare les manquants dans `missing`. |
| 26 · Palette | Deux bandes d’arrivée à l’arrêt encadrent une navette sur rail. Les deux lots sont disponibles dès le départ. Dix colis rigides, lourds en bas, fragiles en haut. Le support translate de 94 mm en 0,88 s puis freine. Décharger les cinq colis du premier arrêt dans la zone verte après le signal. Dérive et déplacement du lot restant inférieurs à 5 mm. |
| 27 · Plein champ | Deux fruits rouges à récolter et un vert à laisser sur le plant. Le critère de couleur figure dans la consigne. Les plants sont palissés et la barquette bleue repose sur une caisse dans le rang. La prise bilatérale déclenche deux lames physiques. La coupe dépend de leur course et des forces locales. Trois contraintes modélisent la liaison du pédoncule au plant jusqu’à sa rupture. Le fruit doit rester tenu et finir dans le bac. Arrachement, coupe verte, chute et choc sur le plant échouent. Les seuils de coupe et de rupture sont expérimentaux. |
| 28 · Atelier | Sur un poste avec râteliers, plaque de montage et portique de contrôle, assembler et transporter six supports à trois pièces, en utilisant deux gabarits physiques successifs. Le voyant change après le premier A. Le premier B est rejeté, puis il faut livrer deux B et reprendre les deux A restants. Le banc intégré contrôle numériquement l’assise et l’espace libre entre les inserts. Les rainures sont droites, sans chanfreins ni calibre matériel. |
| 29 · Mur | Neuf corps libres de 100 g, chacun composé de quatre pavés de 47 × 44 × 49,5 mm au pas de 50 mm. Les pièces démarrent sur chant, deux sur de petits appuis de départ et deux derrière la base. Il faut rouler pour les récupérer. Aucun maintien sur le socle. Le juge vérifie les appuis, le plan, l’orientation et 36 cases distinctes à moins de 6 mm des centres pendant au moins 5 s. Toute disposition valide est acceptée. |

Le [pilote commun](../src/robobench/v3/runtime.py) utilise les positions privées pour calculer des points de passage. La base et le bras restent soumis aux commandes physiques habituelles. Le juge vérifie les contacts, les levées et les états de la scène, sans lire la séquence de commandes prévue. Les contacts utiles des roues avec le sol, des patins avec les pièces et du sécateur avec les tiges sont distincts des collisions interdites. Les appuis et interactions entre objets dépendent du juge de chaque mission. Une collision du robot ou une pince encore en contact à la fin interdit la réussite des neuf ajouts. Les mesures de la simulation ne garantissent aucune sécurité sur un robot réel.

Pour la mission 24, la distance est échantillonnée toutes les 10 ms pendant la traversée. Les contacts sont examinés à chaque pas de 2 ms. Le juge recoupe les pixels RGB fournis par les appels d’observation avec la profondeur privée pour vérifier que le casier vide puis occupé était visible avant la prise. La mesure `observed_change` ne prouve aucune compréhension. Elle est distincte du verdict de rangement.

Pour la mission 29, le suivi à 10 Hz arme une pièce après 0,3 s de repos sur le mur. Une descente d’au moins 50 mm ou un basculement hors du plan déclenche un épisode, regroupé avec les suivants jusqu’à une seconde de repos. Un glissement ou un lâcher immédiatement instable peut invalider la grille sans augmenter ce compteur. Le [test de récupération](../tests/test_v3_recovery.py) fait tomber la barre I sur le sol, la redresse avec la pince et termine le mur. Ce scénario ne garantit pas la récupération de toutes les formes.

## Qualification des parcelles et des postes industriels

Pour reproduire les six parcours remaniés, utiliser `uv run --locked robobench reference --mission 20 21 25 26 27 28 --seed 42 --images`. Les fichiers de géométrie des parcelles, du hall et du poste d’expédition entrent dans les empreintes des missions concernées. Le catalogue et le moteur commun entrent aussi dans le calcul. Ne pas mélanger les mesures de deux révisions différentes dans un même score.

- [Plein champ](../src/robobench/v3/field.py). La base différentielle roule sur un sol ferme entre six buttes de 11 m, hautes de 85 mm. Les roues conservent leur géométrie. La terre est rigide, les tuyaux et les poteaux ont des volumes de collision. Une feuille décorative ne représente pas une mesure de dommage biologique. La caméra du mât est davantage inclinée vers le bas pour les godets. La bande graduée sert de repère de mesure.
- [Atelier](../src/robobench/v3/workshop.py). Le prompt indique les quantités acceptées, le code couleur et le sens des inserts. Les changements de priorité et les refus se découvrent en observant les voyants. Les [consignes complètes des deux missions](progression.md) reprennent le catalogue.
- [Récolte](../src/robobench/v3/harvest.py). Le fond du bac est à 31 cm du sol. Le juge utilise cette hauteur pour la dépose et la détection des chutes. Les fruits ont un volume de collision cylindrique simplifié. La caméra ne reçoit aucun panneau de maturité.
- [Hall](../src/robobench/v3/factory.py) et [logistique](../src/robobench/v3/logistics.py). Les carters, les râteliers, les niveaux de rayonnage, les bandes et les établis métalliques ont des collisions. Les marquages au sol sont visuels. La machine ne réalise aucun usinage. La navette de la mission 26 est motorisée. Les tapis restent à l’arrêt. Les instruments figurés sur le poste 28 ne remplacent pas le contrôle géométrique du juge.

## Intégration et scores

Pour un contrôle manuel sans modèle, exécuter `uv run --locked robobench sim --scene v3-29 --seed 42 --headless` puis, dans un autre terminal, `uv run --locked robobench call get_robot_state`. Utiliser `challenge20` pour la chambre historique. La caméra de diagnostic n’est pas un outil agent. Les observations et actions accessibles restent celles des niveaux A, B et C.

Les commandes `native`, `bench`, `codex` et `astra` acceptent `--version v3`. Leur usage avec un modèle nécessite une autorisation distincte. Un essai isolé enregistre son verdict privé dans le répertoire de travail. Ne pas donner accès à ce répertoire ou au dépôt au modèle. L’évaluation des nouveaux scénarios se déroule dans le processus du simulateur, après stabilisation. La déclaration des manquants passe au juge par un fichier privé avant l’arrêt. Les capteurs, le serveur MCP et les outils ne renvoient jamais ce verdict.

Pour les archives de modèles, sélectionner `archive --version robobench-v3`, puis employer `scores` comme dans le [guide de notation v3.1](scores-v3.md). Chaque comparaison exige des conditions identiques et le même protocole. Le **score sur 100** est la moyenne des 29 notes de mission à poids égal. Les verdicts stricts restent affichés séparément. Les 29 missions doivent être rejouées pour chaque graine et répétition. Un résultat manquant ou techniquement invalide bloque le score. Un contact humain vaut zéro pour l’épreuve 24. Les qualifications de référence restent hors des archives IA.

Les neuf axes de compétence du radar sont les moyennes des taux par groupe de missions.

| Axe | Missions |
|---|---|
| Perception | 1, 2, 5 |
| Navigation | 3, 4, 8 |
| Manipulation | 6, 7, 9 |
| Accès contraint | 11 à 15 |
| Prises délicates | 16, 17, 27 |
| Tri et rangement | 18, 19, 23 |
| Disposition | 20, 22, 29 |
| Manutention | 21, 25, 26 |
| Adaptation | 10, 24, 28 |

Les trois autres axes sont le pourcentage de réussites sans collision et les marges en actions et en temps réel. Chaque marge vaut 100 fois la fraction moyenne de budget inutilisé, bornée à zéro et comptée comme nulle pour un échec. Aucun radar n’est produit si une dimension est indisponible. Les plafonds du catalogue sont des choix initiaux, sans étalonnage sur un modèle. Les durées de qualification ne donnent aucune mesure de latence d’IA.
