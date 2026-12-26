# Architecture du démonstrateur DevSecOps

```mermaid
flowchart LR
    Dev[Développeur] --> Hook[pre-commit\nGitleaks + Ruff]
    Hook --> GH[GitHub\nmain + CODEOWNERS]
    GH --> CI[GitHub Actions\npermissions minimales]
    CI --> Tests[Lint + tests + couverture]
    CI --> Scan[Secrets + SAST + SCA\nTrivy FS + Hadolint]
    Scan --> Build[Build image multi-stage]
    Build --> IScan[Trivy image]
    IScan --> Stage[Ansible staging éphémère\nDocker Compose sur runner hébergé]
    Stage --> DAST[OWASP ZAP API]
    DAST --> Gate{Quality gate\naudit / block}
    Gate -->|push main et CI réussie| SBOM[Syft CycloneDX]
    SBOM --> GHCR[GHCR\nimage par digest]
    GHCR --> Sign[Cosign OIDC\nsignature + attestation SBOM]
    Sign --> Verify[Vérification identité workflow + issuer]
    Verify --> Prod[Déploiement production\nnon configuré]
    Gate -->|échec| Stop[Run échoue]
    Gate --> Artifacts[Artefacts 7j\nrapports expurgés + SBOM]
    Gate --> Notify[Job notify\nrésumé + webhook optionnel]
    Artifacts -. import manuel .-> DD[DefectDojo 3.6.201 local\n127.0.0.1:8080]
```

## Frontières réseau et confiance

- Le `compose.yaml` local lie l’application et PostgreSQL à `127.0.0.1`.
- Le staging CI s’exécute sur un runner GitHub hébergé, dans un environnement éphémère. Le test ZAP vise l’API sur le loopback du runner; aucun runner personnel ne rejoint le dépôt public.
- Le job d’analyse est limité à `contents: read`. Le job distinct de publication sur `main` reçoit `packages: write` et `id-token: write` afin de publier et signer. Le jeton GHCR est le `GITHUB_TOKEN` à durée limitée.
- Le digest d’image est vérifié par Cosign avec l’identité du workflow et l’émetteur OIDC GitHub Actions.
- La signature est produite après staging et gate dans le flux actuel. Il ne contient pas actuellement de déploiement production.

## Flux actuellement implémenté

1. Lint, tests, couverture et hooks.
2. Gitleaks, Semgrep, Bandit et Trivy filesystem.
3. Construction et scan de l’image; Hadolint et validation Compose.
4. Déploiement staging isolé par Ansible et scan ZAP.
5. Gate en mode audit par défaut ou blocage sur secret/High/Critical; erreur de scanner ou rapport manquant invalide le run.
6. Sur push `main` après succès, reconstruction, SBOM, publication GHCR, signature et vérification.

## Éléments restant à réaliser

Déployer le digest vérifié en production avec Ansible et un environnement GitHub protégé; automatiser l’import DefectDojo (actuellement manuel à partir de l’artefact `security-reports-<run_id>`); configurer le secret `NOTIFY_WEBHOOK_URL` si une alerte externe (Slack/Discord/e-mail) est souhaitée. Le scénario vulnérable/bloqué (`adb27a0`, run #16 `51864054279`, 5 min 10 s), le passage au vert de `main` (`294b526`, run #15 `51612535406`, 3 min 38 s), l’archivage court des artefacts et le job `notify` sont en place.
