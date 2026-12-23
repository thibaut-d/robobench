# Maturité et prochaines étapes · 22 décembre 2026

Le [parcours v5.1-dev](parcours-souple.md) insère trois exercices de préhension
avant le convoyeur. Ce document de conception conserve la numérotation
initiale des pilotes v5-dev. Les missions 30 et 31
rejoindront le parcours standard en v5 après qualification. Leurs seuils
et leurs budgets restent à valider.

## Ce que l’on peut conclure

Le banc MuJoCo est prêt à être présenté et à accueillir un pilote encadré
après gel du protocole. Le [journal](suivi.md) recense 370 tests distincts
réussis, trois tests PhysX ignorés, 14 parcours v4.2 reproduits et trois
parcours modifiés validés en v4.3. Ce sont des contrôles du logiciel et de
la physique. Il reste à qualifier le parcours complet sous une même version
et à constituer des séries comparables de modèles.

Le [registre](../experiments/) contient des résultats historiques. Par
exemple, sur les quatre missions du premier pilote Astra v3, la relecture
v3.1 donne 89,75/100 de moyenne et aucune réussite stricte. La note graduée
permet de voir le travail accompli, le verdict strict indique si le contrat
est rempli. Conserver les deux côte à côte et identifier les notations
rétrospectives.

Un passage sur la graine 42 décrit une performance observée. Il ne permet
pas de mesurer la variabilité d’un modèle ni sa généralisation. Les scènes
fixes facilitent la comparaison et les vidéos publiques permettent de
comprendre les résultats. Pour éviter les indices accidentels, démarrer
chaque essai dans une session vierge avec les seuls outils du benchmark,
sans historique de développement, dépôt, solutions ou traces privées.
Documenter les accès réellement disponibles. Les [variantes](v42.md)
restent facultatives et différées.

## Du README aux vidéos

Générer une prévisualisation statique depuis le catalogue et les archives
vérifiées. Le lecteur doit pouvoir partir d’une mission ou d’un modèle.

| Entrée | Contenu à afficher |
|---|---|
| Scènes | Une carte par mission avec vignette, objectif et capacité visée. Sur la fiche, ajouter consigne, critères publics, budgets, film de référence et liens vers les essais de la même version. Identifier le contrôleur qui connaît la scène. |
| Comparatif | Une ligne par configuration. Indiquer modèle exact, effort, orchestrateur, assistance, version, graine, couverture, succès stricts, note et radar. Montrer les résultats partiels dans un encart séparé. Pour la v4.3, exiger 29 verdicts exploitables pour la note et le radar. |
| Modèle et effort | Une page par couple, avec sections distinctes par série. Pour chaque tentative, inclure verdict, note, motif d’échec, incidents, actions, temps réel et simulé, tokens, coût et film. Afficher les données manquantes comme indisponibles. |

Une comparaison de modèles doit garder la même boucle, les mêmes outils,
budgets et conditions. Un agent commercial avec sa propre orchestration
constitue une catégorie distincte. Ne pas déduire le niveau de réflexion
d’un nom de dossier. Conserver l’identifiant déclaré de la configuration.

### Diffusion et volume

Relevé local en Mo décimaux, avant tout nouvel encodage.

| Ensemble | MP4 | Volume |
|---|---:|---:|
| Revue des références v3.2 | 29 | 692 Mo |
| Références v4 des cinq postes | 5 | 419 Mo |
| Essais Astra v4 des cinq postes | 5 | 674 Mo |

