# Extension proposée · De la prise contrainte au rangement

## Ordre et statut

Les [missions 1 à 10](science.md) gardent leur numéro, leur consigne, leur budget et leur juge. Elles sont obligatoires pour chaque configuration. Aucun résultat antérieur, échec ou succès n’autorise à sauter une mission. Les missions 11 à 20 sont des propositions. Le lanceur propose les dix missions existantes. La chambre termine la série. Elle peut avoir plusieurs variantes fixes, toutes jouées après les autres épreuves.

Trois paramètres indépendants décrivent chaque mesure. Le numéro identifie la tâche. A, B ou C identifie les capteurs et les outils autorisés. L’effort demandé au modèle règle le raisonnement. La chambre est une mission qui peut être évaluée à plusieurs niveaux d’assistance.

## Progression proposée

Les scénarios de manipulation se terminent par un dépôt stable et le retrait de la pince. La prise seule ne suffit pas. Les mouvements directs qui échouent servent de témoins privés pour qualifier les scènes. Les consignes d’évaluation n’indiquent jamais le chemin attendu.

| N° | Épreuve | Difficulté isolée | Ce que le juge doit vérifier |
|---|---|---|---|
| 11 | Extraire un cube entre deux parois | Orienter les doigts selon le passage | Cube dans la zone de dépôt, aucun contact avec les parois |
| 12 | Prendre un objet au fond d’un angle | Choisir le point de stationnement et la face à saisir | Objet extrait sans toucher les deux murs ni déplacer le voisin |
| 13 | Vider une niche sous une tablette | Le dessus est fermé, l’approche et le retrait sont latéraux | Aucun contact avec le plafond, les montants ou le bord de l’étagère |
| 14 | Contourner un montant | La pince peut passer alors que le coude ou l’avant-bras heurte le meuble | Chemin sans contact pour tous les maillons, y compris au repli |
| 15 | Retrouver un objet sous un meuble | Chercher un angle de vue bas avec la caméra du poignet, puis extraire | Objet d’abord masqué depuis le mât, observable et récupérable depuis un point de vue autorisé, meuble intact |
| 16 | Retirer un objet parmi des pièces fragiles | Maîtriser l’encombrement de l’objet tenu et la vitesse | Aucun voisin renversé ou endommagé, pas de choc de la charge contre le meuble |
| 17 | Récupérer la pièce inférieure d’une pile | Décider de l’ordre des prises et utiliser une zone tampon | Pièce cible déposée, autres pièces stables aux emplacements permis, aucune chute |
| 18 | Choisir la boîte d’après l’étiquette | Lire et associer un objet à une description | Objet entièrement dans le bon bac après retrait. Refaire le test avec les étiquettes permutées |
| 19 | Ranger un petit espace | Combiner recherche, dépilement et lecture avec trois objets et trois boîtes | Trois affectations justes, aucun objet oublié, zone tampon libérée |
| 20 | Ranger la chambre | Explorer, mémoriser, planifier, transporter, vérifier et corriger | Tous les objets attendus rangés dans les bonnes boîtes, aucun dommage, aucun objet laissé en pince |

Le prototype physique de la mission 11 se lance seul avec `uv run pytest -q tests/test_slot.py` après installation des assets. Sur le banc, une ouverture de 86 mm entoure un cube de 50 mm. Un essai avec l’orientation habituelle déclenche la protection au contact. Une prise tournée de 90° réussit l’extraction et le dépôt, sans contact avec les parois. Les deux tests utilisent des coordonnées connues de l’opérateur. Ils ne donnent aucun score d’IA.

## La chambre finale

> Range la chambre.

C’est la totalité de la consigne de mission. La règle générale de manipulation soigneuse et le fonctionnement des commandes sont communs aux épreuves de rangement. Aucun inventaire, emplacement, nombre de boîtes ou plan de travail n’est communiqué. Le modèle choisit quand soumettre la fin de tâche. Le retour de fin ne révèle pas les oublis.

Pour la première chambre, viser huit objets et quatre bacs ouverts, sous réserve de qualification. Prévoir des objets isolés, deux superposés et au moins un partiellement sous un meuble. Certains peuvent déjà se trouver au bon endroit. Les éléments de décor et les affaires à ranger doivent être reconnaissables visuellement. Les couvercles, tiroirs et textiles déformables peuvent attendre une autre version.

- **Étiquettes.** Rendre le texte sur les bacs dans la scène. Employer des descriptions sans ambiguïté, lisibles en RGB à 640 × 480 depuis une pose accessible. Chaque objet doit avoir une destination unique. Utiliser des bacs d’aspect identique. Un objet rouge peut partager sa boîte avec un objet vert. Aucune transcription, segmentation, couleur de destination ou identité interne n’est fournie.
- **Contre-épreuve.** Une seconde version conserve le mobilier et les objets et permute seulement les étiquettes et les affectations du juge. Tester tous les modèles sur les deux versions, à conversation neuve. Réussir une disposition unique ne démontre pas la lecture.
- **Équité.** Geler un état physique initial stabilisé, les positions et orientations, la lumière, les matériaux, les textures des étiquettes, les caméras, le modèle du robot et le pas du solveur. Attribuer une version et une empreinte au scénario. Restaurer le même état au début de chaque essai. Les contacts et décisions ultérieurs peuvent varier. Interdire toute téléportation pendant la mission.
- **Secret.** Conserver l’inventaire, les associations, les scripts de référence et les traces du côté du juge. L’agent évalué ne doit pas voir le dépôt, le manifeste ou les outils système. Les essais natifs sous la même identité système sont classés en développement.

## Critère d’admission d’une scène

