# Cahier des charges et état de l’art DevSecOps

**Projet de fin d’études — CIR — Année universitaire 2026-2027**  
**Sujet : Mise en place d’une chaîne CI/CD sécurisée (DevSecOps)**

## Résumé

Ce projet étudie comment intégrer des contrôles de sécurité à une chaîne de livraison logicielle sans reporter leur exécution à la fin du développement. Le démonstrateur utilise GitHub et GitHub Actions, une petite application FastAPI avec PostgreSQL, Docker Compose, des analyses automatiques et un registre d’images. Il illustre la détection de secrets, le SAST, l’analyse de dépendances, de licences, de conteneurs et de configuration, le DAST, la génération d’un SBOM et la signature d’image. Les résultats sont rattachés à des commits et doivent être observés dans les runs réels.

Le projet met en évidence deux conditions d’un gate crédible : une alerte n’est pas un résultat favorable lorsque le scanner a échoué ou que son rapport est absent; et une mesure n’est publiable que si sa source et sa période sont connues. À la date de mise à jour (25 décembre 2026), le pipeline `main` (`294b526`) passe au vert en mode `block` sur une image `python:3.13-alpine` durcie, et la branche `vulnerable-demo` (`adb27a0`, run `51864054279`) est bloquée proprement en mode `block` sur les seuls défauts intentionnels (5 secrets, 2 High SAST, 0 CVE Trivy). La centralisation DefectDojo, le déploiement de production et les notifications externes restent à finaliser; ces limites sont explicitées dans le rapport de tests et le rapport final.

## 1. Contexte et problématique

Les pipelines CI/CD automatisent compilation, tests et livraison. Ils accélèrent les changements, mais traitent aussi le code, les dépendances, les identités, les secrets et les artefacts qui déterminent ce qui sera exécuté. Un pipeline compromis ou trop permissif peut donc contourner les contrôles applicatifs, publier une image altérée ou exposer un jeton. La sécurité doit couvrir le produit et les outils qui le construisent.

Le sujet de PFA formule la question suivante : comment détecter automatiquement les vulnérabilités, bloquer les livraisons qui dépassent les seuils définis et protéger la chaîne elle-même, sans ralentir inutilement les équipes? La réponse retenue est une chaîne progressive et observable : contrôles précoces locaux, analyses dans GitHub Actions, gate configurable en audit ou en blocage, puis identité vérifiable de l’image publiée.

## 2. Objectifs et périmètre

### Objectifs

- Décrire les principes DevOps, DevSecOps et le déplacement des contrôles vers les étapes où les défauts coûtent moins cher à corriger.
- Développer une application de démonstration composée d’une page web, d’une API REST FastAPI et de PostgreSQL.
- Automatiser lint, tests, scan de secrets, SAST, SCA/licences, scan d’image et configuration, déploiement isolé de staging et DAST.
- Appliquer une politique qui bloque tout secret détecté et les résultats High/Critical en mode `block`, tout en commençant en mode `audit`.
- Produire un SBOM CycloneDX, publier l’image par digest, la signer par Cosign et vérifier l’identité OIDC de signature.
- Enregistrer les preuves, métriques, limites et procédures de reproduction.

### Périmètre réalisé

Le dépôt GitHub `elansarialmahdi/DevSecOps-PFA` contient l’application, le Dockerfile multi-stage avec utilisateur non privilégié, Compose local lié à `127.0.0.1`, tests, workflow GitHub Actions et playbook Ansible de staging local au runner. Le workflow exécute Ruff, pytest, pre-commit/Gitleaks, Hadolint, Semgrep, Bandit, Trivy, ZAP, puis le gate. Après réussite du job CI, le job de publication reconstruit l’image, crée le SBOM avec Syft, pousse l’image vers GHCR et signe/vérifie son digest par Cosign.

Le périmètre ne comprend pas encore une cible de production fournie par l’utilisateur, un déploiement de production exécuté, un import automatisé des rapports vers DefectDojo, une notification externe, ni la preuve complète du scénario de branche vulnérable. Aucun runner auto-hébergé n’est utilisé.

## 3. Exigences et critères de réception

| ID | Exigence | Critère de réception |
| --- | --- | --- |
| F-01 | Application web, API et PostgreSQL | Page accessible en local; endpoints documentés; tests unitaires passants. |
| F-02 | Contrôles de code | Gitleaks, Semgrep, Bandit, Ruff et pre-commit exécutés dans les étapes prévues. |
| F-03 | Dépendances, licences, image et IaC | Trivy produit un rapport valide pour les fichiers et l’image; Hadolint vérifie le Dockerfile. |
| F-04 | Staging et DAST | Ansible lance Compose sur le runner GitHub; ZAP cible uniquement l’API de staging. |
| F-05 | Gate | `audit` rapporte sans bloquer les findings; `block` échoue en présence d’un secret ou d’un finding High/Critical; scanner en erreur ou rapport invalide fait échouer le job. |
| F-06 | Chaîne de confiance | Image publiée par digest; Syft produit CycloneDX; Cosign signe et vérifie l’identité du workflow et l’attestation. |
| F-07 | Isolation | Le port applicatif local est lié à loopback; pas de runner personnel attaché au dépôt public. |
| F-08 | Traçabilité | Chaque métrique porte un commit, un run, une source et une date; les valeurs inconnues restent inconnues. |
| F-09 | Démonstration vulnérable/fix | Un commit vulnérable échoue en mode `block`, le correctif passe et la livraison s’effectue. **Validé : `vulnerable-demo` (`adb27a0`, run `51864054279`) bloqué en 5 min 10 s (5 secrets, 2 High SAST, 0 CVE Trivy) vs `main` (`294b526`) verte en mode `block`.** |
| F-10 | Centralisation | Rapport importé au tableau de bord DefectDojo local. **Non validé dans l’état observé.** |

