# Rapport de tests — état initial et état corrigé

## Périmètre des preuves

Ce rapport sépare les observations disponibles des mesures absentes. Le dépôt contient `main` ainsi que la branche de démo `vulnerable-demo`, et les commits main précédents incluent `e523a3e` (staging/ZAP), `f2e40b3` (SBOM/signature) et `6843740` (correction du nom GHCR). Le mainteneur a indiqué que le run `e523a3e` a réussi en **2 min 25 s** et que le run après la correction GHCR est vert. Les durées du run signé et des jobs individuels ne sont pas disponibles. Le résumé Actions du run vulnérable `51468647008` donne les totaux agrégés; les rapports JSON bruts et le détail par scanner ne sont pas archivés.

## Mesures reproductibles sur l’état actuel de `main`

| Mesure | Résultat observé | Source et interprétation |
| --- | --- | --- |
| Tests unitaires | 9 passés | `python -m pytest -q` exécuté localement dans cette phase. |
| Couverture de code | 74 % affichés par coverage.py; 55 statements, 13 non couverts, 2 branches | `coverage run --branch --source=app -m pytest -q` sur les 9 tests. La colonne `Cover` de coverage.py inclut statements et branches. `app/database.py` : 45 %; `app/main.py` : 91 %. |
| Ruff lint | Passé | `python -m ruff check .` exécuté localement. |
| Ruff format | 7 fichiers déjà formatés | `python -m ruff format --check .` exécuté localement. |
| Compose | Validation locale antérieure passée | `docker compose config --quiet` validé lors de la phase précédente; non relancé ici car les conteneurs locaux étaient arrêtés. |
| Durée pipeline | 2 min 25 s | Valeur affichée et communiquée par le mainteneur pour `e523a3e`, avant le job de signature. Ce n’est pas une moyenne. |
| Bandit | 0 finding dans le rapport local | `work/bandit-local.json`, horodaté `2026-12-23T22:17:22Z`, périmètre `app`, `errors: []`. Cette mesure ne remplace pas le rapport GitHub. |
| Findings agrégés (run `51468647008`) | 6 secrets; 0 Critical, 61 High, 73 Medium, 77 Low | Résumé Actions en mode audit. Ces occurrences additionnées entre scanners peuvent se chevaucher; elles ne sont pas nécessairement 211 vulnérabilités uniques. Détail brut par scanner non conservé. |
| Faux positifs | Non mesuré | Aucun registre de triage avec décisions n’a été fourni. |
| Temps de correction vulnérabilité | Non mesuré | Aucune paire d’horodatages détection/correctif archivée. Le correctif de nom GHCR est un incident de pipeline, pas un MTTR applicatif. |
| Comparaison vulnérable → corrigé | Pas encore démontrée | La branche locale `vulnerable-demo` passe 9 tests et Bandit y détecte un finding High; elle n’a pas encore été poussée ni exécutée dans GitHub Actions. |

## Événements pipeline réels

- Le run du commit `e523a3e` a été communiqué comme réussi avec une durée affichée de 2 min 25 s.
- Le run de `f2e40b3` a échoué à la publication GHCR avec `denied`; les layers avaient été envoyés mais la publication a été refusée.
- Le commit `6843740` a corrigé le chemin d’image GHCR. Le mainteneur a ensuite indiqué que le run est vert. Sa durée et son digest n’ont pas été transmis.
- L’échec GHCR n’est pas un finding de vulnérabilité.

## Comparaison avant/après à compléter

| Indicateur | Branche vulnérable, mode block | `main` corrigée, mode block | État |
| --- | ---: | ---: | --- |
| Secrets détectés | 6 occurrences agrégées | Main: non mesuré dans le run correspondant | Résumé Actions; le nombre d’occurrences peut inclure des doublons entre scanners. |
| Critical / High / Medium / Low | 0 / 61 / 73 / 77 dans `51468647008` | À mesurer sur un run main en block | Résumé agrégé Actions; ventilation par outil et déduplication restent à faire. |
| Résultat du gate | Run vert en audit; block non essayé | CI + publication/signature signalées vertes après `6843740` | `publish-and-sign` ignoré sur la branche vulnérable, car réservé à `main`. |
| Durée totale et jobs | À mesurer | À mesurer pour le run signé | Seul l’ancien run a une durée observée. |
| Tests / couverture | 9 tests; 75 % Actions | 9 tests; 74 % local | Résumé du run vulnérable `51468647008`; couverture combinée des statements/branches. |
| Faux positifs confirmés | À mesurer | À mesurer | Pas de registre de triage. |
| Temps jusqu’au correctif | À mesurer | À mesurer | Les heures de détection et du commit correctif manquent. |

## Protocole de collecte

1. Mettre `SECURITY_GATE_MODE=block` dans les variables Actions et noter la date.
2. Créer un nouveau run de la branche vulnérable après le changement de variable; le run `51468647008` était en audit.
3. Pousser un nouveau commit de démonstration sur `vulnerable-demo` pour déclencher un run frais; relever l’URL, SHA, durées, sortie Gitleaks et résumé par sévérité.
4. Corriger le finding, noter l’heure du commit correctif, pousser et relever le run vert.
5. Calculer le délai à partir des timestamps observés. Enregistrer comme faux positif seulement après triage humain.
6. Ajouter les données à `metrics.csv`; conserver les liens des runs et les rapports expurgés nécessaires.

Ne pas remplacer une valeur « à mesurer » par une estimation présentée comme un résultat.
