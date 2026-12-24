# Script de démonstration en direct

## Préparation

1. Vérifier que `main` est corrigée et que les jobs CI et `publish-and-sign` sont verts.
2. Dans les variables GitHub Actions, régler `SECURITY_GATE_MODE=block` et noter la date.
3. La branche locale `vulnerable-demo` est déjà préparée avec un jeton factice et un appel shell injectable. Mettre `SECURITY_GATE_MODE=block`, puis pousser cette branche seulement pour la démonstration. Bandit local a confirmé un finding High; 9 tests unitaires passent sur cette branche.
4. Ouvrir le lien Actions. Ne pas exposer un rapport qui contiendrait une valeur sensible.

> État observé le 23 décembre 2026 : la branche locale `vulnerable-demo` existe et Bandit signale un High; elle a été testée dans Actions en mode audit (run `51468647008`). Le gate n’a pas bloqué; le scénario en mode block reste à exécuter.

## Déroulé — 5 à 8 minutes

### 1. Montrer le commit vulnérable

Présenter la branche et le commit de démonstration. Expliquer le défaut choisi et préciser que la valeur insérée est factice et non réutilisable. Montrer que la démonstration locale reste liée à loopback.

### 2. Montrer le blocage

Pousser le commit de démo vers sa branche. Dans GitHub Actions, ouvrir le run. Montrer le finding et son niveau dans le résumé du gate. Le run doit échouer en mode block. Noter l’URL, SHA et durées. Si le run passe, ne pas prétendre que le gate fonctionne : vérifier le rapport et la variable.

### 3. Corriger

Retirer la valeur de test/le défaut, faire le correctif et ajouter ou mettre à jour un test. Lancer Ruff, pytest, coverage et pre-commit. Relire le diff pour confirmer qu’aucune chaîne de test n’a été laissée sur `main`.

### 4. Montrer le succès

Pousser le correctif et montrer un run block vert. Sur `main`, montrer la publication GHCR par digest, le SBOM CycloneDX, la signature Cosign et sa vérification. Relever les valeurs sans les arrondir arbitrairement.

### 5. Présenter les métriques

Comparer les runs liés : sévérités avant/après, couverture, durée, faux positifs confirmés et délai réel entre détection et correctif. Utiliser le rapport de tests et compléter `metrics.csv`.

## Conditions d’arrêt

Interrompre si une valeur réelle apparaît dans un log, si le staging n’est pas local/isolé, si le gate est en audit, si un rapport manque ou si la signature échoue. Une erreur de scanner est un échec, jamais un succès.
