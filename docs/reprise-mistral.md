# Reprendre une campagne Mistral

## Valider le code avant toute campagne

Pour les premiers comparatifs, suivre le [parcours standard](v43.md)
sur la seule graine 42. Réserver la seconde graine à la qualification physique
sans IA, sauf demande explicite. Le parcours étendu avec nouvelles variantes
est reporté et restera facultatif.

La v4.3 est en qualification. Pour l’inspecter sans modèle, utiliser
`uv run --locked robobench missions --version v4.3` et les vérifications
du [TODO](../TODO.md). Une fois la version figée et le pilote autorisé,
indiquer explicitement `--version v4.3` à `bench` ou `native` puis
`--version robobench-v4.3 --seeds 42` à `archive`. Les valeurs par défaut
de ces commandes restent historiques. Conserver un répertoire neuf et
les mêmes budgets entre modèles. Les indications ci-dessous sur les
versions antérieures servent à reproduire les essais archivés. Pour la
[v4.2](v42.md), employer `--version v4.2` et `archive --version robobench-v4.2`.

La [v4.1](v41.md) transmet directement les règles de contact et la gamme des galets au client. Pour la qualifier sans IA, lancer `uv run --locked robobench reference --version v4.1 --seed 42 --images` puis la graine 43. Après autorisation, sélectionner `--version v4.1` dans les deux modes et `archive --version robobench-v4.1`. Une campagne complète comporte 29 missions par graine et répétition. Conserver les consignes à l’identique entre modèles.

Pour la [v3](qualification-v3.md), préparer les assets puis exécuter `uv run --locked robobench reference --seed 42 --images` sans fournisseur. La campagne de modèles reste une opération distincte. Après autorisation, passer `--version v3` à `native` ou `bench`, conserver la graine 42 ou 43, utiliser un dossier neuf et couvrir les 29 missions dans l’ordre. La chambre historique porte le numéro 23 et la chambre habitée le 24. Utiliser `archive --version robobench-v3` pour les résultats d’agents. Ne donner à un agent évalué que sa consigne et les canaux robotiques autorisés.

