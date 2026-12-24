# Rapport final

## Objet

Ce PFA met en œuvre un démonstrateur de livraison logicielle sécurisée avec GitHub, GitHub Actions, GHCR, Docker Compose, FastAPI et PostgreSQL. Il répond au sujet en ajoutant des contrôles de sécurité depuis les hooks locaux jusqu’à l’image signée, et en explicitant les seuils de passage et les limites des résultats disponibles.

## Réalisation

L’application comporte une page web, une API REST et un stockage PostgreSQL. Le Dockerfile utilise plusieurs étapes, installe une image de base fixée par digest et exécute le processus applicatif avec un UID non privilégié. Compose réserve les ports à loopback. Les tests utilisent un magasin factice pour ne pas exiger PostgreSQL lors des tests unitaires.

Le workflow lance lint, tests et couverture, hooks, Gitleaks, Semgrep, Bandit, Trivy filesystem/image, Hadolint, staging via Ansible, puis ZAP sur l’API. Le gate accepte `audit` ou `block`; une panne de scanner ou un rapport absent/invalide échoue toujours. La publication GHCR est distincte, limitée au push `main`, puis Syft produit CycloneDX et Cosign signe/vérifie le digest et l’attestation SBOM.

## Résultats réellement mesurés

Dans la phase finale, les 9 tests passent localement; coverage.py affiche 74 % de couverture combinée sur `app`; Ruff lint et format passent. Le rapport local Bandit indique zéro finding pour l’application au moment de sa génération. Le mainteneur a communiqué un run de CI réussi de 2 min 25 s pour `e523a3e`, puis un run de publication/signature vert après correction du chemin de l’image GHCR au commit `6843740`.

Le run vulnérable en mode audit affiche 6 secrets et 0 Critical, 61 High, 73 Medium et 77 Low au total agrégé; la durée, les rapports bruts par scanner, les faux positifs triés et le MTTR ne sont pas disponibles. Les comptes sont des occurrences de scanners et peuvent se chevaucher. Une branche locale `vulnerable-demo` est préparée; 9 tests passent et Bandit détecte un finding High. Le run GitHub `51468647008` a exécuté cette branche en mode audit et le gate a donc laissé le job vert; il faut un run frais en mode block pour capturer le blocage. `docs/04_rapport_tests_avant_apres.md` et `metrics.csv` donnent les valeurs disponibles et indiquent les autres comme à mesurer.

## Évaluation par rapport aux objectifs

| Objectif | État |
| --- | --- |
| Application, conteneurs, CI et analyses | Implémentés; CI de staging communiquée verte. |
| Gate audit/block fail-closed | Implémenté; les rapports requis sont validés avant décision. |
| SBOM, publication et signature par digest | Implémentés dans un job distinct; run après correction GHCR signalé vert par le mainteneur. |
| Branche vulnérable locale et scan Bandit High | Préparés; push et run block hébergé à effectuer. |
| Import dans DefectDojo local | Non intégré dans l’état observé. |
| Déploiement production par Ansible, signature vérifiée au déploiement | Non activé; aucune cible n’a été fournie. |
| Notification finale | Non configurée. |
| Taux de faux positifs et MTTR | Non mesurés faute de triage horodaté. |

## Limites et travaux à poursuivre

La couverture de tests laisse des chemins de `app/database.py` non exercés. Les rapports bruts des scanners doivent être conservés de façon contrôlée ou importés dans DefectDojo afin d’obtenir un historique par commit. Le scénario vulnérable doit être isolé sur sa branche, composé de valeurs entièrement factices, exécuté en mode block, puis corrigé sur `main`. La production nécessite une VM/hôte, un utilisateur de déploiement, des clés ou une identité fédérée, une gestion TLS et une protection de l’environnement GitHub; aucun de ces détails ne peut être inventé. Enfin, la notification doit être liée au résultat du pipeline sans accorder de permissions inutiles.

## Conclusion

Le projet démontre une chaîne de contrôles et une identité vérifiable pour l’image publiée. Son résultat est plus fort qu’un simple scan isolé, car les rapports déterminent le gate et la signature est vérifiée par digest. Les mesures et limites sont présentées sans transformer l’absence de rapport en zéro vulnérabilité. La prochaine étape de validation est la démonstration réelle vulnérable/bloqué/corrigé avec les rapports conservés; la mise en production vient seulement après définition de sa cible et de ses contrôles d’accès.
