# Carnet de bord — CyberLab-Eval

Projet de 3e année SR — ISET'Com Tunis. Soutenance : fin décembre 2026.

| Partie | Responsable | Machine |
|---|---|---|
| A — Infrastructure & détection (VM, Docker, attaques, Suricata/Zeek/Wazuh) | Adam | ASUS TUF 24 Go |
| B — Évaluation & visualisation (moteur, API, base, dashboard, rapports) | Rahma | Lenovo ThinkPad 16 Go |

## Règles d'utilisation de ce carnet

1. **Toujours `git pull` avant de modifier ce fichier.**
2. Chacun écrit **uniquement dans sa partie** (A ou B). Les décisions communes vont dans le tableau des décisions.
3. Une entrée à la fin de chaque séance de travail, même courte.
4. Toujours noter : **ce qui a été fait, pourquoi, les problèmes, les solutions, le résultat.**
5. Une capture d'écran importante → la mettre dans `docs/captures/` et écrire son nom ici.

### Modèle d'entrée (à copier)

```
### JJ/MM/AAAA — Titre court
**Fait :**
-
**Pourquoi :**
-
**Problèmes → solutions :**
-
**Résultat / preuve :** (commit, capture, chiffre)
-
**Notions apprises :**
-
```

---

## Décisions communes

| N° | Date | Décision | Raison principale | Proposé par |
|---|---|---|---|---|
| D-01 | 02/10/2026 | Labo dans une VM Ubuntu 24.04 (VMware), Docker dans la VM | Capture réseau simple, snapshots, double isolation, doc des outils écrite pour Linux | Adam |
| D-02 | 03/10/2026 | Un seul dépôt GitHub **privé** : `adamothmen/cyberlab-eval` | Contiendra des scripts d'attaque ; un seul endroit pour le code des deux | Adam |
| D-03 | 05/10/2026 | Structure des dossiers séparée par responsabilité ; `logs/` = point d'échange entre A et B | Travailler en parallèle sans conflits Git | Rahma |
| D-04 | 05/10/2026 | `.gitignore` commun : logs, pcap, secrets, Python, base SQLite, rapports générés | Ne pas mettre en ligne des fichiers lourds ou secrets | Adam + Rahma |
| D-05 | — | Ordre des outils de détection : Suricata → Zeek → Wazuh | Wazuh est le plus lourd, on le garde pour la fin | Les deux |
| D-06 | 05/10/2026 | *(proposition)* Ce carnet (`docs/journal.md`) est la version officielle ; Adam en garde une copie dans son projet Claude | Une seule version à jour ; l'assistant garde le contexte | Adam |
| D-07 | 05/10/2026 | *(proposition)* Fichiers communs (`.gitignore`, `CLAUDE.md`, `README.md`) : on se prévient avant de les modifier | Éviter un nouveau conflit comme celui du `.gitignore` | Adam |

| D-09 | 05/10/2026 | Format commun des alertes : outil, horodatage, ip_source, ip_destination, signature, severite | Le moteur lit un seul format ; chaque outil sera converti vers ce format (normalisation) | Rahma |
| D-10 | 07/10/2026 | Pas de MTTR : le projet mesure la détection, pas la réponse | Outils en mode détection seule (pas de blocage) ; ajouter une réponse automatique dépasse le temps et le niveau du projet | Adam + Rahma |
---

## Partie A — Infrastructure & détection (Adam)

### 02/10/2026 — Choix de l'environnement du labo
**Fait :**
- Comparaison Docker Desktop (Windows) vs Ubuntu dans une VM VMware.
  - Docker Desktop : + installation facile, + interface graphique, + RAM dynamique ; − capture réseau difficile, − conflit Hyper-V/VMware, − dépannage sur deux couches, − pas de snapshot.
  - VM Ubuntu : + capture réseau simple, + doc applicable, + snapshots, + double isolation, + même environnement pour le binôme ; − terminal, − RAM fixe.
