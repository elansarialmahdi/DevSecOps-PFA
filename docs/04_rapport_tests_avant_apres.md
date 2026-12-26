# Rapport de tests — état avant / après DevSecOps

## Périmètre des preuves

Ce rapport distingue strictement les valeurs réellement observées (runs GitHub Actions, sorties locales) des mesures encore absentes. Aucune valeur n’a été estimée ni inventée.

Les runs clés archivés dans `metrics.csv` sont :
- **`e523a3e`** : premier run staging + ZAP réussi (2 min 25 s).
- **`51468647008`** : ancien run `vulnerable-demo` en mode `audit` sur base Debian 13.8 (6 secrets, 61 High — pollué par les CVE Debian).
- **`51488840398`** (`5a769c5`) : échec à Hadolint `DL3059` (38 s) — instruction `RUN` dupliquée dans le Dockerfile.
- **`51609230828`** (`8b8c2cf`, run #14, **2 min 16 s**) : échec du quality gate en mode `block` sur `main` (base Debian 13.8) : **0 secret, 0 Critical, 62 High** provenant uniquement de Trivy (53 CVE Debian 13.8 sans correctif + 7 CVE Python vendored dans `pip`/`setuptools` + doublons exacts).
- **`51612535406`** (`294b526`, run #15, **3 min 38 s**, base `python:3.13-alpine` patchée, sans `pip`/`ensurepip`) : run `block` **réussi** (CI + `publish-and-sign`) : **0 secret, 0 Critical, 0 High, 0 Medium, 6 Low**, tableau Trivy High/Critical **vide**, couverture **74 %** (55 stmts, 13 miss, 2 branches). Scan local Trivy `0.77.0` de l’image = **0 High / 0 Critical vulnérabilités, 0 misconfiguration, 0 secret**, taille **117 Mo** (contre 310 Mo en Debian).
- **`51864054279`** (`adb27a0`, run #16, `vulnerable-demo`, même base Alpine patchée que `main`) : run `block` **bloqué proprement** en **5 min 10 s** uniquement à cause des défauts volontaires de `app/vulnerable_demo.py`.
- **`51865304382`** (`7d56835`, run #17, **3 min 15 s**, `main`) : reproduction verte identique en mode `block` (`0/0/0/6`, `0` secret, `74 %`).
- **`51869334733`** (`590ba9c`, **3 min 26 s**, `main`, avec `HEALTHCHECK` + `zap.xml` natif + artefacts + job `notify`) : **succès complet** en mode `block` (**`0` secret, `0/0/0/4`**, `Low` abaissé de `6 → 4` après suppression de `DS-0026`), `publish-and-sign=success`, `notify=SUCCESS`, **2 artefacts** importés dans DefectDojo **Engagement 2**.
- **`51869816533`** (`62d7e83`, **5 min 44 s**, `vulnerable-demo`, avec `HEALTHCHECK` + `zap.xml` natif + artefact + job `notify`) : **échec bloqué proprement** en mode `block` (**`5` secrets, `0/2/0/8`**, `Low` abaissé de `10 → 8`), `publish-and-sign=skipped`, `notify=FAILURE`, **1 artefact** importé dans DefectDojo **Engagement 3**.

## Comparaison finale avant / après (avec `HEALTHCHECK`, `zap.xml` natif, `notify` et DefectDojo)

| Indicateur | `vulnerable-demo` (`62d7e83`, run `51869816533`) | `main` (`590ba9c`, run `51869334733`) |
| --- | ---: | ---: |
| Statut global / `notify` | **FAILURE (exit 1)** | **SUCCESS** |
| `publish-and-sign` | `skipped` | `success` |
| Durée totale | **5 min 44 s** | **3 min 26 s** |
| Couverture | **75 %** (`65` stmts, `15` miss, `2` br) | **74 %** (`55` stmts, `13` miss, `2` br) |
| Secrets (gate) | **5** (`Trivy=3`, `Gitleaks=2`) | **0** |
| Critical / High / Medium / Low (gate) | **0 / 2 / 0 / 8** | **0 / 0 / 0 / 4** |
| Artefacts Actions (7 j) | 1 (`security-reports-51869816533`, `46,7 Ko`) | 2 (`security-reports` `41,9 Ko` + `sbom` `73,9 Ko`) |
| DefectDojo Engagement | **#3** (`72` constats : `3` Crit secrets, `4` High SAST/secrets + `16` High licences, `2` Med, `36` Low, `11` Info) | **#2** (`61` constats : `0` Crit, `0` CVE, `0` SAST, `16` High licences, `2` Med, `32` Low, `11` Info) |

## Comparaison avant / après (base Alpine identique, mode `block`)

| Indicateur | `vulnerable-demo` (`adb27a0`, run #16 `51864054279`) | `main` (`294b526`, run #15 `51612535406`) | Interprétation |
| --- | ---: | ---: | --- |
| Mode du quality gate | `block` | `block` | Même politique de blocage |
| Résultat du workflow | **Failure (bloqué, code 1)** | **Success** (`CI` + `publish-and-sign`) | Le gate bloque le code vulnérable et livre `main` |
| Secrets détectés | **5** (Trivy=3, Gitleaks=2) | **0** | Jeton GitHub factice `DEMO_GITHUB_TOKEN` retiré |
| Critical | **0** | **0** | — |
| High | **2** (Semgrep=1, Bandit=1 `B602`) | **0** | Injection `shell=True` corrigée |
| Medium | **0** | **0** | — |
| Low | **10** | **6** | Constats mineurs non bloquants |
| Trivy vulnérabilités High/Crit | **0** | **0** | Base Alpine patchée : zéro bruit CVE OS/Python |
| Détail par outil (Semgrep / Bandit / ZAP) | 1 / 3 / 9 (0 High ZAP) | non fourni dans le résumé | Détail console de `51612535406` non archivé |
| Durée totale du run | **5 min 10 s** (`lint-and-test`: 4 min 58 s) | **3 min 38 s** (inclut `publish-and-sign`) | ZAP = 3 min 37 s sur le run #16 |
| Couverture (statements+branches) | **75 %** (65 stmts, 15 miss, 2 branches) | **74 %** (55 stmts, 13 miss, 2 branches) | `app/database.py`: 45 %, `app/main.py`: 91-92 % |
| Publication GHCR / SBOM / Signature | Ignoré (branche non `main`, gate KO) | **Exécuté (run vert)** | Seule l’image conforme sur `main` est publiée |
| Faux positifs confirmés | Non mesuré | Non mesuré | Triage humain DefectDojo à réaliser |
| MTTR (détection → correctif) | Non mesuré | Non mesuré | Nécessite horodatages de triage/correctif |

## Réduction des vulnérabilités d’image (Debian 13.8 → Alpine 3.25 patchée)

| Indicateur | `main` Debian (`8b8c2cf`, run `51609230828`) | `main` Alpine (`294b526`, local Trivy `0.77.0` + `adb27a0` CI) |
| --- | ---: | ---: |
| Taille de l’image applicative | 310 Mo | **117 Mo** (-62 %) |
| Trivy vulnérabilités totales | 232 | **0** |
| Trivy High / Critical | **62** (53 Debian sans correctif + 7 Python `pip`/`setuptools` + doublons) | **0** |
| Trivy secrets (image) | 0 | **0** |
| Trivy misconfigurations High/Critical (image) | 0 | **0** |

## Détail des étapes observées sur le run bloqué `51864054279` (`adb27a0`)

| Étape | Durée observée | Résultat |
| --- | ---: | --- |
| Collecte des scans statiques (Gitleaks, Semgrep, Bandit, Trivy FS) | 9 s | OK |
| Build image applicative (Alpine) | 16 s | OK |
| Installation Ansible | 2 s | OK |
| Scan Trivy de l’image | 2 s | OK |
| Déploiement staging isolé via Ansible | 20 s | OK |
| Scan OWASP ZAP API | 3 min 37 s | OK |
| Quality gate final (`block`) | < 1 s | **KO (exit code 1)** |
| Arrêt pile staging éphémère (`if: always()`) | 1 s | OK |

## Incidents pipeline réels documentés

- **`f2e40b3`** : échec de publication GHCR (`denied`) — corrigé par `6843740` (nom d’image normalisé).
- **`5a769c5`** (run `51488840398`, 38 s) : échec Hadolint `DL3059` (`RUN` consécutifs dans `Dockerfile`) — corrigé par `8b8c2cf` (+ déduplication `requirements.txt`).
- **`8b8c2cf`** (run `51609230828`) : blocage par 62 High Trivy — corrigé par `294b526` (passage à `python:3.13-alpine` épinglé par digest, `apk upgrade --no-cache`, retrait de `pip`/`ensurepip` du runtime, nettoyage de `requirements.txt`, durcissement de `.dockerignore`).

## Mesures restant à compléter

1. Relever si besoin le digest GHCR exact et le détail par scanner du run `51612535406` (`294b526`).
2. Importer les rapports JSON expurgés dans DefectDojo local pour documenter le triage et calculer un taux de faux positifs réel.
3. Ne jamais remplacer une cellule « non fourni » ou « Non mesuré » par une estimation.
