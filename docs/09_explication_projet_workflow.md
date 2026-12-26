# Guide complet — Comprendre le projet, DefectDojo et le workflow CI/CD

Ce document explique simplement l’ensemble du projet **DevSecOps-PFA** pour faciliter la prise en main et la préparation de la soutenance.

---

## 1. Vue d’ensemble du projet

Le dépôt met en place une **chaîne CI/CD sécurisée de bout en bout** autour d’une petite application de gestion de notes (`Notes API`) :

```text
app/                      Application web (HTML) + API REST FastAPI + accès PostgreSQL
db/init.sql               Schéma SQL initial
tests/                    Tests unitaires (API + quality gate)
Dockerfile                Image multi-stage durcie (Alpine, non-root, sans pip, HEALTHCHECK)
compose.yaml              Exécution locale/staging (ports sur 127.0.0.1 uniquement)
ansible/deploy-staging.yml Déploiement automatisé du staging éphémère
scripts/                  Installateurs vérifiés (SHA-256) + quality gate Python
.pre-commit-config.yaml   Contrôles locaux avant commit (Gitleaks, Ruff)
.github/workflows/ci.yml  Pipeline GitHub Actions complet (3 jobs)
.github/CODEOWNERS        Revue propriétaire sur les fichiers sensibles
docs/                     Livrables en français + guides
metrics.csv               Mesures réelles collectées sur les runs GitHub Actions
```

### Principe clé : deux branches isolées

- **`main`** : code propre et corrigé. Passe le quality gate en mode `block`, publie l’image vers GHCR par digest, génère le SBOM et signe l’image.
- **`vulnerable-demo`** : même base Alpine propre, avec **seulement 2 fichiers modifiés** (`app/main.py` et `app/vulnerable_demo.py`) introduisant un jeton GitHub **factice** et une injection shell (`subprocess.run(..., shell=True)`). Sert à prouver que le gate bloque les vraies vulnérabilités sans bruit OS.

---

## 2. Sécurité du conteneur (`Dockerfile` et `compose.yaml`)

- **Image de base épinglée par digest** : `python:3.13-alpine@sha256:2dafa4c9...` (`3.13.18-alpine3.25`). Évite les changements silencieux d’image.
- **Build multi-stage** :
  - Stage `builder` : installe uniquement les 3 vraies dépendances (`fastapi`, `psycopg[binary]`, `uvicorn`) dans `/opt/venv`, puis **désinstalle `pip`**.
  - Stage `runtime` : lance `apk upgrade --no-cache` (corrige les CVE Alpine), supprime `pip` et `ensurepip` du Python système, crée l’utilisateur non-root **`app` (`10001:10001`)**, copie `/opt/venv` et `app/`.
- **Résultat mesuré** : image réduite de **310 Mo (Debian 13.8) → 117 Mo (Alpine)** et **62 vulnérabilités High → 0 High / 0 Critical**.
- **`HEALTHCHECK`** : vérifie `http://127.0.0.1:8000/api/health` avec la bibliothèque standard Python (corrige l’alerte Trivy `DS-0026`).
- **Durcissement Compose** : `read_only: true`, `tmpfs: /tmp`, `cap_drop: ALL`, `no-new-privileges: true`, ports liés à **`127.0.0.1`** uniquement.

---

## 3. Rôle de DefectDojo dans le projet

Les scanners produisent chacun leur rapport brut (JSON/XML). Sans outil central :

- Les rapports sont dispersés dans des artefacts temporaires.
- Il est difficile de comparer la branche vulnérable et `main`, ou de suivre les faux positifs.

**DefectDojo** (`3.6.201`, local sur `http://127.0.0.1:8080`) résout cela en :

1. Regroupant tous les rapports dans un produit (`DevSecOps-PFA`) découpé par run (`Engagement`).
2. Permettant le triage manuel (*Active*, *False Positive*, *Risk Accepted*, *Mitigated*).
3. Distinguant facilement les **CVE** des **classifications de licences** (ex. `psycopg` `LGPL-3.0-only` classée `High` par Trivy comme licence restreinte, alors que les CVE sont à `0`).

Procédure complète : voir [08_defectdojo_local.md](./08_defectdojo_local.md).

---

## 4. Explication détaillée de `.github/workflows/ci.yml`

Le workflow comporte **3 jobs** exécutés sur des runners GitHub hébergés et éphémères (jamais de runner personnel sur un dépôt public).

### En-tête global

- `on: [push, pull_request]` : s’exécute à chaque push et chaque Pull Request.
- `permissions: contents: read` : principe du moindre privilège par défaut.
- `SECURITY_GATE_MODE: ${{ vars.SECURITY_GATE_MODE || 'audit' }}` : **un seul réglage** (variable Actions) permet de passer de `audit` (alerte sans bloquer) à `block` (bloquant).
- `concurrency` : annule automatiquement un ancien run si un nouveau commit arrive sur la même branche.

