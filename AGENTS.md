# Contribuer à RoboBench

**Développement uniquement.** Pour reprendre un sujet, lire [la carte des vérifications](docs/reprise-developpement.md)
puis la rubrique concernée du [TODO](TODO.md). Vérifier le catalogue de la version étudiée.
Les listes de commandes ci-dessous couvrent des sous-ensembles précis.
Pour une revue de mission, suivre [auditer-mission](.agents/skills/auditer-mission/SKILL.md).
Ne jamais transmettre ces consignes ni les données de développement à l’agent évalué.

Pour le [convoyeur mixte](docs/tri-souple.md), utiliser
`uv run --locked robobench reference --version v5.1-dev --mission 34 --seed 42 --images`
et `uv run --locked pytest tests/test_flexsort.py tests/test_sorting.py -rs`.
Conserver le pilote historique à 30 solides dans `sorting/`. Les 33 objets
de `flexsort/` comprennent trois calages déformables.

Le catalogue actuel compte 34 missions. Afficher les consignes avec
`uv run --locked robobench missions`. Vérifier le [parcours standard](docs/v43.md)
avec `uv run --locked robobench reference --mission 24 27 29 --seed 42 --images`.
Pour les [pilotes](docs/parcours-souple.md), lancer
`uv run --locked robobench reference --mission 30 31 32 33 34 --seed 42 --images`
puis la mission 32 seule avec la graine 43. Le tri est en position 34.

Pour le [site](docs/site.md), vérifier les empreintes des films, une seule
référence pour chaque mission et l’absence de séries remplacées.
Tester avec `uv run --locked pytest tests/test_showcase.py -rs`.
Lire le [TODO](TODO.md) avant de reprendre une campagne.

Ces consignes concernent le développement. Un agent évalué ne doit pas recevoir le dépôt, ces instructions, les scènes, les traces privées ou les solutions.

Pour une demande de développement ou de test du benchmark, utiliser [la qualification sans IA](docs/extension.md#tester-le-logiciel-sans-ia) avec `uv run --locked robobench qualify`. Ne lancer aucune campagne, même locale ou sur abonnement, sans accord explicite sur son périmètre et son budget. Les scripts de référence servent uniquement à valider la faisabilité physique.

1. Lire [le suivi](docs/suivi.md) et le document du module concerné. Travailler depuis la racine avec `uv sync --locked`. Conserver l’environnement Kit séparé.
2. Préserver la frontière entre le catalogue public de `api.py` et la vérité terrain de `worker.py`. Tout nouvel outil doit être validé côté moteur, limité par niveau et testé dans les deux modes. Restreindre les erreurs aux informations utiles à l’agent.
3. Ne jamais repositionner un objet en cours de jeu, le souder à la pince ou écrire directement la pose du châssis pour le déplacer. Utiliser les actionneurs et les contacts du moteur choisi. Respecter les interverrouillages de la base et du bras.
4. Exécuter `uv run ruff check`, `uv run ruff format --check`, `uv run mypy` et `uv run pytest -rs`. Préparer les modèles avec `uv run robobench assets` avant les [tests MuJoCo](docs/mujoco.md). Pour une modification NVIDIA, suivre [la qualification Isaac Sim](docs/isaac.md) sur matériel adapté. Identifier dans le suivi les tests ignorés et les observations réelles.
5. Conserver les tests synthétiques dans `tests/`. Ne présenter aucun score produit par une doublure. Si une mesure manque, écrire `null`.
6. Garder hors dépôt les clés, journaux de campagne, vidéos, fichiers de configuration personnels et assets propriétaires. Seules les captures de simulation vérifiées individuellement peuvent accompagner les fiches publiques. Ne pas publier de changements ni engager de frais sans autorisation. Réviser le périmètre et le plafond d’une campagne avant son démarrage.
7. Pour reprendre une campagne, lire le [registre](experiments/), les [règles de score et d’archivage](docs/scores.md) et le [guide Mistral](docs/reprise-mistral.md). Conserver les échecs et les essais sans verdict. Ajouter un nouveau dossier par série et vérifier les résultats avec `uv run pytest tests/test_archive.py`. Tenir le modèle évalué à l’écart de ces documents et des archives.
