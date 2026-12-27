# Reprendre le développement de RoboBench

[Consignes](../AGENTS.md) · [Dossiers de travail](../TODO.md) · [Journal](suivi.md)

Ce document reste du côté développement. Un agent soumis au benchmark reçoit uniquement les informations prévues par le protocole de son épreuve.

## Choisir une preuve

| Question | Où partir | Ce que la preuve permet de conclure |
| --- | --- | --- |
| Quelles missions sont présentes ? | [Commande](../src/robobench/cli.py) `uv run --locked robobench missions` et catalogue chargé par la version étudiée | Comparer les identifiants effectifs avec les objectifs du TODO. Distinguer les numéros réservés et les postes hors classement. |
| Que voit le pilote ? | [Architecture](architecture.md), [API](../src/robobench/api.py), [moteur](../src/robobench/worker.py) | Contrôler les observations, les erreurs et les permissions de chaque niveau. Les données internes restent côté moteur. |
| Le scénario est-il réalisable ? | [Qualification sans IA](extension.md#tester-le-logiciel-sans-ia), fiche de mission et [procédure](../.agents/skills/auditer-mission/SKILL.md) | La référence atteste la faisabilité dans les conditions essayées. Elle ne mesure pas un modèle. |
| Un résultat est-il comparable ? | [Règles de score](scores.md), [registre](../experiments/) et [tests des archives](../tests/test_archive.py) | Comparer les protocoles, les versions, les graines et les cas sans verdict avant toute agrégation. |
| Le site reflète-t-il les résultats ? | [Guide du site](site.md) et [tests de présentation](../tests/test_showcase.py) | Vérifier la correspondance mission, série, vidéo et résultat. Une capture ne valide pas toute la série. |

## Passer le relais

Dans le TODO, conserver une entrée par chantier avec lien vers sa fiche. Pour reprendre, vérifier le dernier constat dans le journal et les changements intervenus depuis. Garder les anciennes cases cochées attachées à leur version.

Dans la fiche du chantier, séparer les identifiants prévus, présents, essayés et validés. Pour chaque anomalie, indiquer la mission, le moteur, le protocole, la graine, le premier écart et le contrôle à rejouer. Après correction, relier la preuve datée du journal et fermer uniquement le périmètre démontré. Garder les résultats manquants distincts des échecs.

Une revue seule ne met pas à jour le journal. Aucune case du TODO ne donne l’autorisation d’engager une campagne ou une dépense.
