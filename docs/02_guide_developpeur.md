# Guide développeur

## Prérequis

Windows 10/11 avec Docker Desktop démarré, Git, Python 3.13 et PowerShell. Les commandes supposent le dépôt `C:\Users\Utilisateur\Desktop\DevSecOps-PFA`.

## Installation et lancement local

```powershell
Set-Location C:\Users\Utilisateur\Desktop\DevSecOps-PFA
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
pre-commit install
pre-commit run --all-files
docker compose up --build
```

Ouvrir `http://127.0.0.1:8000` et `http://127.0.0.1:8000/docs`. L’application et PostgreSQL sont publiés uniquement sur loopback. Pour arrêter la pile, dans un autre terminal : `docker compose down`. L’arrêt de Docker local n’arrête pas les runners GitHub Actions.

## Tests et couverture

Dans l’environnement virtuel actif :

```powershell
python -m ruff check .
python -m pytest -q
coverage run --branch --source=app -m pytest -q
coverage report -m
```

`coverage` est épinglé dans `requirements-dev.txt`. Le workflow écrit le tableau de couverture dans le résumé du run GitHub. La couverture mesure le code exercé par ces tests; elle ne prouve pas l’absence de défauts.

## Workflow GitHub et mode du gate

Le workflow `.github/workflows/ci.yml` démarre avec `SECURITY_GATE_MODE=audit` si la variable Actions `SECURITY_GATE_MODE` n’existe pas. Pour activer le mode bloquant, ouvrir **Settings → Secrets and variables → Actions → Variables**, créer ou modifier `SECURITY_GATE_MODE` et mettre `block`. Une valeur invalide fait échouer le gate.

Les erreurs de scanner, rapports absents et JSON invalides sont des erreurs de pipeline dans les deux modes. En mode `block`, un secret ou un résultat High/Critical bloque. Les runs sur `main` qui passent staging et le gate exécutent ensuite la publication/signature GHCR.

## Faire une modification

1. Créer une branche de travail depuis `main`.
2. Écrire ou modifier les tests liés au changement.
3. Lancer Ruff, pytest, coverage et `pre-commit run --all-files`.
4. Vérifier les rapports des scanners et documenter toute exception selon la politique de sécurité.
5. Ouvrir une pull request et vérifier le run Actions. Ne jamais publier de secret réel dans une branche, un test ou un rapport.

## Dépannage courant

- `Activate.ps1` introuvable : vérifier que le terminal est dans le dossier du dépôt et que `.venv` existe; lancer `Get-ChildItem .venv\Scripts`.
- Port local occupé : fermer le processus qui écoute sur le port 8000 ou arrêter la pile Compose, puis vérifier `docker compose ps`.
- Pas de cible push : configurer `origin` sur le dépôt GitHub puis `git push -u origin main` (déjà fait pour ce dépôt).
- Push GHCR refusé : vérifier d’abord `ghcr.io/${GITHUB_REPOSITORY,,}`, `packages: write`, puis l’accès Actions du package GHCR s’il existe.
- Job staging en panne : ouvrir l’étape qui a échoué. Ne pas contourner un scanner en supprimant la validation de son rapport.

## Limites à connaître

Le staging CI est temporaire et local au runner; il n’est pas un serveur public. Aucun déploiement production n’est activé faute de cible et d’informations de connexion. Les rapports expurgés (`security-reports-<run_id>`) et le SBOM (`sbom-cyclonedx-<run_id>`) sont archivés 7 jours dans Actions pour import dans DefectDojo `3.6.201` local (`docs/08_defectdojo_local.md`), et un job `notify` (`permissions: {}`) résume le statut du run (webhook optionnel via le secret `NOTIFY_WEBHOOK_URL`). La branche `vulnerable-demo` (`adb27a0`, run #16 `51864054279`) démontre le blocage propre en mode `block`.
