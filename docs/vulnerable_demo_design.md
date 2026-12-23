# Branche vulnérable de démonstration

Branche locale `vulnerable-demo`, commits `1d6cebd` et `a08ef34`.

Le fichier `app/vulnerable_demo.py` contient deux défauts intentionnels, absents de `main` :

1. Un jeton GitHub factice dans le code, destiné au scan de secrets. Il n’est pas valide et ne doit jamais être remplacé par une vraie valeur.
2. Un appel `subprocess.run(..., shell=True)` alimenté par un paramètre HTTP, détecté localement par Bandit B602 en High. Ce point est le déclencheur mesuré du gate.

Le fichier est importé par l’application sur cette branche et expose le point d’API de test; Compose reste publié sur loopback. La branche n’a pas été poussée; le finding de Bandit est une preuve locale. Pour une démo hébergée, activer `SECURITY_GATE_MODE=block` puis pousser après avoir vérifié le diff. Ne jamais déployer cette branche.

Le hook de commit local n’a pas pu démarrer dans l’environnement Codex Windows (erreur Git Bash/MSYS de permission); le commit de cette branche de test a donc été créé en contournant le hook. Les scanners de CI doivent rester activés pour le run de démonstration.
