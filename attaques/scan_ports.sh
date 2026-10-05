#!/bin/bash
# Scénario 1 : scan de ports (reconnaissance réseau)
# Lance un scan nmap depuis l'attaquant vers la cible DVWA.

# --- Paramètres ---
CIBLE="dvwa"
ATTAQUANT="attaquant"

# --- Horodatage de début (en UTC, pour le calcul du MTTD) ---
DEBUT=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
echo "=================================================="
echo "Scénario   : scan de ports (nmap)"
echo "Cible      : $CIBLE"
echo "Début (UTC): $DEBUT"
echo "=================================================="

# --- Lancement de l'attaque ---
docker compose -f infra/docker-compose.yml exec -T "$ATTAQUANT" \
    nmap -sV -p 1-1000 "$CIBLE"

# --- Horodatage de fin ---
FIN=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
echo "=================================================="
echo "Fin (UTC)  : $FIN"
echo "=================================================="
