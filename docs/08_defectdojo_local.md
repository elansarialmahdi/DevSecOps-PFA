# Tableau DefectDojo local

## État

Le workflow ne publie pas encore les rapports bruts vers DefectDojo. GitHub Actions affiche maintenant les comptes agrégés, et le fichier local Bandit est résumé dans metrics.csv. Cette procédure prépare un tableau de bord local indépendant; elle n’a pas été exécutée dans cette phase.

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

Créer une organisation, un produit, un engagement puis un test dans l’interface. Choisir Import Scan, le type correspondant (par exemple Bandit, Semgrep, Trivy ou ZAP) et le rapport JSON du scanner. Vérifier le commit, la branche, la date, le nombre et les sévérités. Faire le triage et la déduplication avant de calculer les faux positifs.

Le workflow ne conserve pas encore les rapports bruts. Pour les importer, il faudra soit les produire localement, soit ajouter un artefact d’Actions après avoir vérifié que son contenu ne révèle aucune donnée sensible. Ne jamais importer de secret réel.

## Sources

1. DefectDojo, Installation Open Source, https://docs.defectdojo.com/get_started/open_source/installation/ ; guide Docker Compose, https://github.com/DefectDojo/django-DefectDojo/blob/master/readme-docs/DOCKER.md (consultés le 23 décembre 2026).
