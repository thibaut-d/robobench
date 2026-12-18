# Connecter un modèle au banc d'essai

Le mode expérimental compare des **modèles appelés par API** avec la même boucle Python. Les clients MCP, par exemple Claude Code et Codex, choisissent eux-mêmes leur contexte et leurs stratégies. Conserver leurs résultats dans une série distincte.

## Choisir un profil

Les fiches officielles ci-dessous ont été consultées le 18 décembre 2026. Elles décrivent des modèles capables de traiter des images et d'appeler des fonctions. Les identifiants sont ceux des API. Les droits, quotas, tarifs et versions résolues dépendent du compte. Aucun accès à un compte fournisseur ni aucune génération distante n'ont servi à établir cette liste.

| Profil dans [models.toml](../config/models.toml) | Identifiant et source | Interface | Variable de clé |
| --- | --- | --- | --- |
| `astra` | [gpt-6.3-astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra) | Responses | `OPENAI_API_KEY` |
| `astra62` | [gpt-6.2-astra](https://developers.openai.com/api/docs/models/gpt-6.2-astra) | Responses | `OPENAI_API_KEY` |
| `sol` | [gpt-6.2-sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) | Responses | `OPENAI_API_KEY` |
| `claude` | [claude-sonnet-5-5](https://platform.claude.com/docs/en/models/overview) | Messages | `ANTHROPIC_API_KEY` |
| `gemini` | [gemini-3.8-flash](https://aistudio.google.com/docs/models/gemini-3.8-flash) | generateContent | `GEMINI_API_KEY` |
| `mistral` | [mistral-large-4-0](https://docs.mistral.ai/models/mistral-large-4-0) | Chat Completions | `MISTRAL_API_KEY` |
| `flash` | [mistral-5-flash](https://docs.mistral.ai/models/mistral-5-flash) en préversion publique | Chat Completions | `MISTRAL_API_KEY` |
| `nano` | [mistral-5-nano](https://docs.mistral.ai/models/mistral-5-nano) en préversion publique | Chat Completions | `MISTRAL_API_KEY` |
| `local` | `local-vision`, alias défini par l'opérateur | Chat Completions | aucune |
| `qwen` | [Qwen3.5-0.8B-Q4_K_M et projecteur visuel](mujoco.md#premiers-essais-avec-un-modèle-local) | llama.cpp, Chat Completions | aucune |

Pour comparer Astra et Sol **de la même génération**, sélectionner `astra62` et `sol`. L'abonnement ChatGPT et la facturation API sont gérés séparément, comme le précise le [guide de démarrage OpenAI](https://developers.openai.com/api/docs/quickstart). Pour Mistral, contrôler les capacités du compte avant de retenir un modèle en préversion.

## Vérifier l'accès sans lancer d'inférence

Depuis la racine du dépôt, injecter les clés nécessaires dans l'environnement du **seul processus client**. Ne jamais placer une clé dans le TOML, une URL, une trace ou une ligne de commande. Vérifier la destination avant d'utiliser un profil tiers. Le connecteur enverra la clé désignée à cette adresse.

```sh
uv run python -m robobench.providers local
uv run python -m robobench.providers sol
```

Chaque commande envoie un GET au serveur choisi. Le résultat indique le nom résolu et, si disponibles, les capacités déclarées et les méthodes. Une valeur `null` signifie que la réponse ne les indique pas. Les serveurs compatibles Chat Completions doivent inclure le modèle dans la réponse à `/models`. Les autres profils interrogent une fiche individuelle, par exemple [OpenAI](https://developers.openai.com/api/reference/resources/models/methods/retrieve/) ou [Anthropic](https://platform.claude.com/docs/en/api/http/models/retrieve). La visibilité dans le catalogue ne garantit ni le quota ni le traitement conjoint des images et des appels d'outils.

Une fois le budget autorisé, valider sur une tâche courte que le modèle reçoit le PNG, demande `observe`, récupère l'image de retour et termine. Archiver l'identifiant résolu avec les métadonnées de campagne. Toute inférence distante transmet la mission, les observations et l'historique au fournisseur.

## Serveur local et profils supplémentaires

Avec vLLM, choisir un modèle compatible vision et outils et vérifier le gabarit de conversation. Selon la [documentation des appels d'outils](https://docs.vllm.ai/en/latest/features/tool_calling/), le parseur dépend du modèle. Adapter cette commande sur la machine d'inférence.

```sh
vllm serve "$MODELE" --host 127.0.0.1 --port 8000 --served-model-name local-vision --enable-auto-tool-choice --tool-call-parser "$PARSEUR"
```

La qualification locale vérifie uniquement une adresse de bouclage littérale et l'absence de clé. Un relais local peut lui-même contacter une API distante. Vérifier qu'il s'agit bien d'un moteur local avant la campagne. HTTP est réservé à `127.0.0.1` et `[::1]` sans clé. Le client désactive les redirections et les proxys d'environnement.

Pour ajouter une API compatible OpenAI, copier un profil dans un fichier TOML de confiance. Exemple à adapter avant utilisation.

```toml
[autre]
provider = "compatible"
protocol = "chat"
model = "identifiant-publie"
base_url = "https://example.invalid/v1"
key_env = "COMPATIBLE_API_KEY"
max_tokens = 4096
stream = true
```

Les protocoles possibles sont `responses`, `messages`, `gemini` et `chat`. Le profil `provider = "mistral"` adapte le format des images pour Chat Completions. Un serveur compatible doit accepter `max_tokens` et les outils. En flux, il doit aussi accepter `stream_options.include_usage` pour le profil générique. Pour vérifier ce fichier, exécuter `uv run python -m robobench.providers autre --config chemin/vers/profils.toml`.

## Fonctionnement et limites de mesure

- `load(path, name).complete(messages, tools)` fait une seule requête. Chaque message porte le rôle et le texte, avec une image PNG en base64 facultative. Les résultats d'outils sont associés à leur identifiant. Chat Completions reçoit l'image dans un message utilisateur après les réponses aux outils.
- Reporter `Reply.replay` dans le message assistant suivant **en mémoire uniquement**. Cela préserve les blocs signés de Gemini et Claude ainsi que les [éléments chiffrés de Responses](https://developers.openai.com/api/docs/guides/reasoning), avec `store=false`. Si le contexte doit être réduit, retirer des tours complets. Une modification du préfixe peut changer l'efficacité du raisonnement et du cache.
- Les limites de sortie sont configurables par profil, avec 4 096 jetons par défaut. Les paramètres d'échantillonnage restent ceux du fournisseur. Le plafond de sortie peut également inclure du raisonnement selon le modèle.
- Pour afficher le texte au fil de l'eau, passer `on_text=print` à `complete`. Les fragments d'arguments d'outils sont assemblés avant toute action. Le connecteur rejette les générations tronquées ou invalides. Les spécifications de [Claude](https://platform.claude.com/docs/en/build-with-claude/streaming) et [Gemini](https://aistudio.google.com/api-reference/generate-content) détaillent leurs formats de flux.
- Les erreurs HTTP, les délais et les formats invalides lèvent `ProviderError`. La boucle décide des reprises à partir de `retryable` et de `retry_after` en secondes, si fourni sous forme entière. Après une coupure, la requête d'origine peut avoir été facturée. Le délai réseau s'applique par opération de lecture. Le client vérifie aussi le délai écoulé à chaque ligne de flux et avant d'accepter le résultat.
- Les comptes de jetons proviennent de la réponse. Pour Gemini, le total en sortie additionne les jetons de réponse et de réflexion déclarés. Le coût reste inconnu par défaut. Pour un tarif linéaire vérifié, définir `input_usd_per_million` et `output_usd_per_million` dans le profil. Le résultat est une estimation au tarif fourni. Si le contrat inclut un cache différencié, des paliers, des frais par image ou d'autres remises, laisser ces valeurs absentes et consulter la facture. Une réponse manquante ou rejetée peut laisser des coûts et des jetons non comptabilisés.

Les tests `uv run pytest -q tests/test_providers.py` utilisent des réponses HTTP synthétiques et vérifient les formats, les flux, les limites et les erreurs. Ils ne mesurent aucune performance de modèle. L'interopérabilité réelle, y compris les signatures, les flux de chaque version et les gabarits locaux, reste à tester sur les déploiements choisis.
