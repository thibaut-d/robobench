# Contribuer à RoboBench

La [v4](docs/v4.md) remplace les missions 20, 21, 25, 26 et 28 de la v3.2.
Vérifier leurs parcours avec `uv run --locked robobench reference --version v4 --seed 42` puis la graine 43. Conserver les traces, vidéos et galeries sous `reports/`. Réserver les 29 missions d’une même version aux comparaisons complètes.

La balise `v3.1` fige les règles et les scènes du lot pilote. Pour un changement de barème, créer une nouvelle version et garder les archives existantes sous leur empreinte d’origine.

Le [café de la v3.2](docs/cafe.md) se teste avec `uv run --locked robobench reference --version v3.2 --mission 22 --seed 42 --images` et la graine 43. Le catalogue `v3` conserve le café v3.1. Garder les campagnes séparées et vérifier le transport de la photo par `uv run --locked pytest tests/test_cafe.py`.

La [notation v3.1](docs/scores-v3.md) associe une note graduée au verdict strict pour les essais v3. Conserver les deux valeurs. Recalculer les fiches du lot pilote hors ligne avec `scores --check` et tester les changements avec `uv run --locked pytest tests/test_grading.py tests/test_v3.py`.

Ces consignes concernent le développement. Un agent évalué ne doit pas recevoir le dépôt, ces instructions, les scènes, les traces privées ou les solutions.

Pour la [v3](docs/qualification-v3.md), utiliser `uv run --locked robobench reference --seed 42 --images` après préparation des assets. Cette commande teste uniquement les neuf ajouts. La mission 20 désigne la pépinière en v3 et la chambre en v2. Conserver la version avec chaque résultat. Toute évaluation complète v3 exige 29 missions, y compris les 20 historiques rejouées.

Pour une demande de développement ou de test du benchmark, utiliser [la qualification sans IA](docs/extension.md#tester-le-logiciel-sans-ia) avec `uv run --locked robobench qualify`. Ne lancer aucune campagne, même locale ou sur abonnement, sans accord explicite sur son périmètre et son budget. Garder les [scores v2](docs/scores-v2.md) séparés de la v1. Les scripts de référence servent uniquement à valider la faisabilité physique.

1. Lire [le suivi](docs/suivi.md) et le document du module concerné. Travailler depuis la racine avec `uv sync --locked`. Conserver l’environnement Kit séparé.
2. Préserver la frontière entre le catalogue public de `api.py` et la vérité terrain de `worker.py`. Tout nouvel outil doit être validé côté moteur, limité par niveau et testé dans les deux modes. Restreindre les erreurs aux informations utiles à l’agent.
3. Ne jamais repositionner un objet en cours de jeu, le souder à la pince ou écrire directement la pose du châssis pour le déplacer. Utiliser les actionneurs et les contacts du moteur choisi. Respecter les interverrouillages de la base et du bras.
4. Exécuter `uv run ruff check`, `uv run ruff format --check`, `uv run mypy` et `uv run pytest -rs`. Préparer les modèles avec `uv run robobench assets` avant les [tests MuJoCo](docs/mujoco.md). Pour une modification NVIDIA, suivre [la qualification Isaac Sim](docs/isaac.md) sur matériel adapté. Identifier dans le suivi les tests ignorés et les observations réelles.
5. Conserver les tests synthétiques dans `tests/`. Ne présenter aucun score produit par une doublure. Si une mesure manque, écrire `null`.
6. Garder hors dépôt les clés, journaux de campagne, vidéos, fichiers de configuration personnels et assets propriétaires. Seules les captures de simulation vérifiées individuellement peuvent accompagner les fiches publiques. Ne pas publier de changements ni engager de frais sans autorisation. Réviser le périmètre et le plafond d’une campagne avant son démarrage.
7. Pour reprendre une campagne, lire le [registre](experiments/), les [règles de score et d’archivage](docs/scores.md) et le [guide Mistral](docs/reprise-mistral.md). Conserver les échecs et les essais sans verdict. Ajouter un nouveau dossier par série et vérifier les résultats avec `uv run pytest tests/test_archive.py`. Tenir le modèle évalué à l’écart de ces documents et des archives.
