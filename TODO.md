# RoboBench · Priorités

## Feuille de route v5 · 34 missions

Voir l’[analyse de maturité et les critères de validation](docs/prochaines-etapes.md).
La v4.3 garde ses 29 missions. La v5 vise cinq ajouts au parcours
standard. Les variantes restent facultatives et différées.

### 1 · Construire le site statique et son générateur

- [ ] Inventorier les 29 références et les essais archivés par version, mission et empreinte. Distinguer film complet, extrait et média manquant. Ne pas renommer les films v3.2 ou v4 en v4.3.
- [x] Préparer localement trois entrées depuis le README vers un site statique compatible GitHub Pages. Le [guide](docs/site.md) décrit le catalogue, les résultats et les vidéos. Remplacer les liens vers le guide par les liens publics après validation.
- [x] Créer une fiche par mission avec visuel, situation, consigne, critères, budget et vidéo intégrale du contrôleur de référence en trois vues à ×3. Afficher le statut de qualification.
- [x] Générer le comparatif depuis les archives vérifiées. Séparer versions, assistance, orchestration, effort et conditions. Montrer couverture, succès stricts, note et radar. Garder les séries incomplètes hors classement.
- [ ] Créer une page par couple modèle et effort de raisonnement avec les séries séparées, chaque tentative, incidents, temps, coûts disponibles et toutes les vidéos à ×3, y compris les échecs.
- [ ] Garder les MP4 hors Git et du site publié. Tester sur mobile un lecteur externe et un lien de téléchargement par film. Vérifier droits, confidentialité, empreintes et liens avant toute publication autorisée.
- [x] Tester le site hors ligne sur des archives existantes, dont une série incomplète. Aucune campagne requise.
- [x] Prévisualiser les 29 fiches, les profils par modèle et effort et les 51 films locaux disponibles. Conserver les montages historiques sous leur version.
- [x] Publier la [galerie statique sur GitHub Pages](https://thibaut-d.github.io/robobench/) avec les résultats synthétiques et les 51 aperçus. Les MP4 et les traces restent hors de la branche publique.
- [x] Publier les 51 MP4 720p sur GitHub Releases. Vérifier leurs empreintes et la lecture mobile en émulation. Lier les 15 essais filmés directement aux résultats.
- [x] Illustrer la méthodologie avec une capture du mât, cinq points de mesure et un balayage LiDAR de la même scène.

### 2 · Compléter les références

- [x] Publier les [29 films intégraux v4.3](https://thibaut-d.github.io/robobench/#videos/references), dont le parcours intégral du visiteur. Vérifier les trois vues, les liens et la lecture en émulation mobile.
- [ ] Confirmer la lecture sur téléphone physique, notamment dans Safari.

### 3 · Désherbage sélectif

- [x] **[30 · Désherbage sélectif](docs/desherbage.md)** — prolonger les deux rangs de la 20, vérifier les trois arrêts, la traction et l’accès physique aux six adventices. Contrôler leur visibilité au poignet avant chaque prise.
- [x] Valider dans MuJoCo le parcours complet, la pousse couchée sans prise, la racine laissée en terre, le contact léger, l’écrasement et le plant arraché. Vérifier que rester sur place ne suffit pas.
- [x] Publier la [fiche 30 et sa vidéo](https://thibaut-d.github.io/robobench/#mission/30) sur le site après revue.
- [ ] Discuter la difficulté, les hypothèses du sol et le barème avant d’ouvrir les campagnes v5.

### [Manipulation souple avant le convoyeur](docs/parcours-souple.md)

- [x] Qualifier le [banc indépendant à cinq rigidités](docs/prehension.md) avec effort par doigt, ouverture, capteur de bride, déformation privée et film à trois vues.
- [x] **31** · Transférer un objet fragile isolé avec une limite de compression annoncée. Évaluer la tenue pendant la levée et la récupération après dépose.
- [x] **32** · Classer des objets visuellement identiques par souplesse en limitant le nombre de palpations. Valider que les couleurs et les positions ne donnent pas la réponse.
- [x] **33** · Déballer deux modules électroniques. Retirer les mousses souples avant de saisir les boîtiers par les flancs. Contrôler les contacts sur les composants, les déplacements involontaires et le sens des cartes.
- [x] Vérifier le transport et le freinage des trois calages sur les lames puis tester la régulation en prise et en levée.
- [x] Appliquer les budgets et le juge des trois références en développement local via Python ou MCP.
- [x] Publier les [quatre vidéos de référence 31 à 34](https://thibaut-d.github.io/robobench/#videos/references) à ×3 avec les trois caméras. Conserver les pilotes hors classement.
- [ ] Préparer l’intégration des budgets et du juge aux campagnes.

### 4 · Tri sur convoyeur

- [x] **[34 · Tri sur convoyeur](docs/tri-souple.md)** — conserver les flux, les marquages et les refus du [pilote rigide v5-dev 31](docs/tri.md). Tester la prise du carton aplati et du couvercle.
- [x] Introduire trois calages PP déformables parmi les solides, adapter la force de transport à l’ouverture mesurée et évaluer la compression pendant la prise.
- [x] Poser trois étuis en biais entre une lame et un déchet. Vérifier les contacts porteurs et adapter l’inclinaison du poignet.
- [x] Introduire des poses tirées par graine, six emballages couchés, trois superpositions et deux prises fines supplémentaires dans le [lot en vrac](docs/tri.md#lot-en-vrac).
- [x] Porter le lot à 30 objets. Qualifier les [prises complexes](docs/tri.md#prises-complexes) au goulot, en compartiment, sur cloison, entre deux épaules et sur un double appui.
- [ ] Évaluer les déformations et le roulement sur un convoyeur étalonné.
- [x] Affiner la [consigne de poste](docs/prochaines-etapes.md#proposition-de-consigne) avant le gel. Préciser les matières acceptées par bac, les marquages à vérifier, les refus, la priorité à la pureté, les commandes du tapis et la fin de lot. Ne pas révéler le contenu du lot ni son ordre.
- [ ] Vérifier que chaque règle est applicable avec les caméras et les commandes disponibles. Conserver le même texte versionné pour tous les modèles et les deux modes d’agent.
- [x] Ajouter la vitesse, l’arrêt et la reprise en Python et MCP. Tester l’horloge, l’inertie, les limites, le passage sans prise et la fin de lot.
- [ ] Provoquer un bourrage prolongé et vérifier le budget jusqu’à expiration.
- [x] Mesurer pureté et récupération par flux, erreurs de destination, objets manqués et débit. Tester la référence, les intervalles vides, le passage sans prise et le calcul sur un bac contaminé.
- [ ] Revoir le seuil de fragilité avant de figer les missions 31 à 34.

### 5 et 6 · Qualifier puis figer la v5

- [ ] Qualifier les 34 missions sans IA, compléter les nouvelles fiches et contrôler les films. Revoir la difficulté, les budgets, la pondération et les axes du radar.
- [ ] Figer les scènes, consignes, outils, critères et empreintes de la v5. Garder les scores historiques séparés.

### 7 et 8 · Évaluer Astra puis comparer Astra et Sol

- [ ] Confirmer avant chaque campagne son périmètre et son plafond avec l’utilisateur. Aucun lancement autorisé à ce stade.
- [ ] Pour chaque essai, démarrer une session vierge avec les seuls outils du benchmark. Garder le dépôt, les solutions et les traces privées hors du contexte de l’agent. Cette précaution vise les indices accidentels et n’empêche pas de publier les références.
- [ ] Commencer par une série complète Astra sur les 34 missions, graine 42. Comparer ensuite Astra et Sol à plusieurs niveaux de réflexion dans les mêmes conditions.

### 9 · Plus tard, variantes facultatives

- [ ] Développer un parcours étendu après stabilisation du standard. Garder les résultats séparés et annoncer le nombre d’essais supplémentaires avant toute exécution.

## v4.2 standard

Suite de la [revue des 29 missions](docs/audit-scenarios-v41.md) du 22 décembre 2026.
Conserver le parcours complet, une configuration par mission et les versions
antérieures reproductibles. La graine de référence pour une future comparaison
est 42. Aucune campagne IA n’est engagée.
Voir le [protocole et les commandes de qualification](docs/v42.md).

- [x] Corriger la fraction commune aux points et à l’avancement des missions 25, 26 et 28.
- [x] Unifier le déclenchement de la mission 10, les deux modes d’agent et les arrêts gratuits.
- [x] Séparer les versions et empêcher le mélange de révisions dans les rapports et archives.
- [x] Vérifier les observations et les prises des missions 3, 5, 6, 8 et 10.
- [x] Préciser les consignes, notamment celles du service du café, sans dévoiler les réponses.
- [x] Éviter la double pénalité des voisins en 12 et 16 et vérifier l’ordre de dépose en 17.
- [x] Reprendre les preuves de contact et de manipulation des cinq postes v4.1.
- [x] Contrôler la détection du changement en 24, la stabilité en 27 et les déposes du mur en 29.
- [x] Rejouer les contre-exemples et documenter les tests physiques, limites et commandes.

Les [résultats de qualification](docs/suivi.md) séparent les deux graines
et distinguent les parcours de référence des contrôles de régression.

## Revue et v4.3 standard

- [x] [Revoir le barème](docs/v43.md), les seuils de contact, la tolérance de localisation et les preuves de visibilité.
- [x] Caractériser les réponses fixes et les limites de généralisation du parcours standard.
- [x] Faire passer le visiteur par l’allée occupée, confirmer sa visibilité, la libération du passage et le zéro en cas de contact.
- [x] Vérifier les points partiels de récolte par fruit et du mur en trois dimensions. Clarifier le libellé de l’axe des collisions.
- [x] Examiner les résultats des parcours modifiés avec le contrôleur de référence, en gardant les mesures de la v4.2 séparées.
