# Connexion des agents

## Développement

Après `uv sync --locked`, préparer les modèles MuJoCo avec `uv run robobench assets`. Démarrer `uv run robobench sim --engine mujoco --scene bench --seed 7 --level B` puis attendre le message « Robobench ready ». Ajouter `--headless` pour travailler sans fenêtre. Pour Isaac Sim, choisir `--engine isaac` après avoir configuré [la distribution NVIDIA](isaac.md). Le processus reste indépendant des clients. Les configurations MCP ci-dessous conviennent aux deux moteurs.

Pour protéger l’accès local sur une machine partagée, fournir le même secret aléatoire dans la variable d’environnement `ROBOBENCH_TOKEN` du moteur et du serveur MCP. Le mode de développement sans cette variable autorise tout client local. Ne jamais exposer le port sur le réseau.

Depuis la racine du dépôt, ces commandes enregistrent un serveur stdio. Utiliser uniquement celle du client souhaité. Les exemples PowerShell utilisent le lanceur UV installé dans le PATH et un répertoire absolu.

```powershell
$repo = (Get-Location).Path
claude mcp add --scope local robobench -- uv --directory "$repo" run --locked robobench mcp --level B
claude mcp get robobench
codex mcp add robobench -- uv --directory "$repo" run --locked robobench mcp --level B
codex mcp get robobench
```

Sous Linux, remplacer la première ligne par `repo="$PWD"`. Selon le client, le serveur reçoit un environnement filtré. Transmettre le secret via le mécanisme de gestion d’environnement du client ou un lanceur privé. Aucun secret ne doit figurer dans le dépôt. Employer le même niveau et le même port côté moteur et client. Le serveur de simulation revérifie chaque commande.

Pour un autre client, adapter les chemins dans cette configuration. Le processus écrit uniquement le protocole sur stdout.

```json
{
  "mcpServers": {
    "robobench": {
      "command": "uv",
      "args": ["--directory", "/chemin/absolu/robobench", "run", "--locked", "robobench", "mcp", "--level", "B"]
    }
  }
}
```

Une fois l’usage du modèle autorisé, demander à l’agent d’appeler `observe(camera="mast")`, de décrire uniquement l’image et de lire la profondeur au centre. La réponse MCP associe un bloc `ImageContent` PNG à un texte JSON et à `structuredContent`. Une erreur porte `isError=true` et un champ `error`. Vérifier que le client sait traiter les images retournées par un outil. Pour retirer la configuration, utiliser `claude mcp remove robobench -s local` ou `codex mcp remove robobench`.

Le projet verrouille volontairement le [SDK Python officiel MCP](https://github.com/modelcontextprotocol/python-sdk) en branche 1.x pour l’API bas niveau `Server` testée. La branche 2.x impose une migration et une nouvelle qualification du transport.

## Essai natif instrumenté

Utiliser un hôte d’évaluation distinct et limiter sa surface aux outils de ce serveur. À la place de `mcp --level B`, passer par exemple les arguments suivants après `robobench`, sur une seule ligne. Remplacer les chemins et les trois identifiants par les valeurs réelles.

```text
native --engine mujoco --runs /chemin/prive/runs --agent claude-code --provider anthropic --model IDENTIFIANT_EFFECTIF --mission 2 --seed 42 --level B
```

Le client lance le serveur stdio. La consigne initiale est « Appelle begin une fois, suis la mission reçue et termine avec finish. Utilise seulement les outils RoboBench. » Le premier appel ouvre une simulation neuve, fournit l’image du mât et déclenche le budget. Une soumission `finish(answer=...)` clôt l’essai. Redémarrer le serveur pour un nouvel essai. Le juge enregistre le verdict hors du dialogue. Les tokens et les coûts du client natif restent inconnus. Les identifiants natifs sont déclaratifs.

Préparer les modèles sous le compte qui exécutera le serveur. Si le cache est personnalisé, transmettre `ROBOBENCH_CACHE` dans son environnement. Pour utiliser Isaac Sim, remplacer `--engine mujoco` par `--engine isaac --isaac /chemin/installation`. Prévoir un délai client couvrant le démarrage du moteur, jusqu’à dix minutes pour `begin`.

Pour vérifier la chaîne MuJoCo et MCP sans fournisseur d’IA, lancer `uv run pytest -q tests/test_mcp_mujoco.py` après préparation des modèles. Ce client Python scripté vérifie deux images, une profondeur, le déplacement de la base et la soumission au juge. Sans modèles disponibles le test est ignoré. Le verdict de cet essai qualifie l’intégration logicielle et physique, sans évaluer une IA.

**Frontière d’isolement.** Un client disposant d’un terminal, d’un lecteur de fichiers, d’Internet ou de la même identité système que l’opérateur peut découvrir les réponses. Le serveur MCP ne confine pas le processus hôte. Retirer ces capacités et exécuter le serveur sous une identité de confiance distincte, via un relais stdio contrôlé si nécessaire. Si l’isolation ne peut pas être garantie, conserver ces essais dans une série de développement. Le mode générique envoie uniquement messages et outils au modèle et ne lui offre aucun accès système.

## Model Hardware Standard

Au 18 décembre 2026, [Anthropic et Arm](https://www.anthropic.com/news/model-hardware-standard-arm) annoncent une préversion de recherche et préparent l’ouverture du standard. [Universal Robots](https://www.universal-robots.com/blog/testing-agentic-physical-ai-univeral-robots-cobots/) décrit ses expérimentations. Ces publications ne fournissent pas un contrat public complet permettant ici une intégration vérifiable.

Le point de raccordement prévu est le catalogue `api.catalog` et l’interface `Robot.call`. Lorsqu’une spécification publique et des tests de conformité seront disponibles, écrire un adaptateur séparé, mapper explicitement capacités, unités et limites, puis vérifier les annulations et restrictions A/B/C avec la même batterie de tests. Ne jamais donner accès au stage via cet adaptateur. Aucun protocole MHS n’est émulé.
