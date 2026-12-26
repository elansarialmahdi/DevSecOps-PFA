# Plan de présentation — Soutenance PFA (DevSecOps)

**Sujet :** Mise en place d’une chaîne CI/CD sécurisée (DevSecOps)  
**Durée cible :** 15 à 20 minutes (dont 5 min de démonstration en direct)

---

## Slide 1 — Page de titre
- Titre du PFA, nom de l’étudiant, encadrant, filière CIR, année 2026-2027.
- Dépôt GitHub : `elansarialmahdi/DevSecOps-PFA`.

## Slide 2 — Contexte & problématique
- Livraisons fréquentes : la sécurité tardive coûte cher et laisse passer des défauts.
- La chaîne CI/CD elle-même est une cible (secrets, dépendances, images, runners).
- Problématique : détecter automatiquement, bloquer les livraisons non conformes et sécuriser le pipeline sans ralentir l’équipe.

## Slide 3 — Objectifs & référentiels
- Approche *shift left* : contrôles locaux → CI → image → staging/DAST → gate → signature.
- Référentiels mobilisés : OWASP DevSecOps Guideline, OWASP Top 10 CI/CD, NIST SP 800-218 (SSDF v1.1), SLSA v1.2 (objectifs inspirants, sans sur-revendiquer de certification).

## Slide 4 — Architecture de la chaîne CI/CD
- Schéma Mermaid issu de `docs/architecture.md`.
- Rôle de chaque brique : pre-commit/Gitleaks, Ruff/pytest/coverage, Semgrep, Bandit, Trivy (FS, licences, IaC, image), Hadolint, Ansible (staging éphémère), OWASP ZAP, quality gate `audit`/`block`, Syft (CycloneDX), Cosign (OIDC), GHCR.

## Slide 5 — Application de démonstration & isolation
- Mini application web + API REST FastAPI + PostgreSQL (`compose.yaml`).
- Isolation réseau : ports liés strictement à `127.0.0.1`.
- Aucun runner auto-hébergé sur le dépôt public; staging éphémère sur runner GitHub hébergé.

## Slide 6 — Sécurisation du conteneur (étude de cas réelle)
- Multi-stage, utilisateur non-root (`10001:10001`), filesystem en lecture seule, `cap_drop: ALL`, `no-new-privileges:true`.
- Problème réel résolu (run `51609230828`) : **62 High Trivy** sur Debian 13.8 (53 CVE OS sans correctif + 7 CVE Python dans `pip`/`setuptools` `_vendor`).
- Solution (`294b526`) : image `python:3.13-alpine` épinglée par digest + `apk upgrade --no-cache` + retrait de `pip`/`ensurepip` du runtime.
- Résultat mesuré : **310 Mo → 117 Mo (-62 %)** et **62 High → 0 High / 0 Critical**.

## Slide 7 — Sécurisation de la chaîne CI/CD elle-même
- Permissions `GITHUB_TOKEN` minimales par job (`contents: read` pour CI; `packages: write` et `id-token: write` uniquement sur `publish-and-sign` sur `main`).
- `persist-credentials: false`, Actions épinglées par SHA, images épinglées par digest.
- Vérification SHA-256 des binaires installés (Syft, Cosign, Trivy, Gitleaks).
- `CODEOWNERS` et mode `block` *fail-closed* (une panne de scanner bloque toujours).

## Slide 8 — Quality gate & politique de sécurité
- Tableau des seuils (`audit` vs `block`), secret = blocage immédiat, High/Critical = blocage.
- Gestion des exceptions et faux positifs (traçabilité, date d’expiration, pas d’exemption pour un secret réel).
- Incident réel Hadolint `DL3059` (`5a769c5`) et correction (`8b8c2cf`).

## Slide 9 — Résultats mesurés : comparaison avant / après
- **Branche vulnérable (`adb27a0`, run `51864054279`, mode `block`)** :
  - **Échec bloqué au quality gate** en **5 min 10 s** (ZAP = 3 min 37 s).
  - **5 secrets** (Gitleaks=2, Trivy=3), **2 High** (Semgrep=1, Bandit=1 `B602`), **0 Critical**, **10 Low**, **0 CVE Trivy**, **9 alertes ZAP (0 High)**.
  - Couverture : **75 %** (10 tests passés).
- **Branche `main` corrigée (`294b526`, run #15 `51612535406`, mode `block`)** :
  - **Succès complet** (`lint-and-test` + `publish-and-sign`) en **3 min 38 s**.
  - **0 secret**, **0 Critical**, **0 High**, **0 Medium**, **6 Low**, **0 CVE Trivy**, couverture **74 %**.
  - Image finale **117 Mo** (-62 % vs 310 Mo Debian).

- **État final vérifié avec `HEALTHCHECK`, `zap.xml`, artefacts & `notify`** :
  - `main` (`590ba9c`, run `51869334733`, **3 min 26 s**) : **SUCCESS**, **`0` secret, `0/0/0/4`**, 2 artefacts, DefectDojo Engagement #2 (`61` constats : `0` CVE, `0` secret, `0` SAST High).
  - `vulnerable-demo` (`62d7e83`, run `51869816533`, **5 min 44 s**) : **FAILURE**, **`5` secrets, `0/2/0/8`**, 1 artefact, DefectDojo Engagement #3 (`72` constats : `3` Critical secrets + `4` High SAST/secrets + licences).
  - DefectDojo `3.6.201` local : **196 constats** cumulés sur 3 Engagements (`63 + 61 + 72`).

## Slide 10 — Démonstration en direct (5 min)
1. Montrer le diff `main..vulnerable-demo` (31 lignes, défauts isolés).
2. Montrer le run bloqué `51864054279` dans GitHub Actions (résumé du gate + arrêt staging).
3. Montrer le run vert sur `main` (`294b526`), la publication GHCR par digest, le SBOM CycloneDX et la signature Cosign vérifiée.

## Slide 11 — Limites & perspectives
- Non activés dans le périmètre actuel : cible de production distante (pas d’hôte/TLS fourni), import automatisé DefectDojo, notifications externes (Slack/e-mail/Telegram), calcul du MTTR et des faux positifs triés.
- Pistes d’évolution : archivage court des rapports expurgés, serveur de staging/prod dédié avec vérification Cosign avant `ansible-playbook`, OpenSSF Scorecard, provenance SLSA complète.

## Slide 12 — Conclusion & questions
- Chaîne DevSecOps fonctionnelle, reproductible et prouvée par des blocages réels.
- Double acquis : détection applicative (secrets + SAST) **et** durcissement réel de la supply chain (image Alpine, digest, SBOM, OIDC).
