# Guide DefectDojo local — lancement, import et triage

## 1. Qu’est-ce que DefectDojo ?

**DefectDojo** est une plateforme open-source de gestion des vulnérabilités (*Application Security Posture Management*). Dans une chaîne DevSecOps, chaque scanner produit son propre fichier JSON ou XML dans un format différent (Gitleaks, Semgrep, Bandit, Trivy, OWASP ZAP, Syft). DefectDojo permet de :

- **Centraliser** tous les rapports d’un même run dans un seul tableau de bord.
- **Comparer** plusieurs versions ou branches (par exemple `vulnerable-demo` vs `main`) grâce aux *Engagements*.
- **Dédupliquer** les constats identiques signalés par plusieurs runs.
- **Trier** les alertes humaines (*Active*, *Verified*, *False Positive*, *Risk Accepted*, *Mitigated*) afin de calculer de vraies métriques (faux positifs confirmés, MTTR).

> DefectDojo ne remplace **pas** le quality gate GitHub Actions : le gate décide automatiquement si le pipeline bloque, tandis que DefectDojo sert au suivi, au triage et aux tableaux de bord.

---

## 2. Configuration locale utilisée dans ce PFA

DefectDojo `3.6.201` est installé dans un dossier séparé du dépôt : `C:\Users\Utilisateur\Desktop\DefectDojo-local`.

- Images épinglées dans `.env` (`NGINX_VERSION=3.6.201`, `DJANGO_VERSION=3.6.201`) :
  - `defectdojo-nginx:3.6.201@sha256:8f5267d55f80a81b5ed3ed2255ac05c88a8762dffbc4e54db350c8cb8e6323da`
  - `defectdojo-django:3.6.201@sha256:07519730ba3cbec3c7e656d41fd36c783ae94c37492c54220f46b021251c7d75`
- Ports `8080` et `8443` restreints à **`host_ip: "127.0.0.1"`** dans `docker-compose.yml` (jamais exposés sur le réseau local ou Internet).
- Les archives téléchargées depuis GitHub Actions sont rangées dans `work/actions-artifacts/<run_id>/` (ignoré par `.gitignore` et `.dockerignore`).

> La documentation officielle précise que le `docker-compose.yml` upstream sert à l’évaluation locale et n’est pas une configuration de production sans durcissement supplémentaire [1].

---

## 3. Installer DefectDojo local (première fois uniquement)

```powershell
$dojoDir = "C:\Users\Utilisateur\Desktop\DefectDojo-local"
git clone --depth 1 --branch 3.6.201 https://github.com/DefectDojo/django-DefectDojo.git $dojoDir
Set-Location $dojoDir
```

1. Créer `.env` dans `$dojoDir` :
   ```text
   NGINX_VERSION=3.6.201
   DJANGO_VERSION=3.6.201
   DD_PORT=8080
   DD_TLS_PORT=8443
   ```
2. Ouvrir `docker-compose.yml`, repérer les deux ports du service `nginx` (`8080` et `8443`) et ajouter `host_ip: "127.0.0.1"` à chacun d’eux.
3. Lancer la pile :
   ```powershell
   docker compose up -d
   ```

---

## 4. Démarrer, récupérer le mot de passe et arrêter DefectDojo

### Démarrer (lancements suivants)

```powershell
docker compose -f "C:\Users\Utilisateur\Desktop\DefectDojo-local\docker-compose.yml" --env-file "C:\Users\Utilisateur\Desktop\DefectDojo-local\.env" up -d
```

### Vérifier que les services tournent

```powershell
docker compose -f "C:\Users\Utilisateur\Desktop\DefectDojo-local\docker-compose.yml" ps
```

Le service `nginx` doit afficher `127.0.0.1:8080->8080/tcp, 127.0.0.1:8443->8443/tcp`.

### Lire le mot de passe administrateur initial

```powershell
docker compose -f "C:\Users\Utilisateur\Desktop\DefectDojo-local\docker-compose.yml" logs initializer | Select-String "Admin password:"
```

1. Ouvrir **http://127.0.0.1:8080**.
2. Se connecter avec l’utilisateur `admin` et le mot de passe affiché localement.
3. **Changer immédiatement le mot de passe** (menu profil en haut à droite → *Change Password*). Ne jamais copier ce mot de passe dans le dépôt.

### Arrêter sans perdre les données

```powershell
docker compose -f "C:\Users\Utilisateur\Desktop\DefectDojo-local\docker-compose.yml" stop
```

> Utiliser `docker compose down --volumes` **uniquement** si vous voulez effacer toute la base DefectDojo et repartir de zéro.

---

## 5. Importer les rapports GitHub Actions étape par étape

### Étape 1 — Télécharger les artefacts depuis GitHub Actions

