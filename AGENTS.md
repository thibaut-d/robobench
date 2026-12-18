# Contribuer à RoboBench

Ces consignes concernent le développement. Un agent évalué ne doit pas recevoir le dépôt, ces instructions, les scènes, les traces privées ou les solutions.

1. Lire [le suivi](docs/suivi.md) et le document du module concerné. Travailler depuis la racine avec `uv sync --locked`. Conserver l’environnement Kit séparé.
2. Préserver la frontière entre le catalogue public de `api.py` et la vérité terrain de `worker.py`. Tout nouvel outil doit être validé côté moteur, limité par niveau et testé dans les deux modes. Restreindre les erreurs aux informations utiles à l’agent.
3. Ne jamais repositionner un objet en cours de jeu, le souder à la pince ou écrire directement la pose du châssis pour le déplacer. Utiliser PhysX, les actionneurs et les contacts. Respecter les interverrouillages de la base et du bras.
4. Exécuter `uv run ruff check`, `uv run ruff format --check`, `uv run mypy` et `uv run pytest -m "not physics"`. Pour une modification physique, suivre [la qualification](docs/isaac.md) sur matériel adapté. Identifier dans le suivi les tests ignorés et les observations réelles.
5. Conserver les tests synthétiques dans `tests/`. Ne présenter aucun score produit par une doublure. Si une mesure manque, écrire `null`.
6. Ne pas versionner clés, journaux de campagne, images, fichiers de configuration personnels ou assets propriétaires. Ne pas publier de changements ni engager de frais sans autorisation. Réviser le périmètre et le plafond d’une campagne avant son démarrage.