Les dix derniers fichiers dépassent ensemble 1 Go. Les copies mobiles 720p
déjà disponibles pour les cinq essais Astra occupent 114 Mo au total.
Vérifier la lisibilité des deux petites vues avant de retenir ce format.
[GitHub Pages](https://docs.github.com/fr/pages/getting-started-with-github-pages/github-pages-limits)
limite le site publié à 1 Go avec une limite souple de trafic de 100 Go
par mois. Y servir le HTML, les miniatures, les radars et les données
publiques légères. Conserver les originaux et traces privés hors Git.

Pour la lecture mobile, tester un hébergeur vidéo externe avec lecteur
intégré sur demande. Prévoir un lien direct de secours. Les
[GitHub Releases](https://docs.github.com/fr/repositories/releasing-projects-on-github/about-releases)
peuvent distribuer les MP4 validés en téléchargement, à raison de moins
de 2 Gio par fichier et de 1 000 fichiers au maximum par publication.
Vérifier sur téléphone le démarrage, le plein écran et la navigation temporelle.
Ne créer ni compte ni publication sans accord.

Relier chaque média à une version, une empreinte de scène, une référence
ou un essai précis et au condensat du fichier. Garder les trois vues
synchronisées à ×3. Distinguer une relecture des poses enregistrées d’une
nouvelle exécution. Ne jamais substituer une réussite de référence au film
d’un échec. Rendre explicite toute absence de trace, coupure ou accélération.
Le film actuel du visiteur v4.3 est un extrait. Vérifier les droits sur les
rendus et les données exposées avant diffusion.

## 30 · Désherber deux rangs de laitues

> Désherbe les deux rangs de laitues jusqu’au bout de la planche. Arrache les
> mauvaises herbes avec leur racine et dépose-les dans le panier embarqué.
> Préserve les laitues et garde les roues dans l’allée.

L’[Université de Liège](https://popups.uliege.be/1780-4507/index.php?id=21958)
décrit des robots maraîchers qui retirent les adventices une à une avec
des pinces mécaniques. Réutiliser le [champ de la mission 20](v4.md),
une fois les mottes plantées. Prolonger la planche pour imposer plusieurs
arrêts du châssis. Réemployer la cagette vide comme panier.

- Essayer six adventices réparties sur trois zones, dont certaines proches
  des laitues et une partiellement cachée. Ne pas annoncer leur nombre.
  Fournir des différences de forme observables. Vérifier pour chaque cible
  une vue accessible et une trajectoire sans contact dommageable.
- Modéliser une résistance à l’extraction au niveau de la racine. La pince
  transmet l’effort par contact. Vérifier l’extraction complète et la dépose
  durable par identité. Une tige couchée ou cassée ne suffit pas.
- Les feuilles actuelles sont décoratives. Ajouter des volumes physiques
  simples pour protéger les cœurs et les tiges. Distinguer frôlement,
  écrasement et déplacement de motte par des tests étalons. Documenter les
  approximations du sol et des plantes.
- Mesurer les fractions extraites et collectées, les plants endommagés,
  les incursions de roues et la distance parcourue. Exiger pour la réussite
  toutes les adventices collectées et aucune culture endommagée. Ne donner
  aucun bonus de vitesse à une exécution qui sacrifie des plants.

## 31 · Trier sur une ligne de collecte sélective

### Contexte français

L’[ADEME](https://quefairedemesdechets.ademe.fr/reduction-des-dechets/tri-poubelle-jaune/)
indique que les emballages hors verre et les papiers vont au tri. Les
consignes locales précisent les contenants. Un jouet ou un ustensile en
métal ne devient pas un emballage du fait de sa matière. Les
[appareils électriques](https://quefairedemesdechets.ademe.fr/categories/equipements-electriques-electroniques-deee/)
et les [piles](https://quefairedemesdechets.ademe.fr/categories/piles-petites-batteries/)
ont leurs filières. Un pot de yaourt peut être en
[polystyrène](https://www.citeo.com/le-mag/recyclage-des-pots-de-yaourt-et-autres-emballages-en-polystyrene-ou-en-est-on/).
Sa forme ne justifie donc pas de le classer en PET.

Le [projet du SITTOMAT](https://centredetri.sittomat.fr/les-atouts-du-projet/)
prévoit notamment le retrait robotisé des indésirables sur tapis.
Le poste proposé simplifie une ligne industrielle. Ses bacs représentent
des destinations internes, sans prétendre reproduire une nomenclature
nationale ni déterminer la recyclabilité de chaque objet.

### Proposition de consigne

Cette consigne de travail pourra être affinée jusqu’au gel de la v5.
La même version sera ensuite fournie à chaque modèle.

> Trie tout le lot. La pureté des bacs est prioritaire. Récupère le plus
> possible d’objets conformes sans mélanger les matières.
>
> - **PET** — Bouteilles et flacons marqués PET ou 01 uniquement.
> - **Autres plastiques** — Autres emballages plastiques dont tu peux
>   identifier la matière, y compris les pots marqués PS ou PP.
> - **Métaux** — Emballages métalliques, y compris canettes et couvercles.
> - **Papiers et cartons** — Papiers et emballages en carton.
>
> Vérifie les marquages plastiques avec la caméra du poignet si nécessaire.
> Laisse les jouets, les pièces métalliques hors emballage et les objets
> douteux rejoindre le contrôle en bout de ligne.
>
> Tu peux ralentir ou arrêter le tapis pour inspecter ou saisir un objet.
> Relance-le ensuite. Un espace vide entre deux objets ne marque pas la fin
> du lot. Le poste termine automatiquement le cycle après le dernier objet.

- Commencer avec un lot fixe d’environ 16 objets. Mélanger bouteilles PET,
  pots PS ou PP, canettes, couvercles, boîtes et cartons écrasés avec un
  jouet, une pièce métallique hors emballage et un objet composite inconnu.
  Réserver les appareils et batteries à un protocole de sécurité spécifique.
- Rendre les marquages pertinents lisibles au poignet. Si deux matières
  restent indiscernables, accepter la sortie de contrôle. Interdire toute
  transmission de l’identité privée au modèle. Tester des rebords et des
  prises latérales pour les objets plats avec la 2F-85.
- Garder la base fixe. Commander une vitesse bornée avec arrêt et reprise.
  Le tapis entraîne les objets par friction avec accélération progressive.
  Valider l’arrêt avec un objet roulant, la prise en mouvement et la reprise.
  Pour comparer le raisonnement indépendamment de la latence réseau, tester
  une horloge simulée commune aux deux modes pendant les actions et une
  attente explicite. Mesurer aussi la durée réelle et documenter ce choix.
- Déclencher la fin seulement quand l’alimentation est terminée, le tapis
  vide, la pince libre et le dernier objet stabilisé. Une chute reste une
  perte. Un bourrage ou un arrêt indéfini consomme le budget. Un arrêt
  de sécurité conserve la priorité sur la commande du convoyeur.

### Mesures proposées

Calculer par nombre d’objets distincts, sur leur destination finale stable.

| Mesure | Définition |
|---|---|
| Pureté d’un bac | Objets conformes dans le bac divisés par tous les objets reçus dans ce bac. Bac vide, valeur indisponible. |
| Récupération d’un flux | Cibles du flux dans le bon bac divisées par les cibles présentées du flux. Flux absent, valeur indisponible. |
| Pertes | Cibles parties au contrôle, tombées, restées en ligne ou dans le mauvais bac, ventilées par destination. |
| Débit utile | Objets correctement récupérés par minute simulée, pauses incluses. Rapporter séparément le temps réel. |

Proposer une réussite stricte si toutes les cibles sont récupérées, tous
les indésirables arrivent au contrôle et aucun bac n’est contaminé. Tester
les points partiels sur des cas extrêmes avant de fixer les pénalités.
Tout laisser passer donne zéro récupération. Tout jeter dans un seul bac
doit révéler la contamination. Le débit ne doit pas masquer ces erreurs.
