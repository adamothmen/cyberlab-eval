# CyberLab-Eval — Règles du projet

## Le projet
Laboratoire de cybersécurité isolé sous Docker : on lance des attaques contrôlées,
on les détecte avec Suricata, Zeek et Wazuh, et on mesure l'efficacité de la défense
(taux de détection, MTTD, MTTR, faux positifs, attaques non détectées).
Projet universitaire (ISET'Com, spécialité SR), binôme, 3 mois, soutenance fin décembre.

## Qui nous sommes
- Deux étudiants DÉBUTANTS. Nous devons comprendre et expliquer tout le code au jury.
- Réponds en FRANÇAIS SIMPLE. Explique chaque terme technique.
- Avant de modifier : explique ce que tu vas faire et pourquoi. Après : dis comment tester.
- Préfère toujours la solution la plus SIMPLE et lisible, même si elle est moins élégante.

## Environnement
- VM Ubuntu 24.04 (cyberlab-vm) dans VMware : 8 Go RAM, 4 vCPU, 60 Go.
- Docker 29 + Docker Compose v5 (commande : `docker compose`, avec un espace).
- La RAM est limitée : évite les images lourdes, préviens si un service consomme beaucoup.
- Partie de ce poste : infrastructure, labo Docker, cibles, scénarios d'attaque,
  détection (Suricata → Zeek → Wazuh, dans cet ordre), collecte des logs.
  Le binôme fait l'évaluation et le dashboard sur un autre PC.

## Structure
- `docs/` : documentation et journal de bord (`docs/journal.md`).
- Les autres dossiers seront ajoutés au fur et à mesure (approche incrémentale).

## RÈGLES DE SÉCURITÉ (obligatoires)
- Toutes les attaques visent UNIQUEMENT des conteneurs du labo, sur des réseaux Docker du projet.
- JAMAIS de cible externe : pas d'IP publique, pas de domaine Internet, pas le réseau de l'hôte.
- Les cibles vulnérables (DVWA, Juice Shop...) ne doivent jamais être exposées hors de la VM :
  pas de ports publiés sur 0.0.0.0 ; si besoin, uniquement 127.0.0.1.
- Pas de vrai malware. Les données exfiltrées sont toujours FICTIVES.
- Aucun mot de passe, clé ou token dans Git.

## RÈGLES DE TRAVAIL
- Approche incrémentale : une petite étape à la fois, testée avant la suivante.
- Ne modifie PAS un fichier qui fonctionne sans le demander d'abord.
- Ne supprime jamais de fichiers, conteneurs, volumes ou images sans demander.
- Pas de `sudo` sans expliquer pourquoi et demander.
- Ne fais pas de commit Git toi-même : propose le message, nous faisons le commit.
- Après une étape importante, propose une entrée courte pour `docs/journal.md`
  (décision, problème, solution, résultat).