- Choix final : Ubuntu dans VMware (→ D-01). VS Code Remote-SSH prévu plus tard pour éditer les fichiers de la VM depuis Windows (pas encore installé).

### 02-03/10/2026 — Étape 1 : environnement de base ✅
**Fait :**
- VM `cyberlab-vm` : Ubuntu 24.04.5 LTS, 8 Go RAM, 4 vCPU, 60 Go disque, réseau **NAT** (la VM a Internet mais n'est pas visible depuis le réseau réel).
- Utilisateur `cyberlab`, hostname `cyberlab-vm` (changé avec `hostnamectl` + `/etc/hosts`).
- Docker 29.8.2 + Docker Compose v5.6.0, installés depuis le dépôt officiel (paquets vérifiés par clé GPG).
- Utilisateur `cyberlab` ajouté au groupe `docker` (pas besoin de `sudo`). Limite : groupe docker = équivalent root ; accepté car la VM est un labo isolé.
- Test : conteneur Alpine → hostname propre + IP `172.17.0.2`.

**Pourquoi :**
- Dépôt officiel Docker plutôt que `docker.io` (ancien) ou snap (problèmes de droits sur les fichiers de logs).

**Notions apprises :**
- Image = modèle ; conteneur = instance qui tourne.
- `docker run --rm` = conteneur supprimé à la fin → toujours repartir d'un état propre (principe de la réinitialisation, Module 1).
- Chaque `docker run` crée un nouveau conteneur (nouveau nom, nouvelle instance).

**Problèmes → solutions :**
- `piix4_smbus: SMBus Host Controller not enabled` au démarrage → sans impact (composant non simulé par VMware).

### 03/10/2026 — Blocages de la VM ✅
**Problèmes → solutions :**
- Symptôme : clavier et souris de la VM gelés (Windows OK). Même problème sur une ancienne VM Ubuntu → cause côté Windows.
- Diagnostic : RAM Windows OK (8,3/23,6 Go). `msinfo32` → VBS « Running » + hyperviseur détecté.
- Essai 1 : accélération 3D désactivée, son/CD/disquette supprimés → toujours bloqué → cause écartée.
- Essai 2 : Intégrité de la mémoire + Hyper-V désactivés sous Windows → VM stable (test de 15 min).
- Cause : VMware tournait au-dessus d'Hyper-V (mode lent et instable).
- Compromis sécurité : protection du noyau Windows réduite. Mesures : Defender et Secure Boot actifs, aucun outil d'attaque sur Windows, réactivation prévue après le projet.
- Effet secondaire : WSL2 / Docker Desktop / émulateur Android (sans pilote AEHD) ne marchent plus.

**Notions apprises :**
- Démarche de diagnostic : observer → hypothèses → tester **une cause à la fois** → conclure.

### 03/10/2026 — Étape 2 : outils de travail ✅
**Fait :**
- Dépôt Git créé dans la VM ; `README.md`, `CLAUDE.md`, `docs/journal.md`.
- Claude Code installé **dans la VM** (version 2.1.288), mode avec permission. Installé dans la VM et pas sur Windows : il voit Docker et le labo, et ses erreurs restent dans la VM.
- `CLAUDE.md` : règles pour Claude Code (contexte, français simple, attaques seulement sur les conteneurs du labo, ports des cibles sur 127.0.0.1, données fictives, aucun secret dans Git, pas de commit par Claude Code). Testé : Claude Code résume correctement les règles de sécurité.
- GitHub privé, authentification par **clé SSH ed25519** (clé privée uniquement dans la VM), empreinte de GitHub vérifiée (protection contre le man-in-the-middle).

**Problèmes → solutions :**
- `sign_and_send_pubkey: ... agent refused operation` → l'agent SSH n'avait pas encore la phrase secrète → résolu en relançant (si ça revient : `ssh-add ~/.ssh/id_ed25519`).
- `Repository not found` → adresse `VOTRE_NOM` copiée telle quelle → corrigée avec `git remote set-url`.

### 05/10/2026 — Collaboration Git et fichiers communs ✅
**Fait :**
- Rahma invitée comme collaboratrice sur le dépôt GitHub.
- Création du `.gitignore` (logs, captures `.pcap`, `.env`, fichiers Python, `.vscode/`).
- `git pull` : récupération de la structure créée par Rahma (commit `bd440c3`) puis de ses ajouts au `.gitignore` (commit `f4617a5`) → *fast-forward*, sans conflit.
- Relecture des ajouts de Rahma au `.gitignore` (`*.db`, `*.sqlite`, `rapports/*`) → corrects.
- Correction de la règle des logs : `logs/` → `logs/*` + `!logs/.gitkeep`. Vérifié avec `git check-ignore -v`.
- `CLAUDE.md` mis à jour : nouvelle structure du projet, interdiction pour Claude Code de modifier `backend/`, `dashboard/`, `rapports/` sans demander, et il propose les entrées du carnet au lieu de les écrire.

**Pourquoi :**
- `.gitignore` créé **avant** le labo : un secret envoyé sur GitHub reste dans l'historique.
- `logs/` ignoré entièrement → Git ne regarde plus dans le dossier, donc aucune exception possible. Avec `logs/*`, l'exception `!logs/.gitkeep` fonctionne.

**Problèmes → solutions :**
- `fatal: not a git repository` → commande lancée dans `~` au lieu de `~/cyberlab-eval`, et `.gitignore` créé au mauvais endroit → déplacé avec `mv`, puis `cd ~/cyberlab-eval`.
- `git pull` → `Connection reset by 140.82.121.3 port 22` → coupure passagère, résolu en relançant. Solution de secours si ça revient (réseau qui bloque le port 22) : SSH par le port 443 (`ssh.github.com`) dans `~/.ssh/config`.

**Résultat / preuve :**
- Push ASUS → pull Lenovo et push Lenovo → pull ASUS : OK dans les deux sens.
- Commit `.gitignore` + `CLAUDE.md` : *(hash à compléter)*.

**Notions apprises :**
- Le prompt (`~` ou `~/cyberlab-eval`) indique le dossier actuel : toujours le regarder avant une commande `git` ou `claude`.
- `.gitkeep` : Git ne suit pas les dossiers vides.
- `git check-ignore -v` : indique si un fichier est ignoré et par quelle règle (résultat vide = non ignoré).
- `git show <commit>` : voir ce qu'un commit a changé. `git diff` : relire ses changements avant un commit.
- *Fast-forward* : Git ajoute simplement les nouveaux commits, sans fusion ni conflit.

**À faire :**
- Discuter avec Rahma de l'échange des données A → B : `logs/` est ignoré par Git, donc les alertes de la VM n'arrivent pas sur le Lenovo par Git (voir D-03).

### Snapshots de la VM
| Nom | Contenu |
|---|---|
| `01-ubuntu-propre` | Ubuntu installé et à jour, open-vm-tools |
| `02-docker-installe` | + Docker et Docker Compose |
| `03-vm-stable` | + hostname, correction des blocages |

### 05/10/2026 — Décision sur l'isolement du labo (D-08)
**Décision :** réseau Docker du labo en `internal: false`, mais ports des cibles
publiés uniquement sur `127.0.0.1`.
**Pourquoi :** l'isolement repose sur plusieurs couches (défense en profondeur),
pas sur une seule option :
  1. la VM est en NAT → invisible depuis le réseau réel ;
  2. les ports des cibles sont liés à 127.0.0.1 → accessibles seulement depuis la VM ;
  3. l'attaquant est dans un réseau Docker dédié.
Avec `internal: true`, on ne pouvait pas publier le port 8080, donc pas ouvrir DVWA
dans Firefox (utile pour la démo et les captures). Compromis choisi : voir la cible
tout en gardant un isolement sérieux.

### 05/10/2026 — Étape 3 : premier labo Docker (réseau + cible + attaquant) ✅
**Fait :**
- Exercice réseaux Docker : réseau de test `--internal` (plage 10.10.0.0/24).
  - Conteneurs se joignent par leur nom (DNS interne de Docker).
  - Ping vers Internet (8.8.8.8) depuis le réseau interne → échec → isolement prouvé
    (capture : docs/captures/isolement-internal.png).
  - Interface `br-xxxx` du réseau repérée sur la VM (= là où Suricata écoutera).
- Fichier `infra/docker-compose.yml` : réseau `labnet` (10.10.0.0/24) + cible DVWA.
  - Port publié sur 127.0.0.1:8080 seulement (règle de sécurité).
- DVWA testé : page d'accueil OK dans Firefox, connexion admin/password, niveau Low.
  (captures : dvwa-accueil.png, dvwa-securite-low.png)
- Ajout d'un conteneur `attaquant` : image construite depuis un Dockerfile
  (Debian slim + nmap, curl, ping) → image légère et maîtrisée (pas de Kali, trop lourd).
- Attaquant et cible sur le même réseau → l'attaquant joint `dvwa` par son nom.
**Pourquoi :**
- Docker Compose = tout le labo dans un fichier, lancé/arrêté en une commande
  (reproductible + réinitialisable = Modules 1 du projet).
- Dockerfile pour l'attaquant = on sait exactement quels outils sont installés.
**Problèmes → solutions :**
- `internal: true` empêche la publication du port 8080 → DVWA invisible dans Firefox.
  Testé d'abord depuis un conteneur (wget) → 302 Found → cible OK.
  Puis passage en `internal: false` pour pouvoir ouvrir DVWA dans le navigateur.
- `curl: not found` dans un conteneur sur réseau internal → pas d'Internet pour l'installer
  → utilisé `wget` (déjà présent dans Alpine).
**Notions apprises :**
- Réseau Docker, DNS interne par nom, option `--internal`, défense en profondeur.
- Image = toute faite (`image:`) ; construite = via un Dockerfile (`build:`).
- Ports : `"127.0.0.1:8080:80"` = porte ouverte seulement pour la VM.
- `docker compose up -d`, `ps`, `logs`, `exec`, `down`.

### 05/10/2026 — Étape 4-5 : premier scénario d'attaque + script horodaté ✅
**Fait :**
- Scan de ports avec nmap depuis l'attaquant vers DVWA (`nmap -sV -p 1-1000 dvwa`)
  → découvre 80/tcp open, Apache 2.4.25.
- Script `attaques/scan_ports.sh` : lance le scan ET enregistre l'heure de début/fin en UTC.
  Rendu exécutable avec `chmod +x`.
**Pourquoi :**
- Le scan de ports = reconnaissance, 1ʳᵉ étape d'une attaque, facile à détecter → bon
  premier scénario pour Suricata.
- Script = scénario reproductible + horodatage = base du calcul du MTTD.
**Problème important → solution :**
- Décalage d'1 h entre l'heure des conteneurs (UTC) et l'heure de la VM (Tunis, UTC+1).
  → Risque : MTTD faux. Solution : tout horodater en UTC (`date -u`), comme les vrais SIEM.
**Notions apprises :**
- Port, scan de ports, nmap (`-sV`, `-p`), reconnaissance.
- Script bash : `#!/bin/bash`, variables, `date -u`, format ISO 8601.
- Synchronisation du temps en UTC = condition pour des mesures justes.
**À faire (à discuter avec Rahma) :**
- Comment transférer les alertes de la VM (A) vers le moteur (B) : `logs/` est ignoré par Git.
- Format commun des données d'alerte (le « contrat » A↔B).

---

## Partie B — Évaluation & visualisation (Rahma)

### 03/10/2026 — Structure du projet
**Fait :**
- Installation et configuration de Git sur le Lenovo (Windows, Git Bash, Git 2.50).
- Création de la structure des dossiers :
  - `infra/`, `attaques/` → partie A ;
  - `backend/api/` (API FastAPI), `backend/moteur/` (calcul des indicateurs), `backend/base/` (SQLite) → partie B ;
  - `donnees_test/` (fausses données au même format que les vraies alertes), `dashboard/`, `rapports/` → partie B ;
  - `logs/` → point d'échange : A y dépose les alertes, B les lit ;
  - `docs/captures/`, `docs/schemas/` → pour le rapport.
- Fichiers `.gitkeep` pour que Git garde les dossiers vides.

**Pourquoi :**
- Un dossier = une responsabilité → on travaille en parallèle sans se gêner.
- `donnees_test/` permet de développer le moteur et le dashboard **avant** que le labo soit prêt.

### 05/10/2026 — Fusion dans le dépôt commun
**Fait :**
- Adam avait déjà créé le dépôt GitHub. Mon dépôt local (jamais envoyé) a été renommé `cyberlab-eval-ancien`.
- Invitation acceptée comme collaboratrice, puis `git clone` du dépôt commun.
- Copie de la structure dans le dépôt commun → commit `bd440c3`.
- Ajout au `.gitignore` : `*.db`, `*.sqlite`, `rapports/*` → commit `f4617a5`.

**Problèmes → solutions :**
- `mv: Device or resource busy` → le dossier était ouvert dans un autre programme → fermé, puis relancé.
- Conflit sur `.gitignore` : créé par nous deux en même temps. `git pull` refusé (`Your local changes would be overwritten`).
  → `git restore --staged .gitignore` puis `git pull` → on garde celui d'Adam, puis on ajoute les lignes manquantes à la fin.
  → Leçon : `git pull` **avant** de commencer, et se répartir qui crée les fichiers communs.
- Avertissement `LF will be replaced by CRLF` : Windows et Linux n'écrivent pas les fins de ligne pareil. Git convertit automatiquement ; pas de problème pour l'instant. À surveiller pour les scripts `.sh`.

**Notions apprises :**
- Zone de préparation (*staging area*) : ce qui ira dans le prochain commit (`git add`).
- `clone` = copier un dépôt existant ; `init` = en créer un nouveau.
- `>>` ajoute à la fin d'un fichier ; `>` l'écrase.

---

## Idées pour le rapport (à compléter au fil du projet)
- Chapitre « Organisation du travail » : répartition A/B, Git, règles du carnet, conflit `.gitignore`.
- Chapitre « Environnement » : comparaison Docker Desktop vs VM (tableau D-01), problème Hyper-V.
- Limites déjà connues : groupe docker = root ; protection du noyau Windows réduite pendant le projet.
- Démarche de diagnostic (blocages VM) : bon exemple de méthode « une hypothèse à la fois ».



Installation de Python 3.14.7, création de .venv, FastAPI 0.142.2 et Uvicorn 0.54.0. requirements.txt → commit 188b12e.
Problème : push refusé (fetch first), car les historiques avaient divergé. Solution : git config pull.rebase false, puis git pull --no-edit, puis git push.
Notions apprises : environnement virtuel, pip, requirements.txt (reproductibilité), merge.

- Limites du moteur :
  - la fenêtre de 120 s est un compromis (trop court → vraies détections comptées comme faux positifs ; trop long → fausses associations) ; à ajuster avec les vrais tests ;
  - 0 % de détection ne fait pas la différence entre « outil actif qui n'a rien vu » et « outil non actif » ;
  - les MTTD par outil ne sont pas calculés sur les mêmes attaques → comparer sur les attaques communes ;
  - labo = peu de trafic normal → peu de faux positifs, moins réaliste qu'un vrai réseau.
- Chapitre « Moteur d'évaluation » : tableau des résultats + vérification manuelle des calculs.

### 05/10/2026 — Squelette de l'API FastAPI (v0.1) ✅
**Fait :**
- Python 3.14.7, environnement virtuel `.venv`, FastAPI 0.142.2 + Uvicorn 0.54.0, `backend/requirements.txt`.
- `donnees_test/campagne_test.json` : 3 attaques + 4 alertes au format commun (outil, horodatage, ip_source, ip_destination, signature, severite).
  Cas prévus : ATK-1 détectée par 2 outils, ATK-2 par 1 outil, ATK-3 non détectée, AL-4 = faux positif.
- `backend/api/main.py` : endpoints `GET /`, `GET /attaques`, `GET /alertes?outil=...`.
- Tests dans le navigateur et sur `/docs` : tout fonctionne.

**Pourquoi :**
- FastAPI : même langage que le moteur (Python), documentation interactive automatique (`/docs`, standard OpenAPI), vérification des données.
- Les alertes ne contiennent pas l'identifiant de l'attaque : comme les vrais outils, elles n'ont que l'heure et les IP. Le lien sera fait par le moteur (corrélation).
- API sur `127.0.0.1` seulement : pas accessible depuis le réseau.

**Problèmes → solutions :**
- `git push` refusé (`fetch first`) : historiques divergents → `git config --global pull.rebase false`, `git pull --no-edit`, `git push`.
- `ERR_CONNECTION_REFUSED` dans le navigateur : serveur arrêté par erreur (Ctrl + C) → relancé, terminal laissé ouvert.

**Résultat / preuve :** commit `188b12e` (requirements), commit de l'API, capture `docs/captures/api-v01-docs.png`.

**Notions apprises :** API, endpoint, JSON, requête GET, code 200, port, environnement virtuel, merge, corrélation.

### 07/10/2026 — Moteur d'évaluation : corrélation + 4 indicateurs ✅
**Fait :**
- `backend/moteur/correlation.py` : relie chaque alerte à une attaque.
  - Règle 1 (machines) : l'alerte concerne l'attaquant ET la cible, dans un sens ou dans l'autre.
  - Règle 2 (temps) : l'alerte arrive entre le début de l'attaque et début + 120 s (`FENETRE_SECONDES`).
  - Alerte reliée à aucune attaque → faux positif.
- `backend/moteur/indicateurs.py` : 
  - taux de détection (global et par outil) = attaques détectées / attaques lancées ;
  - attaques non détectées ;
  - MTTD = moyenne des délais entre le début de l'attaque et sa PREMIÈRE alerte (attaques détectées seulement) ;
  - taux de faux positifs = alertes non reliées / total des alertes.
- Chaque indicateur a d'abord été calculé à la main, puis comparé au résultat du programme : identique.

**Résultats sur `campagne_test.json` :**
| Indicateur | Global | Suricata | Zeek | Wazuh |
|---|---|---|---|---|
| Taux de détection | 66,7 % | 66,7 % | 33,3 % | 0 % |
| MTTD | 8,0 s | 8,0 s | 9,0 s | non calculable |
| Taux de faux positifs | 25 % | 33,3 % | 0 % | non calculable |
| Attaques non détectées | ATK-3 | | | |

**Pourquoi :**
- Les outils ne savent pas à quelle attaque correspond leur alerte → la corrélation est indispensable.
- Ensemble (`set`) pour le taux de détection : une attaque vue par 2 outils ne compte qu'une fois.
- Première alerte pour le MTTD : l'attaque est découverte dès la première alerte.
- `None` au lieu de 0 quand il n'y a pas de données : 0 s ou 0 % serait trompeur.
- Une fonction = une responsabilité (corrélation séparée des indicateurs) → plus facile à tester et à expliquer.

**Problèmes → solutions :**
- `ModuleNotFoundError: backend` en lançant `indicateurs.py` directement → lancer comme module : `python -m backend.moteur.indicateurs`.

**Expérience :** AL-2 déplacée à 10:03 (180 s après le début) → plus reliée à ATK-1, comptée comme faux positif. Montre l'effet de la fenêtre de temps. Fichier restauré avec `git restore`.

**Résultat / preuve :** commits `5f04119`, `490692f`, `974868e`, `cafd687` ; captures `06-correlation-resultat.png` à `09-faux-positifs.png`.

**Notions apprises :** corrélation, fenêtre de temps, `datetime` / `timedelta`, ensemble (`set`), compréhension de liste et de dictionnaire, `python -m`, `git restore`, faux positif, fatigue des alertes, SOC.




