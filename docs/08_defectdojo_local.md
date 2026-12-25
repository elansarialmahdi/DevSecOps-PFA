# Tableau DefectDojo local

## État

Le workflow GitHub Actions archive désormais les rapports JSON expurgés (`security-reports-<run_id>`, rétention 7 jours, Gitleaks exécuté avec `--redact`) ainsi que le SBOM CycloneDX (`sbom-cyclonedx-<run_id>`) pour faciliter l’import manuel dans DefectDojo local. DefectDojo `3.6.201` est préparé en local dans `C:\Users\Utilisateur\Desktop\DefectDojo-local` avec :

- `defectdojo-nginx:3.6.201@sha256:8f5267d55f80a81b5ed3ed2255ac05c88a8762dffbc4e54db350c8cb8e6323da`
- `defectdojo-django:3.6.201@sha256:07519730ba3cbec3c7e656d41fd36c783ae94c37492c54220f46b021251c7d75`
- Ports `8080` et `8443` restreints à `host_ip: "127.0.0.1"` (écoute loopback uniquement).

La documentation DefectDojo propose Docker Compose pour une évaluation locale et précise que le Compose upstream n’est pas une configuration de production sans adaptation [1]. L’application doit rester accessible depuis le poste local uniquement.

## Lancement Windows

1. Utiliser un dossier distinct du projet, par exemple C:\Users\Utilisateur\Desktop\DefectDojo-local.
2. Ouvrir PowerShell :

~~~powershell
$dojoDir = "C:\Users\Utilisateur\Desktop\DefectDojo-local"
git clone --depth 1 https://github.com/DefectDojo/django-DefectDojo.git $dojoDir
Set-Location $dojoDir
~~~

3. Avant le lancement, ouvrir docker-compose.yml, trouver le service nginx et remplacer sa publication du port 8080 par 127.0.0.1:8080:8080. Cela évite une écoute sur toutes les interfaces de la machine.
4. Démarrer et lire le mot de passe initial :

~~~powershell
docker compose up -d
docker compose logs initializer | Select-String "Admin password:"
~~~

5. Ouvrir http://127.0.0.1:8080, se connecter avec l’administrateur initial et changer immédiatement son mot de passe. Garder ce secret hors du dépôt.
6. Pour arrêter sans supprimer les données, exécuter docker compose stop ou docker compose down. La commande docker compose down --volumes efface aussi les données; ne l’utiliser que si la base locale doit être supprimée.

Pour une reproduction de soutenance, relever le tag de release et les digests des images utilisées. Ne pas présenter les tags mobiles du Compose de développement comme une configuration durcie de production.

## Import manuel

Depuis un run GitHub Actions, télécharger l’artefact `security-reports-<run_id>` (dézipper localement; Gitleaks est déjà expurgé avec `--redact`). Créer une organisation, un produit, un engagement puis un test dans l’interface DefectDojo. Choisir **Import Scan**, le type correspondant (`Bandit Scan`, `Semgrep JSON Report`, `Trivy Scan`, `ZAP Scan`, `Gitleaks Scan`) et le fichier JSON du scanner. Vérifier le commit, la branche, la date, le nombre et les sévérités. Faire le triage et la déduplication avant de calculer les faux positifs.

Ne jamais importer de secret réel ni conserver les rapports en public au-delà de la rétention courte (7 jours).

## Sources

1. DefectDojo, Installation Open Source, https://docs.defectdojo.com/get_started/open_source/installation/ ; guide Docker Compose, https://github.com/DefectDojo/django-DefectDojo/blob/master/readme-docs/DOCKER.md (consultés le 23 décembre 2026).