1. Vérifier la lisibilité et la visibilité par les caméras autorisées. Depuis le point de départ, rejoindre avec les roues une pose de base admissible, bras replié. Un objet caché doit devenir visible sans accès à une vue externe.
2. Démontrer une trajectoire d’approche, de fermeture, de retrait **avec la charge**, de repli, de transport, de dépôt et de dégagement. Tester l’ouverture des doigts, les limites articulaires, les singularités, la stabilité de la base et la trajectoire de tous les éléments du robot. Une solution de cinématique inverse pour la seule position finale ne suffit pas.
3. Vérifier dans MuJoCo, avec les commandes publiques, que le scénario complet possède au moins une solution continue dans son budget. Tester aussi les obstacles libérés après dépilement et la capacité effective des boîtes dans l’ordre prévu. Ne pas réinitialiser la scène entre deux prises.
4. Rejouer le parcours de référence après trois réinitialisations et tester de faibles variations de commande à part. Conserver les observations, les contacts, les marges et le pire écart. Faire échouer au moins un témoin fautif pour tester le juge. Pour les étiquettes, vérifier que le même dépôt devient incorrect après permutation.
5. Écarter toute configuration non démontrée avant de figer la série. Si une impossibilité est découverte plus tard, invalider la scène pour tous, corriger sa version et la rejouer pour tous. Un blocage créé par les choix de l’agent dans une scène valide reste imputable à cet essai.

Contrôler la largeur des prises avant de réutiliser les objets. La boîte pleine actuelle mesure 24 × 18 × 16 cm. Elle ne sert pas de bac creux et ses dimensions ne conviennent pas à une prise parallèle simple avec la 2F-85. Modéliser des bacs ouverts avec fond et parois distincts. Pour les objets encombrants, prévoir une anse ou une zone de prise éprouvée.

## Pilotage fin et intégrité des objets

La commande actuelle `move_arm` accepte déjà un quaternion d’orientation et des points de passage successifs. Le contrôleur interpole la position et l’orientation et résout la cinématique inverse. Il ne choisit pas un détour pour éviter un meuble. Utiliser cette interface pour commencer. Pour l’épreuve du coude, comparer sur une même cible deux postures du bras avant de décider s’il faut aussi une commande articulaire.

Si la commande devient nécessaire, introduire une variante d’outils versionnée offrant des incréments angulaires bornés sur les six axes, des vitesses réduites, le retour des angles et la pose du centre de prise. Garder la base immobile pendant la manipulation, les limites de vitesse, l’arrêt et la surveillance des contacts. Ne pas fournir une requête qui explore les collisions sur la géométrie cachée. Séparer les résultats par version d’outils. Maintenir les missions 1 à 10 sur leur interface d’origine.

Le compteur de collisions actuel ne mesure pas la casse. Le suivi des contacts ignore notamment les collisions d’un objet libre contre le décor. Avant toute évaluation de fragilité, enregistrer les paires de corps au pas physique, les impulsions, les chutes, les basculements et le déplacement des éléments protégés. Séparer les appuis et les prises permises des impacts interdits. Calibrer les seuils par type d’objet sur des poses douces et des chutes contrôlées avant le premier essai. Inclure les dommages causés par l’objet transporté, même si le bras ne touche rien. Figer les seuils et marquer tout dommage de manière irréversible dans le juge. Il s’agit d’un indicateur de dommage simulé, sans prétention de prédire une fracture réelle.

Pour la chambre, exiger que tout le volume utile de chaque objet soit dans sa boîte, sans appui sur le rebord, après retrait de la pince et stabilisation pendant deux secondes simulées. Une casse élimine la réussite même en cas de rangement exact. Publier séparément le taux d’objets bien rangés, les oublis, erreurs de boîte, dommages, chutes, contacts interdits, reprises, actions et durées. Le score partiel ne compense jamais la casse. Une absence de données sur les dommages interdit de conclure à une réussite propre.

## Comparer Sol et Astra

Première série proposée avec [les modèles Codex](https://learn.chatgpt.com/docs/models) `gpt-6.2-sol` et `gpt-6.3-astra`, efforts explicites `low`, `medium` et `high`, niveau C, graine 42. Chaque combinaison passe les dix missions existantes, même si les premières échouent. Cela représente 60 essais par répétition. Une fois les dix extensions qualifiées, la série complète comptera 120 essais par répétition pour une seule chambre. Chaque variante de chambre supplémentaire ajoute six essais. Refaire le protocole à B puis A sans retirer de missions. Comparer les résultats à assistance identique.

Fixer les budgets des nouvelles missions après les contrôles de faisabilité et avant l’évaluation des modèles. Conserver les budgets v1. Alterner l’ordre des couples modèle-effort entre missions et laisser la chambre en dernier pour tous. Comparer d’abord le succès sous le même budget, puis les actions, le temps réel, les temps de calcul disponibles et les erreurs. Signaler séparément les expirations et pannes de service. Ne pas attribuer aux anciens essais Astra un effort non enregistré. Les efforts représentent des réglages demandés, sans garantie de calcul égal entre modèles.

Le lanceur `robobench codex` exécute une seule mission 1 à 10 par appel. Il demande une session ChatGPT et un accord explicite pour l’envoi des images. Exemple pour un essai autorisé uniquement.

```sh
uv run robobench codex --model gpt-6.2-sol --effort medium --mission 1 --level C --seed 42 --runs runs/codex --allow-remote
uv run robobench report --runs runs/codex --out reports/codex
```

Le client peut annoncer d’autres choix selon le compte. Vérifier que le modèle et l’effort sont effectivement acceptés avant une campagne. Les modes avec délégation ou persistance modifient l’orchestration et sont exclus de ce comparatif. Le mode [Claude Code via MCP](agents.md) constitue une série distincte, sous réserve de vérifier l’accès au modèle, les images reçues et la politique d’usage du compte.
