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

## Astra avec Codex

Le lanceur cible [GPT-6.3 Astra dans Codex](https://learn.chatgpt.com/docs/models) sur un compte ChatGPT connecté. Il exige [Codex CLI](https://developers.openai.com/codex/noninteractive/) dans le PATH et les modèles robotiques en cache. Vérifier que le compte dispose du quota souhaité. La commande transmet les images simulées, la mission et les observations à OpenAI. Elle ne demande aucune clé API. La présence du modèle dans Codex ne prouve pas l’accès à l’API Responses.

```sh
uv run robobench assets
codex login status
uv run robobench astra --mission 6 --seed 42 --level C --allow-remote
uv run robobench report --runs runs/astra --out reports/astra
```

Chaque invocation de `astra` lance un essai de développement et impose une connexion ChatGPT. Le modèle choisit ses mesures, ses positions et ses commandes. Le lanceur crée un dossier temporaire vide pour le client, ignore sa configuration personnelle, désactive les extensions, les applications, le terminal, les sous-agents et la recherche web. Le bac à sable est en lecture seule. La règle d’approbation automatique est limitée au serveur MCP de simulation lancé pour cette exécution. Aucun réglage persistant. Le client et le serveur partagent encore une identité système. Pour une expérience isolée, appliquer les précautions ci-dessous.

Le superviseur limite les actions et la durée de la mission. Le temps de démarrage et le résumé final du client disposent ensemble de 150 s supplémentaires avant interruption du client. Ce délai et le budget du robot ne constituent pas un plafond de jetons. `codex.json` conserve le message initial, la dernière réponse et les compteurs communiqués par Codex pour le tour complet, contexte en cache inclus. `result.json` contient le verdict du juge, les métriques et les compteurs disponibles. Le coût reste inconnu. Un échec de démarrage sans mission ne fournit aucun score. Ne pas agréger ces résultats avec ceux de la boucle générique.

### Enregistrement privé des poses MuJoCo

L’option facultative `--record-poses` de `astra`, `codex` et `native` enregistre les mouvements pour un rendu multicaméra ultérieur. Elle ne modifie ni la consigne ni les outils. Les fichiers restent dans le dossier local de l’essai. Ils donnent accès à la scène entière et doivent rester inaccessibles au modèle.

- `poses.json` décrit les lignes de `poses.bin`. Chaque ligne contient le temps MuJoCo en secondes puis les `nq` positions généralisées, en flottants 64 bits petit-boutistes. La première pose suit la stabilisation initiale. La cadence est de 100 Hz, y compris pendant les commandes et les attentes.
- `starts.jsonl` donne le début simulé des commandes par index. Leur fin figure dans `tools.jsonl`. Une observation RGB peut servir à contrôler la vue reconstruite au même instant.
- Pour la lecture, utiliser le même modèle MuJoCo, la même graine et la même empreinte de scène. Sur une instance de rendu séparée, charger chaque pose et recalculer la cinématique avec `mj_fwdPosition` avant de dessiner les trois vues. À 25 images par seconde, une ligne sur douze donne une vitesse triple en temps simulé. Les vues continues des capteurs sont une reconstruction. Seules les images des appels d’observation ont été transmises au client.

## Essai natif instrumenté

Utiliser un hôte d’évaluation distinct et limiter sa surface aux outils de ce serveur. À la place de `mcp --level B`, passer par exemple les arguments suivants après `robobench`, sur une seule ligne. Remplacer les chemins et les trois identifiants par les valeurs réelles.

```text
native --engine mujoco --runs /chemin/prive/runs --agent claude-code --provider anthropic --model IDENTIFIANT_EFFECTIF --mission 2 --seed 42 --level B
```

Le client lance le serveur stdio. La consigne initiale est « Appelle begin une fois, suis la mission reçue et termine avec finish. Utilise seulement les outils RoboBench. » Le premier appel ouvre une simulation neuve, fournit l’image du mât et déclenche le budget. Une soumission `finish(answer=...)` clôt l’essai. Redémarrer le serveur pour un nouvel essai. Le juge enregistre le verdict hors du dialogue. Avec un client externe sans collecte des compteurs, les tokens et les coûts restent inconnus. Les identifiants natifs sont déclaratifs.

Préparer les modèles sous le compte qui exécutera le serveur. Si le cache est personnalisé, transmettre `ROBOBENCH_CACHE` dans son environnement. Pour utiliser Isaac Sim, remplacer `--engine mujoco` par `--engine isaac --isaac /chemin/installation`. Prévoir un délai client couvrant le démarrage du moteur, jusqu’à dix minutes pour `begin`.

Pour vérifier la chaîne MuJoCo et MCP sans fournisseur d’IA, lancer `uv run pytest -q tests/test_mcp_mujoco.py` après préparation des modèles. Ce client Python scripté vérifie deux images, une profondeur, le déplacement de la base et la soumission au juge. Sans modèles disponibles le test est ignoré. Le verdict de cet essai qualifie l’intégration logicielle et physique, sans évaluer une IA.

**Frontière d’isolement.** Un client disposant d’un terminal, d’un lecteur de fichiers, d’Internet ou de la même identité système que l’opérateur peut découvrir les réponses. Le serveur MCP ne confine pas le processus hôte. Retirer ces capacités et exécuter le serveur sous une identité de confiance distincte, via un relais stdio contrôlé si nécessaire. Si l’isolation ne peut pas être garantie, conserver ces essais dans une série de développement. Le mode générique envoie uniquement messages et outils au modèle et ne lui offre aucun accès système.

## Model Hardware Standard

Au 18 décembre 2026, [Anthropic et Arm](https://www.anthropic.com/news/model-hardware-standard-arm) annoncent une préversion de recherche et préparent l’ouverture du standard. [Universal Robots](https://www.universal-robots.com/blog/testing-agentic-physical-ai-univeral-robots-cobots/) décrit ses expérimentations. Ces publications ne fournissent pas un contrat public complet permettant ici une intégration vérifiable.

Le point de raccordement prévu est le catalogue `api.catalog` et l’interface `Robot.call`. Lorsqu’une spécification publique et des tests de conformité seront disponibles, écrire un adaptateur séparé, mapper explicitement capacités, unités et limites, puis vérifier les annulations et restrictions A/B/C avec la même batterie de tests. Ne jamais donner accès au stage via cet adaptateur. Aucun protocole MHS n’est émulé.
