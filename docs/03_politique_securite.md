# Politique de sécurité du dépôt et du pipeline

## Portée et responsabilités

Cette politique couvre le code, les workflows, les images, les dépendances, les rapports et les secrets du projet. Le mainteneur traite les alertes et documente la décision. Les modifications de `.github/workflows`, Dockerfile, Compose, Ansible et du gate doivent être revues. `CODEOWNERS` nomme le compte du mainteneur; son enforcement dépend de la protection de `main`. Avec un mainteneur unique, la revue n’est pas indépendante.

## Seuils du gate

| Classe | Mode audit (défaut) | Mode block |
| --- | --- | --- |
| Secret détecté (Gitleaks ou Trivy) | Afficher le constat; run non bloqué par ce constat seul | Bloquer sans exception pour un secret réel; le révoquer/rotater et nettoyer l’historique selon l’incident |
| Critical | Afficher et conserver dans le résumé | Bloquer |
| High | Afficher et conserver dans le résumé | Bloquer |
| Medium / Low | Afficher et trier | Ne bloque pas par défaut; correction selon le risque et échéance approuvée |
| Scanner en erreur, rapport absent, JSON invalide ou rapport de schéma inattendu | Bloquer | Bloquer |
| Faux positif confirmé | Garder le constat et une justification de suppression ciblée | Même traitement, limité au finding et à la règle concernés |

`audit` sert à établir un état initial, pas à déclarer qu’un code est sûr. Le mode `block` est la référence de livraison. Les images signées doivent être vérifiées par digest et par identité attendue avant un futur déploiement.

## Délais de traitement proposés

Ce sont des objectifs de gestion, pas des temps observés : Critical sous 24 heures; High sous 7 jours; Medium sous 30 jours; Low sous 90 jours. Un risque exploité ou un secret divulgué est traité immédiatement. Adapter ces objectifs au contexte du projet et noter le propriétaire et l’échéance dans l’issue.

## Exceptions et faux positifs

Une exception exige : identifiant du finding/règle, fichier et portée, preuve de reproduction, analyse du risque, justification, propriétaire, approbateur distinct lorsque possible, date d’expiration et ticket de suivi. Elle est limitée à une ligne, un fichier ou une règle suffisamment précise. Toute extension du périmètre demande une nouvelle justification. L’exception expire à la date inscrite et doit être réévaluée à chaque changement pertinent.

Ne jamais exempter un secret actif ou un échec de scanner. Pour un faux positif de secret, supprimer la chaîne du dépôt si possible et ajouter un allowlist ciblé qui ne divulgue pas sa valeur; vérifier qu’elle est factice. Les findings Medium/Low sont triés par exploitabilité, exposition, impact et correction disponible. L’absence de triage n’est pas une preuve de faux positif.

## Secrets et accès

- Secrets de production uniquement dans GitHub encrypted secrets ou une fédération OIDC appropriée; aucun secret réel dans le code, les fixtures, l’historique, les journaux ou le SBOM.
- Utiliser `GITHUB_TOKEN` à permissions minimales par job; désactiver la persistance du credential checkout si inutile.
- Aucun runner auto-hébergé ne doit être attaché à ce dépôt public.
- Faire tourner immédiatement tout secret réel exposé; supprimer la valeur ne révoque pas le secret.
- Protéger `main` par checks requis et revue; un compte unique ne fournit pas d’approbation indépendante.

## Actions, images et artefacts

Les GitHub Actions sont épinglées par SHA et commentées avec leur version. Les images de CI sont épinglées par digest. Les scripts d’installation vérifient les sommes de contrôle. L’image finale est publiée par digest, signée et vérifiée avec l’identité attendue du workflow. Le SBOM CycloneDX suit le même digest. Une signature valide atteste une identité et une intégrité selon le mécanisme; elle ne garantit pas l’absence de vulnérabilité.

## Journalisation et métriques

Conserver l’URL du run et le commit, la durée, les comptes de findings par sévérité, la couverture, les erreurs des scanners et les exceptions. Les valeurs inconnues sont marquées « non enregistrées ». Les rapports contenant des données sensibles doivent être expurgés ou stockés dans un espace à accès contrôlé. Les résultats et décisions sont examinés à chaque release et avant la soutenance.