1. Ouvrir le dépôt GitHub → onglet **Actions** → cliquer sur le run voulu (ex. `51867438011` sur `main`, ou un run `vulnerable-demo`).
2. Descendre jusqu’à la section **Artifacts**.
3. Télécharger :
   - `security-reports-<run_id>.zip` (contient les rapports JSON/XML/HTML expurgés; Gitleaks est déjà généré avec `--redact`).
   - `sbom-cyclonedx-<run_id>.zip` (uniquement sur `main`, contient `sbom.cdx.json`).

### Étape 2 — Déplacer et dézipper dans `work/` (hors Bureau et hors Git)

```powershell
$runId = "51867438011"  # remplacer par l'ID du run
$dest  = "C:\Users\Utilisateur\Desktop\DevSecOps-PFA\work\actions-artifacts\$runId"
New-Item -ItemType Directory -Force -Path "$dest\security-reports", "$dest\sbom" | Out-Null
Move-Item -Force "C:\Users\Utilisateur\Desktop\security-reports-$runId.zip" "$dest\"
Move-Item -Force "C:\Users\Utilisateur\Desktop\sbom-cyclonedx-$runId.zip" "$dest\"
Expand-Archive -Force "$dest\security-reports-$runId.zip" "$dest\security-reports"
Expand-Archive -Force "$dest\sbom-cyclonedx-$runId.zip" "$dest\sbom"
```

### Étape 3 — Créer le Product et l’Engagement dans DefectDojo

1. Dans DefectDojo, aller dans **Products → All Products → Add Product** (ou réutiliser `DevSecOps-PFA`).
   - **Name** : `DevSecOps-PFA`
   - **Product Type** : `DevSecOps` (à créer dans **Products → Product Types** si absent)
2. Ouvrir le produit `DevSecOps-PFA` → **Engagements → New Engagement**.
   - **Name** : par exemple `Run 51867438011 (main)` ou `Run <id> (vulnerable-demo)`
   - **Engagement Type** : `CI/CD`
   - **Status** : `In Progress`
   - Renseigner les dates de début et de fin, puis **Done**.

### Étape 4 — Importer chaque rapport (**Import Scan**)

Dans l’Engagement → menu **Import Scan Results** (ou **⋮ → Import Scan**), importer les fichiers un par un en respectant exactement le **Scan Type** :

| Fichier | Scan Type DefectDojo | Remarque |
| --- | --- | --- |
| `security-reports/gitleaks.json` | **`Gitleaks Scan`** | Déjà expurgé (`--redact`) en CI |
| `security-reports/semgrep.json` | **`Semgrep JSON Report`** | SAST Python (`p/python`) |
| `security-reports/bandit.json` | **`Bandit Scan`** | SAST Python (`app/`) |
| `security-reports/trivy.json` | **`Trivy Scan`** | Dépendances, licences, secrets, IaC (filesystem) |
| `security-reports/trivy-image.json` | **`Trivy Scan`** | Image conteneur finale + licences OS/Python |
| `zap-reports/zap.xml` | **`ZAP Scan`** | **Important : format XML requis** (généré par `-x zap.xml`) |
| `sbom/sbom.cdx.json` | **`CycloneDX Scan`** | Inventaire des composants logiciels (SBOM) |

> Si vous disposez d’un ancien run qui ne contient que `zap.json` (avant l’ajout de `-x zap.xml`), il faut le convertir en XML (`OWASPZAPReport`) avant import — comme fait pour le run `51867438011`.

---

## 6. Bien lire les résultats (point important pour la soutenance)

Dans l’Engagement `Run 51867438011 (main)` déjà importé (`http://127.0.0.1:8080/engagement/1`) :

- `Gitleaks Scan` = **0**, `Semgrep JSON Report` = **0**, `Bandit Scan` = **0**, `CycloneDX Scan` = **0** (942 composants), `ZAP Scan` = **7** (`4 Low`, `3 Info`, `0 High`).
- `Trivy Scan` affiche des constats **High** (`1` dans `trivy-fs.json`, `15` dans `trivy-image.json`) : **ce ne sont pas des CVE**, mais des **classifications de licences** restreintes (`LGPL-3.0-only` pour `psycopg`, `GPL` pour des paquets Alpine). Les vulnérabilités CVE sont bien à **0**.
- C’est pourquoi notre script `scripts/security_gate.py` sépare les `Vulnerabilities` et `Misconfigurations` (bloquantes en High/Critical) des `Licenses` (informatives).

> **Astuce démonstration** : créer un second Engagement `Run <id> (vulnerable-demo)` dans le même produit `DevSecOps-PFA` afin de montrer côte à côte dans le tableau de bord une branche bloquée (secrets + SAST High) et `main` propre.

---

## 7. Sécurité

- Ne jamais importer de **secret réel** dans DefectDojo.
- Garder l’interface uniquement sur `127.0.0.1:8080`.
- Conserver les artefacts GitHub Actions sur une rétention courte (**7 jours**).

## Sources

1. DefectDojo, Installation Open Source, https://docs.defectdojo.com/get_started/open_source/installation/ ; guide Docker Compose, https://github.com/DefectDojo/django-DefectDojo/blob/master/readme-docs/DOCKER.md (consultés le 23 décembre 2026).