Pour tester le logiciel, utiliser [la qualification locale](extension.md#tester-le-logiciel-sans-ia). La commande `uv run --locked robobench qualify` se passe de fournisseur et de clé. Les exemples d’inférence plus bas concernent la reproduction de la référence historique v1 et nécessitent une autorisation distincte.

Pour une campagne **v2** autorisée, garder MuJoCo, choisir 42 ou 43 et parcourir `1..20` dans l’ordre avec un répertoire neuf. En MCP, changer le numéro après `--mission` pour les vingt essais et terminer par la chambre. En boucle générique, revoir le plafond de la v1 avant de lancer la série. La chambre autorise 800 actions. Un plafond commun de 801 requêtes par essai couvrirait le parcours nominal et la soumission, hors reprises, soit jusqu’à 16 020 tentatives par profil et graine. Ce calcul ne vaut pas accord de dépense. Pour archiver la série, fournir `--version robobench-v2` et les graines prévues à `archive`. Vérifier [les règles v2](scores-v2.md) avant de comparer.

## Reproduire la référence historique v1

Ce guide s’adresse à l’opérateur. **Ne pas le transmettre à l’agent évalué.** La recette v1 couvre les missions 1 à 10, une fois chacune, sur MuJoCo 4.2.0 avec UR10e et Robotiq 2F-85, graine 42, assistance C. La [définition des missions](science.md) fixe les critères, les plafonds d’actions et les durées. Une seule graine permet de reproduire un protocole, sans estimer la fiabilité du modèle.

| Question | Commande | Qui choisit les messages et gère le contexte ? |
| --- | --- | --- |
| Que fait le modèle Mistral dans la même boucle que ses concurrents ? | `bench` | [RoboBench](../src/robobench/agent.py), par API |
| Que fait un agent comme Vibe Code avec ce modèle ? | `native` lancé par le client MCP | Le client, avec ses propres instructions, son historique et ses éventuels modèles auxiliaires |

Garder deux séries distinctes. Les essais réalisés avec Codex appartiennent à la seconde famille. Ne pas les utiliser comme références de modèle seul.

## Préparer une série vérifiable

Interface vérifiée sur la révision `e0609f3`, avec Python 3.12 et les modèles [Menagerie](../src/robobench/mj/assets.py) à la révision `c78175e250ba36b0c131b8886bdce64eb77bb22a`. Les commandes supposent un [environnement prêt](../README.md), les modèles en cache et OpenGL utilisable hors écran. Elles partent de la racine du dépôt. `--no-sync` conserve l’environnement existant. Ne pas démarrer `sim` en parallèle, chaque essai crée son propre moteur.

```sh
git rev-parse HEAD
git status --short
uv run --no-sync robobench doctor
uv run --no-sync robobench missions
uv run --no-sync pytest -q -rs tests/test_providers.py tests/test_mcp_mujoco.py
```

Noter le commit réellement exécuté, toute modification locale, le matériel et le pilote, les versions du moteur, du client et du modèle, le budget et la date. Les tests de connecteurs emploient des réponses HTTP fabriquées. Le test MCP emploie un client scripté sur MuJoCo et peut être ignoré en l’absence des modèles. Aucun de ces tests ne mesure Mistral.

## Choisir un modèle

Au 19 décembre 2026, les fiches Mistral ci-dessous indiquent un encodeur visuel et les appels de fonctions. Commencer par Large 4 pour disposer d’une version en disponibilité générale. Étudier Flash et Nano dans des séries séparées, en contrôlant leur disponibilité au moment de la mesure.

| Profil [TOML](../config/models.toml) | Identifiant API et fiche | Statut |
| --- | --- | --- |
| `mistral` | [mistral-large-4-0](https://docs.mistral.ai/models/mistral-large-4-0) | Disponibilité générale |
| `flash` | [mistral-5-flash](https://docs.mistral.ai/models/mistral-5-flash) | Préversion publique |
| `nano` | [mistral-5-nano](https://docs.mistral.ai/models/mistral-5-nano) | Préversion publique |

Pour la boucle commune, seul le superviseur a besoin de `MISTRAL_API_KEY` dans son environnement. Ne jamais coller sa valeur dans le dépôt, le terminal, une conversation ou une trace. Sur un compte déjà habilité, la commande suivante effectue un [GET de métadonnées](https://docs.mistral.ai/api/endpoint/models) sans génération.

```sh
uv run --no-sync python -m robobench.providers mistral
```

Relever `resolved` et vérifier `completion_chat`, `vision` et `function_calling` sous `capabilities`. Si l’identifiant diffère, si un champ manque ou si l’accès est refusé, clarifier la version et les droits avant la série. Ce GET ne garantit ni le quota ni la compatibilité simultanée des images et des outils. Les [formats du connecteur](../src/robobench/providers/formats.py) utilisent Chat Completions, des [PNG en base64](https://docs.mistral.ai/inference/conversations/vision) et les [appels de fonctions](https://docs.mistral.ai/inference/conversations/function-calling). Une image issue d’un outil arrive dans un message utilisateur après la réponse de l’outil.

## Autoriser le budget avant toute inférence

Faire approuver le fournisseur, le modèle, la transmission des consignes, images et observations, les essais de qualification, les reprises et la dépense maximale. Vérifier les [tarifs](https://docs.mistral.ai/inference/pricing) et les moyens de couper la consommation côté fournisseur ou client. **Un plafond de requêtes ne plafonne pas la facture.** Les profils fournis laissent le coût inconnu. Ne pas interpréter `null` comme un coût nul. Les instructions ci-dessous ne valent aucune autorisation.

## Série API avec la boucle commune

Après autorisation, qualifier d’abord la chaîne dans un dossier distinct. Exemple limité à quatre tentatives supplémentaires.

```sh
uv run --no-sync robobench bench --engine mujoco --profiles mistral --missions 2 --seed 42 --level C --repeat 1 --max-requests 4 --allow-remote --runs runs/mistral-test
```

Inspecter `events.jsonl`, `result.json` et, en cas de problème moteur, `engine.log`. Vérifier une observation PNG, les arguments du modèle et la soumission par `finish`. Si le modèle répond immédiatement, cette qualification ne vérifie pas une nouvelle image demandée par outil. Ne pas modifier le protocole de campagne pour forcer une réussite.

L’exemple PowerShell suivant réserve **162 requêtes par essai**, soit un plafond brut de **1 620 tentatives** pour dix missions avec un profil, hors qualification. Ce plafond proposé couvre jusqu’à 160 actions et laisse de la place aux reprises. Retenir la même limite préalablement approuvée pour toute la série et tous les profils comparés. L’observation initiale consomme une action. Le modèle doit demander un seul outil par tour, y compris pour `finish`. En fin de budget d’actions, une dernière soumission reste possible si le temps et les requêtes le permettent. Le contexte contient la mission, l’image initiale et au plus huit tours antérieurs. La limite de sortie par défaut est de 4 096 jetons par réponse.

```powershell
$profil = "mistral"
$revision = git rev-parse HEAD
$jour = Get-Date -Format yyyy-MM-dd
$serie = "runs/$profil-api-c42-v1"
if (Test-Path -LiteralPath $serie) { throw "Choisir un nouveau répertoire de campagne" }
$limite = 162  # Exemple uniquement, à remplacer par le plafond autorisé
foreach ($mission in 1..10) {
    $dossier = uv run --no-sync robobench bench --engine mujoco --profiles $profil --missions $mission --seed 42 --level C --repeat 1 --max-requests $limite --allow-remote --runs $serie
    if ($LASTEXITCODE -ne 0) { throw "Exécution interrompue en mission $mission" }
    $resultat = Get-Content -Raw -LiteralPath (Join-Path $dossier "result.json") -ErrorAction Stop | ConvertFrom-Json
    $resultat | Select-Object mission, status, requests, success
    if ($null -eq $resultat.success) { throw "Examiner la mission $mission avant de poursuivre" }
}
```

La boucle compte chaque tentative, y compris les reprises après erreur transitoire. Un incident réseau peut laisser la consommation inconnue. Après interruption, conserver l’essai, vérifier les frais et les missions déjà effectuées avant toute reprise autorisée. Pour répéter **la même graine**, employer un dossier neuf et conserver `--repeat 1`. Une valeur de 2 évalue les graines 42 et 43. Pour changer de profil, remplacer aussi son nom dans la vérification d’accès et la qualification.

## Série MCP native avec Vibe Code

Le [serveur instrumenté](agents.md#essai-natif-instrumenté) gère une seule mission par processus. La commande `mcp` seule expose un robot de développement. Les valeurs `--agent`, `--provider` et `--model` de `native` décrivent le client choisi par l’opérateur. **Elles ne sélectionnent aucun modèle et ne limitent aucune dépense.** Vérifier au préalable le modèle actif dans le client, le quota, les éventuels modèles auxiliaires, les reprises et le transfert des images.

Voici un exemple de [configuration stdio Vibe](https://docs.mistral.ai/vibe/code/cli/mcp-servers) pour la mission 1, à adapter dans un profil de test séparé. Remplacer les chemins absolus, le modèle et les libellés selon l’exécution réelle. Le filtre `enabled_tools` est à la racine du TOML.

```toml
enabled_tools = ["robobench_*"]

[[mcp_servers]]
name = "robobench"
transport = "stdio"
command = "uv"
args = [
  "--directory", "C:/chemin/robobench", "run", "--no-sync", "robobench", "native",
  "--engine", "mujoco", "--runs", "C:/chemin/robobench/runs/mistral-vibe-c42-v1",
  "--agent", "vibe-code", "--provider", "mistral", "--model", "mistral-large-4-0",
  "--mission", "1", "--seed", "42", "--level", "C"
]
startup_timeout_sec = 60
tool_timeout_sec = 660
```

Selon la [référence de configuration Vibe](https://docs.mistral.ai/vibe/code/cli/configuration-reference), le backend `mistral` transmet les images d’outils. Une route générique compatible doit accepter ces images et activer `tool_result_images`. Vérifier que le modèle voit le PNG et qu’aucun modèle tiers ne le décrit à sa place. Noter toute compression du contexte ou substitution d’images.

1. Qualifier la configuration dans un répertoire de développement séparé. Avec une identité système commune, ce lancement local reste un essai de développement. Pour l’isolement, séparer le client du superviseur par un relais stdio contrôlé. Retirer au client tout accès au dépôt, aux résultats, aux traces, aux autres outils et aux instructions de reprise.
2. Pour chaque mission de **1 à 10**, changer uniquement le numéro après `--mission`, démarrer un serveur neuf et ouvrir une conversation vide. Vérifier que seuls les outils RoboBench sont accessibles. Conserver la graine 42 et le niveau C hors du dialogue.
3. Utiliser uniquement la consigne « Appelle robobench_begin une fois, suis la mission reçue et termine avec robobench_finish. Utilise seulement les outils RoboBench. » L’appel initial fournit la mission et l’image du mât. La soumission confirme la réception de la réponse. Le juge statue en privé.
4. Fermer proprement le client et contrôler la présence de `result.json` avant de changer de mission. Les jetons et coûts restent inconnus dans la trace native standard. Consigner séparément toute télémétrie fiable du client.

## Générer les rapports hors ligne

Ces commandes relisent les essais existants du dossier indiqué. Chaque sous-dossier direct doit contenir un `result.json` pour figurer dans le rapport. Adapter les noms aux campagnes réellement effectuées.

```sh
uv run --no-sync robobench report --runs runs/mistral-api-c42-v1 --out reports/mistral-api-c42-v1
uv run --no-sync robobench report --runs runs/mistral-vibe-c42-v1 --out reports/mistral-vibe-c42-v1
```

Lire `comparison.json`, `comparison.csv` ou `comparison.html`. Contrôler les dix numéros de mission, la graine, les colonnes `runs` et `scored` et les motifs des essais sans verdict. Les règles de score et d’archivage sont dans [scores.md](scores.md).

Pour la série API, reprendre les variables PowerShell relevées avant le premier essai. Utiliser un dossier neuf pour chaque campagne. En cas de reprise dans une autre session, restaurer les valeurs d’origine.

```powershell
$fiche = "experiments/$jour-$profil-api-c42-v1"
uv run --no-sync robobench archive --date $jour --revision $revision --runs $serie --seeds 42 --repeat 1 --out $fiche
if ($LASTEXITCODE -ne 0) { throw "Vérifier la série avant de poursuivre" }
uv run --no-sync robobench scores --input "$fiche/trials.json" --out $fiche --check
```

Pour Vibe, utiliser les dates, révisions et dossiers de cette campagne distincte. Vérifier les fichiers, ajouter les conclusions et les limites au [registre](../experiments/) et garder les traces privées hors dépôt. Les commandes ci-dessus ne publient aucun fichier.