### Job 1 — `lint-and-test` (`permissions: contents: read`)

| Étape | Rôle |
| --- | --- |
| `actions/checkout` (SHA épinglé) | Récupère le code avec `persist-credentials: false`. |
| `actions/setup-python` (SHA épinglé) | Installe Python `3.13` avec cache pip. |
| `pip install -r requirements-dev.txt` | Installe l’app + outils de test/lint/SAST. |
| `ruff check .` | Vérifie le style et les erreurs statiques Python. |
| `coverage run --branch --source=app -m pytest` | Exécute les 10 tests unitaires avec couverture de branches et publie le tableau Markdown dans le résumé. |
| `pre-commit run --all-files` (`SKIP=gitleaks`) | Rejoue les hooks Ruff (Gitleaks tourne juste après avec rapport JSON expurgé). |
| **Hadolint** (image épinglée par digest) | Vérifie les bonnes pratiques du `Dockerfile`. |
| `docker compose config --quiet` | Valide la syntaxe et le schéma de `compose.yaml`. |
| `install-gitleaks.sh` / `install-trivy.sh` | Installe Gitleaks et Trivy avec **vérification SHA-256**. |
| `security_gate.py` (`stage=static`) | Lance **Gitleaks** (`--redact`), **Semgrep**, **Bandit**, **Trivy FS** (vuln, licences, secrets, IaC). Échoue si un outil plante ou produit un JSON invalide. |
| `docker compose build app` | Construit l’image applicative durcie. |
| `security_gate.py` (`stage=image`) | Lance **Trivy image** sur `devsecops-pfa-app:local`. |
| `ansible-playbook ansible/deploy-staging.yml` | Déploie le staging temporaire sur le runner hébergé (loopback uniquement). |
| **OWASP ZAP API scan** (image épinglée par digest) | Attaque dynamiquement l’API OpenAPI sur `127.0.0.1:8000` et génère `zap.json`, **`zap.xml`** (pour DefectDojo) et `zap.html`. |
| `security_gate.py` (`stage=gate`) | Agrège **tous** les rapports, affiche les comptes par sévérité et le tableau Trivy High/Critical. En mode `block`, échoue (`exit 1`) sur **tout secret** ou **tout finding High/Critical**. |
| `actions/upload-artifact` (SHA épinglé, `if: always()`) | Archive les rapports expurgés (`security-reports-<run_id>`) pendant **7 jours** même en cas d’échec. |
| `docker compose down --volumes` (`if: always()`) | Nettoie systématiquement la pile de staging éphémère. |

### Job 2 — `publish-and-sign` (`needs: lint-and-test`, uniquement `push` sur `main`)

Permissions élevées **uniquement** pour ce job : `contents: read`, `packages: write`, `id-token: write`.

1. Reconstruit l’image applicative.
2. Installe **Syft** (vérifié SHA-256) et génère le SBOM CycloneDX **`sbom.cdx.json`**.
3. Archive `sbom.cdx.json` pendant 7 jours (`sbom-cyclonedx-<run_id>`).
4. Se connecte à **GHCR** avec `GITHUB_TOKEN` (éphémère) et pousse l’image en enregistrant son **digest immuable `sha256:...`**.
5. Installe **Cosign** (vérifié SHA-256).
6. **Signe** l’image par digest en mode **keyless (OIDC)** et **attache le SBOM** comme attestation.
7. **Vérifie** la signature et l’attestation en exigeant l’identité exacte du workflow (`ci.yml@refs/heads/main`) et l’émetteur OIDC GitHub Actions.
8. Se déconnecte de GHCR (`if: always()`).

### Job 3 — `notify` (`needs: [lint-and-test, publish-and-sign]`, `if: always()`)

Permissions : **`permissions: {}`** (aucune permission).

1. Calcule le statut global (`SUCCESS` ou `FAILURE`).
2. Émet une annotation GitHub Actions (`::notice` ou `::error`).
3. Publie un tableau récapitulatif dans le résumé du run (branche, commit, mode de gate, statut de chaque job, lien direct).
4. Si le secret `NOTIFY_WEBHOOK_URL` est configuré, envoie une notification JSON construite proprement via Python (aucun secret ni rapport brut transmis).

---

## 5. Comment fonctionne le *fail-closed* dans `scripts/security_gate.py`

Le gate refuse de compter une erreur comme un succès :

- Scanner absent, code de retour non nul, rapport manquant ou JSON invalide → **`exit 2`** (dans les modes `audit` **et** `block`).
- Mode `SECURITY_GATE_MODE` inconnu → **`exit 2`**.
- Mode `audit` → affiche tous les constats, n’échoue pas sur les findings seuls.
- Mode `block` → échoue (**`exit 1`**) dès qu’un **secret** ou un finding **High/Critical** (Semgrep, Bandit, Trivy vuln/misconfig, ZAP) est présent.
- Les erreurs de disponibilité ou les **licences** ne sont pas confondues avec des CVE.
