# Démonstrateur DevSecOps

Ce dépôt commence par une application web minimale: une page HTML, une API REST FastAPI et PostgreSQL. La chaîne CI de cette première phase installe les dépendances, lance Ruff et exécute les tests unitaires.

## Prérequis

- Python 3.13
- Docker Compose v2

## Lancer en local avec Docker Compose

La pile publie l'API et PostgreSQL uniquement sur la machine locale. Pour tout lancer:

```sh
docker compose up --build
```

Ouvrir <http://127.0.0.1:8000>. Pour arrêter les conteneurs:

```sh
docker compose down
```

La configuration PostgreSQL `trust` reste réservée à cette démonstration locale.

## Lancer l'API directement en Python

1. Démarrer PostgreSQL:

   ```sh
   docker compose up -d --wait db
   ```

2. Créer un environnement Python et installer les dépendances:

   ```sh
   python -m venv .venv
   # Linux/macOS
   . .venv/bin/activate
   # Windows PowerShell: .venv\Scripts\Activate.ps1
   python -m pip install -r requirements-dev.txt
   ```

3. Démarrer l'application en écoute locale:

   ```sh
   # Linux/macOS
   DATABASE_URL=postgresql://notes@localhost:5432/notes uvicorn app.main:app --reload --host 127.0.0.1
   # Windows PowerShell
   $env:DATABASE_URL = "postgresql://notes@localhost:5432/notes"
   uvicorn app.main:app --reload --host 127.0.0.1
   ```

Ouvrir <http://127.0.0.1:8000>. L'API est décrite sur <http://127.0.0.1:8000/docs>.

## Vérifications locales

```sh
ruff check .
pytest
```

Les tests unitaires remplacent le magasin PostgreSQL par un faux magasin en mémoire. Le service Compose est réservé au développement local: il n'écoute que sur `127.0.0.1` et utilise l'authentification `trust`. Ne réutilisez pas cette configuration pour un environnement partagé ou de production; elle sera remplacée par la configuration de déploiement sécurisée dans les phases suivantes.

## Contrôles de sécurité (phase 2)

- Installer les hooks locaux: `pre-commit install`.
- Lancer les hooks sur tous les fichiers: `pre-commit run --all-files`.
- Le workflow GitHub Actions exécute Gitleaks, Semgrep, Bandit et Trivy. Il démarre avec `SECURITY_GATE_MODE=audit`; créer une variable Actions du même nom avec la valeur `block` pour bloquer les secrets et les résultats High/Critical.
- Une erreur de scanner, un rapport absent ou un rapport JSON invalide fait échouer le job dans les deux modes.

Les rapports sont écrits dans le répertoire temporaire du runner et les rapports Gitleaks sont expurgés (`--redact`). Gitleaks 8.30.1 a un avis concernant les permissions de rapports quand ceux-ci contiennent des secrets; l'expurgation évite d'écrire les valeurs détectées dans le rapport. Les versions des outils sont épinglées dans la configuration.

## Conteneur et IaC (phase 3)

- Le Dockerfile utilise deux étapes, une image Python épinglée par digest et un utilisateur non-root au runtime.
- L'image de l'API est en lecture seule, sans capacités Linux et publiée uniquement sur `127.0.0.1:8000` en local.
- CI vérifie Dockerfile avec Hadolint, valide Compose, construit l'image et ajoute les analyses Trivy des dépendances, licences, secrets, configurations et image.

## Déploiement de staging et DAST (phase 4)

- GitHub-hosted Actions déploie la pile temporaire sur son propre runner avec `ansible/deploy-staging.yml`; aucun runner personnel n'est utilisé.
- OWASP ZAP exécute un scan actif limité à l'API OpenAPI de ce staging éphémère. Le service n'est publié que sur l'interface loopback du runner.
- La qualité finale agrège les rapports statiques, image et ZAP. Le JSON ZAP absent ou invalide fait échouer le job; en mode `block`, les alertes ZAP High comptent avec les autres findings High/Critical.
- Le job arrête et supprime les conteneurs et volumes temporaires même en cas d'échec.

## Signature et SBOM de l’image (phase 5)

Sur un push vers `main`, après la réussite du job de CI et du contrôle DAST, un job séparé reconstruit l’image, génère `sbom.cdx.json` au format CycloneDX avec Syft, pousse l’image vers GHCR et la signe par digest avec Cosign keyless. Le SBOM est attaché comme attestation à ce même digest. Le job vérifie la signature et l’attestation en exigeant l’identité du workflow `ci.yml` sur `main` et l’émetteur OIDC GitHub Actions. Les binaires Syft et Cosign sont vérifiés par SHA-256 avant exécution.

Le job de publication n’existe que sur `main`; son jeton dispose de `packages: write` et `id-token: write`, tandis que le job de CI conserve `contents: read`. L’image est référencée par digest dans les journaux. Cette phase ne déploie pas encore sur un serveur de production: aucun hôte, compte SSH ni procédure TLS de production n’a été fourni. Une fois la cible choisie, le déploiement devra utiliser ce digest et vérifier la signature avant l’application Ansible.

`CODEOWNERS` demande une revue du mainteneur pour les changements de workflow, déploiement et contrôles de sécurité. Pour rendre cette protection effective, activer dans les paramètres de protection de `main` l’exigence d’une approbation de propriétaire de code; avec un compte unique, la règle ne fournit pas une revue indépendante.
## Livrables PFA — phase 6

Les livrables rédigés en français se trouvent dans `docs/` : cahier des charges et état de l’art (références OWASP, NIST SP 800-218 et SLSA), diagramme d’architecture, guide développeur, politique de sécurité, rapport de tests avant/après, rapport final, plan de présentation (`docs/06_plan_presentation.md`), script de démonstration (`docs/07_script_demo_live.md`), guide DefectDojo pas à pas (`docs/08_defectdojo_local.md`) et explication complète du projet et du workflow (`docs/09_explication_projet_workflow.md`). Les observations réellement disponibles et les mesures manquantes sont listées dans `docs/04_rapport_tests_avant_apres.md` et `metrics.csv`.

L’image applicative utilise désormais `python:3.13-alpine` épinglée par digest (`apk upgrade --no-cache`, sans `pip`/`ensurepip` au runtime, **117 Mo** contre 310 Mo). En mode `block`, `main` (`294b526`, run #15 `51612535406`, 3 min 38 s) passe au vert, et `vulnerable-demo` (`adb27a0`, run #16 `51864054279`, 5 min 10 s) est bloquée proprement sur les seuls défauts intentionnels (5 secrets, 2 High SAST, 0 CVE Trivy).

Le workflow archive désormais les rapports expurgés (`security-reports-<run_id>`) et le SBOM CycloneDX (`sbom-cyclonedx-<run_id>`) pendant 7 jours via `actions/upload-artifact` épinglé par SHA, et inclut un job `notify` (`permissions: {}`) qui publie un résumé de statut et envoie optionnellement un webhook si le secret `NOTIFY_WEBHOOK_URL` est défini. Voir `docs/08_defectdojo_local.md` pour DefectDojo `3.6.201` local (écoute `127.0.0.1` uniquement) et `docs/vulnerable_demo_design.md` pour la branche de test. Le déploiement production reste désactivé faute de cible distante.
