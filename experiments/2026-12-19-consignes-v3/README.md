# Pépinière et atelier sans fiches imprimées

Quatre réussites sur quatre, sans collision interdite. Les résultats par parcours sont identiques sur les deux graines.

| Mission | Actions | Temps simulé | Résultat par graine |
|---|---:|---:|---|
| 20 · Pépinière | 32 | 78,40 s | 0,33 mm d’erreur de pas et 0,014 mm d’erreur de décalage. Aucun contact avec les tiges. |
| 28 · Atelier | 232 | 284,79 s | Trois A et deux B acceptés, un B refusé puis isolé. Deux changements de série. |

Les [résultats détaillés](summary.json) regroupent les prompts utilisés, les empreintes des scènes et les mesures de chaque parcours. Le contrôleur de référence utilise la vérité terrain sous MuJoCo, avec le bras UR10e et la pince 2F-85. Cette vérification porte sur la faisabilité physique. Aucun modèle ne lit la consigne pendant ces essais.

La pépinière conserve sa bande graduée. Le prompt spécifie les entraxes et le sens du quinconce. À l’atelier, le prompt donne les quantités de produits conformes, le sens de montage et le code couleur. Le robot doit surveiller les voyants pour connaître la priorité et le verdict du contrôle. La consigne ne dévoile ni la séquence des changements ni la pièce qui sera refusée.

Pour rejouer ces contrôles, choisir trois dossiers de sortie neufs. La dernière commande vérifie les journaux et génère une galerie des vues embarquées.

~~~sh
uv run --locked robobench reference --mission 20 28 --seed 42 --images --out reports/direct-42
uv run --locked robobench reference --mission 20 28 --seed 43 --out reports/direct-43
uv run --locked python -m robobench.v3.audit --mission 20 28 --logs reports/direct- --out reports/direct-vues
~~~

Les graines 42 et 43 ne changent pas la disposition physique de ces deux missions. Les résultats servent à vérifier les deux configurations prises en charge. Les [essais précédents](../2026-12-19-audit-v3/) restent associés à leur ancienne version.
