# Journal de reprise · 18 décembre 2026

## État observé

Dernier contrôle Windows sous Python 3.12.13, le 18 décembre 2026. **73 tests réussis, 3 tests physiques ignorés.** Ruff, formatage, mypy et construction de la roue Python validés. Le test d’intégration de campagne démarre un processus Python distinct avec une doublure explicite dans `tests/worker_double.py`. Il vérifie la séparation des données, l’arrêt, le calcul du verdict et les exports.

- Windows 11, RTX 3060 Laptop 6 Go, pilote 528.92, environ 14 Go libres et 32 Go de RAM. Matériel et espace sous les prérequis publiés pour Isaac Sim 6.2. L’installation de Kit et les essais de physique ont été différés. Le pilote système n’a pas été modifié.
- UV 0.11.8 et Python 3.12.13. Environnement verrouillé, OpenUSD 26.11 pour les tests CPU et MCP Python 1.30.0. Quatre scènes construites en mémoire. La pièce exportée pour la graine 42 a été rouverte avec six corps dynamiques.
- Composition des références NVIDIA vérifiée ponctuellement sur CPU. Les tests reproductibles du dépôt utilisent un petit asset synthétique en mémoire pour contrôler les ancrages. Aucun fichier NVIDIA fourni.
- SDK MCP testé par véritable sous-processus stdio sur un serveur de commandes avec doublure. Claude Code 2.1.346 a indiqué « Connected » dans une configuration locale temporaire. La syntaxe de configuration de Codex CLI 0.177.3 a été vérifiée. Aucune conversation commerciale exécutée.
- Tests HTTP synthétiques pour quatre formats de fournisseurs et le streaming. Deux orchestrations exercées sur traces synthétiques. Aucun modèle réel évalué. Les fiches d’API publiques ne garantissent pas l’accès d’un compte.
- Les tests logiciels couvrent aussi les budgets, le filtrage, les délais, l’arrêt concurrent, les dix juges et les rapports. Les trois tests PhysX sont ignorés en l’absence du lanceur NVIDIA.

## Suite dans l’ordre

1. Sur une machine compatible, vérifier la distribution 6.2.0 et le cache d’assets puis suivre [les essais physiques](isaac.md). Archiver le pilote, les versions et les sorties. Reproduire d’abord le tutoriel, puis la prise sur base fixe. Si un test échoue, traiter la cause avant de comparer des modèles.
2. Contrôler sous Kit l’orientation du poignet, le retard image-profondeur, la persistance des événements de contact et l’offset du centre de prise. Mesurer l’odométrie sur plusieurs sols et comparer aux poses privées. Éprouver le robot chargé et qualifier les auto-collisions, actuellement désactivées. Tester les protections en cas de perte du client.
3. Vérifier la stabilité de la tour, le maintien en posture repliée, le transport et la perturbation par impulsion. Les meubles et contenants utilisent des primitives simples. Le réalisme des matériaux, le volume intérieur des récipients et le bruit des capteurs restent à améliorer. Les missions de description et d’inventaire reposent sur des effectifs structurés.
4. Qualifier `native` avec un hôte sans accès au dépôt, et le mode générique sur un serveur local de vision. Contrôler les permissions, les doublons de requêtes et le coût avant toute campagne externe autorisée. Conserver les séries natives séparées des séries génériques.
5. Pour chaque changement du protocole, versionner les critères et réexaminer la comparabilité des séries. Étudier ensuite les niveaux D à F et la publication du standard MHS.
