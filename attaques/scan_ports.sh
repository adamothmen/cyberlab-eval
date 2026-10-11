#!/bin/bash
# Scénario 1 : scan de ports (reconnaissance réseau)
# Lance un scan nmap depuis l'attaquant vers DVWA
# ET enregistre l'attaque dans donnees_test/attaques.json (pour le moteur de Rahma).

# --- Paramètres ---
CIBLE="dvwa"
ATTAQUANT="attaquant"
COMPOSE="infra/docker-compose.yml"
FICHIER_ATTAQUES="donnees_test/attaques.json"

# --- Récupérer les IP automatiquement ---
IP_ATTAQUANT=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$ATTAQUANT")
IP_CIBLE=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$CIBLE")

# --- Horodatage de début (UTC) ---
DEBUT=$(date -u +"%Y-%m-%dT%H:%M:%S.%3NZ")
ID_ATTAQUE="ATK-$(date -u +"%Y%m%d-%H%M%S")"

echo "=================================================="
echo "Scénario    : scan de ports (nmap)"
echo "ID attaque  : $ID_ATTAQUE"
echo "Attaquant   : $IP_ATTAQUANT"
echo "Cible       : $CIBLE ($IP_CIBLE)"
echo "Début (UTC) : $DEBUT"
echo "=================================================="

# --- Lancement de l'attaque ---
docker compose -f "$COMPOSE" exec -T "$ATTAQUANT" nmap -sV -p 1-1000 "$CIBLE"

# --- Horodatage de fin (UTC) ---
FIN=$(date -u +"%Y-%m-%dT%H:%M:%S.%3NZ")
echo "=================================================="
echo "Fin (UTC)   : $FIN"
echo "=================================================="

# --- Enregistrer l'attaque dans le fichier JSON ---
jq --arg id "$ID_ATTAQUE" \
   --arg sc "scan_ports" \
   --arg outil "nmap" \
   --arg src "$IP_ATTAQUANT" \
   --arg dst "$IP_CIBLE" \
   --arg deb "$DEBUT" \
   --arg fin "$FIN" \
   '. += [{id_attaque:$id, scenario:$sc, outil:$outil, ip_source:$src, ip_cible:$dst, debut:$deb, fin:$fin}]' \
   "$FICHIER_ATTAQUES" > /tmp/attaques.tmp && mv /tmp/attaques.tmp "$FICHIER_ATTAQUES"

echo "Attaque enregistrée dans $FICHIER_ATTAQUES"
