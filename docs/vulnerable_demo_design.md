# Branche vulnérable de démonstration

Branche `vulnerable-demo`, commit actuel `adb27a0` (alignée sur la base `python:3.13-alpine` patchée de `main` afin d’isoler uniquement les défauts applicatifs).

Le fichier `app/vulnerable_demo.py` contient deux défauts intentionnels, absents de `main` :

1. Un jeton GitHub factice dans le code (`DEMO_GITHUB_TOKEN`), destiné au scan de secrets (Gitleaks et Trivy secrets). Il n’est pas valide et ne doit jamais être remplacé par une vraie valeur.
2. Un appel `subprocess.run(..., shell=True)` alimenté par un paramètre HTTP (`/api/demo/ping`), détecté en **High** par Bandit (`B602`, CWE-78) et Semgrep.

Preuve réelle en mode `block` (run GitHub Actions `51864054279`, `adb27a0`, 5 min 10 s) : le quality gate échoue (`exit code 1`) avec **5 secrets** (Gitleaks=2, Trivy=3), **2 High** (Semgrep=1, Bandit=1), **0 Critical**, **10 Low**, **0 vulnérabilité Trivy** et **9 alertes ZAP (0 High)**. Le staging éphémère est nettoyé (`if: always()`). Ne jamais fusionner cette branche dans `main` ni la déployer hors laboratoire local.
