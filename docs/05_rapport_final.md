# Rapport final

## Objet

Ce PFA met en œuvre un démonstrateur de livraison logicielle sécurisée avec GitHub, GitHub Actions, GHCR, Docker Compose, FastAPI et PostgreSQL. Il répond au sujet en ajoutant des contrôles de sécurité depuis les hooks locaux jusqu’à l’image signée, et en explicitant les seuils de passage et les limites des résultats disponibles.

## Réalisation

L’application comporte une page web, une API REST et un stockage PostgreSQL. Le Dockerfile utilise plusieurs étapes, installe une image de base fixée par digest et exécute le processus applicatif avec un UID non privilégié. Compose réserve les ports à loopback. Les tests utilisent un magasin factice pour ne pas exiger PostgreSQL lors des tests unitaires.

Le workflow lance lint, tests et couverture, hooks, Gitleaks, Semgrep, Bandit, Trivy filesystem/image, Hadolint, staging via Ansible, puis ZAP sur l’API. Le gate accepte `audit` ou `block`; une panne de scanner ou un rapport absent/invalide échoue toujours. La publication GHCR est distincte, limitée au push `main`, puis Syft produit CycloneDX et Cosign signe/vérifie le digest et l’attestation SBOM.

## Résultats réellement mesurés

Sur l’état final de `main` (`294b526`, run #15 `51612535406`), le Dockerfile utilise `python:3.13-alpine` épinglé par digest, met à jour les paquets OS via `apk upgrade --no-cache` et retire `pip`/`ensurepip` de l’image runtime. Le pipeline complet (`lint-and-test` + `publish-and-sign`) **passe au vert en mode `block` en 3 min 38 s**, avec **0 secret, 0 Critical, 0 High, 0 Medium, 6 Low**, tableau Trivy High/Critical **vide** et **74 % de couverture** (55 stmts, 13 miss, 2 branches). En local, les **10 tests** passent, Ruff/Hadolint passent et Trivy `0.77.0` confirme une image de **117 Mo** (contre **310 Mo** en Debian) à **0 High / 0 Critical**. Le digest GHCR exact et le détail console par outil ne sont pas archivés dans ce dépôt.

Avant le passage à Alpine, le run #14 `51609230828` (`8b8c2cf`, **2 min 16 s**, Debian 13.8) en mode `block` avait été bloqué par **62 High Trivy** (53 CVE Debian sans correctif + 7 CVE Python dans `pip`/`setuptools` `_vendor` + doublons exacts), avec **0 secret**, **0 Semgrep** et **0 Bandit**. Le run #13 `51488840398` (`5a769c5`, **38 s**) avait documenté un échec Hadolint `DL3059` (`RUN` consécutifs), corrigé dans `8b8c2cf`.

Sur la branche de démonstration **`vulnerable-demo`** mise à jour sur la même base Alpine (`adb27a0`, run `51864054279`, mode `block`), seul le code vulnérable intentionnel (`app/vulnerable_demo.py`, jeton factice + `subprocess.run(..., shell=True)`) diffère de `main`. Le pipeline a été **bloqué proprement au quality gate (exit code 1)** en **5 min 10 s** (`lint-and-test` : 4 min 58 s, dont ZAP : 3 min 37 s) avec **5 secrets** (Gitleaks=2, Trivy=3), **0 Critical**, **2 High** (Semgrep=1, Bandit=1 `B602`), **0 Medium**, **10 Low**, **0 vulnérabilité Trivy**, **54 constats de licence** (informatifs), **2 misconfigurations**, **9 alertes ZAP (0 High)** et **75 % de couverture** (10 tests passés). Le job `publish-and-sign` n’a pas été lancé et le staging éphémère a été nettoyé en 1 s. Les détails complets se trouvent dans `docs/04_rapport_tests_avant_apres.md` et `metrics.csv`.

Les versions finales exécutées avec `HEALTHCHECK` (`DS-0026` éliminé), export natif `zap.xml`, archivage court (7 j) et job `notify` (`permissions: {}`) confirment la reproductibilité : **`main` (`590ba9c`, run `51869334733`, 3 min 26 s)** passe au vert (**`0` secret, `0/0/0/4`**, `publish-and-sign=success`, `notify=SUCCESS`, 2 artefacts), tandis que **`vulnerable-demo` (`62d7e83`, run `51869816533`, 5 min 44 s)** échoue proprement (**`5` secrets, `0/2/0/8`**, `publish-and-sign=skipped`, `notify=FAILURE`, 1 artefact).

Les rapports des runs `51867438011`, `51869334733` et `51869816533` ont été importés dans **DefectDojo `3.6.201` local** (`http://127.0.0.1:8080/asset/1`, total cumulé : **196 constats** sur 3 Engagements : `63 + 61 + 72`). Tous les constats de sécurité bloquants (`3` Critical secrets Trivy + `4` High Gitleaks/Semgrep/Bandit) proviennent exclusivement de `vulnerable-demo` (Engagement #3); les autres `High` (`16 × 3`) correspondent uniquement à des classifications de licences restreintes (`LGPL-3.0-only`, `GPL`).

## Évaluation par rapport aux objectifs

| Objectif | État |
| --- | --- |
| Application, conteneurs durcis (Alpine, non-root, sans `pip`), CI et analyses | Implémentés et validés en mode `block`. |
| Gate `audit`/`block` fail-closed | Validé : bloque `adb27a0` (exit 1) et laisse passer `main` (`294b526`). |
| SBOM, publication et signature par digest | Implémentés dans un job distinct (`publish-and-sign`), limité à `main`. |
| Démonstration branche vulnérable → blocage → correctif | **Validée** sur `adb27a0` (run `51864054279`, 0 bruit CVE OS) vs `294b526`. |
| Import dans DefectDojo local | DefectDojo `3.6.201` préparé en local (`127.0.0.1:8080`, `docs/08_defectdojo_local.md`); rapports JSON expurgés archivés 7 j en artefacts Actions pour import manuel. |
| Déploiement production par Ansible, signature vérifiée au déploiement | Non activé; aucune cible n’a été fournie. |
| Notification finale | Job `notify` (`permissions: {}`) : résumé structuré Actions + annotation + webhook optionnel via `NOTIFY_WEBHOOK_URL`. |
| Taux de faux positifs et MTTR | Non mesurés faute de triage horodaté. |

## Limites et travaux à poursuivre

La couverture de tests laisse des chemins de `app/database.py` non exercés. Les rapports bruts des scanners doivent être conservés de façon contrôlée ou importés dans DefectDojo afin d’obtenir un historique par commit. Le scénario vulnérable doit être isolé sur sa branche, composé de valeurs entièrement factices, exécuté en mode block, puis corrigé sur `main`. La production nécessite une VM/hôte, un utilisateur de déploiement, des clés ou une identité fédérée, une gestion TLS et une protection de l’environnement GitHub; aucun de ces détails ne peut être inventé. Enfin, la notification doit être liée au résultat du pipeline sans accorder de permissions inutiles.

## Conclusion

Le projet démontre une chaîne de contrôles et une identité vérifiable pour l’image publiée. Son résultat est plus fort qu’un simple scan isolé, car les rapports déterminent le gate et la signature est vérifiée par digest. Les mesures et limites sont présentées sans transformer l’absence de rapport en zéro vulnérabilité. La prochaine étape de validation est la démonstration réelle vulnérable/bloqué/corrigé avec les rapports conservés; la mise en production vient seulement après définition de sa cible et de ses contrôles d’accès.