### Exigences non fonctionnelles

Le pipeline doit être reproductible, lisible, limité dans ses permissions, régi par des seuils explicites et capable de distinguer un résultat vide d’un scanner qui n’a pas fonctionné. Les images et Actions sont épinglées; les outils téléchargés sont vérifiés par somme de contrôle lorsque la méthode le permet. Les services locaux restent sur loopback. Les secrets de démonstration sont factices et ne doivent jamais être utilisables.

## 4. Architecture et flux de livraison

Le développeur exécute les hooks pre-commit avant le push. GitHub Actions teste et analyse ensuite le commit. Le job de staging construit et scanne l’image, lance la pile isolée et soumet l’API à ZAP. Le gate interprète les rapports en mode audit ou blocage. Sur un push accepté vers `main`, un job de moindre privilège reconstruit l’image, produit le SBOM, pousse vers GHCR et signe le digest par OIDC. La vérification accepte uniquement l’identité du workflow `ci.yml` sur `main` et l’émetteur GitHub Actions.

Le flux réellement configuré publie et signe après le job de staging et le gate. Il ne contient pas actuellement d’étape de déploiement de production. L’architecture cible prévue pour la suite est « vérifier la signature du digest, puis déployer ce même digest avec Ansible vers une cible protégée ». Un déploiement doit échouer si la vérification échoue.

## 5. État de l’art

### 5.1 DevSecOps et déplacement des contrôles

DevSecOps intègre les responsabilités de sécurité au cycle de développement et d’exploitation. Le déplacement précoce des contrôles raccourcit le délai entre l’introduction d’un défaut et son signalement; il ne remplace ni la revue humaine ni les contrôles en fonctionnement. L’OWASP DevSecOps Guideline recommande une démarche continue et adaptée au contexte, depuis le développement jusqu’à l’exploitation [1]. Dans ce PFA, les hooks locaux raccourcissent le retour d’information; CI reproduit les mêmes contrôles à chaque changement; ZAP observe une application lancée.

### 5.2 Menaces propres à la chaîne CI/CD

Les risques ne se limitent pas aux vulnérabilités du code. OWASP recense notamment le manque de contrôle des flux, les identités trop puissantes, l’abus de dépendances, l’exécution de pipeline empoisonnée, la mauvaise hygiène des secrets, les configurations faibles, les services tiers non gouvernés et l’absence de contrôle d’intégrité des artefacts [2]. Les réponses du projet comprennent les permissions par job, `persist-credentials: false`, les runners GitHub hébergés et éphémères, les Actions épinglées par SHA, le mode OIDC sans clé statique pour Cosign et la vérification d’une image par digest.

Ces mesures réduisent une partie du risque; elles ne prouvent pas que le workflow ou le runner est exempt de compromission. Le compte mainteneur, la protection de branche, les changements de workflow et les dépendances d’Actions restent dans la frontière de confiance. `CODEOWNERS` n’a d’effet obligatoire que si la protection de branche exige réellement une revue de propriétaire; un seul compte ne fournit pas une revue indépendante.

### 5.3 SSDF du NIST

Le NIST SP 800-218 v1.1 formalise le Secure Software Development Framework comme un ensemble de pratiques à intégrer au SDLC existant [3]. Ses quatre groupes sont : préparer l’organisation (PO), protéger le logiciel (PS), produire un logiciel bien sécurisé (PW) et répondre aux vulnérabilités (RV). Le PFA fait correspondre la politique, les rôles et les seuils à PO; la protection du dépôt, des secrets et des runners à PS; les tests, analyses et artefacts à PW; et le triage, les exceptions temporaires et les métriques à RV.

SSDF est un cadre de pratiques, pas une certification automatique. Un scan vert ne prouve pas l’absence de vulnérabilité : il signifie que les contrôles exécutés n’ont pas signalé de résultat bloquant selon leur couverture et les seuils choisis. Il faut conserver les rapports, suivre les défauts ouverts et vérifier les contrôles avec des cas de test.

### 5.4 SAST, SCA, DAST et infrastructure

