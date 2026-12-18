# Score global et profil radar v1

Le [registre](../experiments/) conserve les résultats des dix [missions v1](science.md#critères-et-budgets). Un score décrit **un modèle, une orchestration et des conditions précises**. Le résultat de Codex avec Astra inclut les décisions de Codex sur le contexte et les outils. Pour mesurer les modèles dans une boucle identique, utiliser `bench` pour tous les candidats. Les [missions supplémentaires](extension.md) feront l’objet d’une nouvelle version du score.

## Vérifier un résultat public

Depuis un clone du dépôt, ces commandes installent les dépendances, vérifient toutes les séries publiées puis contrôlent la fiche Astra. Une fois les dépendances présentes, le calcul se fait hors ligne, sans GPU, assets, fournisseur ou clé.

```sh
uv sync --locked
uv run --locked pytest -q tests/test_archive.py
uv run --locked robobench scores --input experiments/2026-12-18-astra-c42/trials.json --out experiments/2026-12-18-astra-c42 --check
```

Le test relit `trials.json`, recalcule `score.json` et reconstruit `README.md` et, s’il est disponible, `radar.svg`. La commande `--check` échoue si les fichiers calculés diffèrent. On vérifie ainsi le calcul à partir des verdicts. Pour rejouer le juge et auditer les contacts, il faut les traces privées du simulateur. L’empreinte SHA-256 de chaque `result.json`, avec fins de ligne LF, permet de rapprocher les archives et leurs sources. Elle ne garantit pas l’authenticité de l’expérience.

## Comment lire le score

Avant de commencer, fixer les graines, le nombre de répétitions par graine et les budgets. Avec deux graines et trois répétitions, chaque modèle doit passer 10 × 2 × 3 = 60 essais. Conserver toutes les tentatives prévues.

1. Un succès (`success=true`) vaut 1. Une réponse incorrecte, un abandon ou un budget épuisé jugé en échec (`false`) valent 0. Le statut `finished` signifie que la réponse a été soumise. Le verdict du juge fait foi.
2. Pour chaque mission, calculer le pourcentage de réussites sur **tous** ses essais prévus. La mission reste sans taux tant qu’il manque un verdict.
3. Le **score global sur 100** est la moyenne des dix pourcentages. Chaque mission pèse dix points. Une série complète avec huit missions toujours réussies, une réussie à moitié et une toujours échouée donne 85/100. Cet exemple est arithmétique.

Une interruption technique ou une vérité terrain insuffisante donnent un verdict `null`. Une case absente ou sans verdict rend le score global et le profil indisponibles. Le tableau distingue essais manquants, non jugés et jugés. Conserver la série interrompue séparément et documenter toute nouvelle campagne. Ne jamais choisir après coup le meilleur essai ou supprimer un échec.

## Les huit axes

Le centre vaut 0 et le bord 100. Les cinq premiers axes prennent la moyenne des taux de leurs deux missions. Ils indiquent quelles tâches ont réussi. L’inventaire suppose par exemple à la fois navigation et perception.

| Axe | Définition |
| --- | --- |
| Perception | 1, décrire le mobilier et 2, compter les objets rouges |
| Navigation | 3, explorer et inventorier et 4, rejoindre une table |
| Localisation | 5, localiser le cube et 10, le retrouver après déplacement |
| Manipulation | 6, saisir et 7, empiler |
| Rangement et transport | 8, transporter et 9, trier |
| Sans collision | Pourcentage de tous les essais à la fois réussis et sans événement de collision enregistré |
| Marge en actions | Pour chaque succès, part du plafond d’actions encore disponible. Moyenne sur tous les essais avec zéro pour chaque échec |
| Marge en temps | Même formule pour les secondes réelles de mission |

Pour les marges, chaque essai réussi contribue `100 × max(0, 1 − consommation / plafond de la mission)`. Une mission réussie en 30 actions sur 40 contribue 25. On prend la moyenne des ratios individuels pour éviter qu’un grand budget pèse davantage. Les trois derniers axes servent à distinguer les profils à réussite égale. Ils ne modifient pas le score global. Si une mesure nécessaire manque, son axe reste `null` et le graphique entier est omis. Les autres valeurs restent consultables. Le JSON conserve la précision du calcul, les tableaux arrondissent au dixième.

### Compteurs et limites

- `actions` compte l’observation initiale et les commandes facturées au budget par le lanceur. `finish` est séparé. `stop` est hors budget dans le client natif et compte dans la boucle générique.
- `seconds` mesure la durée réelle de la boucle, délais du modèle compris. `wall_seconds` inclut aussi le démarrage et l’arrêt. `sim_seconds` est le temps écoulé dans le moteur. Seul `seconds` sert au radar. Latence réseau, matériel et charge influencent cette mesure.
- `collisions` est le compteur d’événements du simulateur. Zéro signifie qu’il n’a rien signalé. Ce compteur ne certifie ni l’absence de dégâts ni le respect de contraintes de fragilité.
- `requests` compte les tentatives de la boucle commune. `max_requests` limite leur nombre et `max_tokens` la sortie par réponse. `input_tokens` et `output_tokens` reprennent la télémétrie disponible, avec entrées en cache comprises dans le total Codex. `cost_usd` exige un coût connu. Une valeur inconnue reste `null`, y compris pour un abonnement.
- Les mesures spécifiques à une mission sont conservées dans `metrics`. Les distances sont en mètres (`_m`), les angles en degrés (`_deg`). Voir [les seuils et fenêtres physiques](science.md#critères-et-budgets). Le regroupement des axes et les calculs sont dans [archive.py](../src/robobench/science/archive.py).

## Ajouter une série

1. Avant la campagne, partir d’un commit propre, relever `git rev-parse HEAD`, versions, matériel, effort demandé, autorisations, budget et plan d’essais. Préparer les assets avec `uv run robobench assets`. Pour l’exécution, suivre le [guide Mistral](reprise-mistral.md) ou le [guide des clients natifs](agents.md). Isoler l’agent évalué des archives et des instructions de reprise.
2. Ranger les essais privés d’une même condition dans un ou plusieurs dossiers dédiés sous `runs/`. Chaque sous-dossier direct d’essai doit contenir `config.json` et `result.json`. Contrôler aussi les processus interrompus avant création de ces fichiers. Conserver les rapports locaux JSON, CSV et HTML de `robobench report` dans `reports/`.
3. Extraire uniquement les graines prévues dans un répertoire neuf. Voici la commande historique sur la machine source. Les révisions multiples de cette campagne expliquent l’absence de `--revision`. Pour une nouvelle série, préciser `--revision` avec le hash Git relevé au lancement et `--date` avec la date de campagne.

```sh
uv run robobench archive --date 2026-12-18 --runs runs/astra runs/astra-1-5 runs/astra-7-10 --seeds 42 --repeat 1 --out reports/recalcul-astra-c42
```

**Attention au sens de `--repeat`.** Pour `bench --seed 42 --repeat 2`, le lanceur parcourt les graines 42 et 43. Pour archiver cette série une fois, utiliser `archive --seeds 42 43 --repeat 1`. Répéter la campagne complète dans un autre dossier puis fournir les deux dossiers après `--runs` et `--repeat 2` pour deux essais par graine. Les doublons identiques et les dépassements du plan sont refusés.

4. Pour une fiche à publier, choisir `--out experiments/AAAA-MM-JJ-nom`. Le schéma sélectionne les champs publics et remplace les consignes et outils par des empreintes. Vérifier quand même tous les libellés, les fichiers ajoutés et `git diff --cached`. Compléter le [registre](../experiments/) avec le contexte, les limites, les incidents et les liens. Le calcul seul ne publie rien.
5. Pour illustrer un échec, vérifier visuellement une capture de simulation, sa provenance, ses droits et ses métadonnées. Préférer un PNG de moins de 200 ko, sans interface personnelle, solution ni annotation privée. Ajouter une exception limitée à ce fichier dans `.gitignore`. Donner mission, graine, observation et conséquence mesurée. Garder hors dépôt les autres images, les [vidéos](videos.md), les journaux, les secrets et la vérité terrain.

## Comparer des modèles ou des efforts

Après deux séries complètes, remplacer les noms d’exemple par leurs chemins réels. La commande produit un tableau commun, les scores JSON et un radar superposé si les huit axes sont disponibles.

```sh
uv run robobench scores --input experiments/serie-a/trials.json experiments/serie-b/trials.json --out reports/duel
```

On peut superposer jusqu’à six séries de libellés distincts. Le contrôle automatique exige les mêmes missions, graines, répétitions, agent, moteur et version, pince, assets, niveau, empreintes des outils et de la consigne, plafonds et mode de streaming. Le modèle, le fournisseur, le protocole de transport et l’effort demandé peuvent varier. Les séries Codex sans effort consigné restent hors comparaison.

Avant de conclure, contrôler aussi le commit, les versions des clients, les paramètres non capturés, l’isolation, les machines, les incidents et l’ordre des essais. Deux champs `unknown` ne prouvent pas que les conditions étaient identiques. `requested_effort` décrit le réglage demandé, sans garantir le calcul réellement effectué. Comparer à effort identique pour isoler le modèle, puis à modèle identique pour étudier l’effort. Lire les effectifs et les résultats par graine avec le score. Une réussite sur une seule disposition ne mesure pas la robustesse.
