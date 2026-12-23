# Plan de soutenance

## Diapositive 1 — Titre et problématique

Mise en place d’une chaîne CI/CD sécurisée (DevSecOps); comment intégrer les contrôles sans retarder la livraison?

## Diapositive 2 — Contexte et objectifs

Menaces sur le code et la chaîne; objectifs du sujet; critères de réception.

## Diapositive 3 — État de l’art

DevSecOps/shift-left; OWASP CI/CD Security Risks; NIST SP 800-218; SLSA. Expliquer les limites d’un scanner seul.

## Diapositive 4 — Application de démonstration

FastAPI, page web, PostgreSQL; architecture Docker Compose; ports loopback.

## Diapositive 5 — Architecture pipeline

Diagramme `architecture.md`; runner GitHub hébergé; moindre privilège; séparation CI et publication.

## Diapositive 6 — Contrôles source et dépendances

pre-commit, Gitleaks, Semgrep, Bandit, Trivy, Hadolint. Rôle de chaque scanner.

## Diapositive 7 — Staging et DAST

Playbook Ansible local au runner; ZAP API scan; durée et findings relevés depuis le run réel.

## Diapositive 8 — Quality gate

Mode audit, bascule block; secrets et High/Critical; panne scanner échoue toujours; exceptions.

## Diapositive 9 — SBOM et signature

Syft CycloneDX; GHCR par digest; Cosign keyless OIDC; vérification identité workflow et attestation.

## Diapositive 10 — Résultats mesurés

9 tests; couverture locale 74 % combinée; ancien run 2 min 25 s. Présenter uniquement les findings par sévérité exportés de la démo et préciser les limites de mesure.

## Diapositive 11 — Démonstration

Commit vulnérable → gate block rouge → correction → gate vert → image signée. La branche locale existe; ne pas annoncer la preuve bloquée/corrigée avant d’avoir poussé et enregistré les runs.

## Diapositive 12 — Limites et suites

DefectDojo, déploiement production, notifications, MTTR et faux positifs à finaliser. Conclusion et questions.

## Sources

OWASP DevSecOps Guideline, OWASP CI/CD Security Cheat Sheet, NIST SP 800-218, SLSA, GitHub Actions, Sigstore Cosign, Syft et OWASP ZAP (liens dans le cahier des charges).