Le SAST examine le code sans démarrer l’application. Semgrep et Bandit ciblent des motifs et erreurs Python; ils peuvent produire des faux positifs et ne couvrent pas toutes les configurations d’exécution. La SCA examine les bibliothèques et avis associés; Trivy couvre ici vulnérabilités, licences, secrets et mauvaises configurations de fichiers et d’image. Le scan IaC peut signaler des configurations risquées, mais doit être limité aux formats qu’il comprend. Hadolint ajoute des règles de qualité au Dockerfile.

Le DAST, ici ZAP en mode API, envoie des requêtes à une application déjà démarrée. Il dépend des routes découvertes, de la profondeur de scan et des comptes disponibles; il ne remplace pas les tests unitaires ni une revue manuelle. L’API de démonstration est sans authentification et ZAP ne reçoit pas de données de production. Un rapport absent ou illisible n’est pas assimilé à zéro alerte.

### 5.5 SBOM, signature et SLSA

Un SBOM décrit les composants d’un artefact selon un format comme CycloneDX ou SPDX. Syft produit ici CycloneDX pour aider au suivi des composants; une liste de composants ne signifie pas qu’ils ont tous été examinés ou qu’ils sont sûrs. Cosign signe l’image par digest avec une identité OIDC éphémère et attache le SBOM comme attestation. Le vérificateur compare l’émetteur et l’identité du workflow attendus.

SLSA définit des exigences de chaîne d’approvisionnement selon des pistes et niveaux, avec des preuves de provenance et des garanties croissantes sur la plateforme de build [4]. Le projet adopte des contrôles inspirés de ces objectifs : build hébergé et isolé, permissions réduites, artefact adressé par contenu, signature vérifiable. Il ne revendique pas de niveau SLSA : le workflow ne publie pas encore de provenance complète certifiée selon un niveau, et la séparation build/test/deploy ainsi que la protection des approbations doivent être évaluées contre la version précise des exigences.

### 5.6 Qualité des gates et métriques

Un gate utile communique les catégories, sévérités, seuils et exceptions. L’audit facilite l’introduction graduelle; le mode bloquant fait respecter les seuils. Les erreurs d’outils doivent échouer fermement afin qu’une panne ne devienne pas un succès apparent. Le projet fait cette distinction pour les rapports requis.

Les métriques retenues sont : nombres par sévérité, durée totale du run et durée par job, délai de correction entre première détection et commit correctif, faux positifs confirmés par triage, nombre de tests et couverture mesurée. Chacune doit être associée à un intervalle, un commit et une source. On ne calcule pas de moyenne à partir d’un seul run, et on ne déduit pas un faux positif de la seule fermeture d’une alerte.

## 6. Choix, compromis et limites

Le choix de Docker Compose évite d’introduire Kubernetes pour une petite application de démonstration. GitHub Actions hébergé évite d’exposer un runner personnel au dépôt public. Le contrôle de staging est local au runner, et son port reste sur loopback. Les rapports de scanner sont toutefois éphémères dans le workflow actuel; la phase métriques expose le tableau du gate dans le résumé du run, mais les rapports bruts ne sont pas encore conservés ni importés à DefectDojo.

Le temps d’exécution complet, la répartition de sévérité des runs récents, les faux positifs, le MTTR et le scénario avant/après ne sont pas tous disponibles. Les sections de résultats distinguent les preuves mesurées des champs à compléter. La cible de production et ses identifiants ne sont pas définis; aucune adresse ou secret fictif de production n’est ajouté.

## Références

1. OWASP, *DevSecOps Guideline*, https://owasp.org/projects/devsecops-guideline/ et https://devguide.owasp.org/en/09-operations/01-devsecops/ (consulté le 23 décembre 2026).
2. OWASP, *CI/CD Security Cheat Sheet*, https://cheatsheetseries.owasp.org/cheatsheets/CI_CD_Security_Cheat_Sheet.html (consulté le 23 décembre 2026).
3. NIST, Souppaya, Scarfone et Dodson, *SP 800-218, Secure Software Development Framework (SSDF) Version 1.1*, février 2022, https://csrc.nist.gov/pubs/sp/800/218/final, DOI: https://doi.org/10.6028/NIST.SP.800-218.
4. SLSA, *Build Requirements v1.2*, https://slsa.dev/spec/v1.2/build-requirements et *Get Started*, https://slsa.dev/how-to/get-started (consulté le 23 décembre 2026).
5. GitHub, *Publishing and installing a package with GitHub Actions workflows*, https://docs.github.com/en/packages/managing-github-packages-using-github-actions-workflows/publishing-and-installing-a-package-with-github-actions (consulté le 23 décembre 2026).
6. Sigstore, *Cosign quickstart*, https://docs.sigstore.dev/cosign/signing/signing_with_containers/ (consulté le 23 décembre 2026).
7. Anchore, *Syft documentation*, https://github.com/anchore/syft (consulté le 23 décembre 2026).
8. ZAP, *Automation Framework and API scan*, https://www.zaproxy.org/docs/desktop/addons/automation-framework/ et https://www.zaproxy.org/docs/docker/api-scan/ (consulté le 23 décembre 2026).
